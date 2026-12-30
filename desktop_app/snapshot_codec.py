"""Authenticated backup envelope and canonical fingerprints."""
import json, hashlib, os, base64
from Crypto.Cipher import AES
from i18n import lang
from message_codec import encode
class Problem(Exception):pass

def check(ok,zh,en):
    if not ok:raise Problem(lang(zh,en))
def dump(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def fingerprint(x):return hashlib.sha256(dump(x)).hexdigest()
def crypt(c,nonce):
    cipher=AES.new(bytes.fromhex(c['recovery']),AES.MODE_GCM,nonce=nonce)
    cipher.update(('MJS1.'+c['email']).encode())
    return cipher

def wrap(c,data):
    nonce=os.urandom(12)
    body,tag=crypt(c,nonce).encrypt_and_digest(dump(data))
    result='MJS1.'+encode(nonce+body+tag)
    return result

def unwrap(c,blob):
    try:
        if not blob.startswith('MJS1.'):raise ValueError()
        raw=base64.b64decode(blob[5:],validate=True)
        return json.loads(crypt(c,raw[:12]).decrypt_and_verify(raw[12:-16],raw[-16:]))
    except Exception:raise Problem(lang('恢复码不匹配或备份损坏，未覆盖数据','Wrong recovery key or damaged backup')) from None
