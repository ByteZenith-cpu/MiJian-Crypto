"""Only the user's selected Windows IME and this focused field receive the draft."""
import group_session, reading, notes
from bar_drag import Placement
from message_limits import capacity
from i18n import tr, lang
import tkinter as tk
import groupview
from PIL import ImageTk,Image
import sys
if sys.platform=='darwin':import mac_native as d
else:import desktop as d
import shortcuts as sc
from cipherbox import CipherBox
from message_codec import seal, card, need

from compact_widgets import BLUE, INK, GRAY, RED, WHITE, FONT, label

def surface(app,anchor,position_key):
    w=tk.Toplevel(app.r,bg=WHITE,highlightbackground='#AFB8E8',highlightcolor=BLUE,highlightthickness=1)
    w.withdraw()
    if sys.platform!="darwin":w.overrideredirect(True)
    else:w.title(tr("密笺"))
    w.attributes('-topmost',True)
    head=tk.Frame(w,bg=WHITE)
    head.pack(fill='x',padx=12,pady=(8,5))
    w.logo=ImageTk.PhotoImage(app.img.resize((22,22),Image.Resampling.LANCZOS))
    icon=tk.Label(head,image=w.logo,bg=WHITE,bd=0)
    icon.pack(side='left')
    title=label(head,tr('密笺'),14,BLUE,True)
    title.pack(side='left',padx=(6,11))
    w.anchor=anchor
    w.placement=Placement(app,w,d,position_key,anchor)
    w.placement.bind(head,icon,title)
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

def read_bar(app,author,body,h,group=None,*,private=None):
    w,head=surface(app,d.input_anchor(h),'reader_position')
    seconds=app.st.data.get('read_seconds',60)
    caption=f'{seconds} s  ×' if seconds else '×'
    tk.Button(head,text=caption,command=w.destroy,font=(FONT,-16),bd=0,bg=WHITE).pack(side='right')
    sender_label=label(head,author,14,INK,True,wraplength=280,justify='left')
    sender_label.pack(side='left')
    w.placement.bind(sender_label)
    panel=tk.Frame(w,bg=WHITE)
    panel.pack(fill='x',padx=9,pady=(1,9))
    t=tk.Text(panel,font=(FONT,-reading.size(app)),width=42,height=2,wrap='char',relief='flat',
              padx=12,pady=6,bg='#F4F6FF',fg=INK,exportselection=False)
    t.insert('1.0',body)
    t.config(state='disabled')
    reading.pack_text(t,panel)
    copy_row=tk.Frame(w,bg=WHITE)
    copy_row.pack(fill='x',padx=10,pady=(0,6))
    status=label(copy_row,'',12,BLUE,wraplength=260,justify='left')
    status.pack(side='left')
    def copy_body():
        status.config(text='',fg=BLUE)
        limit=max(notes.MAX_TEXT,len(body.encode('utf-16-le'))//2+body.count('\n')+8)
        try:
            app.copy(body)
            actual=d.clipboard(limit,strip=False).replace('\r\n','\n')
            copied=actual==body.replace('\r\n','\n')
        except Exception:
            copied=False
        status.config(text=lang('已复制','Copied') if copied else lang('未确认复制成功，请重试','Copy not confirmed. Try again.'),
                      fg=BLUE if copied else RED)
        return copied
    tk.Button(copy_row,text=lang('复制正文','Copy text'),command=copy_body,
              font=(FONT,-13,'bold'),bg='#EBF1FC',fg=BLUE,activebackground='#DDE6FA',
              relief='flat',cursor='hand2',padx=10,pady=3,bd=0).pack(side='right')
    if group:
        row=tk.Frame(w,bg=WHITE);row.pack(fill='x',padx=10,pady=(0,8))
        def reply():
            anchor=w.anchor
            w.destroy()
            groupview.choose(app,lambda g:app.compose(g,anchor=anchor) if g else None,group)
        tk.Button(row,text=lang('回复全群','Reply all'),command=reply,bg=BLUE,fg=WHITE,bd=0,padx=10,pady=5).pack(side='right')
        label(row,lang(f'全群 {len(group.others)+1} 人',f'All {len(group.others)+1} members'),12,wraplength=330,justify='left').pack(side='left')
    elif private:
        from private_reply import add_action
        add_action(app,w,private)
    t.bind('<<Copy>>',lambda e:'break')
    w.bind('<Escape>',lambda e:w.destroy())
    if seconds:w.after(seconds*1000,w.destroy)
    reveal(w,t)
    def fit():
        reading.fit(t,w,body)
        d.position_bar(w,w.anchor)
    fit_timer=w.after(50,fit)
    w.bind('<Destroy>',lambda event:w.after_cancel(fit_timer) if event.widget==w else None,add='+')
    return w

class InputBar:
    def __init__(self,app,h=None,name=None,*,anchor=None):
        self.app,self.h=app,h
        app.clear_result()
        self.name=self.token=None
        self.identity=card(app.st.me)
        self.closed=False
        self.win,head=surface(app,anchor if anchor is not None else d.input_anchor(h),'writer_position')
        w=self.win
        app.writer=w
        w.input_bar=self
        app.submit=self.send
        close=label(head,'×',19,GRAY,cursor='hand2')
        close.pack(side='right',padx=(10,0))
        close.bind('<Button-1>',self.cancel)
        self.pick=tk.Button(head,command=self.search,text=tr('选联系人 ▾'),bg=WHITE,fg=INK,activebackground='#EDF0FF',
                                font=(FONT,-14,'bold'),relief='flat',padx=3,pady=0,cursor='hand2',
                                wraplength=150,justify='left')
        self.pick.pack(side='left')
        panel=tk.Frame(w,bg=WHITE)
        panel.pack(fill='x',padx=8,pady=(8,0),before=head)
        self.draft=tk.Text(panel,font=(FONT,-reading.size(app)),width=42,height=1,wrap='char',bd=0,relief='flat',
                           padx=10,pady=8,insertbackground=BLUE,insertwidth=2,bg='#F0F3FF',
                           fg=INK,undo=False,exportselection=False)
        t=self.draft
        reading.pack_text(t,panel)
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
        w.placement.bind(self.hint,self.counter)
        w.bind('<Escape>',self.cancel)
        w.protocol('WM_DELETE_WINDOW',self.cancel)
        for sequence in ('<KeyPress>', '<Control-Return>', '<Control-KP_Enter>', '<Control-Linefeed>'):
            t.bind(sequence,self.on_key)
        t.bind('<<Modified>>',self.changed)
        for event in ('<<Copy>>','<<Cut>>'):
            t.bind(event,lambda e:'break')
        if name:self.select(name)
        else:self.fallback(tr('请选择收件人'))
        reveal(w,t)


    def on_key(self,event):
        if self.send_key != sc.OFF and sc.event_value(event)==self.send_key:
            return self.send()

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

    def reply_to(self, name, sender):
        from tkinter import messagebox
        if self.closed or self.app.locked:
            return
        if self.token != sender and self.draft.get('1.0', 'end-1c'):
            previous = self.name or lang('未选择', 'None')
            if isinstance(self.token, group_session.Group):
                previous = lang('群聊 · ', 'Group · ') + previous
            prompt = lang('保留草稿，把收件人从「'+previous+'」改为「'+name+'」？',
                          'Keep this draft and change the recipient from '+previous+' to '+name+'?')
            if not messagebox.askyesno('MiJian', prompt, parent=self.win, default='no'):
                if not self.closed:self.draft.focus_force()
                return
        if self.closed or self.app.locked or self.app.st.contact_name(sender) != name:
            return
        self.select(name)
        self.win.lift()
        self.draft.focus_force()

    def select(self,name,previous=False):
        if isinstance(name,group_session.Group):
            self.name,self.token=name.name,name
            from recipient_scan import group_title
            self.pick.config(text=lang('群 · ','Group · ')+(group_title(name.name) or name.name)+' ▾')
            self.hint.config(text=lang(f'全群 {len(name.others)+1} 人',f'All {len(name.others)+1} members'),fg=BLUE,wraplength=190)
            self.action.config(text=lang('群加密','Encrypt')+self.key_hint)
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
        group=isinstance(self.token,group_session.Group)
        members=len(self.token.others)+1 if group else 0
        limit=capacity(self.app.st.data.get('cipher_chars',2048),members,group and bool(self.token.gid))
        warning=lang('  ·  超过 1200 字节，请收件人升级至 1.6.5','  ·  Requires 1.6.5') if size>1200 else ''
        self.counter.config(text=f'{size} / {limit} '+tr('字节')+warning,fg=RED if size>limit else GRAY)
        self.counter.pack(anchor='e',padx=12,pady=(0,5))
        enabled=self.token and body.strip() and size<=limit
        self.action.config(state='normal' if enabled else 'disabled')
        return body

    def changed(self,event=None):
        if self.closed or not self.draft.edit_modified():return
        self.draft.edit_modified(False)
        self.validate()
        if getattr(self,'resizing',None):self.win.after_cancel(self.resizing)
        self.resizing=self.win.after(30,self.resize)

    def resize(self):
        self.resizing=None
        if self.closed:return
        reading.fit(self.draft,self.win,self.draft.get('1.0','end-1c'))
        self.win.update_idletasks()
        if (self.win.winfo_reqheight()!=self.win.winfo_height() or
            self.win.winfo_reqwidth()!=self.win.winfo_width()):
            d.position_bar(self.win,self.win.anchor)
        self.draft.see('insert')

    def groups(self):
        self.open_picker(lambda done:groupview.pick(self.app,done,True))

    def search(self):
        self.open_picker(lambda done:groupview.pick(self.app,done))

    def add(self):
        self.open_picker(self.app.add,True)

    def open_picker(self,dialog,adding=False):
        self.win.withdraw()
        def resume(name):
            if self.closed:return
            if name:
                self.select(name)
            elif not self.token:self.no_match(tr('请选择收件人'))
            self.win.after(60,lambda:None if self.closed else reveal(self.win,self.draft))
        dialog(done=resume)

    def close(self):
        if self.closed:return
        self.closed=True
        if getattr(self,'resizing',None):self.win.after_cancel(self.resizing)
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
        if self.closed:return 'break'
        if not self.token:
            self.no_match(tr('请选择收件人'))
            return 'break'
        try:
            st=self.app.st
            peer=st.book.get(self.name,{})
            group=isinstance(self.token,group_session.Group)
            need(self.identity==card(st.me))
            if not group:need(peer.get('card')==self.token)
            body=self.validate()
            if self.action['state']=='disabled':return 'break'
            if group:
                encrypted=group_session.encrypt(st,self.token,body)
            else:encrypted=seal(body,self.token,st.me)
            need(len(encrypted)<=self.app.st.data.get("cipher_chars",2048))
        except Exception:
            self.hint.config(text=lang('请重新选择已更新的群聊','Reselect updated group') if isinstance(self.token,group_session.Group) else tr('未完成，请检查名片及正文'),fg=RED)
            return 'break'
        try:
            if not group:st.remember(self.token)
        except OSError:pass
        anchor=self.win.anchor
        self.close()
        w,head=surface(self.app,anchor,'writer_position')
        self.app.result=w
        label(head,tr('已加密给  ')+self.name,14,INK,True,wraplength=265).pack(side='left')
        close=label(head,'×',20,GRAY,cursor='hand2')
        close.pack(side='right')
        close.bind('<Button-1>',lambda e:self.app.clear_result())
        w.bind('<Escape>',lambda e:self.app.clear_result())
        self.output=CipherBox(w,self.app,encrypted)
        d.position_bar(w,w.anchor)
        w.deiconify()
        copied=self.output.copy()
        if copied:w.after(10000,lambda:self.app.clear_result() if self.app.result==w else None)
        if self.h:
            if sys.platform=="darwin":d.restore(self.h)
            else:d.u.SetForegroundWindow(d.w.HWND(self.h))
        if copied:self.output.status.config(text=tr('已复制密文，请手动粘贴'))
        return 'break'
