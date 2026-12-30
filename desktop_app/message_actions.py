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
        self.writer.input_bar.draft.focus_force()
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
        else:self.writer.input_bar.draft.focus_force()
        return
    self.write_to(d.foreground())


def write_to(self,h):
    if self.writer:return self.writer.input_bar.draft.focus_force()
    if self.popup and self.popup.winfo_exists():self.popup.destroy()
    inputbar.InputBar(self,h)


def compose(self,name,*,anchor=None):
    if self.writer:self.writer.input_bar.draft.focus_force();return
    inputbar.InputBar(self,name=name,anchor=anchor)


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
    private=None
    try:
        if content.strip().startswith('MJG1.'):
            import group_session
            author,plain,group=group_session.open_message(self.st,content.strip())
        else:
            private=self.st.open_private(content)
            author,plain=private.author,private.body
    except Exception:
        if not quiet:
            from message_codec import decode
            token=content.strip()
            try:
                if token[:5] not in ('MJG1.','MJA1.','MJK1.') or len(token)>4096:raise ValueError()
                packet=decode(token[5:])
                if len(packet)<{'MJA1.':81,'MJK1.':49,'MJG1.':430}[token[:5]]:raise ValueError()
            except ValueError:
                reason=i18n.lang('密文格式错误或复制不完整，请重新复制整条消息。','Invalid format. Copy the whole message again.')
            else:
                reason=i18n.lang('密文校验失败。消息可能被修改、截断，或没有发给当前身份。','Verification failed. Check the message and identity.')
            mb.showwarning(tr('未能解密'),reason,parent=self.r)
        return
    self.clear_result()
    if self.popup and self.popup.winfo_exists():self.popup.destroy()
    if content.strip().startswith('MJG1.'):author=i18n.lang('群信 · ','Group · ')+author
    self.popup=inputbar.read_bar(self,author,plain,d.foreground(),group,private=private)
