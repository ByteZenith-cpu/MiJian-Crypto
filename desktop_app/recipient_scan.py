"""One explicit, single-line screen selection. No saved capture region."""
import group_session
from i18n import tr, lang
import asyncio
import ctypes as c
from ctypes import wintypes as w
import re
import threading
import tkinter as tk
from PIL import Image
from contact_rules import match, norm
from message_codec import need
import sys
if sys.platform=='darwin':import mac_native as d
else:import desktop as d

def resolve(text,book):
    """Only a unique full name or email may become a manual-copy recipient."""
    query=norm(text)
    if not query or '\n' in query or '…' in query or '...' in query:return query,None
    if '@' not in query and '＠' not in query:return query,match(query,book)
    query=query.translate(str.maketrans('＠．','@.'))
    query=re.sub(r'\s*([@.])\s*',r'\1',query)
    names=[name for name,person in book.items() if person.get('email','').casefold()==query.casefold()]
    return query,names[0] if len(names)==1 else None

def group_title(text):
    return re.sub(r'\s*[(（]\s*[0-9０-９]+\s*[)）]$', '', norm(text)).strip()

def target(text,st):
    from message_codec import card
    from group_session import Group
    query,person=resolve(text,st.book)
    raw=norm(text)
    if not raw or any(c in raw for c in ('…','...','\n','\r')):return query,None,False
    title=group_title(raw)
    if title!=raw:query=title
    matches=[(k,v) for k,v in st.data.get('groups',{}).items()
             if title and (group_title(k)==title or group_title(v.get('name',''))==title)]
    people={k for k,v in st.book.items() if norm(k)==raw or
            ('@' in query and v.get('email','').casefold()==query.casefold())}
    if title!=raw:
        if not matches:return title,None,True
    elif not matches:return query,next(iter(people)) if len(people)==1 else None,False
    if people or len(matches)!=1:return query,None,True
    name,g=matches[0]
    cards=tuple(g['cards'])
    if (g.get('pending') or g.get('local',card(st.me))!=card(st.me)
        or not 2<=len(cards)<g['limit']<=10 or not g.get('gid')):
        return query,None,True
    return query,Group(name,cards,g['limit'],g['gid'],g['rev']),True

def bounds(a,b):
    x,y=min(a[0],b[0]),min(a[1],b[1])
    width,height=abs(a[0]-b[0]),abs(a[1]-b[1])
    need(8<=width<=3200 and 8<=height<=240,tr('请只框选一行群名、备注名或邮箱'))
    return x,y,width,height

def capture_line(rect):
    """Copy only the selected pixels into a top-down 32-bit DIB."""
    x,y,width,height=rect
    if sys.platform=='darwin':
        from PIL import ImageGrab
        return ImageGrab.grab(bbox=(x,y,x+width,y+height))
    user,gdi=c.WinDLL('user32'),c.WinDLL('gdi32')
    user.GetDC.restype=gdi.CreateCompatibleDC.restype=w.HDC
    gdi.CreateDIBSection.restype=gdi.SelectObject.restype=w.HANDLE
    screen=w.HDC(user.GetDC(None))
    need(screen.value,tr('屏幕不可用'))
    dc=bitmap=previous=None
    try:
        dc=w.HDC(gdi.CreateCompatibleDC(screen))
        need(dc.value,tr('无法读取选区'))
        # BITMAPINFOHEADER: size, width, negative height, planes=1, bpp=32, BI_RGB.
        header=(c.c_int32*10)(40,width,-height,1|(32<<16))
        bits=c.c_void_p()
        bitmap=w.HANDLE(gdi.CreateDIBSection(screen,c.byref(header),0,c.byref(bits),None,0))
        need(bitmap.value and bits.value,tr('无法创建选区'))
        previous=w.HANDLE(gdi.SelectObject(dc,bitmap))
        need(previous.value and gdi.BitBlt(dc,0,0,width,height,screen,x,y,0x40CC0020),tr('无法读取选区'))
        gdi.GdiFlush()
        return Image.frombytes('RGB',(width,height),c.string_at(bits,width*height*4),'raw','BGRX')
    finally:
        if previous:gdi.SelectObject(dc,previous)
        if bitmap:gdi.DeleteObject(bitmap)
        if dc:gdi.DeleteDC(dc)
        user.ReleaseDC(None,screen)

class Selection:
    def __init__(self,app,done):
        self.app,self.done=app,done
        self.point=None
        self.finished=False
        self.pending=False
        app.scanning=True
        if app.toolbar:app.toolbar.hide()
        win=self.win=tk.Toplevel(app.r)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes('-topmost',True)
        win.attributes('-alpha',.32)
        left,top,width,height=(0,0,win.winfo_screenwidth(),win.winfo_screenheight()) if sys.platform=='darwin' else [d.u.GetSystemMetrics(i) for i in (76,77,78,79)]
        win.geometry(f'{width}x{height}+0+0')
        area=self.area=tk.Canvas(win,bg='#0C1745',cursor='crosshair',highlightthickness=0)
        area.pack(fill='both',expand=True)
        _,(x,y,right,bottom)=d.input_anchor()
        area.create_text((x+right)//2-left,y-top+38,text=tr('框选群名、备注名或邮箱 · Esc 取消'),
                         font=('Microsoft YaHei UI',-19,'bold'),fill='white',tags='tip')
        area.bind('<ButtonPress-1>',self.begin)
        area.bind('<B1-Motion>',self.draw)
        area.bind('<ButtonRelease-1>',self.finish)
        win.bind('<Escape>',self.cancel)
        win.bind('<Button-3>',self.cancel)
        win.deiconify()
        win.update_idletasks()
        if sys.platform=='darwin':d.activate()
        else:d.u.SetWindowPos(w.HWND(d.u.GetAncestor(win.winfo_id(),2)),-1,left,top,width,height,0x40)
        win.grab_set()
        win.focus_force()
        self.timer=app.r.after(30000,self.cancel)

    def begin(self,e):
        self.area.delete('tip')
        self.point=(e.x_root,e.y_root)
        self.origin=(e.x,e.y)

    def draw(self,e):
        if self.point:
            self.area.delete('box')
            self.area.create_rectangle(*self.origin,e.x,e.y,outline='#FFFFFF',width=3,fill='#738BFF',tags='box')

    def close_overlay(self):
        if self.win.winfo_exists():
            self.win.grab_release()
            self.win.destroy()

    def cancel(self,event=None):
        if self.finished:return
        self.finished=True
        self.app.r.after_cancel(self.timer)
        self.close_overlay()
        self.app.scanning=False
        self.done(None)

    def finish(self,e):
        if not self.point or self.pending:return
        try:rect=bounds(self.point,(e.x_root,e.y_root))
        except ValueError as err:
            self.point=None
            self.area.delete('box')
            self.area.create_text(e.x,e.y+20,text=str(err)+tr('，请重试'),fill='white',tags='tip')
            return
        self.pending=True
        self.app.r.after_cancel(self.timer)
        self.timer=self.app.r.after(15000,self.cancel)
        self.close_overlay()
        self.app.r.after(100,self.read,rect)

    def read(self,rect):
        if self.finished:return
        try:image=capture_line(rect)
        except Exception:return self.complete('')
        def work():
            try:text=asyncio.run(d.recognize(image))
            except Exception:text=''
            finally:image.close()
            self.app.events.put(('scanned',(self,text)))
        threading.Thread(target=work,daemon=True).start()

    def complete(self,text):
        if self.finished:return
        self.finished=True
        self.app.r.after_cancel(self.timer)
        self.app.scanning=False
        import groupview
        from tkinter import messagebox as mb
        query,name,group=target(text,self.app.st)
        if isinstance(name,group_session.Group):
            if any(token not in group_session.names(self.app.st) for token in name.others):
                if not mb.askokcancel('MiJian',lang('群内含未保存的公钥，请核对名单。','Check unknown keys in this group.')+'\n'+group_session.summary(self.app.st,name),default='cancel',parent=self.app.r):
                    return self.done(None)
            self.done(name)
        elif group:
            choice=mb.askyesnocancel('MiJian',lang('群名存在冲突或名单需核对。选「是」手动选群，选「否」查找个人。','Ambiguous group or roster. Yes: choose group. No: search contacts.'),default='cancel',parent=self.app.r)
            if choice is None:self.done(None)
            elif choice:groupview.choose(self.app,self.done)
            else:self.app.find_contact(self.done,query=query,scanned=True)
        elif name:self.done(name)
        else:self.app.find_contact(self.done,query=query,scanned=True)
