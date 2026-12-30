"""Group directory and roster actions."""
import i18n,reading
from i18n import lang,tr
from tkinter import messagebox as mb,simpledialog
from message_codec import code
import tkinter as tk
import group_session
from message_codec import card
from ui_widgets import INK, GRAY, FONT, frame, text, button


def group_title(self):
    return i18n.lang('群聊','Groups')


def group_contacts(self):
    import groupview
    self.layout(tr('通讯录'),i18n.lang('读信识别 MGC1 群名片、MGC2 完整名单更新和 MGC3 换钥申请。','Read an MGC1. invitation to save a group separately.'))
    self.page=self.group_title()
    row=frame(self.main);row.pack(fill='x',pady=(0,10))
    button(row,lang('个人 ','People ')+str(len(self.st.book)),self.contacts).pack(side='left')
    text(row,self.group_title()+' '+str(len(self.st.data.get('groups',{}))),15,True).pack(side='left',padx=8)
    button(row,i18n.lang('＋ 创建群聊','New group'),self.groups,True).pack(side='right')
    button(row,i18n.lang('读取群名片','Read invitation'),self.decrypt).pack(side='right',padx=8)
    p=self.panel()
    listing=tk.Listbox(p,height=5,exportselection=False,font=(FONT,-reading.size(self)),bg='#F4F7FD',fg=INK,bd=0,highlightthickness=0)
    scroll=tk.Scrollbar(p,command=listing.yview)
    listing.config(yscrollcommand=scroll.set)
    scroll.pack(side='right',fill='y')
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
        detail.config(text=source+group_session.summary(self.st,groupview.saved_group(self.st,k)))
    def choose(event=None):
        k=selected()
        if not k:return
        if self.writer:return self.writer.lift()
        v=groups[k]
        groupview.choose(self,lambda g:self.compose(g) if g else None,groupview.saved_group(self.st,k))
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

        def members():
            k=selected()
            if not k:return
            v=groups[k]
            gid=v.get('gid',k)
            w,panel=self.dialog(k,680,510)
            w.grab_set()
            text(panel,lang('双击修改本机备注，不会更改个人通讯录或公钥。','Double-click for a local nickname only.'),15).pack()
            entries=[card(self.st.me),*v['cards']]
            box=tk.Listbox(panel,font=(FONT,-reading.size(self)),exportselection=False)
            box.pack(expand=True,fill='both')
            def draw():
                box.delete(0,'end')
                for c in entries:
                    who=lang('我','Me') if c==entries[0] else group_session.member(self.st,gid,c)
                    role=lang('群主 · ','Owner · ') if c==v.get('owner') else ''
                    box.insert('end',role+who+'   '+code(c)[:14])
            def rename(event=None):
                if not box.curselection():return
                c=entries[box.curselection()[0]]
                if c==entries[0]:return
                all_names=dict(self.st.data.get('group_aliases',{}))
                local=dict(all_names.get(gid,{}))
                label=simpledialog.askstring(k,code(c)+'\n'+lang('本机备注（留空清除）','Nickname (blank to clear)'),initialvalue=local.get(c,''),parent=w)
                if label is None:return
                label=label.strip()
                if len(label)>24 or not label.isprintable():return mb.showwarning(k,lang('最多 24 个可见字符','Max 24 visible characters'),parent=w)
                if label:local[c]=label
                else:local.pop(c,None)
                all_names[gid]=local
                self.st.commit(dict(self.st.data,group_aliases=all_names))
                draw()
                refresh()
            box.bind('<Double-1>',rename)
            button(panel,lang('修改本机备注','Edit nickname'),rename).pack()
            draw()
        def delete():
            k=selected()
            if not k or not mb.askyesno(k,lang('删除本机群名单和备注？不会解散微信群。','Delete local roster and nicknames?'),parent=self.r):return
            if groups!=self.st.data.get('groups'):return self.group_contacts()
            updated=dict(groups)
            item=updated.pop(k)
            aliases=dict(self.st.data.get('group_aliases',{}))
            aliases.pop(item.get('gid',k),None)
            self.st.commit(dict(self.st.data,groups=updated,group_aliases=aliases))
            self.group_contacts()
        def caption(event=None):
            k=selected()
            for child in actions.winfo_children():child.destroy()
            if not k:return
            def action(title,fn,primary=False):
                b=button(actions,title,fn,primary)
                b.config(padx=6)
                b.pack(side='left',padx=2)
            action(lang('写群信','Write'),choose,True)
            action(lang('查看成员','Members'),members)
            if groups[k].get('owner')==card(self.st.me):
                action(lang('增减成员','Edit'),lambda:groupview.edit(self,lambda g:None,groupview.saved_group(self.st,k)))
                action(lang('重发名单','Resend'),lambda:groupcard.resend(self,k))
            elif groups[k].get('gid'):
                action(lang('申请换钥','Change key'),lambda:groupcard.start_request(self,k))
            action(lang('删除本机名单','Delete locally'),delete)
        listing.bind('<<ListboxSelect>>',caption,add='+')
        caption()


def groups(self):
    import groupview
    groupview.edit(self,lambda group:None)
