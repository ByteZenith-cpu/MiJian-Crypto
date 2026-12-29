"""Local public-key rosters. New invitations save separately from personal contacts."""
import tkinter as tk
from tkinter import ttk,messagebox as mb
from dataclasses import dataclass
from core import card,code,decode,need,DH
import i18n
from groupmail import read_group,seal_group
def lang(zh,en):return en if i18n.language=='en' else zh

@dataclass(frozen=True)
class Group:
    name:str
    others:tuple
    limit:int
    gid:str=""
    rev:int=0

def names(st):
    return {v['card']:k for k,v in st.book.items()}

def summary(st,group):
    book=names(st)
    return f'{len(group.others)+1}/{group.limit}  '+lang('我','Me')+' · '+'、'.join(book.get(c,code(c)[:9]) for c in group.others)

def pause(st,k,item,rev,confirmed=False):
    if not confirmed and item.get('pending',0)>=rev:return
    pending=dict(item,pending=rev)
    if confirmed:pending['known_rev']=rev
    account=dict(st.data,groups=dict(st.data['groups'],**{k:pending}))
    st._write(account)
    st.data=account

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
            return label+name+f' V{rev} · '+st.author(sender),body,group
        name=next((k for k,v in st.data.get('groups',{}).items() if sorted(v['cards'])==list(others)),lang('本次群聊','This group'))
        if any(v.get('gid') for v in st.data.get('groups',{}).values()):
            return lang('未标版本 · 请从通讯录回复 · ','Unversioned · ')+st.author(sender),body,None
        return st.author(sender),body,Group(name,others,limit)
    raise ValueError('Not addressed to this identity')

def choose(app,done,reply=None):
    from contactlist import search
    st=app.st
    book=names(st)
    saved=dict(st.data.get('groups',{}))
    if reply and reply.gid:
        match=next(((k,v) for k,v in saved.items() if v.get('gid')==reply.gid),None)
        if not match:
            done(None);return
        k,v=match
        reply=Group(k,tuple(v['cards']),v['limit'],reply.gid,v['rev'])
    w,p=app.dialog(lang('群聊 · 密笺','Groups · MiJian'),624,590)
    w.grab_set()
    w.attributes('-topmost',True)
    def finish(value=None):
        w.destroy()
        done(value)
    w.protocol('WM_DELETE_WINDOW',finish)
    w.bind('<Escape>',lambda e:finish())
    def row():
        f=tk.Frame(p,bg='white')
        f.pack(fill='x',pady=4)
        return f
    def title(parent,s,size=14):
        l=tk.Label(parent,text=s,bg='white',fg='#203656',font=('Microsoft YaHei UI',-size,'bold'),anchor='w')
        l.pack(side='left')
        return l
    def btn(parent,s,fn,primary=False):
        b=tk.Button(parent,text=s,command=fn,font=('Microsoft YaHei UI',-14,'bold'),bd=0,
            padx=12,pady=8,bg='#4163B6' if primary else '#EBF1FC',fg='white' if primary else '#365694')
        b.pack(side='right',padx=3)
        return b
    head=row()
    title(head,lang('核对群成员' if reply else '群聊写信','Review group' if reply else 'Group message'),22)
    cap=tk.IntVar(w,reply.limit if reply else 5)
    selected=list(reply.others if reply else [])
    for count in (10,5):
        tk.Radiobutton(head,text=lang(f'最多 {count} 人',f'Up to {count}'),variable=cap,value=count,bg='white',
            command=lambda:refresh()).pack(side='right')
    tk.Label(p,text=lang('人数含自己。选齐群友后只发一条密文。群内可见彼此公钥，不会自动同步微信成员。',
        'Includes you. One message shares member public keys within the group. No WeChat sync.'),
        bg='white',fg='#546783',wraplength=560,justify='left').pack(anchor='w')
    line=row()
    title(line,lang('群名称  ','Group name  '))
    name=ttk.Combobox(line,values=sorted(saved),width=23,font=('Microsoft YaHei UI',-15))
    name.pack(side='left')
    name.set(reply.name if reply and reply.name in saved else '')
    def load(event):
        item=saved[name.get()]
        selected[:]=item['cards']
        cap.set(item['limit'])
        refresh()
    name.bind('<<ComboboxSelected>>',load)
    def remove():
        k=name.get()
        if k in saved and mb.askyesno('MiJian',lang('删除本机群名单？','Delete local group?')+' '+k,parent=w):
            if persist(k,None):
                name.set('');selected.clear();refresh()
    btn(line,lang('删除','Delete'),remove)
    def clear():
        selected.clear();name.set('');refresh()
    btn(line,lang('新建','New'),clear)
    bar=row()
    count_label=title(bar,'')
    query=ttk.Entry(bar,width=19,font=('Microsoft YaHei UI',-14))
    query.pack(side='right')
    tk.Label(bar,text=lang('搜索联系人 ','Search '),bg='white').pack(side='right')
    body=row()
    canvas=tk.Canvas(body,bg='#F5F8FF',height=249,highlightthickness=0)
    scroll=ttk.Scrollbar(body,command=canvas.yview)
    canvas.config(yscrollcommand=scroll.set)
    scroll.pack(side='right',fill='y');canvas.pack(fill='x',expand=True)
    listing=tk.Frame(canvas,bg='#F5F8FF')
    canvas.create_window(0,0,anchor='nw',window=listing,width=550)
    listing.bind('<Configure>',lambda e:canvas.config(scrollregion=canvas.bbox('all')))
    info=tk.Label(p,bg='white',fg='#865317',justify='left',wraplength=555,anchor='w',font=('Microsoft YaHei UI',-14))
    info.pack(fill='x',pady=5)
    footer=row()
    def persist(k,item):
        if saved!=st.data.get('groups',{}):
            info.config(text=lang('群列表已变化，请重新打开','Reopen the updated group list'));return False
        groups=saved.copy()
        if item:groups[k]=item
        else:groups.pop(k)
        account=dict(st.data,groups=groups)
        try:st._write(account)
        except OSError:
            info.config(text=lang('保存失败，请检查磁盘权限','Save failed'));return False
        saved.clear();saved.update(groups)
        st.data=account
        if app.page==app.group_title():app.group_contacts()
        elif app.page in ('通讯录','Contacts'):app.contacts()
        name.config(values=sorted(saved))
        return True
    def proceed(save=False):
        k=name.get().strip()
        if len(k)>24 or not k.isprintable():
            if k:return info.config(text=lang('群名请使用 1–24 个可见字符','Use 1–24 visible characters'))
        if save and not k:return info.config(text=lang('保存名单前请填写群名','Enter a group name to save'))
        cards=tuple(selected)
        if not 2<=len(cards)<cap.get():return
        old=saved.get(k,{})
        if reply and reply.gid and not save and not old.get('gid'):
            return info.config(text=lang('请选择已保存的群聊。','Select a saved group.'))
        if old.get('gid') and not save:
            if old.get('pending'):
                return info.config(text=lang('名单待更新，请先读取群主最新 MGC2。','Read the latest MGC2 first.'))
            if old.get('local',card(st.me))!=card(st.me):
                return info.config(text=lang('请先申请换钥并读取群主更新。','Request a key change first.'))
            if sorted(cards)!=sorted(old['cards']) or cap.get()!=old['limit']:
                return info.config(text=lang('请先由群主发布群更新。','Owner must publish the roster first.'))
        group=Group(k or lang('临时群','Group'),cards,cap.get(),old.get('gid',''),old.get('rev',0))
        unknown=[c for c in cards if c not in book]
        if unknown or (k in saved and sorted(cards)!=sorted(saved[k]['cards'])):
            warning=lang('名单有变化或包含陌生公钥。请确认没有退群成员或失效的旧钥，核对后再继续。','Changed roster or unknown keys. Check for former members and outdated keys.')
            if not mb.askokcancel('MiJian',warning+'\n\n'+summary(st,group),parent=w,default='cancel'):return
        if save:
            import groupcard
            old=saved.get(k,{})
            if old.get('owner',card(st.me))!=card(st.me):
                info.config(text=lang('此群由他人创建，请换一个新群名。','Use a new name for your own group.'));return
            if save=='invite':
                try:token,item=groupcard.invite(st,k,cards,cap.get(),old)
                except Exception:
                    info.config(text=lang('生成失败，请核对群成员。','Check the group members.'));return
                if persist(k,item):
                    w.destroy()
                    groupcard.show(app,token,lambda:done(None))
                return
            if old.get('gid'):
                info.config(text=lang('请用「生成群名片」更新并重新发送。','Generate a new invitation to update.'));return
            if persist(k,dict(cards=list(cards),limit=cap.get())):
                info.config(text=lang('名单已保存在本机。点「写群信」继续。','Saved locally. Select Write to continue.'))
            return
        finish(group)
    send=btn(footer,lang('写群信','Write'),proceed,True)
    invite=btn(footer,lang('生成群名片','Invite'),lambda:proceed('invite'))
    save=btn(footer,lang('保存名单','Save group'),lambda:proceed(True))
    btn(footer,lang('取消','Cancel'),finish)
    def toggle(c):
        if c in selected:selected.remove(c)
        elif len(selected)<cap.get()-1:selected.append(c)
        refresh()
    def refresh(event=None):
        for child in listing.winfo_children():child.destroy()
        total=len(selected)+1
        count_label.config(text=lang(f'已选 {total} / {cap.get()} 人（含我）',f'{total} / {cap.get()} incl. me'))
        old=saved.get(name.get().strip(),{})
        invite.config(text=lang('发布群更新','Update') if old.get('gid') else lang('生成群名片','Invite'))
        valid=3<=total<=cap.get()
        for control in (send,save,invite):control.config(state='normal' if valid else 'disabled')
        if old.get('owner',card(st.me))!=card(st.me):invite.config(state='disabled')
        if old.get('pending'):
            send.config(state='disabled')
            hint=lang('名单待更新，请先读取群主最新 MGC2。','Read the latest MGC2 first.')
        elif total>cap.get():hint=lang('已超过人数上限，请手动移除成员','Remove members to fit this limit')
        elif old.get('gid'):hint=f"V{old['rev']}  ·  "+lang('群主发布完整名单，成员需读取更新。','Owner distributes the full roster.')
        elif reply:hint=lang('回复沿用原信名单。群友退群或换钥后，请先移除旧公钥。','Check the original roster for former members and old keys.')
        else:hint=lang(f'选 2–{cap.get()-1} 位好友，填群名后生成群名片。群名和公钥将分享给全群。',f'Choose 2–{cap.get()-1} contacts. Invites share the group name and public keys.')
        info.config(text=hint)
        candidates=list(selected)+[st.book[n]['card'] for n in search(st.book,query.get()) if st.book[n]['card'] not in selected]
        if not candidates:title(listing,lang('没有匹配的联系人，请先在通讯录添加好友。','No matches. Add contacts first.'))
        for c in candidates:
            person=book.get(c)
            state=lang('未在通讯录 · 请核对','Unknown · verify') if not person else (lang('已核对','Verified') if st.book[person]['verified'] else lang('未核对','Unverified'))
            line=tk.Frame(listing,bg='#F5F8FF')
            line.pack(fill='x',pady=1)
            tk.Button(line,text=code(c)[:14],font=('Consolas',-14),fg='#395A98',bg='#EAF0FD',bd=0,padx=10,pady=7,
                command=lambda key=c:mb.showinfo(lang('安全码','Safety code'),code(key),parent=w)).pack(side='right')
            b=tk.Button(line,text=('✓  ' if c in selected else '＋  ')+(person or lang('陌生公钥','Unknown'))[:18]+'    '+state,
                command=lambda key=c:toggle(key),anchor='w',padx=10,pady=6,bd=0,font=('Microsoft YaHei UI',-14),
                bg='#E2EBFF' if c in selected else '#F5F8FF',fg='#294E9B' if c in selected else '#253C5E',
                state='normal' if c in selected or total<cap.get() else 'disabled')
            b.pack(fill='x')
            b.bind('<MouseWheel>',lambda e:canvas.yview_scroll(-int(e.delta/120),'units'))
        canvas.yview_moveto(0)
    name.bind('<KeyRelease>',refresh)
    query.bind('<KeyRelease>',refresh)
    refresh()
