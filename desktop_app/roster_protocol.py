"""MGC1 encrypted roster invitations, independent of private contacts."""
import json,re,secrets,time
from message_codec import card, need, code
from groupmail import seal_group,read_group
from message_codec import cipher, encode, decode, public, raw, digest
from Crypto.Protocol import DH
from i18n import lang
from group_session import Group, pause
PREFIX='MGC1.'
UPDATE='MGC2.'
CHANGE='MGC3.'
UPDATE_TEXT='🔐 密笺 · 群名单更新\n请复制整条消息，在密笺点「读信」核对完整名单。\n'
CHANGE_TEXT='🔑 密笺 · 成员换钥申请\n仅发给群主，请复制整条消息后读信。\n'
INTRO='🔐 密笺 · 加密群名片\n请复制整条消息，在密笺点「读信」自动保存群聊。\n'

def save_roster(st,groups,key,prior):
    item=groups[key]
    gid=item['gid']
    aliases=dict(st.data.get('group_aliases',{}))
    local=dict(aliases.get(gid,{}))
    if prior and 'replacement' in item and item['rev']==prior['rev']+1:
        fingerprint,new=item['replacement']
        old=next((c for c in prior['cards'] if code(c)==fingerprint),None)
        if old and old not in item['cards'] and new not in prior['cards'] and new in item['cards']:
            label=local.get(old) or next((n for n,v in st.book.items() if v['card']==old),None)
            if label:local[new]=label
    aliases[gid]={c:n for c,n in local.items() if c in item['cards']}
    st.commit(dict(st.data,groups=groups,group_aliases=aliases))


def invite(st,name,cards,limit,old,replacement=None):
    owner=card(st.me)
    need(old.get('owner',owner)==owner)
    gid=old.get('gid') or secrets.token_hex(16)
    rev=old.get('rev',0)+1
    meta=dict(name=name,gid=gid,rev=rev,created=int(time.time()))
    if replacement:meta["replacement"]=replacement
    body=json.dumps(meta,ensure_ascii=False,separators=(',',':'))
    prefix=UPDATE if rev>1 else PREFIX
    token=seal_group(body,cards,st.me,limit,prefix)
    return (UPDATE_TEXT if rev>1 else INTRO)+token,dict(meta,owner=owner,local=owner,cards=list(cards),limit=limit)

def receive(st,text,approve):
    token=text.strip().replace('\r\n','\n').removeprefix(INTRO).removeprefix(UPDATE_TEXT)
    body,owner,roster,limit=read_group(token,st.me,True,UPDATE if token.startswith(UPDATE) else PREFIX)
    m=json.loads(body)
    need(isinstance(m,dict) and set(m)-{'replacement'}=={'gid','rev','name','created'})
    gid,rev,name=m['gid'],m['rev'],m['name']
    need(isinstance(name,str) and 0<len(name)<=24 and name==name.strip() and name.isprintable())
    need(isinstance(gid,str) and re.fullmatch('[0-9a-f]{32}',gid))
    need(type(rev)==int and 0<rev<2**53 and type(m['created'])==int)
    need(not token.startswith(UPDATE) or rev>1)
    if 'replacement' in m:
        pair=m['replacement']
        need(token.startswith(UPDATE) and isinstance(pair,list) and len(pair)==2)
        need(isinstance(pair[0],str) and re.fullmatch(r'(?:[A-F0-9]{4} ){7}[A-F0-9]{4}',pair[0]))
        need(pair[0] not in {code(c) for c in roster} and pair[1] in roster and pair[1]!=owner)
    groups=dict(st.data.get('groups',{}))
    need(not any(v.get('gid')==gid and v.get('owner')!=owner for v in groups.values()))
    previous=next((k for k,v in groups.items() if v.get('owner')==owner and v.get('gid')==gid),None)
    cards=[c for c in roster if c!=card(st.me)]
    if previous:
        old=groups[previous]
        if rev==old['rev']:
            need(sorted(old['cards'])==cards and old['limit']==limit and old.get('local',card(st.me))==card(st.me) and old.get('name',name)==name)
        if rev<=old['rev']:return previous,lang('重复或较旧版本，未覆盖','Duplicate or older version ignored')
        if rev<old.get('known_rev',0):return previous,lang('已有更高版本待处理，请索取最新完整名单','Newer update pending')
        if not approve(previous,old,Group(name,tuple(cards),limit,gid,rev)):
            need(groups==st.data.get('groups',{}))
            pause(st,previous,old,rev,confirmed=True)
            return previous,lang('待更新，已暂停本群发送','Pending update, sending paused')
        need(groups==st.data.get('groups',{}))
        del groups[previous]
    key=previous or name
    index=2
    while key in groups:
        suffix=f' ({index})'
        key=name[:24-len(suffix)]+suffix
        index+=1
    need(len(groups)<200)
    groups[key]=dict(m,owner=owner,local=card(st.me),cards=cards,limit=limit)
    save_roster(st,groups,key,old if previous else None)
    return key,lang('群名单已更新','Group updated') if previous else lang('群聊已自动保存','Group saved')

def request_change(st,item):
    new=card(st.me)
    old=item.get('local',new)
    owner=item['owner']
    need(old!=new and old!=owner and new not in item['cards'])
    fields=[item['gid'],item['rev'],old,new]
    proof=''
    for saved in st.data.get('previous',[]):
        key=DH.import_x25519_private_key(decode(saved))
        if card(key)==old:
            ctx=cipher(public(owner),key,'MGC3.old')
            proof=encode(ctx.enc+ctx.seal(json.dumps(fields).encode()))
            break
    ctx=cipher(public(owner),st.me,CHANGE)
    return CHANGE_TEXT+CHANGE+encode(raw(st.me)+ctx.enc+ctx.seal(json.dumps(fields+[proof]).encode()))

def inspect_request(st,text):
    token=text.strip().replace('\r\n','\n').removeprefix(CHANGE_TEXT)
    need(token.startswith(CHANGE) and len(token)<1600)
    data=decode(token[5:])
    sender=public(encode(data[:32]))
    fields=json.loads(cipher(st.me,sender,CHANGE,data[32:64]).unseal(data[64:]))
    gid,rev,old,new,proof=fields
    need(new==card(sender) and type(rev)==int and new!=card(st.me))
    matches=[(k,v) for k,v in st.data['groups'].items()
             if v.get('gid')==gid and v.get('owner')==card(st.me)]
    need(len(matches)==1)
    name,item=matches[0]
    need(rev==item['rev'] and old in item['cards'] and new not in item['cards'])
    if proof:
        blob=decode(proof)
        payload=cipher(st.me,public(old),'MGC3.old',blob[:32]).unseal(blob[32:])
        need(payload==json.dumps(fields[:4]).encode())
    return name,item,old,new,bool(proof)

def approve_change(st,request):
    name,item,old,new,_=request
    groups=dict(st.data['groups'])
    need(groups.get(name)==item)
    cards=[new if c==old else c for c in item['cards']]
    token,groups[name]=invite(st,name,cards,item['limit'],item,[code(old),new])
    save_roster(st,groups,name,item)
    return token



def resend_token(st, item):
    need(item['owner']==card(st.me))
    meta={field:item[field] for field in ('name','gid','rev','created')}
    if 'replacement' in item:meta['replacement']=item['replacement']
    prefix=UPDATE if item['rev']>1 else PREFIX
    token=seal_group(json.dumps(meta,ensure_ascii=False),item['cards'],st.me,item['limit'],prefix)
    return (UPDATE_TEXT if prefix == UPDATE else INTRO) + token
