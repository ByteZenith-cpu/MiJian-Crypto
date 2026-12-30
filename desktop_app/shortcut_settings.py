"""Shortcut configuration and floating toolbar."""
from i18n import tr
from tkinter import messagebox as mb
import shortcuts as sc
from keyeditor import Editor
from ui_widgets import focus
from app_platform import MAC, applock


def key_label(self,action):
    return sc.display(self.shortcuts[action])


def edit_shortcuts(self):
    if self.editor:return focus(self.editor.win)
    if self.writer:return mb.showinfo(tr('请先处理草稿'),tr('请关闭输入栏后再更改快捷键。'),parent=self.r)
    self.editor=Editor(self)


def configure_keys(self,values,repeat):
    sc.validate(values)
    if not MAC and self.st.data.get('app_lock') and 'Alt+L' in values.values():
        raise ValueError(applock.t('Alt + L 用于锁定密笺。','Alt + L locks MiJian.'))
    def persist():
        account=dict(self.st.data,shortcuts=values.copy(),repeat_write=repeat)
        self.st.commit(account)
    if self.bindings:self.bindings.apply(values,persist)
    else:persist()
    self.shortcuts=values.copy()
    if self.page==tr('收发首页'):self.home()


def toggle_global_bar(self):
    enabled=not self.st.data.get('global_bar',False)
    account=dict(self.st.data,global_bar=enabled)
    try:self.st.commit(account)
    except (OSError,ValueError):
        self.global_bar.set(not enabled)
        mb.showerror(tr('切换失败'),tr('无法保存加密栏设置，请检查账户权限。'),parent=self.r)
        return
    self.global_bar.set(enabled)
    if self.toolbar:self.toolbar.refresh()
    if self.page==tr('收发首页'):self.home()
