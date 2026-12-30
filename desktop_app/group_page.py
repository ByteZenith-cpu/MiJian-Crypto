"""Group directory and roster actions."""
import i18n
import tkinter as tk
import group_session
from message_codec import card
from ui_widgets import INK, GRAY, FONT, frame, text, button


def group_title(self):
    return i18n.lang('群聊','Groups')


def group_contacts(self):
    import groupview
    self.layout(self.group_title(),i18n.lang('读信识别 MGC1 群名片、MGC2 完整名单更新和 MGC3 换钥申请。','Read an MGC1. invitation to save a group separately.'))
    row=frame(self.main);row.pack(fill='x',pady=(0,10))
    button(row,i18n.lang('个人联系人','People'),self.contacts).pack(side='left')
    button(row,i18n.lang('＋ 创建群聊','New group'),self.groups,True).pack(side='right')
    button(row,i18n.lang('读取群名片','Read invitation'),self.decrypt).pack(side='right',padx=8)
    p=self.panel()
    listing=tk.Listbox(p,height=7,exportselection=False,font=(FONT,-16),bg='#F4F7FD',fg=INK,bd=0,highlightthickness=0)
    listing.pack(fill='x')
    groups=self.st.data.get('groups',{})
    keys=sorted(groups)
    detail=text(p,'',14,False,GRAY,wraplength=520)
    detail.pack(fill='x',pady=9)
    def selected():
        if listing.curselection():return keys[listing.curselection()[0]]
    def refresh(event=None):
        k=selected()
        if not k:
            detail.config(text=i18n.lang('还没有群聊。创建群聊或复制朋友发来的群名片。','Create a group or read an invitation.'))
            return
        v=groups[k]
        owner=v.get('owner')
        source=(i18n.lang('我是群主','Owner') if owner==card(self.st.me) else self.st.author(owner))+' · ' if owner else ''
        if v.get('pending'):source=i18n.lang('待更新 · ','Pending · ')+source
        detail.config(text=source+group_session.summary(self.st,group_session.Group(k,v['cards'],v['limit'])))
    def choose(event=None):
        k=selected()
        if not k:return
        if self.writer:return self.writer.lift()
        v=groups[k]
        groupview.choose(self,lambda g:self.compose(g) if g else None,group_session.Group(k,tuple(v['cards']),v['limit']))
    for k in keys:
        v=groups[k]
        listing.insert('end',f"  {k}     {len(v['cards'])+1}/{v['limit']}   "+(f"V{v['rev']}  ·  {v['gid'][:8]}" if v.get('gid') else ''))
    if keys:listing.selection_set(0)
    listing.bind('<<ListboxSelect>>',refresh)
    listing.bind('<Double-1>',choose)
    refresh()
    if keys:
        import groupcard
        actions=frame(p);actions.pack(fill='x')
        button(actions,i18n.lang('查看成员 / 写群信','Members / Write'),choose,True).pack(side='left')
        def manage():
            k=selected()
            if not k:return
            if groups[k].get('owner')==card(self.st.me):groupcard.resend(self,k)
            else:groupcard.start_request(self,k)
        manage_btn=button(actions,'',manage)
        manage_btn.pack(side='left',padx=6)
        def caption(event=None):
            k=selected()
            if not k:return
            manage_btn.config(text=i18n.lang('重发当前完整名单','Resend roster') if groups[k].get('owner')==card(self.st.me) else i18n.lang('申请更换我的公钥','Change my key'))
        listing.bind('<<ListboxSelect>>',caption,add='+')
        caption()


def groups(self):
    if self.writer:
        self.writer.input_bar.groups()
        return
    import groupview
    groupview.choose(self,lambda group:self.compose(group) if group else None)
