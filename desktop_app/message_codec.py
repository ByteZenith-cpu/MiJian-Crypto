"""Card encoding and authenticated private messages."""
from i18n import tr
import base64, hashlib, re
from Crypto.Protocol import DH, HPKE
def need(test,msg=None):
    if not test:raise ValueError(msg if msg is not None else tr('内容无效或密钥不匹配'))
def encode(b):return base64.b64encode(b).decode('ascii')
def decode(s):
    b=base64.b64decode(s,validate=True)
    need(encode(b)==s)
    return b
def raw(k):return k.public_key().export_key(format='raw')
def digest(b):return hashlib.sha256(b).digest()
def card(k):
    b=raw(k)
    return 'MJC1.'+encode(b+digest(b)[:4])
def public(s):
    s=s.strip()
    if s.startswith('MJC1.') and len(s)==53:
        b=decode(s[5:])
        need(b[32:]==digest(b[:32])[:4],tr('名片校验不通过'))
        b=b[:32]
    elif re.fullmatch('[0-9a-fA-F]{64}',s):b=bytes.fromhex(s)
    else:b=decode(s)
    need(len(b)==32,tr('需要完整名片或 32 字节 X25519 公钥'))
    return DH.import_x25519_public_key(b)
def code(s):return digest(raw(public(s)))[:16].hex(' ',2).upper()
def cipher(peer,other,prefix,enc=None):
    return HPKE.new(receiver_key=peer,sender_key=other,enc=enc,
        info=prefix.encode(),aead_id=HPKE.AEAD.CHACHA20_POLY1305)
from message_limits import capacity, MAX_CHARS

def seal(body,to,me):
    data=body.encode()
    need(body.strip() and len(data)<=capacity(MAX_CHARS))
    ctx=cipher(public(to),me,'MJA1.')
    return 'MJA1.'+encode(raw(me)+ctx.enc+ctx.seal(data))
def read(token,me):
    token=token.strip()
    if token.startswith('MJG1.'):
        from groupmail import read_group
        return read_group(token,me)
    prefix=token[:5]
    need(len(token)<=MAX_CHARS and prefix in ('MJK1.','MJA1.'),tr('请先复制整条 MJA1. 或 MJK1. 密文'))
    packet=decode(token[5:]); sender=None
    if prefix=='MJA1.':
        sender=DH.import_x25519_public_key(packet[:32]); packet=packet[32:]
    need(49<=len(packet)<=capacity(MAX_CHARS)+48)
    data=cipher(me,sender,prefix,packet[:32]).unseal(packet[32:])
    return data.decode(),card(sender) if sender else None
