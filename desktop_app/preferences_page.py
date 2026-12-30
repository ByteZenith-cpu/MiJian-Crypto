"""Settings controls and offline mode changes."""
from i18n import tr
import i18n
import tkinter as tk
from tkinter import messagebox as mb, ttk
import network
import account as cloud_ui
from version import VERSION
from ui_widgets import BLUE, INK, GRAY, BG, WHITE, FONT, frame, text, button
from app_platform import MAC, applock, startup


def set_network(self):
    requested=self.offline.get()
    if requested:
        network.blocked=True
        cloud_ui.stop(self)
        if self.start_check:
            self.r.after_cancel(self.start_check)
            self.start_check=None
        self.updater.stop()
        self.busy=False
        self.item=None
        self.status=tr(network.OFFLINE)
    account=dict(self.st.data,offline=requested)
    try:
        self.st.commit(account)
    except Exception:
        network.blocked=True
        self.offline.set(True)
        self.st.data['offline']=True
        mb.showerror(tr('未能保存联网设置'),tr('本次运行已禁止联网。请检查磁盘和权限，下次启动前请确认设置已保存。'),parent=self.r)
    else:
        network.blocked=requested
        self.status=tr(network.OFFLINE) if requested else tr('等待检查')
    if self.page==tr('设置与更新'):self.settings()


def settings(self):
    self.layout(tr('设置与更新'),tr('密笺 Windows  ')+VERSION+tr('    ·    公开测试通道'))
    links=frame(self.main)
    links.pack(side='bottom',fill='x')
    def browse(url):
        if network.blocked or self.offline.get():return
        import webbrowser
        webbrowser.open(url)
    notice=('Free official app. Report impersonation or deceptive sales.' if i18n.language=='en' else '密笺官方版永久免费。如遇冒充官方收费，请向平台举报卖家。')
    text(links,notice,13,False,GRAY,wraplength=540).pack(anchor='w')
    for zh,en,path in [('官方网站','Website',''),('隐私政策','Privacy','privacy'),('法律文件','Legal','legal')]:
        title=en if i18n.language=='en' else zh
        tk.Button(links,text=title+' ↗',command=lambda dest=path:browse('https://mijian.fun/'+(dest+'/' if dest else '')),
                  font=(FONT,-14,'underline'),cursor='hand2',fg=BLUE,bg=BG,bd=0,
                  state='disabled' if network.blocked else 'normal').pack(side='left',padx=(0,16))
    lang=frame(self.main)
    lang.place(relx=1,y=2,anchor='ne')
    text(lang,'Language',14,True).pack(side='left',padx=8)
    self.language_picker=ttk.Combobox(lang,values=('简体中文','English'),width=10,
        state='disabled' if self.busy else 'readonly',font=(FONT,-15))
    self.language_picker.current(int(i18n.language=='en'))
    self.language_picker.pack(side='left')
    self.language_picker.bind('<<ComboboxSelected>>',self.change_language)
    p=self.panel()
    def toggle(title,key):
        var=tk.BooleanVar(value=self.st.data[key])
        def save():
            self.st.data[key]=var.get();self.st.save()
        b=tk.Checkbutton(p,text=title,bg=WHITE,fg=INK,font=(FONT,-15,'bold'),variable=var,command=save,activebackground=WHITE)
        b.pack(anchor='w',pady=1)
    edit=button(p,tr('自定义快捷键'),self.edit_shortcuts)
    edit.place(relx=1.0,y=0,anchor='ne')
    if not MAC:
        lockbutton=button(p,applock.t('应用锁','App lock'),lambda:applock.configure(self))
        lockbutton.place(relx=1.0,y=50,anchor='ne')
    self.st.data.setdefault('toolbar',True)
    try:started=startup.enabled()
    except OSError:started=None
    self.startup_var=tk.BooleanVar(p,value=bool(started))
    def change_startup():
        try:startup.set_enabled(self.startup_var.get())
        except (OSError,ValueError) as err:
            self.startup_var.set(not self.startup_var.get())
            mb.showerror(tr('未修改开机自启'),str(err) if isinstance(err,ValueError) else tr('请检查 Windows 启动应用设置和账户权限。'),parent=self.r)
    cb=tk.Checkbutton(p,text=tr('开机自启 · 登录后在托盘运行') if started is not None else tr('开机自启 · 暂时无法读取'),
             variable=self.startup_var,command=change_startup,bg=WHITE,fg=INK,activebackground=WHITE,
             state='normal' if started is not None else 'disabled',font=(FONT,-15,'bold'))
    cb.pack(anchor='w',pady=1)
    toggle(tr('在微信显示密笺状态栏'),'toolbar')
    tk.Checkbutton(p,text=tr('全局加密栏 · 在微信以外的应用显示'),variable=self.global_bar,
                   command=self.toggle_global_bar,bg=WHITE,fg=INK,activebackground=WHITE,
                   font=(FONT,-15,'bold')).pack(anchor='w',pady=1)
    toggle(tr('微信在前台时，复制密文自动读信'),'auto')
    text(p,tr('开启后会检查微信在前台时变化的文本剪贴板。共享屏幕时建议关闭。'),13,False,GRAY,wraplength=515).pack(fill='x',pady=4)
    if network.blocked:
        p=self.panel()
        text(p,tr('已禁止联网'),18,True,BLUE).pack(fill='x')
        text(p,tr('已停止在线更新。启动时不会检查，也不能手动检查或安装在线更新。\n本地收发、备忘录和密钥迁移仍可使用。'),14,False,GRAY,wraplength=480).pack(fill='x',pady=10)
        text(p,tr('取消勾选左侧「禁止联网」可恢复。'),14,True).pack(fill='x')
        return
    if MAC:
        import webbrowser
        toggle(tr('启动时检查更新'),'updates')
        p=self.panel()
        text(p,i18n.lang('macOS 测试版 · 手动更新','macOS beta · Manual updates'),16,True).pack(anchor='w')
        self.status_label=text(p,self.status,14,False,BLUE,wraplength=480)
        self.status_label.pack(anchor='w')
        button(p,tr('取消更新') if self.busy else i18n.lang('检查更新','Check for updates'),self.cancel_update if self.busy else lambda:self.check(True)).pack(side='left',padx=(0,8))
        button(p,i18n.lang('查看 Mac 下载与版本','Mac releases'),lambda:webbrowser.open('https://github.com/ByteZenith-cpu/MiJian-Crypto/releases') if not network.blocked else None).pack(side='left',pady=8)
        return
    toggle(tr('启动时检查更新'),'updates')
    p=self.panel();text(p,tr('在线更新'),18,True).pack(fill='x')
    self.status_label=text(p,self.status,14,False,BLUE,wraplength=470)
    self.status_label.pack(fill='x',pady=6)
    help_text=tr('有新版时，验签后自动安装并重启，保留身份和通讯录。')
    if self.busy and not self.manual_update:help_text=tr('正在后台检查。发现新版后会通知你确认安装。')
    text(p,help_text,14,False,GRAY).pack(fill='x')
    row=frame(p);row.pack(fill='x',pady=(10,0))
    if self.busy:
        if not self.manual_update:
            button(row,tr('有新版时自动安装并重启'),self.enable_install,True).pack(side='left',padx=(0,8))
        button(row,tr('取消更新'),self.cancel_update).pack(side='left')
    elif self.item:button(row,tr('安装并重启'),self.install,True).pack(side='left')
    else:button(row,tr('检查并更新'),lambda:self.check(True),True).pack(side='left')
