"""Desktop entry point and compatibility API."""
if __name__=='__main__':
    import multiprocessing
    multiprocessing.freeze_support()
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent/'desktop_app'))
from i18n import tr
import i18n
import sys, os, ctypes as c, threading, queue, time
from pathlib import Path
import tkinter as tk
from tkinter import messagebox as mb
from PIL import Image, ImageTk
from core import State
import shortcuts as sc
from toolbar import Toolbar
import upgrade
import network
import account as cloud_ui
from version import VERSION
from ui_widgets import BG, center, focus, frame, text, button, field, NAV, BLUE, GRAY, INK, WHITE, LIGHT, FONT
import shell_view, desktop_events, shortcut_settings, group_page, contact_page, identity_page, message_actions, preferences_page, update_actions
from app_platform import d, u, MAC, applock, Tray


HERE=Path(__file__).resolve().parent
def start(fn):
    threading.Thread(target=fn,daemon=True).start()
def tray_thread(events,tray):
    try:tray.init()
    except Exception:pass
    events.put(('tray',tray.visible))
    msg=d.w.MSG()
    while u.GetMessageW(c.byref(msg),None,0,0)>0:
        u.DispatchMessageW(c.byref(msg))


class App:
    def __init__(self,r,state,test=False):
        i18n.set_language(state.data.get('language'))
        self.r=r;self.st=state;self.events=queue.Queue();self.tray=None
        self.shortcuts=sc.load(state.data);self.bindings=None;self.editor=None
        state.data.pop('box',None)
        if 'shortcuts' in state.data:state.data['shortcuts']=self.shortcuts.copy()
        self.writer=None;self.popup=None;self.busy=False;self.item=None;self.status=tr('等待检查');self.page=''
        self.updater=network.UpdateTask(self.events)
        self.start_check=None
        self.manual_update=False
        self.update_deadline=0
        self.status_label=None
        network.blocked=bool(state.data.get('offline',False))
        self.offline=tk.BooleanVar(r,value=network.blocked)
        if network.blocked:self.status=tr(network.OFFLINE)
        self.last=u.GetClipboardSequenceNumber();self.scanning=False
        self.img=Image.open(HERE/'logo.png');self.icon=ImageTk.PhotoImage(self.img.resize((48,48),Image.Resampling.LANCZOS))
        if MAC:
            center(r,960,660);r.minsize(900,620)
        else:
            r.iconbitmap(default=str(HERE/'logo.ico'));center(r,870,636);r.minsize(800,605)
        r.configure(bg=BG);r.protocol('WM_DELETE_WINDOW',self.minimize)
        self.locked=not MAC and 'app_lock' in state.data
        self.gate=None
        self.clip_sequence=u.GetClipboardSequenceNumber
        if self.locked:r.withdraw()
        else:self.build_shell()
        if not test:
            self.bindings=sc.Bindings(sc.NativeWindow(self.events),self.shortcuts)
            self.shortcuts=self.bindings.values.copy()
        self.memo=self.toolbar=self.result=None
        self.global_bar=tk.BooleanVar(r,value=state.data.get('global_bar',False))
        if self.locked:
            self.gate=applock.Gate(self)
            if '--startup' not in sys.argv and '--locked' not in sys.argv:self.gate.request()
        else:self.home()
        if test:return
        if not self.locked and '--updated' in sys.argv[1:]:
            self.status=tr('已更新到 ')+VERSION+tr('，密笺已自动重启。')
            self.settings()
        elif not self.locked and (self.st.book or '--startup' in sys.argv[1:]) and not self.bindings.missing():r.withdraw()
        self.toolbar=Toolbar(self)
        self.tray=Tray(self.events,HERE/'logo.ico')
        if not MAC:
            applock.register(self)
            start(lambda:tray_thread(self.events,self.tray))
        if not MAC:r.after(1800,lambda:cloud_ui.startup(self))
        r.after(30,self.tick)
        if not self.locked and '--updated' not in sys.argv[1:] and not network.blocked and self.st.data.get('updates'):
            self.start_check=r.after(4200,self.auto_check)
    def build_shell(self):
        return shell_view.build_shell(self)
    def change_language(self, event):
        return shell_view.change_language(self, event)

    def minimize(self):
        if self.tray and self.tray.visible:self.r.withdraw()
        else:self.r.iconify()
    def close(self):
        cloud_ui.stop(self)
        self.updater.stop()
        if self.bindings:self.bindings.close()
        if self.tray:self.tray.stop()
        self.r.destroy()
    def copy(self, s):
        return desktop_events.copy(self, s)
    def clipboard_matches(self, token):
        return desktop_events.clipboard_matches(self, token)
    def clear_result(self):
        return desktop_events.clear_result(self)
    def tick(self):
        return desktop_events.tick(self)
    def layout(self, name, sub):
        return shell_view.layout(self, name, sub)
    def panel(self):
        return shell_view.panel(self)
    def key_label(self, action):
        return shortcut_settings.key_label(self, action)
    def edit_shortcuts(self):
        return shortcut_settings.edit_shortcuts(self)
    def configure_keys(self, values, repeat):
        return shortcut_settings.configure_keys(self, values, repeat)
    def toggle_global_bar(self):
        return shortcut_settings.toggle_global_bar(self)
    def personal(self, token=None):
        return message_actions.personal(self, token)
    def home(self):
        return shell_view.home(self)
    def group_title(self):
        return group_page.group_title(self)

    def group_contacts(self):
        return group_page.group_contacts(self)

    def groups(self):
        return group_page.groups(self)

    def files(self):
        if self.locked:
            return self.gate.request('files')
        if not self.r.grab_current():
            from file_window import FileWindow
            return FileWindow(self)
    def demo(self):
        return shell_view.demo(self)
    def contacts(self, selected=None):
        return contact_page.contacts(self, selected)
    def find_contact(self, done, query='', scanned=False):
        return contact_page.find_contact(self, done, query, scanned)
    def dialog(self, title, width, height):
        return shell_view.dialog(self, title, width, height)
    def add(self, old=None, done=None, *, sender=None):
        return contact_page.add(self, old, done, sender=sender)
    def mycard(self):
        return identity_page.mycard(self)
    def transfer(self, importing=False):
        return identity_page.transfer(self, importing)
    def reset_key(self):
        return identity_page.reset_key(self)
    def forget_old(self):
        return identity_page.forget_old(self)
    def update_card(self, name):
        return contact_page.update_card(self, name)
    def scan_recipient(self):
        return message_actions.scan_recipient(self)
    def quick(self):
        return message_actions.quick(self)
    def write_to(self, h):
        return message_actions.write_to(self, h)
    def compose(self, name, *, anchor=None):
        return message_actions.compose(self, name, anchor=anchor)
    def decrypt(self, s=None, quiet=False):
        return message_actions.decrypt(self, s, quiet)
    def auto_check(self):
        return update_actions.auto_check(self)
    def set_network(self):
        return preferences_page.set_network(self)
    def settings(self):
        return preferences_page.settings(self)
    def enable_install(self):
        return update_actions.enable_install(self)
    def cancel_update(self, status=None):
        return update_actions.cancel_update(self, status)
    def check(self, force=False):
        return update_actions.check(self, force)
    def install(self):
        return update_actions.install(self)
def main():
    if MAC:
        import fcntl,certifi
        from core import ROOT
        os.umask(0o077)
        os.environ['SSL_CERT_FILE']=certifi.where()
        ROOT.mkdir(parents=True,exist_ok=True)
        lock=(ROOT/'app.lock').open('a')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        r=tk.Tk()
        try:st=State()
        except Exception:
            mb.showerror('MiJian','无法读取身份，请检查登录钥匙串。请勿删除原数据。\nCheck your login Keychain. Keep your account files.',parent=r)
            r.destroy();return
        sys.addaudithook(network.guard)
        app=App(r,st)
        r.createcommand('tk::mac::ReopenApplication',lambda:app.events.put(('open',None)))
        r.createcommand('tk::mac::Quit',lambda:app.events.put(('quit',None)))
        r.mainloop()
        return
    u.SetProcessDPIAware()
    if sys.argv[1:2]==['--replace']:
        try:upgrade.replace(sys.argv[2])
        except Exception:mb.showerror(tr('更新中断'),tr('无法完成替换，旧版仍可使用。请从项目主页下载新版。'))
        return
    if sys.argv[1:2]==['--selftest']:
        import checks
        checks.run();return
    kernel=c.windll.kernel32
    kernel.CreateMutexW.restype=c.c_void_p
    kernel.CloseHandle.argtypes=[c.c_void_p]
    for attempt in range(100 if '--locked' in sys.argv else 1):
        mutex=kernel.CreateMutexW(None,True,r'Local\MiJianDesktop')
        if not mutex:return
        if kernel.GetLastError()!=183:break
        kernel.CloseHandle(mutex)
        time.sleep(.05)
    else:
        if '--startup' not in sys.argv[1:]:u.MessageBoxW(None,tr('密笺正在运行，请从任务栏托盘打开。'),tr('密笺'),64)
        return
    r=tk.Tk()
    try:st=State()
    except Exception:
        mb.showerror(tr('身份不可用'),tr('请使用原 Windows 账号打开，勿删除本机数据。'),parent=r);r.destroy();return
    sys.addaudithook(network.guard)
    from policy_links import first_use
    r.withdraw()
    first_use(r,st,shown_by_installer='--documents-shown' in sys.argv[1:])
    r.deiconify()
    app=App(r,st);r.mainloop()
if __name__=='__main__':main()
