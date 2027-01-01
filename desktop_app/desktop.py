from i18n import tr
import ctypes as c, ctypes.wintypes as w
from pathlib import Path
from PIL import Image,ImageOps
from message_codec import need
from contact_rules import norm
u,k=c.windll.user32,c.windll.kernel32
u.GetForegroundWindow.restype=w.HWND
u.GetAncestor.restype=w.HWND
u.WindowFromPoint.restype=w.HWND
k.OpenProcess.restype=w.HANDLE
u.GetClipboardData.restype=w.HANDLE
k.GlobalLock.restype=c.c_void_p
k.GlobalSize.restype=c.c_size_t
u.MonitorFromPoint.restype=w.HANDLE
u.MonitorFromWindow.restype=w.HANDLE

class GuiInfo(c.Structure):
    _fields_=[('size',w.DWORD),('flags',w.DWORD)]+[
        (name,w.HWND) for name in ('active','focus','capture','menu','move','caret')
    ]+[('rect',w.RECT)]

class MonitorInfo(c.Structure):
    _fields_=[('size',w.DWORD),('monitor',w.RECT),('work',w.RECT),('flags',w.DWORD)]

def input_anchor(h=None):
    """Use a visible system caret in this chat or its lower client area."""
    point=w.POINT()
    u.GetCursorPos(c.byref(point))
    if h:
        x,y,width,height,dpi=frame(h)
        point=w.POINT(x+int(width*.60)-225,y+height-round(68*dpi/96))
        info=GuiInfo()
        info.size=c.sizeof(info)
        if (u.GetGUIThreadInfo(u.GetWindowThreadProcessId(w.HWND(h),None),c.byref(info))
            and info.caret and u.GetAncestor(info.caret,2)==h):
            caret=w.POINT(info.rect.left,info.rect.top)
            if (u.ClientToScreen(info.caret,c.byref(caret)) and x<=caret.x<x+width
                and y+height//2<=caret.y<y+height):
                point=caret
    return (point.x,point.y),work_area(u.MonitorFromPoint(point,2))

def area_at(x, y):
    return work_area(u.MonitorFromPoint(w.POINT(x, y), 2))


def work_area(handle):
    monitor=MonitorInfo()
    monitor.size=c.sizeof(monitor)
    if not u.GetMonitorInfoW(w.HANDLE(handle),c.byref(monitor)):
        return (0,0,u.GetSystemMetrics(0),u.GetSystemMetrics(1))
    a=monitor.work
    return a.left,a.top,a.right,a.bottom

def active_work_area():
    return work_area(u.MonitorFromWindow(w.HWND(u.GetForegroundWindow()),2))

def bar_position(anchor,width,height):
    from bar_drag import Fixed
    if isinstance(anchor, Fixed):return anchor.position(width,height)
    (x,y),(l,t,r,b)=anchor
    top=y-height-10
    if top<t+6:top=y+28
    return max(l+6,min(x,r-width-6)),max(t+6,min(top,b-height-6))

def position_bar(win,anchor):
    win.update_idletasks()
    width,height=win.winfo_reqwidth(),win.winfo_reqheight()
    x,y=bar_position(anchor,width,height)
    win.geometry(f'{width}x{height}+{x}+{y}')
    win.update_idletasks()
    u.SetWindowPos(w.HWND(u.GetAncestor(win.winfo_id(),2)),-1,x,y,width,height,0x10)

def foreground():
    h=u.GetForegroundWindow()
    pid=w.DWORD()
    u.GetWindowThreadProcessId(w.HWND(h),c.byref(pid))
    p=k.OpenProcess(0x1000,False,pid)
    if not p:return None
    try:
        sz=w.DWORD(2048);path=c.create_unicode_buffer(sz.value)
        if not k.QueryFullProcessImageNameW(w.HANDLE(p),0,path,c.byref(sz)):return None
        if Path(path.value).name.lower() not in ('weixin.exe','wechat.exe'):return None
        return h
    finally:k.CloseHandle(w.HANDLE(p))
def frame(h):
    r=w.RECT();pt=w.POINT()
    need(u.GetClientRect(w.HWND(h),c.byref(r)) and u.ClientToScreen(w.HWND(h),c.byref(pt)),tr('微信窗口不可用'))
    return pt.x,pt.y,r.right,r.bottom,u.GetDpiForWindow(w.HWND(h)) or 96
async def recognize(image):
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.graphics.imaging import SoftwareBitmap,BitmapPixelFormat,BitmapAlphaMode
    from winrt.windows.storage.streams import DataWriter
    langs=list(OcrEngine.available_recognizer_languages)
    lang=next((v for v in langs if v.language_tag.startswith('zh-Hans')),None)
    engine=OcrEngine.try_create_from_language(lang) if lang else OcrEngine.try_create_from_user_profile_languages()
    need(engine,tr('请在 Windows 语言选项安装中文 OCR'))
    g=ImageOps.grayscale(image)
    if g.getpixel((0,0))<100:g=ImageOps.invert(g)
    # Oversized glyphs can result in no lines. Retry with the same local pixels.
    limit=max(1,min(4,3200//g.width))
    best=max(1,min(limit,64//g.height))
    for scale in dict.fromkeys((best,1,min(2,limit),limit)):
        img=ImageOps.expand(g.resize((g.width*scale,g.height*scale),Image.Resampling.LANCZOS),20,255).convert('RGBA')
        writer=DataWriter();writer.write_bytes(img.tobytes('raw','BGRA'))
        bmp=SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(),BitmapPixelFormat.BGRA8,img.width,img.height,BitmapAlphaMode.IGNORE)
        result=await engine.recognize_async(bmp)
        lines=[norm(line.text) for line in result.lines if line.text.strip()]
        need(len(lines)<=1,tr('请只框选一行群名、备注名或邮箱'))
        if lines:return lines[0]
    raise ValueError(tr('未识别到姓名或邮箱'))
def clipboard(limit=4096,*,strip=True):
    if not u.OpenClipboard(None):return ''
    try:
        handle=w.HANDLE(u.GetClipboardData(13))
        if not handle.value:return ''
        n=k.GlobalSize(handle)
        if n<4 or n>2*(limit+8):return ''
        addr=k.GlobalLock(handle)
        if not addr:return ''
        try:
            value=c.wstring_at(addr,n//2).partition('\0')[0]
            return value.strip() if strip else value
        finally:k.GlobalUnlock(handle)
    finally:u.CloseClipboard()
