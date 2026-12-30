"""MJG1: one fresh content key, authenticated HPKE envelope per member."""
import secrets,hmac
from message_limits import capacity, MAX_CHARS
from Crypto.Cipher import ChaCha20_Poly1305
from message_codec import raw, card, public, need, cipher, encode, decode, digest

PREFIX='MJG1.'

def seal_group(body,cards,me,limit=5,prefix=PREFIX,meta=None):
    need(prefix in (PREFIX,'MGC1.','MGC2.'))
    data=body.encode()
    need(body.strip() and len(data)<=capacity(MAX_CHARS,len(cards)+1,bool(meta)) and 2<=len(cards)<=9)
    need(limit in (5,10) and len(cards)<limit)
    if meta:
        need(prefix==PREFIX and len(meta)==56)
        data=meta+data
    peers=[public(value) for value in cards]+[me.public_key()]
    need(len({raw(key) for key in peers})==len(peers))
    secrets.SystemRandom().shuffle(peers)
    contexts=[cipher(peer,me,prefix) for peer in peers]
    header=raw(me)+bytes([len(peers)+(64 if meta else 0)+(128 if limit==10 else 0)])+b''.join(ctx.enc for ctx in contexts)
    key=secrets.token_bytes(32)
    nonce=secrets.token_bytes(12)
    box=ChaCha20_Poly1305.new(key=key,nonce=nonce)
    box.update(prefix.encode()+header)
    encrypted,tag=box.encrypt_and_digest(b''.join(raw(peer) for peer in peers)+data)
    payload=header+nonce+encrypted+tag
    # Bind the payload to each *authenticated* envelope, even against another member.
    aad=digest(prefix.encode()+payload)
    packet=payload+b''.join(ctx.seal(key,aad) for ctx in contexts)
    return prefix+encode(packet+hmac.digest(key,prefix.encode()+b'packet'+packet,'sha256'))

def read_group(token,me,details=False,prefix=PREFIX,include_meta=False):
    need(prefix in (PREFIX,'MGC1.','MGC2.'))
    need(token.startswith(prefix) and 5<len(token)<=MAX_CHARS)
    blob=decode(token[5:])
    need(len(blob)>65)
    limit=10 if blob[32]&128 else 5
    n=blob[32]&63
    extra=56 if blob[32]&64 else 0
    need(not extra or prefix==PREFIX)
    size=33+32*n
    need(3<=n<=limit and 1<=len(blob)-size-28-80*n-32-extra<=capacity(MAX_CHARS,n,bool(extra)))
    packet,mac=blob[:-32],blob[-32:]
    payload,wraps=packet[:-48*n],packet[-48*n:]
    sender=public(encode(blob[:32]))
    aad=digest(prefix.encode()+payload)
    for i in range(n):
        enc=blob[33+32*i:65+32*i]
        try:
            key=cipher(me,sender,prefix,enc).unseal(wraps[i*48:i*48+48],aad)
        except ValueError:continue
        need(hmac.compare_digest(mac,hmac.digest(key,prefix.encode()+b'packet'+packet,'sha256')))
        box=ChaCha20_Poly1305.new(key=key,nonce=payload[size:size+12])
        box.update(prefix.encode()+payload[:size])
        plain=box.decrypt_and_verify(payload[size+12:-16],payload[-16:])
        members=[card(public(encode(plain[j:j+32]))) for j in range(0,n*32,32)]
        need(members[i]==card(me) and card(sender) in members and len(set(members))==n)
        pair=(plain[32*n+extra:].decode(),card(sender))
        if include_meta:return (*pair,tuple(sorted(members)),limit,plain[32*n:32*n+extra])
        return (*pair,tuple(sorted(members)),limit) if details else pair
    raise ValueError('Not addressed to this identity')
