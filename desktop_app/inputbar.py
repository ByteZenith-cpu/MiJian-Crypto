"""Only the user's selected Windows IME and this focused field receive the draft."""
from i18n import tr
import tkinter as tk
import groupview
from PIL import ImageTk,Image
import sys
if sys.platform=='darwin':import mac_native as d
else:import desktop as d
import shortcuts as sc
from cipherbox import CipherBox
from core import seal,card,need

BLUE='#4163B6'
INK='#131C40'
GRAY='#566280'
RED='#A62C3A'
WHITE='#FFFFFF'
FONT='PingFang SC' if sys.platform=='darwin' else 'Microsoft YaHei UI'

def label(parent,title,size=13,fg=GRAY,bold=False,**kw):
    return tk.Label(parent,text=title,font=(FONT,-size,'bold' if bold else 'normal'),
                    bg=WHITE,fg=fg,padx=0,pady=0,bd=0,anchor='w',**kw)

def surface(app,anchor):
    w=tk.Toplevel(app.r,bg=WHITE,highlightbackground='#AFB8E8',highlightcolor=BLUE,highlightthickness=1)
    w.withdraw()
    if sys.platform!="darwin":w.overrideredirect(True)
    else:w.title(tr("密笺"))
    w.attributes('-topmost',True)
    head=tk.Frame(w,bg=WHITE)
    head.pack(fill='x',padx=12,pady=(8,5))
    w.logo=ImageTk.PhotoImage(app.img.resize((22,22),Image.Resampling.LANCZOS))
    tk.Label(head,image=w.logo,bg=WHITE,bd=0).pack(side='left')
    label(head,tr('密笺'),14,BLUE,True).pack(side='left',padx=(6,11))
    w.anchor=anchor
    return w,head

def reveal(w,target):
    d.position_bar(w,w.anchor)
    w.deiconify()
    w.update_idletasks()
    w.lift()
    if sys.platform=="darwin":d.activate()
    else:d.u.SetForegroundWindow(d.w.HWND(d.u.GetAncestor(w.winfo_id(),2)))
    target.focus_force()

def notice(app,message,anchor):
    w=tk.Toplevel(app.r,bg=INK)
    w.withdraw()
    if sys.platform!="darwin":w.overrideredirect(True)
    else:w.title(tr("密笺"))
    w.attributes('-topmost',True)
    tk.Label(w,text=tr('密笺    ')+message,bg=INK,fg=WHITE,font=(FONT,-14),padx=14,pady=9).pack()
    d.position_bar(w,anchor)
    if sys.platform!="darwin":
        hwnd=d.w.HWND(d.u.GetAncestor(w.winfo_id(),2))
        d.u.SetWindowLongW(hwnd,-20,d.u.GetWindowLongW(hwnd,-20)|0x08000000)
    w.deiconify()
    w.after(2200,w.destroy)
    return w

def read_bar(app,author,body,h,group=None):
    w,head=surface(app,d.input_anchor(h))
    label(head,tr('15 秒  ·  Esc'),12).pack(side='right')
    label(head,author,14,INK,True,wraplength=280,justify='left').pack(side='left')
    t=tk.Text(w,font=(FONT,-17),width=42,height=2,wrap='char',relief='flat',
              padx=12,pady=6,bg='#F4F6FF',fg=INK,exportselection=False)
    t.insert('1.0',body)
    t.config(state='disabled')
    t.pack(fill='x',padx=9,pady=(1,9))
    if group:
        row=tk.Frame(w,bg=WHITE);row.pack(fill='x',padx=10,pady=(0,8))
        def reply():
            w.destroy()
            groupview.choose(app,lambda g:app.compose(g) if g else None,group)
        tk.Button(row,text=groupview.lang('回复全群','Reply all'),command=reply,bg=BLUE,fg=WHITE,bd=0,padx=10,pady=5).pack(side='right')
        label(row,groupview.summary(app.st,group),12,wraplength=330,justify='left').pack(side='left')
    t.bind('<<Copy>>',lambda e:'break')
    w.bind('<Escape>',lambda e:w.destroy())
    w.after(15000,w.destroy)
    reveal(w,t)
    def fit():
        rows=t.count('1.0','end','displaylines')[0]
        t.config(height=min(7,max(1,rows)))
        if rows>7:label(head,tr('滚动查看'),12,BLUE).pack(side='right',padx=5)
        d.position_bar(w,w.anchor)
    w.after(50,fit)
    return w

class InputBar:
    def __init__(self,app,h=None,name=None):
        self.app,self.h=app,h
        app.clear_result()
        self.name=self.token=None
        self.identity=card(app.st.me)
        self.timer=None
        self.lost_focus=False
        self.closed=False
        self.win,head=surface(app,d.input_anchor(h))
        w=self.win
        app.writer=w
        w.input_bar=self
        app.submit=self.send
        close=label(head,'×',19,GRAY,cursor='hand2')
        close.pack(side='right',padx=(10,0))
        close.bind('<Button-1>',self.cancel)
        self.pick=tk.Menubutton(head,text=tr('选联系人 ▾'),bg=WHITE,fg=INK,activebackground='#EDF0FF',
                                font=(FONT,-14,'bold'),relief='flat',padx=3,pady=0,cursor='hand2',
                                wraplength=150,justify='left')
        self.pick.pack(side='left')
        self.menu=menu=tk.Menu(self.pick,tearoff=False,font=(FONT,-14))
        menu.add_command(label=tr('搜索联系人…'),command=lambda:w.after_idle(self.search))
        menu.add_command(label=tr('框选群名、备注名或邮箱'),command=lambda:w.after_idle(app.scan_recipient))
        menu.add_command(label=tr('＋ 添加联系人'),command=lambda:w.after_idle(self.add))
        menu.add_command(label=groupview.lang('群聊 · 选成员…','Group message…'),command=lambda:w.after_idle(self.groups))
        menu.add_separator()
        for person in sorted(app.st.book)[:12]:
            menu.add_command(label=person,command=lambda n=person:self.select(n))
        self.pick.configure(menu=menu)
        self.draft=tk.Text(w,font=(FONT,-18),width=42,height=1,wrap='char',bd=0,relief='flat',
                           padx=10,pady=8,insertbackground=BLUE,insertwidth=2,bg='#F0F3FF',
                           fg=INK,undo=False,exportselection=False)
        t=self.draft
        t.pack(fill='x',padx=8,pady=(8,0),before=head)
        head.pack_configure(pady=(5,6))
        self.send_key=app.shortcuts['S']
        self.key_hint='' if self.send_key==sc.OFF else '  '+app.key_label('S')
        self.action=tk.Button(head,text=tr('加密')+self.key_hint,command=self.send,
                             font=(FONT,-13,'bold'),bg=BLUE,fg=WHITE,activebackground='#1E229E',
                             activeforeground=WHITE,relief='flat',cursor='hand2',padx=9,pady=1,
                             state='disabled',disabledforeground='#C7CBFF',bd=0)
        self.action.pack(side='right')
        self.hint=label(head,'',12,wraplength=155,justify='left')
        self.hint.pack(side='left',padx=6)
        self.counter=label(w,'',12)
        w.bind('<Escape>',self.cancel)
        w.protocol('WM_DELETE_WINDOW',self.cancel)
        t.bind('<KeyPress>',self.on_key)
        t.bind('<<Modified>>',self.changed)
        for event in ('<<Copy>>','<<Cut>>'):
            t.bind(event,lambda e:'break')
        self.reset_timer()
        if name:self.select(name)
        else:self.fallback(tr('请选择收件人'))
        reveal(w,t)
        w.after(300,self.check_focus)

    def on_key(self,event):
        if self.send_key!=sc.OFF and sc.event_value(event)==self.send_key:
            return self.send()

    def check_focus(self):
        if self.closed:return
        if self.win.state()=='withdrawn' or self.win.grab_current():
            self.lost_focus=False
            self.win.after(250,self.check_focus)
            return
        current=self.win.focus_displayof()
        lost=not current or current.winfo_toplevel()!=self.win
        if lost and self.lost_focus:
            self.close()
            return
        self.lost_focus=lost
        self.win.after(250,self.check_focus)

    def reset_timer(self):
        if self.timer:self.win.after_cancel(self.timer)
        self.timer=self.win.after(180000,self.close)

    def fallback(self,reason):
        name=self.app.st.last_recipient()
        if not name:return self.no_match(reason)
        self.select(name,previous=True)

    def no_match(self,reason):
        self.name=self.token=None
        self.action.config(state='disabled')
        self.pick.config(text=tr('选联系人 ▾'))
        self.hint.config(text=reason,fg=RED)
        if self.win.winfo_viewable():d.position_bar(self.win,self.win.anchor)

    def select(self,name,previous=False):
        if isinstance(name,groupview.Group):
            self.name,self.token=name.name,name
            from recipient_scan import group_title
            self.pick.config(text=groupview.lang('群 · ','Group · ')+(group_title(name.name) or name.name)+' ▾')
            self.hint.config(text=groupview.summary(self.app.st,name),fg=BLUE,wraplength=190)
            self.action.config(text=groupview.lang('群加密','Encrypt')+self.key_hint)
            self.validate()
            return
        dest=self.app.st.book[name]
        self.name,self.token=name,dest['card']
        self.pick.config(text=name+' ▾')
        status=(tr('上次联系人') if previous else tr('已选联系人'))+(tr(' · 已核对') if dest['verified'] else tr(' · 未核对'))
        self.hint.config(text=status,fg=GRAY if dest['verified'] else '#96521B')
        if not previous:
            try:self.app.st.remember(self.token)
            except OSError:self.hint.config(text=tr('本次可用，未能记住联系人'),fg=RED)
        self.action.config(text=tr('加密复制')+self.key_hint)
        self.validate()
        if self.win.winfo_viewable():
            d.position_bar(self.win,self.win.anchor)
            self.draft.focus_set()

    def validate(self):
        body=self.draft.get('1.0','end-1c')
        size=len(body.encode())
        self.counter.config(text=f'{size} / 1200 '+tr('字节'),fg=RED if size>1200 else GRAY)
        if size>=900:self.counter.pack(anchor='e',padx=12,pady=(0,5))
        else:self.counter.pack_forget()
        enabled=self.token and body.strip() and size<=1200
        self.action.config(state='normal' if enabled else 'disabled')
        return body

    def changed(self,event=None):
        if self.closed or not self.draft.edit_modified():return
        self.draft.edit_modified(False)
        self.reset_timer()
        self.validate()
        self.win.after(10,self.resize)

    def resize(self):
        if self.closed:return
        lines=self.draft.count('1.0','end','displaylines')[0]
        height=min(5,max(1,lines))
        if int(self.draft['height'])!=height:self.draft.config(height=height)
        self.win.update_idletasks()
        if (self.win.winfo_reqheight()!=self.win.winfo_height() or
            self.win.winfo_reqwidth()!=self.win.winfo_width()):
            d.position_bar(self.win,self.win.anchor)
        self.draft.see('insert')

    def groups(self):
        current=self.token if isinstance(self.token,groupview.Group) else None
        self.open_picker(lambda done:groupview.choose(self.app,done,current))

    def search(self):
        self.open_picker(self.app.find_contact)

    def add(self):
        self.open_picker(self.app.add,True)

    def open_picker(self,dialog,adding=False):
        self.reset_timer()
        self.win.withdraw()
        def resume(name):
            if self.closed:return
            if name:
                if adding and len(self.app.st.book)<=12:
                    self.menu.add_command(label=name,command=lambda:self.select(name))
                self.select(name)
            elif not self.token:self.no_match(tr('请选择收件人'))
            self.lost_focus=False
            self.win.after(60,lambda:None if self.closed else reveal(self.win,self.draft))
        dialog(done=resume)

    def close(self):
        if self.closed:return
        self.closed=True
        self.draft.delete('1.0','end')
        self.win.destroy()
        self.app.writer=self.app.submit=None

    def cancel(self,event=None):
        self.close()
        if self.h:
            if sys.platform=="darwin":d.restore(self.h)
            else:d.u.SetForegroundWindow(d.w.HWND(self.h))
        return 'break'

    def send(self,event=None):
        if self.closed or not self.token:return 'break'
        try:
            st=self.app.st
            peer=st.book.get(self.name,{})
            group=isinstance(self.token,groupview.Group)
            need(self.identity==card(st.me))
            if not group:need(peer.get('card')==self.token)
            body=self.validate()
            if self.action['state']=='disabled':return 'break'
            if group:
                encrypted=groupview.encrypt(st,self.token,body)
            else:encrypted=seal(body,self.token,st.me)
        except Exception:
            self.hint.config(text=groupview.lang('请重新选择已更新的群聊','Reselect updated group') if isinstance(self.token,groupview.Group) else tr('未完成，请检查名片及正文'),fg=RED)
            return 'break'
        try:
            if sys.platform=='win32':
                import cloud
                cloud.record(st,encrypted,self.name,body,True)
            if not group:st.remember(self.token)
        except OSError:pass
        anchor=self.win.anchor
        self.close()
        w,head=surface(self.app,anchor)
        self.app.result=w
        label(head,tr('已加密给  ')+self.name,14,INK,True,wraplength=265).pack(side='left')
        close=label(head,'×',20,GRAY,cursor='hand2')
        close.pack(side='right')
        close.bind('<Button-1>',lambda e:self.app.clear_result())
        w.bind('<Escape>',lambda e:self.app.clear_result())
        self.output=CipherBox(w,self.app,encrypted)
        d.position_bar(w,anchor)
        w.deiconify()
        copied=self.output.copy()
        if self.h:
            if sys.platform=="darwin":d.restore(self.h)
            else:d.u.SetForegroundWindow(d.w.HWND(self.h))
        if copied:self.output.status.config(text=tr('已复制密文，请手动粘贴'))
        return 'break'
