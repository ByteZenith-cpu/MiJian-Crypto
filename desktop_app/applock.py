"""Optional Windows UI gate. Password verifier lives in the DPAPI account."""
import os,sys,hashlib,hmac,threading,subprocess,time,queue
import tkinter as tk
from tkinter import messagebox as mb
import i18n

def t(c,e):return e if i18n.language=='en' else c
def derive(password,salt):
    return hashlib.scrypt(password.encode(),salt=salt,n=32768,r=8,p=1,dklen=32,maxmem=67108864)
def create(password,hello):
    if not 6<=len(password)<=128 or not password.strip():raise ValueError()
    salt=os.urandom(16)
    return dict(salt=salt.hex(),digest=derive(password,salt).hex(),hello=hello)
def matches(data,password):
    try:return len(password)<=128 and hmac.compare_digest(derive(password,bytes.fromhex(data['salt'])).hex(),data['digest'])
    except Exception:return False

def panel(root,modal=False):
    w=tk.Toplevel(root) if modal else root
    w.title(t('密笺 · 应用锁','MiJian · App lock'))
    w.configure(bg='white')
    w.resizable(False,False)
    p=tk.Frame(w,bg='white',padx=30,pady=22)
    p.pack(fill='both',expand=True)
    if modal:w.transient(root);w.grab_set()
    return w,p
def label(p,s,size=14,color='#455978'):
    a=tk.Label(p,text=s,font=('Microsoft YaHei UI',-size),wraplength=375,justify='left',bg='white',fg=color)
    a.pack(anchor='w',pady=4)
    return a
def field(p,title):
    label(p,title)
    a=tk.Entry(p,show='●',font=('Segoe UI',-18),width=33,relief='flat',bg='#EFF4FC')
    a.pack(fill='x',ipady=6)
    return a
def button(p,title,command,primary=False):
    b=tk.Button(p,text=title,command=command,bd=0,pady=7,font=('Microsoft YaHei UI',-15,'bold'),
                bg='#4163B6' if primary else '#EBF1FC',fg='white' if primary else '#304F92')
    b.pack(fill='x',pady=4)
    return b

def authenticate(w,callback):
    import ctypes
    hwnd=ctypes.windll.user32.GetAncestor(ctypes.c_void_p(w.winfo_id()),2)
    answer=queue.Queue()
    def worker():
        try:
            from hello import verify
            ok=verify(hwnd,'MiJian')
        except Exception:ok=False
        answer.put(ok)
    def poll():
        if answer.empty():w.after(100,poll)
        else:callback(answer.get())
    threading.Thread(target=worker,daemon=True).start()
    poll()

def configure(app):
    st=app.st
    old=st.data.get('app_lock')
    w,p=panel(app.r,True)
    label(p,t('应用锁','App lock'),23,'#243B65')
    label(p,t('开启后每次启动都要解锁。托盘右键或 Alt + L 手动锁定，未保存的草稿会丢失。','Unlock on startup. Lock via the tray or Alt + L. Unsaved drafts are discarded.'))
    current=field(p,t('当前密码','Current password')) if old else None
    new=field(p,t('设置密笺密码（6–128 位）','App password (6–128 characters)'))
    again=field(p,t('再次输入密码','Confirm password'))
    use=tk.BooleanVar(w,bool(old and old.get('hello')))
    tk.Checkbutton(p,variable=use,bg='white',text=t('也允许 Windows Hello 解锁','Allow Windows Hello too')).pack(anchor='w',pady=5)
    label(p,t('请记住密码。密笺无法找回密码。Windows Hello 也可能提供系统 PIN。','Keep your password safe. No password recovery. Windows Hello may also offer your system PIN.'))
    error=label(p,'',14,'#A22C37')
    def save(remove=False):
        if not remove and 'Alt+L' in app.shortcuts.values():
            error.config(text=t('请先将其他功能的 Alt + L 改为别的组合。','Reassign Alt + L in Shortcuts first.'));return
        if old and not matches(old,current.get()):
            error.config(text=t('当前密码不正确','Incorrect password'));return
        account=st.data.copy()
        if remove:account.pop('app_lock',None)
        else:
            if new.get()!=again.get():
                error.config(text=t('两次输入不一致','Passwords differ'));return
            try:account['app_lock']=create(new.get(),use.get())
            except ValueError:
                error.config(text=t('请输入 6–128 位有效密码','Enter 6–128 characters'));return
        def finish(ok):
            for b in controls:b.config(state='normal')
            if not ok:
                error.config(text=t('系统验证未通过。可取消勾选，仅使用密码。','Hello unavailable or cancelled. Uncheck it to use password only.'));return
            target=st.data.copy()
            if remove:target.pop('app_lock',None)
            else:target['app_lock']=account['app_lock']
            try:st.commit(target)
            except OSError:
                error.config(text=t('保存失败','Could not save'));return
            w.destroy()
            app.settings()
            register(app)
        if not remove and use.get():
            for b in controls:b.config(state='disabled')
            authenticate(w,finish)
        else:finish(True)
    controls=[button(p,t('修改密码并保存','Save new password') if old else t('开启应用锁','Enable app lock'),save,True)]
    if old:controls.append(button(p,t('关闭应用锁','Disable app lock'),lambda:save(True)))
    (current or new).focus_set()

LOCK_SLOT=90
def register(app):
    if not app.bindings:return
    enabled=bool(app.st.data.get('app_lock'))
    if app.tray:app.tray.can_lock=enabled and not app.locked
    if getattr(app,'lock_key',False):app.bindings.backend.release(LOCK_SLOT)
    app.lock_key=enabled and not app.locked and app.bindings.backend.register(LOCK_SLOT,'Alt+L')
    if enabled and not app.locked and not app.lock_key:
        mb.showwarning('MiJian',t('Alt + L 已被占用，请使用托盘右键锁定。','Alt + L unavailable. Use the tray menu to lock.'),parent=app.r)

def lock(app):
    if app.locked or not app.st.data.get('app_lock'):return
    # End this UI session entirely, including modal dialogs and queued callbacks.
    import account
    account.stop(app)
    app.locked=True
    try:
        app.r.withdraw()
        for w in app.r.winfo_children():
            if isinstance(w,tk.Toplevel):w.withdraw()
        if app.tray:app.tray.stop()
        app.updater.stop()
        frozen=getattr(sys,'frozen',False)
        cmd=[sys.executable]+([] if frozen else [os.path.abspath(sys.argv[0])])
        subprocess.Popen(cmd+['--locked'],env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'))
    finally:
        os._exit(0)

class Gate:
    def __init__(self,app):
        self.app=app
        self.action=None
        self.checking=False
        self.attempts=0
        self.until=0
        r=app.r
        self.win=tk.Toplevel(r)
        w=self.win
        w.withdraw()
        w.title(t('密笺已锁定','MiJian locked'))
        w.resizable(False,False)
        w.protocol('WM_DELETE_WINDOW',self.cancel)
        w.bind('<Escape>',lambda e:self.cancel())
        p=tk.Frame(w,bg='white',padx=32,pady=24)
        p.pack()
        label(p,t('密笺已锁定','MiJian locked'),23,'#263D66')
        self.password=field(p,t('密笺密码','App password'))
        self.error=label(p,'',14,'#AA3644')
        self.password.bind('<Return>',lambda e:self.unlock())
        button(p,t('解锁','Unlock'),self.unlock,True)
        if app.st.data['app_lock'].get('hello'):
            button(p,'Windows Hello',self.system)
        button(p,t('取消','Cancel'),self.cancel)
        button(p,t('退出密笺','Quit MiJian'),app.close)
        w.update_idletasks()
        w.geometry('+%d+%d'%((w.winfo_screenwidth()-w.winfo_reqwidth())//2,(w.winfo_screenheight()-w.winfo_reqheight())//2))
    def cancel(self):
        if self.checking:return
        self.action=None
        self.password.delete(0,'end')
        self.win.withdraw()
        if not self.app.tray or not self.app.tray.visible:
            if self.app.bindings:self.app.close()
    def request(self,action=None):
        if self.checking:return
        if self.win.winfo_viewable() and self.action and self.action!=action:
            self.password.delete(0,'end')
        self.action=action
        self.win.title(t('密笺已锁定','MiJian locked')+' · '+{'files':t('密件','Files'),'B':t('写信','Write'),'C':t('读信','Read'),'Q':t('框选','Select'),'M':t('全局栏','Toolbar')}.get(action,'MiJian'))
        self.win.deiconify()
        self.win.lift()
        self.win.attributes('-topmost',True)
        self.win.after(200,self.lower_priority)
        self.password.focus_force()
    def lower_priority(self):
        if self.win.winfo_exists():self.win.attributes('-topmost',False)
    def system(self):
        if self.checking or not self.app.st.data['app_lock'].get('hello'):return
        self.checking=True
        self.win.attributes('-topmost',False)
        authenticate(self.win,self.complete)
    def unlock(self):
        if self.checking:return
        if time.monotonic()<self.until:
            self.error.config(text=t('请稍后重试','Try again later'));return
        value=self.password.get()
        self.password.delete(0,'end')
        ok=matches(self.app.st.data['app_lock'],value)
        if not ok:
            self.attempts+=1
            if self.attempts>=5:self.until=time.monotonic()+30
        self.complete(ok)
    def complete(self,ok):
        self.checking=False
        if not ok:
            self.error.config(text=t('验证未通过','Verification failed'))
            return
        self.win.destroy()
        a=self.app
        a.locked=False
        import account
        a.r.after(1500,lambda:account.startup(a))
        a.gate=None
        a.last=a.clip_sequence()
        a.build_shell()
        a.home()
        register(a)
        if self.action in ('B','C','M','Q'):
            a.events.put(('hot',self.action))
        else:
            if self.action=='settings':a.settings()
            if self.action=='sync':a.events.put(('sync',None))
            a.r.deiconify()
            a.r.lift()
            if self.action=='files':a.files()
        if a.st.data.get('updates') and not a.offline.get():
            a.start_check=a.r.after(4200,a.auto_check)
