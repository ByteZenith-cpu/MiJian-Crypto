"""Dispatch native events and monitor clipboard changes."""
from i18n import tr
import time
from tkinter import messagebox as mb
import notes
import update_actions
import account as cloud_ui
from ui_widgets import focus
from app_platform import d, u, MAC, applock


def copy(self,s):
    if MAC:d.copy(s)
    else:self.r.clipboard_clear();self.r.clipboard_append(s);self.r.update_idletasks()
    self.last=u.GetClipboardSequenceNumber()


def clipboard_matches(self,token):
    return d.clipboard(notes.MAX_TEXT)==token


def clear_result(self):
    if self.result:
        self.result.destroy()
        self.result=None


def tick(self):
    self.r.after(35,self.tick)
    while not self.events.empty():
        kind,v=self.events.get()
        if self.locked:
            if kind=='quit':self.close();return
            if kind=='shortcut':
                action=self.bindings.action(v)
                if action:self.gate.request(action)
            elif kind in ('open','settings','sync') or (kind=='tray' and not v):self.gate.request(kind)
            continue
        if not MAC and (kind=='lock' or (kind=='shortcut' and v==applock.LOCK_SLOT)):
            applock.lock(self)
            continue
        if kind=='tray' and not v:self.r.deiconify()
        if kind=='shortcut':
            v=self.bindings.action(v)
            if not v:continue
            if self.editor:
                self.editor.accept(self.shortcuts[v])
                continue
            kind='hot'
        if kind=='quit':
            if (self.writer or self.memo or self.r.grab_current()) and not mb.askyesno(
                tr('退出密笺？'),tr('退出将关闭当前窗口并丢弃未保存的内容。是否退出？'),default='no',parent=self.r):continue
            self.close();return
        if kind=='sync':
            focus(self.r)
            cloud_ui.show(self)
            cloud_ui.run(self)
        if kind in ('open','settings'):
            if self.r.grab_current():self.r.grab_current().winfo_toplevel().lift()
            elif self.memo:self.memo.win.lift()
            elif self.writer:self.writer.lift()
            else:
                if kind=='settings':self.settings()
                focus(self.r)
        if kind=='scanned':v[0].complete(v[1])
        if kind=='hot' and not self.scanning and not self.r.grab_current():
            if self.writer and v not in ('B','Q','C'):continue
            if v=='Q':self.scan_recipient()
            if v=='B':self.quick()
            if v=='C':self.decrypt()
            if v=='M':self.toggle_global_bar()
        if kind in ('progress', 'checked') and update_actions.handle_event(self, kind, v):
            return
    if self.locked:return
    if self.busy and time.monotonic()>=self.update_deadline:
        self.cancel_update(tr('更新超时，请检查网络后重试。'))
    count=u.GetClipboardSequenceNumber()
    if count!=self.last:
        self.last=count
        if self.st.data['auto'] and not self.writer and not self.r.grab_current() and d.foreground():
            s=d.clipboard()
            if s.startswith(('MJA1.','MJK1.','MJG1.','MGC1.','MGC2.','MGC3.','🔐 密笺 · 加密群名片','🔐 密笺 · 群名单更新','🔑 密笺 · 成员换钥申请')):self.decrypt(s,True)
