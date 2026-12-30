"""Connect an authenticated private message to a writer by public card."""
import tkinter as tk
from tkinter import messagebox
from compact_widgets import BLUE, FONT, WHITE
from i18n import lang
from message_codec import card


def add_action(app, window, message):
    sender = message.sender
    if not sender or sender == card(app.st.me):
        return
    name = app.st.contact_name(sender)
    if name:
        caption = lang('回复 '+name, 'Reply to '+name)
    else:
        caption = lang('添加联系人并回复', 'Add contact and reply')
    row = tk.Frame(window, bg=WHITE)
    row.pack(fill='x', padx=10, pady=(0, 8))
    tk.Button(row, text=caption, command=lambda: _reply(app, window, message),
              font=(FONT, -15, 'bold'), wraplength=380, bg=BLUE, fg=WHITE,
              bd=0, padx=12, pady=6).pack(side='right')


def _reply(app, window, message):
    if app.locked or app.r.grab_current():
        return
    sender = message.sender
    identity = card(app.st.me)
    name = app.st.contact_name(sender)
    if message.old_key:
        prompt = lang('这封信使用了你的旧密钥。请提醒对方更新你的名片。继续回复？',
                      'This message used your old key. Ask the sender to update your card. Reply?')
        if not messagebox.askyesno('MiJian', prompt, parent=window, default='no'):
            return
    if not window.winfo_exists() or app.locked:
        return
    anchor = window.anchor
    window.destroy()

    def resume(saved_name):
        if app.locked or not saved_name:
            return
        if identity != card(app.st.me) or app.st.contact_name(sender) != saved_name:
            messagebox.showwarning('MiJian', lang('名片已变化，请重新读信。', 'Card changed. Read the message again.'), parent=app.r)
            return
        if app.writer:
            app.writer.input_bar.reply_to(saved_name, sender)
        else:
            app.compose(saved_name, anchor=anchor)

    if name:
        resume(name)
    else:
        app.add(sender=sender, done=resume)
