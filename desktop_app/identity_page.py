"""Local identity, key rotation and transfer actions."""
from i18n import tr
import i18n
import tkinter as tk
from tkinter import messagebox as mb
from PIL import ImageTk
import qrcode, qrshare
from message_codec import card, code, encode, raw
from transferwindow import Transfer
import keyshare
from ui_widgets import INK, WHITE, FONT, frame, text, button


def mycard(self):
    self.layout(tr('我的名片'),tr('把这张公开名片发给好友，让对方可以给你加密写信。'))
    p=self.panel();token=card(self.st.me)
    text(p,i18n.lang('在线查找  ','Find online  ')+keyshare.KEY_URL,14,False).pack()
    qr=qrcode.make(token,box_size=5,border=4).get_image()
    self.qr=ImageTk.PhotoImage(qr);tk.Label(p,image=self.qr,bd=0,bg=WHITE).pack()
    text(p,tr('本机安全码    ')+code(token),15,True).pack(anchor='center',pady=(4,14))
    bar=frame(p);bar.pack()
    b=button(bar,tr('复制我的名片'),lambda:(self.copy(token),b.config(text=tr('名片已复制'))),True);b.pack(side='left')
    pub=encode(raw(self.st.me))
    k=button(bar,tr('复制我的公钥'),lambda:(self.copy(pub),k.config(text=tr('公钥已复制'))))
    k.pack(side='left',padx=(8,0))
    button(bar,tr('重置密钥'),self.reset_key).pack(side='left',padx=(8,0))
    if self.st.data.get('previous'):
        button(bar,tr('移除旧密钥'),self.forget_old).pack(side='left',padx=(8,0))
    foot=frame(self.main);foot.pack(fill='x')
    button(foot,tr('导入密钥'),lambda:self.transfer(True)).pack(side='left')
    export=button(foot,tr('导出密钥'),self.transfer)
    export.configure(fg='#B42318',activeforeground='#B42318')
    export.pack(side='left',padx=(8,0))
    button(foot,i18n.lang('导出二维码','Save QR code'),lambda:qrshare.save(self.r,token)).pack(side='left',padx=8)
    button(foot,i18n.lang('分享和查找公钥','Share and find keys'),lambda:keyshare.hub(self),True).pack(side='right')


def transfer(self,importing=False):
    if self.writer or self.memo:return mb.showinfo(tr('请先处理草稿'),tr('请先关闭输入栏或备忘录。'),parent=self.r)
    Transfer(self,importing)


def reset_key(self):
    if self.writer:return mb.showinfo(tr('请先处理草稿'),tr('请先关闭密笺输入栏。'),parent=self.r)
    if self.r.grab_current():return
    w,p=self.dialog(tr('重置密钥'),534,342);w.grab_set()
    text(p,tr('为这台电脑生成新名片'),21,True).pack(fill='x')
    text(p,tr('通讯录和设置会保留。重置后，请把新名片发给好友，让对方更新并重新核对安全码。'),15,False,INK,wraplength=475).pack(fill='x',pady=(10,12))
    keep=tk.BooleanVar(w,False)
    msg=text(p,'',14,False,'#AC3446',wraplength=475)
    def explain():
        msg.config(text=(tr('会保留原私钥。若怀疑私钥泄露，请取消勾选。新密钥无法保护已经泄露的旧消息。')
                         if keep.get() else tr('将移除本机当前和所有历史私钥。以前收到的密文将无法再用密笺解密。此操作无法撤销。')))
    tk.Checkbutton(p,text=tr('保留旧密钥，仅用来解密旧消息'),variable=keep,bg=WHITE,fg=INK,
                   activebackground=WHITE,font=(FONT,-15,'bold'),command=explain).pack(anchor='w')
    explain();msg.pack(fill='x',pady=(7,14))
    row=frame(p);row.pack(side='bottom',fill='x')
    def commit():
        warning=tr('旧密钥将保留在本机。') if keep.get() else tr('将移除全部旧密钥，旧密文将无法再读。')
        if not mb.askyesno(tr('确认重置密钥？'),warning+tr('\n\n确认生成新密钥并更换名片？'),default='no',parent=w):return
        try:self.st.rotate(keep_old=keep.get())
        except ValueError as e:return mb.showwarning(tr('无法重置'),str(e),parent=w)
        except Exception:return mb.showerror(tr('重置失败'),tr('未能保存新密钥，请检查磁盘和账户权限。'),parent=w)
        if self.popup and self.popup.winfo_exists():self.popup.destroy()
        w.destroy();self.mycard()
        mb.showinfo(tr('新名片已生成'),tr('请点「复制我的名片」，把新名片发给好友。请对方在通讯录中更新名片并通过电话或当面核对。'),parent=self.r)
    action=button(row,tr('重置密钥'),commit,True)
    action.config(bg='#AC3446');action.pack(side='right')
    button(row,tr('取消'),w.destroy).pack(side='right',padx=10)


def forget_old(self):
    if not mb.askyesno(tr('移除全部旧密钥？'),tr('移除后，对应的旧消息将无法再解密。此操作无法撤销。\n当前名片和通讯录保持不变。'),default='no',parent=self.r):return
    try:self.st.forget_previous()
    except Exception:return mb.showerror(tr('移除失败'),tr('请检查磁盘和账户权限。'),parent=self.r)
    if self.popup and self.popup.winfo_exists():self.popup.destroy()
    self.mycard()
