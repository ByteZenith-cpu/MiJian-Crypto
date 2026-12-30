"""Portable user-initiated backup. Generate a fresh random transfer key per file."""
from i18n import tr
import json, hashlib
import os
import re
import secrets
import unicodedata
from pathlib import Path
from network import local_path
from Crypto.Cipher import AES
from Crypto.Protocol import DH
from core import card,code,decode,need,norm,public,contact_email

MAGIC=b'MJB1.'
LOCKED=b'MJB2.'
CLEAR=b'MJP1.'
MAX_FILE=4*1024*1024
MAX_KEYS=8

def identity(value):
    private=decode(value)
    need(len(private)==32)
    return DH.import_x25519_private_key(private)

def payload_bytes(state,include_contacts):
    payload=dict(current=state.data['key'],previous=state.data.get('previous',[]),
                 contacts={name:f['card'] for name,f in state.book.items()} if include_contacts else {})
    emails={name:state.book[name]['email'] for name in payload['contacts'] if state.book[name].get('email')}
    if emails:payload['emails']=emails
    plain=json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode('utf8')
    need(len(plain)+49<=MAX_FILE,tr('备份太大，请取消勾选通讯录后重试'))
    return plain

def derive(password,salt):
    need(15<=len(password)<=256,tr('密码需为 15 至 256 个字符'))
    return hashlib.scrypt(password.encode(),salt=salt,n=2**16,r=8,p=2,maxmem=128*1024**2,dklen=32)

def encode_backup(state,include_contacts,mode,password):
    plain=payload_bytes(state,include_contacts)
    if mode=='plain':
        return CLEAR+plain
    need(mode=='password')
    salt=secrets.token_bytes(16)
    header=LOCKED+salt+secrets.token_bytes(12)
    cipher=AES.new(derive(password,salt),AES.MODE_GCM,nonce=header[-12:])
    cipher.update(header)
    body,tag=cipher.encrypt_and_digest(plain)
    return header+body+tag

def pack(state,include_contacts):
    plain=payload_bytes(state,include_contacts)
    key,nonce=secrets.token_bytes(16),secrets.token_bytes(12)
    cipher=AES.new(key,AES.MODE_GCM,nonce=nonce)
    cipher.update(MAGIC)
    encrypted,tag=cipher.encrypt_and_digest(plain)
    return MAGIC+nonce+encrypted+tag,key.hex('-',2).upper()

def export_file(state,path,include_contacts,mode='legacy',password=''):
    local_path(path)
    path=Path(path)
    need(path.suffix.lower()==('.mjp' if mode=='plain' else '.mjb'),tr('文件扩展名不正确'))
    if mode=='legacy':
        blob,transfer_code=pack(state,include_contacts)
    else:
        blob,transfer_code=encode_backup(state,include_contacts,mode,password),None
    with path.open('xb') as out:
        out.write(blob)
        out.flush()
        os.fsync(out.fileno())
    need(path.read_bytes()==blob,tr('文件写入不完整，请另选位置导出'))
    return transfer_code

def read_file(path):
    local_path(path)
    with Path(path).open('rb') as f:return f.read(MAX_FILE+1)

def unpack(blob,transfer_code):
    need(5<len(blob)<=MAX_FILE,tr('文件大小无效'))
    if blob.startswith((CLEAR,LOCKED)):
        try:
            if blob.startswith(CLEAR):
                need(not transfer_code)
                plain=blob[5:]
            else:
                need(len(blob)>49)
                cipher=AES.new(derive(transfer_code,blob[5:21]),AES.MODE_GCM,nonce=blob[21:33])
                cipher.update(blob[:33])
                plain=cipher.decrypt_and_verify(blob[33:-16],blob[-16:])
            return validate(plain)
        except (ValueError,TypeError,AttributeError,RecursionError):
            raise ValueError(tr('密码错误或文件无效，本机身份未更改。')) from None
    key=re.sub(r'[\s-]','',transfer_code)
    need(re.fullmatch(r'[0-9a-fA-F]{32}',key),tr('请填写完整的 32 位迁移码'))
    need(33<len(blob)<=MAX_FILE and blob.startswith(MAGIC),tr('请选择完整的密笺 .mjb 迁移文件'))
    try:
        cipher=AES.new(bytes.fromhex(key),AES.MODE_GCM,nonce=blob[5:17])
        cipher.update(MAGIC)
        return validate(cipher.decrypt_and_verify(blob[17:-16],blob[-16:]))
    except (ValueError,TypeError,AttributeError,RecursionError):
        raise ValueError(tr('迁移码不匹配，或文件已损坏。当前账户未更改。')) from None

def validate(plain):
    data=json.loads(plain.decode('utf8'))
    need(isinstance(data,dict) and set(data)-{'emails'}=={'current','previous','contacts'})
    need(isinstance(data['contacts'],dict))
    emails=data.get('emails',{})
    need(isinstance(emails,dict) and emails.keys()<=data['contacts'].keys())
    need(isinstance(data['previous'],list) and len(data['previous'])<=MAX_KEYS)
    for key in [data['current'],*data['previous']]:identity(key)
    for token in data['contacts'].values():need(isinstance(token,str))
    return data

class ImportPlan:
    """Preview is read-only. Commit re-protects the merged account for this user."""
    def __init__(self,state,blob,transfer_code):
        data=unpack(blob,transfer_code)
        self.original=state.data['key']
        self.current=data['current']
        self.me=identity(self.current)
        self.fingerprint=code(card(self.me))
        self.previous=[]
        seen={card(self.me)}
        for value in [*data['previous'],*state.data.get('previous',[]),self.original]:
            token=card(identity(value))
            if token not in seen:
                self.previous.append(value)
                seen.add(token)
        need(len(self.previous)<=MAX_KEYS,tr('合并后旧密钥超过 8 把，已取消迁移。请先备份两台电脑的密钥。'))
        self.book=dict(state.book)
        need(all(f['card']!=card(self.me) for f in self.book.values()),
             tr('待导入的名片已在本机通讯录中。请核对并移除该联系人后再试。'))
        self.added=self.skipped=0
        known={f['card'] for f in self.book.values()} | seen
        for name,token in data['contacts'].items():
            if (not name or len(name)>48 or name!=norm(name) or
                any(unicodedata.category(ch).startswith('C') for ch in name) or
                name in self.book or token in known):
                self.skipped+=1
                continue
            need(isinstance(token,str) and token==card(public(token)),tr('备份中的名片无效'))
            self.book[name]=dict(card=token,verified=False,email=contact_email(data.get('emails',{}).get(name,'')))
            self.added+=1
            known.add(token)
    def commit(self,state):
        need(self.original==state.data['key'],tr('本机身份有变化，请重新导入'))
        from core import card
        groups={k:dict(v,local=v.get('local',card(state.me))) for k,v in state.data.get('groups',{}).items()}
        account=dict(state.data,key=self.current,previous=self.previous,book=self.book,groups=groups)
        account.pop('last_recipient',None)
        state._write(account)
        state.data,state.me,state.book=account,self.me,self.book
