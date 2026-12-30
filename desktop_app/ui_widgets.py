"""Common desktop controls and window positioning."""
import tkinter as tk
import i18n
from compact_widgets import FONT
NAV='#263D66'; BLUE='#4163B6'; INK='#171E38'; GRAY='#53617A'; BG='#F2F4FA'; WHITE='#FFFFFF'
LIGHT='#EBF1FC'
def frame(parent,bg=None,**kw):
    return tk.Frame(parent,bg=bg or parent['bg'],**kw)
def text(p,s,n=14,bold=False,fg=INK,**kw):
    return tk.Label(p,text=s,font=(FONT,-n,'bold' if bold else 'normal'),bg=p['bg'],fg=fg,anchor='w',
                    justify='left',bd=0,padx=0,pady=0,**kw)
def button(p,s,fn,strong=False):
    return tk.Button(p,text=s,command=fn,font=(FONT,-14,'bold'),fg=WHITE if strong else BLUE,
                     bg=BLUE if strong else LIGHT,activebackground='#CCD5FE',activeforeground=NAV,
                     relief='flat',bd=0,padx=9 if i18n.language=='en' else 15,pady=8,cursor='hand2')
def field(p,height=1):
    t=tk.Text(p,width=1,height=height,padx=12,pady=10,wrap='char',font=(FONT,-16),
              bg=BG,fg=INK,insertbackground=BLUE,relief='flat',undo=False)
    t.pack(fill='x',pady=(6,14));return t
def center(w,width,height):
    w.geometry('%dx%d+%d+%d'%(width,height,max(0,(w.winfo_screenwidth()-width)//2),max(0,(w.winfo_screenheight()-height)//2)))
def focus(w):
    import sys
    if sys.platform == 'darwin':
        import mac_native
        mac_native.activate()
    w.deiconify();w.lift();w.attributes('-topmost',True);w.focus_force()
    w.after(250,lambda:w.attributes('-topmost',False) if w.winfo_exists() else None)
