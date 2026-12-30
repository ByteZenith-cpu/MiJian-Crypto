"""Update checks, cancellation and installer handoff."""
from i18n import tr
import time
from tkinter import messagebox as mb
import upgrade
import network
from version import VERSION


def auto_check(self):
    self.start_check=None
    if self.st.data.get('updates') and not network.blocked:self.check()


def enable_install(self):
    if self.busy and not network.blocked:
        self.manual_update=True
        self.settings()


def cancel_update(self,status=None):
    if status is None:status=tr('已取消更新，可重新检查。')
    self.updater.stop()
    self.busy=self.manual_update=False
    self.status=status
    if self.page==tr('设置与更新'):self.settings()


def check(self,force=False):
    if self.busy or network.blocked or self.offline.get():return
    if self.start_check:
        self.r.after_cancel(self.start_check)
        self.start_check=None
    self.manual_update=force
    self.item=None
    self.busy=True;self.status=tr('正在连接 GitHub，检查版本…')
    self.update_deadline=time.monotonic()+45
    try:self.updater.start(VERSION)
    except Exception:
        self.busy=False
        self.status=tr('无法启动更新检查，请稍后重试')
    if self.page==tr('设置与更新'):self.settings()


def install(self):
    if network.blocked or self.offline.get() or not self.item:return
    if self.memo or self.writer or self.r.grab_current() or self.scanning:
        mb.showinfo(tr('请先完成写信'),tr('更新会重启密笺，请先处理草稿并关闭对话框。'));return
    if self.result and self.result.winfo_exists():
        mb.showinfo(tr('请先保存密文'),tr('请先保存密文，关闭密文窗口后再更新。'));return
    try:
        upgrade.install(self.item)
        self.close()
        return True
    except Exception as e:mb.showwarning(tr('更新失败'),str(e))



def handle_event(self, kind, v):
    """Return true when the installer takes over the event loop."""
    if kind=='progress':
        generation,status=v
        if network.blocked or generation!=self.updater.generation:return False
        self.update_deadline=time.monotonic()+45
        self.status=status
        if self.status_label and self.status_label.winfo_exists():self.status_label.config(text=status)
    if kind=='checked':
        generation,result=v
        if network.blocked or generation!=self.updater.generation:return False
        self.updater.stop()
        self.busy=False;self.status,self.item=result
        manual,self.manual_update=self.manual_update,False
        ready=not (self.r.grab_current() or self.writer or self.memo or self.scanning
                   or (self.result and self.result.winfo_exists()) or (self.popup and self.popup.winfo_exists()))
        if self.item and not ready:self.status=tr('新版已就绪。请先处理草稿或收发窗口，再点「安装并重启」。')
        if self.page==tr('设置与更新'):self.settings()
        if self.item and manual and ready:
            if self.install():return True
            return False
        if self.item and not self.r.winfo_viewable() and self.tray and self.tray.visible:
            self.tray.updated(self.item[0]['version'])
        if self.item and ready and self.r.winfo_viewable() and mb.askyesno(tr('发现新版'),tr('密笺 ')+self.item[0]['version']+'\n'+self.item[0]['notes']+tr('\n\n更新包已验签。立即重启安装？'),parent=self.r):
            if self.install():return True
    return False
