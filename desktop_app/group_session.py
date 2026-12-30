"""Local public-key rosters. New invitations save separately from personal contacts."""
from dataclasses import dataclass
from message_codec import card, code, decode, need
from Crypto.Protocol import DH
from groupmail import read_group,seal_group
from i18n import lang
@dataclass(frozen=True)
class Group:
    name:str
    others:tuple
    limit:int
    gid:str=""
    rev:int=0

def names(st):
    return {v['card']:k for k,v in st.book.items()}

def member(st,gid,c):
    alias=st.data.get('group_aliases',{}).get(gid,{}).get(c)
    person=names(st).get(c)
    verified=person and st.book[person].get('verified')
    return (alias or person or code(c)[:9])+('' if verified else lang(' · 未核对',' · Unverified'))


def summary(st,group):
    return f'{len(group.others)+1}/{group.limit}  '+lang('我','Me')+' · '+'、'.join(member(st,group.gid or group.name,c) for c in group.others)

def pause(st,k,item,rev,confirmed=False):
    if not confirmed and item.get('pending',0)>=rev:return
    pending=dict(item,pending=rev)
    if confirmed:pending['known_rev']=rev
    account=dict(st.data,groups=dict(st.data['groups'],**{k:pending}))
    st.commit(account)

def encrypt(st,group,body):
    item=st.data.get('groups',{}).get(group.name,{})
    meta=None
    if group.gid or item.get('gid'):
        need(not item.get('pending'))
        need(group.gid and item.get('gid')==group.gid and group.rev==item['rev'])
        need(item.get('local',card(st.me))==card(st.me))
        need(sorted(group.others)==sorted(item['cards']) and group.limit==item['limit'])
        import hashlib
        roster=sorted([*group.others,card(st.me)])
        meta=bytes.fromhex(group.gid)+group.rev.to_bytes(8,'big')+hashlib.sha256(''.join(roster).encode()).digest()
    return seal_group(body,group.others,st.me,group.limit,meta=meta)

def open_message(st,token):
    for key in [st.me]+[DH.import_x25519_private_key(decode(k)) for k in reversed(st.data.get('previous',[]))]:
        try:body,sender,roster,limit,meta=read_group(token,key,True,include_meta=True)
        except ValueError:continue
        if card(key)!=card(st.me):
            return lang('旧密钥 · 请更新群名单 / ','Old key · update roster / ')+st.author(sender),body,None
        others=tuple(c for c in roster if c!=card(key))
        if meta:
            import hashlib
            gid=meta[:16].hex()
            rev=int.from_bytes(meta[16:24],'big')
            need(meta[24:]==hashlib.sha256(''.join(roster).encode()).digest())
            match=next(((k,v) for k,v in st.data.get('groups',{}).items() if v.get('gid')==gid),None)
            if not match:return lang('请先读取群名片 · ','Import roster · ')+st.author(sender),body,None
            name,item=match
            exact=sorted(item['cards'])==list(others) and limit==item['limit']
            if sender not in (*item['cards'],card(st.me)):
                return lang('未知成员 · 请核对名单 · ','Unknown member · ')+st.author(sender),body,None
            if rev>item['rev'] or item.get('local',card(st.me))!=card(st.me):
                if rev>item['rev'] and item['owner']!=card(st.me):pause(st,name,item,rev)
                return lang('请更新群名片 · ','Update roster · ')+st.author(sender),body,None
            if rev==item['rev'] and not exact:
                if item['owner']!=card(st.me):pause(st,name,item,rev)
                return lang('名单冲突 · 暂停回复 · ','Conflict · ')+st.author(sender),body,None
            if item.get('pending'):
                return lang('请先更新群名单 · ','Update roster · ')+st.author(sender),body,None
            label=lang('旧群信 · 回复用最新名单 · ','Old · reply to latest · ') if rev<item['rev'] else ''
            group=Group(name,tuple(item['cards']),item['limit'],gid,item['rev'])
            return label+name+f' V{rev} · '+(member(st,gid,sender) if sender!=card(st.me) else lang('我','Me')),body,group
        name=next((k for k,v in st.data.get('groups',{}).items() if sorted(v['cards'])==list(others)),lang('本次群聊','This group'))
        if any(v.get('gid') for v in st.data.get('groups',{}).values()):
            return lang('未标版本 · 请从通讯录回复 · ','Unversioned · ')+st.author(sender),body,None
        return st.author(sender),body,Group(name,others,limit)
    raise ValueError('Not addressed to this identity')
