"""MGC1 encrypted roster invitations, independent of private contacts."""
import json,re,secrets,time
import tkinter as tk
from tkinter import messagebox as mb
from core import card,need,code
from groupmail import seal_group,read_group
from groupview import lang,Group,summary
from cipherbox import CipherBox

PREFIX='MGC1.'
UPDATE='MGC2.'
CHANGE='MGC3.'
UPDATE_TEXT='🔐 密笺 · 群名单更新\n请复制整条消息，在密笺点「读信」核对完整名单。\n'
CHANGE_TEXT='🔑 密笺 · 成员换钥申请\n仅发给群主，请复制整条消息后读信。\n'
INTRO='🔐 密笺 · 加密群名片\n请复制整条消息，在密笺点「读信」自动保存群聊。\n'

def invite(st,name,cards,limit,old):
    owner=card(st.me)
    need(old.get('owner',owner)==owner)
    gid=old.get('gid') or secrets.token_hex(16)
    rev=old.get('rev',0)+1
    meta=dict(name=name,gid=gid,rev=rev,created=int(time.time()))
    body=json.dumps(meta,ensure_ascii=False,separators=(',',':'))
    prefix=UPDATE if rev>1 else PREFIX
    token=seal_group(body,cards,st.me,limit,prefix)
    return (UPDATE_TEXT if rev>1 else INTRO)+token,dict(meta,owner=owner,local=owner,cards=list(cards),limit=limit)

def receive(st,text,approve):
    token=text.strip().replace('\r\n','\n').removeprefix(INTRO).removeprefix(UPDATE_TEXT)
    body,owner,roster,limit=read_group(token,st.me,True,UPDATE if token.startswith(UPDATE) else PREFIX)
    m=json.loads(body)
    need(isinstance(m,dict) and set(m)=={'gid','rev','name','created'})
    gid,rev,name=m['gid'],m['rev'],m['name']
    need(isinstance(name,str) and 0<len(name)<=24 and name==name.strip() and name.isprintable())
    need(isinstance(gid,str) and re.fullmatch('[0-9a-f]{32}',gid))
    need(type(rev)==int and 0<rev<2**53 and type(m['created'])==int)
    need(not token.startswith(UPDATE) or rev>1)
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
            from groupview import pause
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
    account=dict(st.data,groups=groups)
    st._write(account)
    st.data=account
    return key,lang('群名单已更新','Group updated') if previous else lang('群聊已自动保存','Group saved')

def previous_label(old,new):
    return f"V{old['rev']} → V{new.rev}   ·   {new.name}"

def handle(app,text,quiet):
    if text.strip().startswith((CHANGE,CHANGE_TEXT.strip().splitlines()[0])):
        return review_request(app,text)
    def approve(k,old,new):
        from groupview import names
        book=names(app.st)
        def describe(cards):
            return ', '.join(book.get(c,code(c)[:14]) for c in sorted(cards)) or '—'
        before=lang('移除：','Removed: ')+describe(set(old['cards'])-set(new.others))
        before+='\n'+lang('新增：','Added: ')+describe(set(new.others)-set(old['cards']))
        return mb.askyesno('MiJian',lang('群主发来了新版群名片，是否更新？','Update group roster?')+
            f"\n{previous_label(old,new)}\n"+before+'\n↓\n'+summary(app.st,new),parent=app.r,default='no')
    try:
        key,status=receive(app.st,text,approve)
    except Exception:
        if not quiet:mb.showwarning('MiJian',lang('未保存。请检查名片是否完整、是否发给当前身份，或检查磁盘权限。','Could not save. Check the invitation, identity and storage.'))
        return
    if app.page==app.group_title():app.group_contacts()
    item=app.st.data['groups'][key]
    note=status+' · '+key+'\n'+lang('发起人：','From: ')+app.st.author(item['owner'])+'\n'+lang('通讯录 → 群聊。请先核对名单。','Contacts → Groups. Check members first.')
    if quiet:
        import inputbar
        app.popup=inputbar.notice(app,note,inputbar.d.input_anchor(inputbar.d.foreground()))
    else:mb.showinfo('MiJian',note,parent=app.r)

def resend(app,name):
    item=app.st.data['groups'][name]
    try:
        need(item['owner']==card(app.st.me))
        meta={field:item[field] for field in ('name','gid','rev','created')}
        prefix=UPDATE if item['rev']>1 else PREFIX
        token=seal_group(json.dumps(meta,ensure_ascii=False),item['cards'],app.st.me,item['limit'],prefix)
        show(app,(UPDATE_TEXT if prefix==UPDATE else INTRO)+token,lambda:None)
    except Exception:mb.showwarning('MiJian',lang('仅原群主可重发已发布的名单。','Only the owner can resend.'))

def show(app,text,closed):
    w,p=app.dialog(lang('群名片','Group invitation'),550,345)
    w.grab_set()
    heading=lang('把完整换钥申请私发给群主','Send privately to the owner') if text.startswith(CHANGE_TEXT) else lang('把完整群名片或更新发到微信群','Send the full roster to your group')
    tk.Label(p,text=heading,bg='white',
             font=('Microsoft YaHei UI',-17,'bold'),fg='#203656').pack(anchor='w',pady=8)
    w.bind('<Destroy>',lambda event:closed() if event.widget==w else None)
    box=CipherBox(p,app,text)
    box.copy()
    tk.Button(p,text=lang('完成','Done'),command=w.destroy,bg='#4163B6',fg='white',relief='flat',padx=18,pady=5).pack(anchor='e')

from core import cipher,encode,decode,public,raw,DH,digest
from tkinter import simpledialog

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
    token,groups[name]=invite(st,name,cards,item['limit'],item)
    account=dict(st.data,groups=groups)
    st._write(account)
    st.data=account
    return token

def review_request(app,text):
    try:
        request=inspect_request(app.st,text)
        name,item,old,new,proved=request
        warning=lang('新旧私钥持有验证通过','Both keys verified') if proved else lang('无法证明旧钥归属！须先通过电话或当面核对本人及完整新安全码。','No old-key proof. Verify identity and full new code independently.')
        desc=f"{name}  V{item['rev']}\n{app.st.author(old)}\n{warning}\n\n"+lang('旧：','Old: ')+code(old)+'\n'+lang('新：','New: ')+code(new)
        if not proved:
            answer=simpledialog.askstring('MiJian',desc+'\n'+lang('请输入从本人处核对的新安全码','Enter independently verified new code'),parent=app.r)
            if not answer or answer.replace(' ','').upper()!=code(new).replace(' ',''):return
        if not mb.askyesno('MiJian',desc+'\n\n'+lang('仅替换本群公钥并生成完整群更新？','Replace this group key and create a full roster?'),parent=app.r,default='no'):return
        token=approve_change(app.st,request)
        app.group_contacts()
        show(app,token,lambda:None)
    except Exception:
        mb.showwarning('MiJian',lang('未处理申请。请检查群主身份、群版本或申请是否已经处理。','Check owner, version or duplicate request.'))

def start_request(app,k):
    item=app.st.data['groups'][k]
    if not item.get('gid') or item['owner']==item.get('local',card(app.st.me)):
        return mb.showinfo('MiJian',lang('仅普通成员可以申请。群主换钥需要重新建群。','Only members can request. Owners must recreate after key changes.'))
    if item.get('local',card(app.st.me))==card(app.st.me):
        return mb.showinfo('MiJian',lang('本机名片没有变化。更换身份后再申请，无需为了测试而重置真实密钥。','No key change detected. Do not reset your real keys for testing.'))
    try:token=request_change(app.st,item)
    except Exception:return mb.showwarning('MiJian',lang('无法生成申请，请联系群主。','Contact the owner.'))
    show(app,token,lambda:None)
