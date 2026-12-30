"""Desktop text sizing and encoded message budgets."""
import tkinter as tk
from tkinter import ttk, font
from i18n import lang
from compact_widgets import FONT

def size(app):
    return app.st.data.get('message_font', 19)

def pack_text(widget,panel):
    scroll=ttk.Scrollbar(panel,command=widget.yview)
    scroll.pack(side='right',fill='y')
    widget.configure(yscrollcommand=scroll.set)
    widget.pack(fill='x',expand=True)


def fit(widget, window, body):
    from sys import platform
    if platform == 'darwin':
        width, height = window.winfo_screenwidth(), window.winfo_screenheight()
    else:
        left, top, right, bottom = window.anchor[1]
        width, height = right-left, bottom-top
    metrics = font.Font(font=widget['font'])
    cell = max(1, metrics.measure('0'))
    target = min(int(width * .88), 900 if len(body)>65 or '\n' in body else 560)
    widget.configure(width=max(16, (target-50)//cell))
    window.update_idletasks()
    if window.winfo_reqwidth()!=window.winfo_width():
        from app_platform import d
        d.position_bar(window,window.anchor)
    count = widget.count('1.0','end','displaylines')
    rows = count[0] if count else 1
    maximum = max(3, int(height*.60)//metrics.metrics('linespace'))
    widget.configure(height=min(maximum, max(2,rows)))

def settings(app,parent):
    from tkinter import messagebox
    row=tk.Frame(parent,bg='white')
    row.pack(fill='x',pady=4)
    for key,label,values,default in [
        ('read_seconds',lang('读信秒数','Read (s)'),(15,30,60,120,300,0),60),
        ('message_font',lang('正文字号','Text size'),(16,19,22,26,30),19),
        ('cipher_chars',lang('密文字符','Cipher limit'),(2048,4096),2048)]:
        tk.Label(row,text=label,bg='white',font=(FONT,-14)).pack(side='left')
        labels=[str(v) if v else lang('手动关闭','Manual') for v in values]
        box=ttk.Combobox(row,state='readonly',values=labels,width=8,font=(FONT,-14))
        box.current(values.index(app.st.data.get(key,default)))
        box.pack(side='left',padx=(3,12))
        def save(event,k=key,choices=values,fallback=default):
            control=event.widget
            try:app.st.commit(dict(app.st.data,**{k:choices[control.current()]}))
            except OSError:
                control.current(choices.index(app.st.data.get(k,fallback)))
                messagebox.showerror('MiJian',lang('设置保存失败','Could not save'),parent=app.r)
        box.bind('<<ComboboxSelected>>',save)
