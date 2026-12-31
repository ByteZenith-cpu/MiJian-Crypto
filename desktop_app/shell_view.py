"""Navigation, layout and language changes."""
from i18n import tr
import i18n
import tkinter as tk
from tkinter import messagebox as mb

import shortcuts as sc
import network
import account as cloud_ui
from version import VERSION
from ui_widgets import NAV, BLUE, GRAY, WHITE, LIGHT, FONT, frame, text, button, center, focus
from app_platform import MAC, applock


def build_shell(self):
    r=self.r
    r.title(tr('密笺 for Win'))
    self.side=side=frame(r,NAV,width=188);side.pack(side='left',fill='y');side.pack_propagate(False)
    brand=frame(side);brand.pack(fill='x',pady=(32,38),padx=22)
    tk.Label(brand,image=self.icon,bd=0,bg=NAV).pack(side='left')
    text(brand,tr('密笺'),21 if i18n.language=='en' else 25,True,WHITE).pack(side='left',padx=12)
    self.nav={}
    for title,fn in [(tr('收发首页'),self.home),(tr('通讯录'),self.contacts),(tr('我的名片'),self.mycard),(tr('设置与更新'),self.settings)]+([] if MAC else [(cloud_ui.title(),lambda:cloud_ui.show(self))]):
        b=button(side,title,fn);b.configure(anchor='w',padx=19,pady=12);b.pack(fill='x',padx=14,pady=3);self.nav[title]=b
    if i18n.language=='zh':
        self.nav['设置与更新'].configure(text='设置与更新  /  EN',padx=11)
    text(side,('macOS β / ' if MAC else 'for Win   /   ')+VERSION,13,False,'#BBC3FF').pack(side='bottom',anchor='w',padx=28,pady=(6,25))
    ex=button(side,tr('退出密笺'),self.close);ex.configure(bg=NAV,fg='white');ex.pack(side='bottom',anchor='w',padx=12)
    self.net_button=tk.Checkbutton(side,text=tr('禁止联网'),variable=self.offline,command=self.set_network,
        bg=NAV,fg=WHITE,selectcolor=BLUE,activebackground=NAV,activeforeground=WHITE,
        font=(FONT,-15,'bold'),cursor='hand2',padx=6,pady=5)
    self.net_button.pack(side='bottom',anchor='w',padx=19,pady=(0,6))
    self.main=frame(r);self.main.pack(fill='both',expand=True,padx=30,pady=25)


def change_language(self,event):
    language=('zh','en')[event.widget.current()]
    if language==i18n.language:return
    account=dict(self.st.data,language=language)
    try:self.st.commit(account)
    except OSError:
        event.widget.current(int(i18n.language=='en'))
        mb.showerror(tr('无法保存语言设置'),tr('请检查磁盘和账户权限。'),parent=self.r)
        return
    i18n.set_language(language)
    self.status=tr(network.OFFLINE) if network.blocked else tr('新版本已就绪' if self.item else '等待检查')
    self.main.destroy()
    self.side.destroy()
    self.build_shell()
    if self.toolbar:self.toolbar.refresh_language()
    if self.tray:self.tray.refresh_language()
    self.settings()


def layout(self,name,sub):
    self.page=name
    for b in self.main.winfo_children():b.destroy()
    for key,b in self.nav.items():b.configure(bg='#405989' if name==key else NAV,fg=WHITE)
    text(self.main,name,27,True).pack(fill='x')
    text(self.main,sub,14,False,GRAY).pack(fill='x',pady=(4,18))


def panel(self):
    box=frame(self.main,WHITE,padx=22,pady=17);box.pack(fill='x',pady=(0,14));return box


def home(self):
    self.layout(tr('收发首页'),tr('开启全局加密栏后，邮件、浏览器等窗口上方也会显示「写信 / 读信」。'))
    p=self.panel()
    row=frame(p);row.pack(fill='x')
    switch=tr('关闭全局加密栏') if self.global_bar.get() else tr('开启全局加密栏')
    def write():
        import groupview
        if self.writer:return self.writer.input_bar.draft.focus_force()
        groupview.pick(self,lambda target:self.compose(target) if target else None)
    for title,action in [(tr('写信'),write),(switch,self.toggle_global_bar),(tr('给自己'),self.personal),(tr('读剪贴板'),self.decrypt),(tr('添加联系人'),self.add)]:
        control=button(row,title,action,action==self.toggle_global_bar)
        control.configure(font=(FONT,-13,'bold'),padx=5)
        control.pack(side='left',padx=(0,6))
    if not MAC:
        button(row,i18n.lang('密件','Files'),self.files,True).pack(side='left')
    text(p,tr('给自己写信时设置专用口令。换设备后，复制密文并点「读信」。'),13,False,GRAY).pack(fill='x',pady=(10,0))
    p=self.panel()
    missing=self.bindings.missing() if self.bindings else []
    for key,title in sc.TITLES.items():
        title=tr(title)
        row=frame(p);row.pack(fill='x',pady=1)
        text(row,title,16,True).pack(side='left',pady=2)
        label=self.key_label(key)+(tr('  ·  已占用') if key in missing else '')
        if key=='Q' and self.bindings and self.bindings.scan_fallback:label+=tr('  ·  备用')
        badge=text(row,'   '+label+'   ',14,True,'#AD333B' if key in missing else BLUE,cursor='hand2')
        badge.configure(bg=LIGHT,pady=4);badge.pack(side='right')
        badge.bind('<Button-1>',lambda e:self.edit_shortcuts())
    tip=tr('写信栏「选联系人 → 框选群名、备注名或邮箱」') if 'Q' in missing or self.shortcuts['Q']==sc.OFF else self.key_label('Q')
    text(p,tr('用 ')+tip+tr(' 临时选人。写信默认沿用上次联系人。'),13,False,GRAY,wraplength=460).pack(fill='x',pady=(6,0))
    bar=frame(self.main);bar.pack(fill='x')
    for title,action in [(tr('自定义快捷键'),self.edit_shortcuts),(i18n.lang('第一次使用','Getting started'),self.demo)]:
        button(bar,title,action).pack(side='left',padx=(0,7))
    if not MAC:
        lock = button(bar,i18n.lang('应用锁','App lock'),lambda:applock.configure(self))
        lock.config(fg='#B32338',bg='#FDE9ED',activeforeground='#922235',activebackground='#F9D7DE')
        lock.pack(side='left')
    text(bar,tr('已保存 %d 位联系人')%len(self.st.book),13,False,GRAY).pack(side='right')


def demo(self):
    from onboarding import show
    show(self)


def dialog(self,title,width,height):
    w=tk.Toplevel(self.r);w.title(title);w.configure(bg=WHITE);center(w,width,height)
    w.resizable(False,False);w.bind('<Escape>',lambda e:w.destroy())
    b=frame(w,WHITE,padx=24,pady=20);b.pack(fill='both',expand=True)
    focus(w);return w,b
