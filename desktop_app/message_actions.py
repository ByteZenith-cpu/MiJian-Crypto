"""Compose, read and scan recipients."""
from i18n import tr
import i18n
from tkinter import messagebox as mb
import inputbar
from recipient_scan import Selection
from notewindow import NoteWindow
import notes
from app_platform import d


def personal(self,token=None):
    if self.memo:
        self.memo.win.lift()
        return
    if self.writer:
        self.writer.lift()
        return
    if self.popup and self.popup.winfo_exists():self.popup.destroy()
    self.clear_result()
    self.memo=NoteWindow(self,token)


def scan_recipient(self):
    if self.scanning or self.r.grab_current() or self.memo:return
    if not self.st.book and not self.st.data.get('groups'):
        mb.showinfo(tr('通讯录为空'),tr('请先在通讯录添加联系人和公钥。邮箱可选填。'),parent=self.r)
        return
    if self.writer:
        self.writer.input_bar.open_picker(lambda done:Selection(self,done))
        return
    def compose(name):
        if name:
            if self.popup and self.popup.winfo_exists():self.popup.destroy()
            self.compose(name)
    Selection(self,compose)


def quick(self):
    if self.toolbar:self.toolbar.hide()
    if self.writer and self.writer.winfo_exists():
        if self.st.data.get('repeat_write',True) and self.writer.focus_displayof() and self.writer.focus_displayof().winfo_toplevel()==self.writer:self.submit()
        else:self.writer.lift()
        return
    self.write_to(d.foreground())


def write_to(self,h):
    if self.writer:return self.writer.lift()
    if self.popup and self.popup.winfo_exists():self.popup.destroy()
    inputbar.InputBar(self,h)


def compose(self,name):
    if self.writer:self.writer.lift();return
    inputbar.InputBar(self,name=name)


def decrypt(self,s=None,quiet=False):
    if self.toolbar:self.toolbar.hide()
    content=s if s is not None else d.clipboard(notes.MAX_TEXT)
    if not quiet and content.startswith(notes.PREFIX):
        self.personal(content)
        return
    content=content.replace('\r\n','\n')
    if content.strip().startswith(('MGC1.','MGC2.','MGC3.','🔐 密笺 · 加密群名片','🔐 密笺 · 群名单更新','🔑 密笺 · 成员换钥申请')):
        import groupcard
        groupcard.handle(self,content,quiet)
        return
    group=None
    try:
        if content.strip().startswith('MJG1.'):
            import group_session
            author,plain,group=group_session.open_message(self.st,content.strip())
        else:author,plain=self.st.decrypt(content)
    except Exception:
        if not quiet and content.strip().startswith('MJG1.'):
            mb.showwarning('MiJian',i18n.lang('无法读群信。请确认你在收件名单中，密文完整且名片未更换。','Cannot open group message. Check membership, key and ciphertext.'))
            return
        if not quiet:mb.showwarning(tr('未能解密'),tr('请复制完整的 MJN1. 备忘录，或发给本机的 MJA1. / MJK1. 密文。'))
        return
    self.clear_result()
    if self.popup and self.popup.winfo_exists():self.popup.destroy()
    if content.strip().startswith('MJG1.'):author=i18n.lang('群信 · ','Group · ')+author
    if group:
        self.popup=inputbar.read_bar(self,author,plain,d.foreground(),group)
    else:self.popup=inputbar.read_bar(self,author,plain,d.foreground())
