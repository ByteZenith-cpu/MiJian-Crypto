"""Policy links and first-use notice for the Windows desktop."""
import tkinter as tk
from tkinter import messagebox
import webbrowser
import i18n
import network
from ui_widgets import BLUE, FONT, GRAY, WHITE, button, center, frame, text


DOCUMENTS = (
    ('用户协议', 'Terms of Use', 'terms/'),
    ('隐私政策', 'Privacy Policy', 'privacy/'),
    ('法律文件', 'Legal', 'legal/'),
)


def links(parent, offline, *, website=False):
    items = (('官方网站', 'Website', ''), *DOCUMENTS) if website else DOCUMENTS

    def open_page(path):
        if offline() or network.blocked:
            return
        if not webbrowser.open('https://mijian.fun/'+path):
            messagebox.showwarning('MiJian', i18n.lang('请在浏览器打开 mijian.fun/'+path,
                                                        'Open mijian.fun/'+path+' in your browser.'), parent=parent)

    for zh, en, path in items:
        link = tk.Button(parent, text=i18n.lang(zh,en)+' ↗', command=lambda p=path:open_page(p),
                         font=(FONT,-14,'underline'), cursor='hand2', fg=BLUE, bg=parent['bg'], bd=0,
                         state='disabled' if offline() or network.blocked else 'normal')
        link.pack(side='left', padx=(0,16))


def first_use(root, state, *, shown_by_installer=False):
    # The notice records display only. Acknowledging it is not a condition for use.
    if state.data.get('documents_shown'):
        return
    if not shown_by_installer:
        i18n.set_language(state.data.get('language'))
        offline = bool(state.data.get('offline'))
        dialog = tk.Toplevel(root, bg=WHITE)
        dialog.title(i18n.lang('欢迎使用密笺', 'Welcome to MiJian'))
        dialog.resizable(False,False)
        center(dialog, 510, 240)
        panel = frame(dialog, WHITE, padx=24, pady=20)
        panel.pack(fill='both',expand=True)
        text(panel, i18n.lang('欢迎使用密笺', 'Welcome to MiJian'), 22, True).pack(anchor='w')
        text(panel, i18n.lang('首次使用前，请阅读以下文件。之后可在「设置与更新」中查看。',
                              'Please review these documents before using MiJian. You can find them later in Settings.'),
             15, wraplength=455).pack(anchor='w',pady=12)
        row=frame(panel)
        row.pack(fill='x')
        links(row,lambda:offline)
        if offline:
            text(panel,i18n.lang('已禁止联网，链接暂不可用。','Offline mode is on. Links are disabled.'),13,False,GRAY).pack(anchor='w')
        proceed=button(panel,i18n.lang('继续使用','Continue'),dialog.destroy,True)
        proceed.pack(side='bottom',anchor='e')
        dialog.bind('<Escape>',lambda event:dialog.destroy())
        dialog.bind('<Return>',lambda event:dialog.destroy())
        dialog.grab_set()
        proceed.focus_force()
        root.wait_window(dialog)
    try:
        state.commit(dict(state.data,documents_shown=True))
    except OSError:
        messagebox.showwarning('MiJian', i18n.lang('未能保存首次提示记录。','Unable to save the notice status.'),parent=root)
