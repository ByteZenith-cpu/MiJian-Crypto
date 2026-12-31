"""MJF1 file container. Only the filename and file data are encrypted as records."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import os
import secrets
import struct
import re
import tempfile

from Crypto.Cipher import AES
from Crypto.Protocol import HPKE
from message_codec import public
from network import local_path
from notes import password, ROUNDS

MAGIC = b'MJF1.'
LIMIT = 1_000_000_000
CHUNK = 1024 * 1024
PREFIX = struct.Struct('>5scQ8sH')
WRAPPED = {b'S': 16, b'P': 80}
INFO = b'MiJian/MJF1/file-key'


class FileError(ValueError):
    pass


class Cancelled(Exception):
    pass


def require(valid, reason='format'):
    if not valid:
        raise FileError(reason)


def read_exact(stream, count):
    data = stream.read(count)
    require(len(data) == count)
    return data


def derive(phrase, salt):
    return hashlib.pbkdf2_hmac('sha256', password(phrase), salt, ROUNDS, 32)


def envelope(recipient, phrase):
    if recipient is None:
        salt = secrets.token_bytes(16)
        return b'S', salt, derive(phrase, salt)
    key = secrets.token_bytes(32)
    ctx = HPKE.new(receiver_key=public(recipient), info=INFO, aead_id=HPKE.AEAD.AES256_GCM)
    return b'P', ctx.enc + ctx.seal(key), key


def unwrap(mode, wrapped, phrase, identities):
    if mode == b'S':
        return derive(phrase, wrapped)
    for identity in identities:
        try:
            ctx = HPKE.new(receiver_key=identity, enc=wrapped[:32], info=INFO,
                           aead_id=HPKE.AEAD.AES256_GCM)
            return ctx.unseal(wrapped[32:])
        except ValueError:
            continue
    raise FileError('recipient')


@dataclass(frozen=True)
class Header:
    mode: bytes
    size: int
    nonce: bytes
    name_size: int
    wrapped: bytes

    @property
    def encoded(self):
        return PREFIX.pack(MAGIC, self.mode, self.size, self.nonce, self.name_size) + self.wrapped

    @property
    def total(self):
        blocks = (self.size + CHUNK - 1) // CHUNK
        return len(self.encoded) + self.name_size + self.size + 16 * (1 + blocks)

    @classmethod
    def parse(cls, stream, length):
        magic, mode, size, nonce, name_size = PREFIX.unpack(read_exact(stream, PREFIX.size))
        require(magic == MAGIC and mode in WRAPPED and 0 < name_size <= 1024)
        header = cls(mode, size, nonce, name_size, read_exact(stream, WRAPPED[mode]))
        require(header.total == length and length <= LIMIT)
        return header

    def cipher(self, key, index):
        counter = index.to_bytes(4, 'big')
        cipher = AES.new(key, AES.MODE_GCM, nonce=self.nonce + counter)
        cipher.update(self.encoded + counter)
        return cipher


def inspect(path):
    local_path(path)
    with Path(path).open('rb') as stream:
        return Header.parse(stream, os.fstat(stream.fileno()).st_size)


def encrypt_record(stream, header, key, index, payload):
    ciphertext, tag = header.cipher(key, index).encrypt_and_digest(payload)
    stream.write(ciphertext)
    stream.write(tag)


def decrypt_record(stream, header, key, index, size):
    data = read_exact(stream, size + 16)
    try:
        return header.cipher(key, index).decrypt_and_verify(data[:-16], data[-16:])
    except ValueError as error:
        raise FileError('authentication') from error


def open_header(stream, phrase, identities):
    header = Header.parse(stream, os.fstat(stream.fileno()).st_size)
    key = unwrap(header.mode, header.wrapped, phrase, identities)
    name = decrypt_record(stream, header, key, 0, header.name_size).decode('utf8')
    require(not re.search(r'[<>:"/\\|?*\x00-\x1f]', name) and name.rstrip(' .') == name)
    require(not re.fullmatch(r'(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])', name.split('.')[0]))
    return header, key, name


def process(source, target, *, decrypt=False, recipient=None, phrase='', identities=(),
            directory=False,
            progress=lambda done, total: None, cancelled=lambda: False):
    """Authenticate each record and publish only a complete file. Never overwrite."""
    source, target = Path(source), Path(target)
    local_path(source)
    local_path(target)
    if not directory and target.exists():
        raise FileExistsError(target)
    with source.open('rb') as stream:
        length = os.fstat(stream.fileno()).st_size
        if decrypt:
            header, key, name = open_header(stream, phrase, identities)
            if directory:
                target = target / name
                if target.exists():
                    raise FileExistsError(target)
        else:
            name = source.name
            encoded_name = name.encode('utf8')
            require(0 < len(encoded_name) <= 1024)
            require(length < LIMIT, 'size')
            mode, wrapped, key = envelope(recipient, phrase)
            header = Header(mode, length, secrets.token_bytes(8), len(encoded_name), wrapped)
            require(header.total <= LIMIT, 'size')
        if cancelled():
            raise Cancelled()
        fd, temporary = tempfile.mkstemp(prefix='.mijian-', suffix='.part', dir=target.parent)
        try:
            with os.fdopen(fd, 'wb') as out:
                if not decrypt:
                    out.write(header.encoded)
                    encrypt_record(out, header, key, 0, encoded_name)
                count = 0
                while count < header.size:
                    if cancelled():
                        raise Cancelled()
                    size = min(CHUNK, header.size - count)
                    index = count // CHUNK + 1
                    if decrypt:
                        out.write(decrypt_record(stream, header, key, index, size))
                    else:
                        encrypt_record(out, header, key, index, read_exact(stream, size))
                    count += size
                    progress(count, header.size)
                require(not stream.read(1))
                out.flush()
                os.fsync(out.fileno())
            if cancelled():
                raise Cancelled()
            if os.name == 'nt':
                os.rename(temporary, target)
            else:
                os.link(temporary, target)
        finally:
            Path(temporary).unlink(missing_ok=True)
    return name
