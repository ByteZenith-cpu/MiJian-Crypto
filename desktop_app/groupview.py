"""Local public-key rosters. New invitations save separately from personal contacts."""
import tkinter as tk
from tkinter import ttk,messagebox as mb
from message_codec import card, code
from i18n import lang
from group_session import Group, names, summary, pause, encrypt, open_message

def edit(app,done,reply=None):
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
    title(head,lang('核对群成员' if reply else '新建群聊','Review group' if reply else 'New group'),22)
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
    name=ttk.Entry(line,width=28,font=('Microsoft YaHei UI',-17))
    name.pack(side='left')
    if reply:
        if saved.get(reply.name,{}).get('owner')!=card(st.me):return finish()
        name.insert(0,reply.name)
        name.config(state='readonly')
        book.update(st.data.get('group_aliases',{}).get(reply.gid,{}))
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
    def publish():
        import groupcard
        k=name.get().strip()
        if not k or len(k)>24 or not k.isprintable():
            return info.config(text=lang('请输入 1–24 字的群名','Enter 1–24 characters'))
        if saved!=st.data.get('groups',{}):
            return info.config(text=lang('名单已变化，请重开窗口','Reopen the updated list'))
        if not reply and (k in saved or len(saved)>=200):
            return info.config(text=lang('群名已存在或已达 200 群上限','Duplicate name or group limit'))
        old=saved.get(k,{})
        try:
            token,item=groupcard.invite(st,k,selected,cap.get(),old)
            st.commit(dict(st.data,groups={**saved,k:item}))
        except (OSError,ValueError):
            return info.config(text=lang('未保存，请检查成员及磁盘权限','Check members and storage'))
        w.destroy()
        if app.page in (app.group_title(),'通讯录','Contacts'):app.group_contacts()
        groupcard.show(app,token,lambda:done(saved_group(st,k)))
    invite=btn(footer,lang('发布更新','Publish update') if reply else lang('新建','Create'),publish,True)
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
        invite.config(state='normal' if 3<=total<=cap.get() and not old.get('pending') else 'disabled')
        if old.get('pending'):
            hint=lang('名单待更新，请先读取群主最新 MGC2。','Read the latest MGC2 first.')
        elif total>cap.get():hint=lang('已超过人数上限，请手动移除成员','Remove members to fit this limit')
        elif old.get('gid'):hint=f"V{old['rev']}  ·  "+lang('群主发布完整名单，成员需读取更新。','Owner distributes the full roster.')
        elif reply:hint=lang('回复沿用原信名单。群友退群或换钥后，请先移除旧公钥。','Check the original roster for former members and old keys.')
        else:hint=lang(f'选 2–{cap.get()-1} 位好友，填群名后点「新建」。群名和公钥将分享给全群。',f'Choose 2–{cap.get()-1} contacts. Invites share the group name and public keys.')
        info.config(text=hint)
        candidates=list(selected)+[st.book[n]['card'] for n in search(st.book,query.get()) if st.book[n]['card'] not in selected]
        if not candidates:title(listing,lang('没有匹配的联系人，请先在通讯录添加好友。','No matches. Add contacts first.'))
        for c in candidates:
            person=book.get(c)
            state=lang('未核对','Unknown · verify') if not person else (lang('已核对','Verified') if st.book.get(person,{}).get('card')==c and st.book[person]['verified'] else lang('未核对','Unverified'))
            line=tk.Frame(listing,bg='#F5F8FF')
            line.pack(fill='x',pady=1)
            tk.Button(line,text=code(c)[:14],font=('Consolas',-14),fg='#395A98',bg='#EAF0FD',bd=0,padx=10,pady=7,
                command=lambda key=c:mb.showinfo(lang('安全码','Safety code'),code(key),parent=w)).pack(side='right')
            b=tk.Button(line,text=('✓  ' if c in selected else '＋  ')+(person or code(c)[:9])[:18]+'    '+state,
                command=lambda key=c:toggle(key),anchor='w',padx=10,pady=6,bd=0,font=('Microsoft YaHei UI',-14),
                bg='#E2EBFF' if c in selected else '#F5F8FF',fg='#294E9B' if c in selected else '#253C5E',
                state='normal' if c in selected or total<cap.get() else 'disabled')
            b.pack(fill='x')
            b.bind('<MouseWheel>',lambda e:canvas.yview_scroll(-int(e.delta/120),'units'))
        canvas.yview_moveto(0)
    name.bind('<KeyRelease>',refresh)
    query.bind('<KeyRelease>',refresh)
    refresh()


def saved_group(st,k):
    item=st.data['groups'][k]
    return Group(k,tuple(item['cards']),item['limit'],item.get('gid',''),item.get('rev',0))


def choose(app,done,reply=None):
    if not reply:return pick(app,done,True)
    items=app.st.data.get('groups',{})
    item=items.get(reply.name,{})
    if (item.get('gid','')!=reply.gid or item.get('pending') or
        item.get('local',card(app.st.me))!=card(app.st.me) or
        (reply.gid and item.get('rev')!=reply.rev)):
        mb.showwarning('MiJian',lang('请读取最新群名单，再重新选群。','Import the latest roster and reselect.'),parent=app.r)
        return done(None)
    done(saved_group(app.st,reply.name) if item else reply)


def pick(app,done,groups=False):
    import reading
    from contactlist import search
    from recipient_scan import Selection
    from ui_widgets import button,FONT
    w,p=app.dialog(lang('选择收件人','Choose recipient'),580,520)
    w.resizable(True,True)
    w.grab_set()
    w.attributes('-topmost',True)
    def finish(value=None):
        w.destroy()
        done(value)
    w.protocol('WM_DELETE_WINDOW',finish)
    w.bind('<Escape>',lambda e:finish())
    row=tk.Frame(p,bg='white');row.pack(fill='x')
    mode=tk.BooleanVar(w,groups)
    font=(FONT,-reading.size(app))
    for flag,title in [(False,lang('个人','People')),(True,lang('群聊','Groups'))]:
        tk.Radiobutton(row,text=title,variable=mode,value=flag,indicatoron=False,font=font,
            bg='white',selectcolor='#DFEAFF',relief='flat',padx=14,command=lambda:refresh()).pack(side='left')
    def new():
        group=mode.get()
        w.destroy()
        if group:edit(app,done)
        else:app.add(done=done)
    add=button(row,'',new);add.pack(side='right')
    query=tk.StringVar(w)
    entry=ttk.Entry(p,textvariable=query,font=font)
    entry.pack(fill='x',pady=10)
    keys=[]
    def select(event=None):
        if not box.curselection():return
        k=keys[box.curselection()[0]]
        if mode.get():choose(app,finish,saved_group(app.st,k))
        else:finish(k)
    foot=tk.Frame(p,bg='white');foot.pack(side='bottom',fill='x',pady=6)
    button(foot,lang('选择','Select'),select,True).pack(side='right')
    button(foot,lang('框选姓名或群名','Scan name'),lambda:(w.destroy(),Selection(app,done))).pack(side='left')
    hint=tk.Label(p,bg='white',anchor='w');hint.pack(fill='x')
    box=tk.Listbox(p,font=font,exportselection=False,bd=0,activestyle='none',selectbackground='#4163B6')
    scroll=ttk.Scrollbar(p,command=box.yview);scroll.pack(side='right',fill='y')
    box.config(yscrollcommand=scroll.set);box.pack(fill='both',expand=True)
    def refresh(*args):
        group=mode.get()
        data=app.st.data.get('groups',{}) if group else app.st.book
        keys[:]=search(data,query.get())
        add.config(text=lang('新建群聊','New group') if group else lang('添加联系人','Add contact'))
        hint.config(text=lang('搜索群名 · 默认发给全群','Search groups · Send to all') if group else lang('搜索备注名或邮箱','Search name or email'))
        box.delete(0,'end')
        for k in keys:
            item=data[k]
            suffix=str(len(item['cards'])+1)+lang(' 人',' members') if group else item.get('email','')
            box.insert('end','  '+k+'    '+suffix)
        if keys:box.selection_set(0)
        else:hint.config(text=lang('没有匹配结果','No matches'))
    box.bind('<Double-1>',select)
    entry.bind('<Return>',select)
    box.bind('<Return>',select)
    query.trace_add('write',refresh)
    refresh()
    entry.focus_force()
