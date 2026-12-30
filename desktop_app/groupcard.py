"""Group invitation dialogs and key-change review."""
import tkinter as tk
from tkinter import messagebox as mb
from message_codec import card, need, code
from i18n import lang
from group_session import Group, summary, names
from cipherbox import CipherBox
from tkinter import simpledialog
from roster_protocol import (PREFIX, UPDATE, CHANGE, UPDATE_TEXT, CHANGE_TEXT, INTRO,
                             invite, receive, resend_token, request_change, inspect_request, approve_change)

def previous_label(old,new):
    return f"V{old['rev']} → V{new.rev}   ·   {new.name}"

def handle(app,text,quiet):
    if text.strip().startswith((CHANGE,CHANGE_TEXT.strip().splitlines()[0])):
        return review_request(app,text)
    def approve(k,old,new):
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
    elif app.page in ('通讯录','Contacts'):app.group_contacts()
    item=app.st.data['groups'][key]
    note=status+' · '+key+'\n'+lang('发起人：','From: ')+app.st.author(item['owner'])+'\n'+lang('通讯录 → 群聊 → 查看成员。核对名单后再发信，群信对全群可读。','Contacts → Groups. Check members first.')
    if quiet:
        import inputbar
        app.popup=inputbar.notice(app,note,inputbar.d.input_anchor(inputbar.d.foreground()))
    else:mb.showinfo('MiJian',note,parent=app.r)

def resend(app,name):
    item=app.st.data['groups'][name]
    try:
        show(app,resend_token(app.st, item),lambda:None)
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
