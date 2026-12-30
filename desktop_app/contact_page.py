"""Contact browsing, selection and editing."""
from i18n import tr
import i18n
import tkinter as tk
from tkinter import messagebox as mb
import qrshare
from message_codec import code
from contact_rules import norm
from contactlist import ContactList
import keyshare
from ui_widgets import BLUE, INK, GRAY, BG, FONT, frame, text, button, field
from app_platform import d


def contacts(self,selected=None):
    self.layout(tr('通讯录'),tr('输入姓名、拼音、首字母或邮箱查找联系人。双击联系人即可写信。'))
    row=frame(self.main);row.pack(fill='x',pady=(0,10))
    button(row,tr('＋ 添加联系人'),self.add,True).pack(side='right')
    button(row,i18n.lang('邮箱查找','Find by email'),lambda:keyshare.show(self,True)).pack(side='right',padx=8)
    text(row,i18n.lang('个人 ','People ')+str(len(self.st.book)),15,True).pack(side='left')
    button(row,self.group_title()+' '+str(len(self.st.data.get('groups',{}))),self.group_contacts).pack(side='left',padx=8)
    if not self.st.book:
        p=self.panel();text(p,tr('还没有联系人'),18,True).pack(anchor='w')
        text(p,tr('请好友打开「我的名片」，把 MJC1. 开头的文字发给你。'),14,False,GRAY).pack(anchor='w',pady=10);return
    results=self.panel()
    p=self.panel()
    details=text(p,'',14,True);details.pack(fill='x')
    hint=text(p,'',13,False,GRAY);hint.pack(fill='x',pady=(4,10))
    bar=frame(p);bar.pack(fill='x')
    def refresh(name):
        details.config(text=tr('安全码    ')+code(self.st.book[name]['card']) if name else tr('没有匹配的联系人，请换个关键词。'))
        verified=name and self.st.book[name]['verified']
        verify.config(text=tr('取消核对') if verified else tr('核对安全码'))
        hint.config(text=(tr('已与对方核对这张名片。更换公钥后需重新核对。') if verified else
                    tr('核对可选，未核对也能加密。建议通话比对对方「我的名片」安全码。')) if name else '')
        for b in bar.winfo_children():b.config(state='normal' if name else 'disabled')
    def who():return contacts.current()
    def change(remove=False):
        name=who();f=self.st.book[name]
        msg=tr('删除后需重新添加此名片。') if remove else (tr('取消已核对标记？') if f['verified'] else tr('请当面或通话，让对方打开「我的名片」并读出安全码。\n\n')+code(f['card'])+tr('\n\n每组都相同吗？尚未核对或有任何不同，请选「否」。'))
        if mb.askyesno(name,msg,parent=self.r,default='no'):
            if remove:
                if self.st.last_recipient()==name:self.st.data.pop('last_recipient',None)
                del self.st.book[name]
            else:f['verified']=not f['verified']
            self.st.save();self.contacts(name)
    for s,fn in [(tr('写信'),lambda:self.compose(who())),(tr('核对安全码'),change),(tr('更新名片'),lambda:self.update_card(who())),(tr('编辑'),lambda:self.add(who())),(tr('删除'),lambda:change(True))]:
        b=button(bar,s,fn,s==tr('写信'))
        b.pack(side='left',padx=(0,8))
        if fn is change:verify=b
    contacts=ContactList(results,self.st.book,self.compose,refresh,selected)


def find_contact(self,done,query='',scanned=False):
    w,p=self.dialog(tr('搜索联系人'),540,428)
    w.grab_set()
    def finish(name=None):
        w.destroy()
        done(name)
    w.bind('<Escape>',lambda e:finish())
    w.protocol('WM_DELETE_WINDOW',finish)
    title=tr('按姓名、拼音、首字母或邮箱搜索')
    if scanned:title=tr('没有唯一匹配，请核对后选择') if query else tr('未识别到单行文字，请手动搜索')
    text(p,title,16,True).pack(fill='x',pady=(0,12))
    row=frame(p);row.pack(side='bottom',fill='x')
    confirm=button(row,tr('选择联系人'),lambda:contacts.accept(),True)
    confirm.pack(side='right')
    button(row,tr('取消'),finish).pack(side='right',padx=8)
    info=text(row,'',13,False,GRAY);info.pack(side='left')
    def refresh(name):
        confirm.config(state='normal' if name else 'disabled')
        info.config(text=tr('双击或按回车选择') if name else tr('没有匹配的联系人'))
    contacts=ContactList(p,self.st.book,finish,refresh,rows=9)
    if query:
        contacts.query.set(query)
        contacts.entry.selection_range(0,'end')
        contacts.entry.icursor('end')


def add(self,old=None,done=None,*,sender=None):
    w,p=self.dialog(tr('编辑联系人') if old else tr('添加联系人'),540,506);w.grab_set()
    def finish(name=None):
        w.destroy()
        if done:done(name)
        elif name:self.contacts(name)
    w.bind('<Escape>',lambda e:finish())
    w.protocol('WM_DELETE_WINDOW',finish)
    text(p,tr('姓名或备注（框选时请使用相同的完整名称）'),15,True).pack(fill='x')
    name=field(p);name.focus_set()
    text(p,tr('电子邮箱（选填，仅用于查找联系人）'),15,True).pack(fill='x')
    email=tk.Entry(p,font=(FONT,-16),bg=BG,fg=INK,bd=0,insertbackground=BLUE)
    email.pack(fill='x',ipady=7,pady=(6,14))
    if old:email.insert(0,self.st.book[old].get('email',''))
    text(p,tr('联系人的 X25519 公钥或密笺名片'),15,True).pack(fill='x')
    token=field(p,3)
    if old:
        name.insert('1.0',old);token.insert('1.0',self.st.book[old]['card']);token.config(state='disabled')
    if sender:
        token.insert('1.0',sender)
        token.config(state='disabled')
        w.attributes('-topmost',True)
        name.focus_force()
    help_text=tr('输入 Base64 公钥、64 位十六进制公钥或 MJC1. 名片。请勿输入私钥。')
    msg=text(p,help_text,13,False,GRAY,wraplength=482);msg.pack(fill='x')
    def preview(*args):
        if not token.edit_modified():return
        token.edit_modified(False)
        value=token.get('1.0','end-1c').strip()
        if not value:return msg.config(text=help_text,fg=GRAY)
        try:msg.config(text=tr('安全码    ')+code(value),fg=BLUE)
        except Exception:msg.config(text=tr('请检查公钥或名片是否完整。'),fg='#AD333B')
    token.bind('<<Modified>>',preview)
    if sender:preview()
    def save():
        try:
            key=norm(name.get('1.0','end-1c'))
            if old:self.st.edit_contact(old,key,email.get())
            else:self.st.add(key,sender or token.get('1.0','end-1c'),email.get())
        except Exception as e:
            msg.config(text=str(e) if isinstance(e,ValueError) else tr('保存失败，请检查备注、公钥格式与磁盘权限'),fg='#AD333B')
            return
        finish(key)
    row=frame(p);row.pack(side='bottom',fill='x')
    caption=i18n.lang('保存并回复','Save and reply') if sender else tr('保存联系人')
    button(row,caption,save,True).pack(side='right')
    button(row,tr('取消'),finish).pack(side='right',padx=8)
    if not old and not sender:
        def paste_key():
            value=d.clipboard()
            if not value:return msg.config(text=tr('剪贴板中没有公钥或名片'),fg='#AD333B')
            token.delete('1.0','end');token.insert('1.0',value)
        def scan(clipboard=False):
            value=qrshare.load(w,clipboard)
            if value:
                token.delete('1.0','end');token.insert('1.0',value)
                name.focus_set()
        tools=frame(p);tools.pack(side='bottom',fill='x',pady=(0,10))
        button(tools,tr('粘贴公钥'),paste_key).pack(side='left')
        button(tools,i18n.lang('识别二维码','Open QR image'),scan).pack(side='left',padx=8)
        button(tools,i18n.lang('识别剪贴板','Scan clipboard'),lambda:scan(True)).pack(side='left')


def update_card(self,name):
    w,p=self.dialog(tr('更新联系人名片'),540,320);w.grab_set()
    text(p,tr('更新「')+name+tr('」的名片'),17,True,wraplength=480).pack(fill='x')
    text(p,tr('粘贴对方的新名片。保存后需重新核对安全码。'),14,False,GRAY).pack(fill='x',pady=6)
    token=field(p,3);token.focus_set()
    msg=text(p,tr('请先通过电话或当面确认好友确实更换了密钥。'),13,False,GRAY);msg.pack(fill='x')
    def save():
        try:
            new=self.st.replacement(name,token.get('1.0','end-1c'))
            old=self.st.book[name]['card']
            if not mb.askyesno(tr('确定更换名片？'),tr('旧安全码\n')+code(old)+tr('\n\n新安全码\n')+code(new)+tr('\n\n更新后会清除已核对标记。'),default='no',parent=w):return
            self.st.replace_card(name,new)
        except Exception:
            msg.config(text=tr('未保存，请检查名片是否有效、重复或与原名片相同。'),fg='#AD333B')
            return
        w.destroy();self.contacts(name)
    button(p,tr('检查新名片'),save,True).pack(anchor='e',pady=12)
