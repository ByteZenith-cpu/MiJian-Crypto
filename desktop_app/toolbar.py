"""A non-activating bar anchored to WeChat or the active monitor's work area."""
from i18n import tr, lang
import tkinter as tk
from PIL import Image, ImageTk
import sys
if sys.platform=='darwin':import mac_native as d
else:import desktop as d
from compact_widgets import BLUE,INK,WHITE,FONT

WIDTH = 257 if sys.platform != 'darwin' else 202
CLOSE_X = WIDTH-25


def toolbar_position(box,offset):
    x,y,width,height,dpi=box
    right,bottom=offset
    return x+max(0,min(width-WIDTH,width-WIDTH-right)),y+max(0,min(height-42,height-42-bottom))

def global_box():
    left,top,right,bottom=d.active_work_area()
    return left,top,right-left,bottom-top,96

class Toolbar:
    def __init__(self,app):
        self.app=app
        self.target=None
        self.drag=None
        self.point=None
        self.offsets={'toolbar_pos':app.st.data.get('toolbar_pos',[20,82]),
                      'global_pos':app.st.data.get('global_pos',[32,88])}
        w=self.win=tk.Toplevel(app.r)
        w.withdraw()
        w.overrideredirect(True)
        w.attributes('-topmost',True)
        w.geometry(f'{WIDTH}x42')
        canvas=self.canvas=tk.Canvas(w,width=WIDTH,height=42,bg=WHITE,bd=0,highlightthickness=0)
        canvas.pack()
        self.icon=ImageTk.PhotoImage(app.img.resize((28,28),Image.Resampling.LANCZOS))
        canvas.create_rectangle(0,0,WIDTH-1,41,outline='#B7BFE5')
        canvas.create_image(22,21,image=self.icon)
        canvas.create_line(WIDTH-49,11,WIDTH-49,31,fill='#DDE1F5')
        self.buttons=[]
        actions=[(68,tr('写信')),(123,tr('读信'))]
        if sys.platform!='darwin':actions.append((178,lang('密件','Files')))
        actions.append((CLOSE_X,tr('关闭')))
        for x,title in actions:
            rect=canvas.create_rectangle(x-24,6,x+24,36,fill=WHITE,width=0)
            canvas.create_text(x,21,tags="label"+str(x),text=title,font=(FONT,-14,'bold'),fill=BLUE if x==68 else INK)
            self.buttons.append((x,rect))
        canvas.bind('<Motion>',self.hover)
        canvas.bind('<Leave>',lambda e:self.hover(None))
        canvas.bind('<Button-1>',self.press)
        canvas.bind('<B1-Motion>',self.move)
        canvas.bind('<ButtonRelease-1>',self.release)
        w.update_idletasks()
        if sys.platform=="darwin":
            app.r.after(200,self.poll)
            return
        self.hwnd=d.w.HWND(d.u.GetAncestor(w.winfo_id(),2))
        style=d.u.GetWindowLongW(self.hwnd,-20)
        d.u.SetWindowLongW(self.hwnd,-20,style|0x08000080) # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
        app.r.after(200,self.poll)

    def refresh_language(self):
        self.canvas.itemconfigure('label'+str(CLOSE_X),text=tr('关闭'))
        if sys.platform!='darwin':self.canvas.itemconfigure('label178',text=lang('密件','Files'))
        self.canvas.itemconfigure('label68',text=tr('写信'))
        self.canvas.itemconfigure('label123',text=tr('读信'))

    def hide(self):
        if self.point is not None:
            self.win.withdraw()
            self.target=self.point=self.drag=None

    def poll(self):
        self.app.r.after(200,self.poll)
        self.refresh()

    def refresh(self):
        a=self.app
        if a.memo or a.writer or a.scanning or self.win.grab_current():
            self.hide()
            return
        if self.drag:return
        h=d.foreground()
        if not h:
            if a.global_bar.get():self.show(None,global_box())
            else:self.hide()
            return
        if not a.st.data.get('toolbar',True):
            self.hide()
            return
        try:
            box=d.frame(h)
            if box[2]<340 or box[3]<250:
                self.hide()
                return
            self.show(h,box)
        except ValueError:self.hide()

    def show(self,h,box):
        pt=toolbar_position(box,self.offsets['toolbar_pos' if h else 'global_pos'])
        if self.target==h and self.point==pt:return
        self.target,self.point=h,pt
        self.win.geometry(f'{WIDTH}x42+%d+%d'%pt)
        if not self.win.winfo_viewable():self.win.deiconify()
        if sys.platform!="darwin":d.u.SetWindowPos(self.hwnd,-1,*pt,WIDTH,42,0x10)

    def hover(self,e):
        x=e.x if e else -100
        self.canvas.config(cursor='fleur' if x<42 else 'hand2')
        for center,rect in self.buttons:
            self.canvas.itemconfigure(rect,fill='#EBEEFF' if abs(center-x)<25 else WHITE)

    def press(self,e):
        if self.point is None:return
        if e.x<42:
            self.drag=(e.x,e.y)
        elif e.x<WIDTH-49:
            h=self.target
            # Never route a click to a different session after switching windows.
            if sys.platform!="darwin" and d.foreground()!=h:return
            self.hide()
            action='B' if e.x<96 else 'C' if e.x<153 else 'files'
            if getattr(self.app,'locked',False):
                self.app.gate.request(action)
                return
            if action=='B':self.app.write_to(h)
            elif action=='C':self.app.decrypt()
            else:self.app.files()
        elif getattr(self.app,"locked",False):self.app.gate.request()
        elif self.target:
            from tkinter import messagebox
            a=self.app
            account=dict(a.st.data,toolbar=False)
            try:a.st.commit(account)
            except (OSError,ValueError):
                messagebox.showerror(tr('切换失败'),tr('无法保存加密栏设置，请检查账户权限。'),parent=a.r)
                return
            self.hide()
            if a.page==tr('设置与更新'):a.settings()
        elif self.app.global_bar.get():
            self.app.toggle_global_bar()
            self.hide()

    def move(self,e):
        if not self.drag:return
        try:box=d.frame(self.target) if self.target else global_box()
        except ValueError:return self.hide()
        x,y,width,height,_=box
        key='toolbar_pos' if self.target else 'global_pos'
        self.offsets[key]=[max(0,min(width-WIDTH,x+width-WIDTH-e.x_root+self.drag[0])),
                           max(0,min(height-42,y+height-42-e.y_root+self.drag[1]))]
        self.show(self.target,box)

    def release(self,e):
        if self.drag:
            self.drag=None
            key='toolbar_pos' if self.target else 'global_pos'
            self.app.st.data[key]=self.offsets[key]
            self.app.st.save()
