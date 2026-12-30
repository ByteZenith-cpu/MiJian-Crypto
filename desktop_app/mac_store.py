"""Keep a random wrapping key in the login Keychain. No command-line secrets."""
import ctypes as C
import secrets
from Crypto.Cipher import AES

security=C.CDLL('/System/Library/Frameworks/Security.framework/Security')
service=b'fun.mijian.desktop'
account=b'local-store-v1'

def key(create):
    size=C.c_uint32()
    data=C.c_void_p()
    args=(None,len(service),service,len(account),account)
    status=security.SecKeychainFindGenericPassword(*args,C.byref(size),C.byref(data),None)
    if status==0:
        try:
            if size.value!=32:raise OSError('Keychain entry invalid')
            return C.string_at(data,32)
        finally:security.SecKeychainItemFreeContent(None,data)
    if status==-25300 and create:
        value=secrets.token_bytes(32)
        status=security.SecKeychainAddGenericPassword(*args,32,value,None)
        if status==0:return value
    raise OSError('Keychain unavailable: '+str(status))

def protect(data,unlock=False):
    from local_storage import ROOT
    secret=key(not unlock and not (ROOT/'account.macos').exists())
    if unlock:
        if len(data)<32 or data[:4]!=b'MJS1':raise ValueError('Invalid local store')
        cipher=AES.new(secret,AES.MODE_GCM,nonce=data[4:16])
        return cipher.decrypt_and_verify(data[32:],data[16:32])
    nonce=secrets.token_bytes(12)
    body,tag=AES.new(secret,AES.MODE_GCM,nonce=nonce).encrypt_and_digest(data)
    return b'MJS1'+nonce+tag+body
