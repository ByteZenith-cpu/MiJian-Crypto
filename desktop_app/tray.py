"""Windows notification area icon and native menu on their own message thread."""
import i18n
from i18n import tr
import ctypes as c
from ctypes import wintypes as w
class IconData(c.Structure):
    _fields_=[('cbSize',w.DWORD),('hWnd',w.HWND),('uID',w.UINT),('uFlags',w.UINT),
              ('uCallbackMessage',w.UINT),('hIcon',w.HICON),('szTip',w.WCHAR*128),
              ('dwState',w.DWORD),('dwStateMask',w.DWORD),('szInfo',w.WCHAR*256),
              ('uTimeout',w.UINT),('szInfoTitle',w.WCHAR*64),('dwInfoFlags',w.DWORD),
              ('guidItem',c.c_byte*16),('balloon',w.HICON)]
u=c.windll.user32
notify=c.windll.shell32.Shell_NotifyIconW
u.CreateWindowExW.restype=w.HWND
u.CreatePopupMenu.restype=w.HMENU
u.AppendMenuW.argtypes=[w.HMENU,w.UINT,c.c_size_t,w.LPCWSTR]
u.TrackPopupMenu.argtypes=[w.HMENU,w.UINT,c.c_int,c.c_int,c.c_int,w.HWND,c.c_void_p]
u.DestroyMenu.argtypes=[w.HMENU]
u.LoadImageW.restype=w.HICON
u.SetWindowLongPtrW.restype=c.c_void_p
u.CallWindowProcW.restype=c.c_ssize_t
u.CallWindowProcW.argtypes=[c.c_void_p,w.HWND,w.UINT,w.WPARAM,w.LPARAM]
class Tray:
    can_lock=False
    visible=False
    def __init__(self,events,icon):
        self.events=events;self.icon=icon
    def init(self):
        self.data=IconData()
        self.data.cbSize=c.sizeof(IconData)
        hwnd=u.CreateWindowExW(0,'STATIC','MiJianTray',0,0,0,0,0,None,None,None,None)
        if not hwnd:return
        self.data.hWnd=hwnd
        self.data.hIcon=u.LoadImageW(None,str(self.icon),1,32,32,0x10)
        if not self.data.hIcon:return
        self.data.uID=1;self.data.uFlags=7;self.data.uCallbackMessage=0x8002
        self.data.szTip=tr('密笺 for Win · 单击打开，右键查看菜单')
        self.restart=u.RegisterWindowMessageW('TaskbarCreated')
        callback=c.WINFUNCTYPE(c.c_ssize_t,w.HWND,w.UINT,w.WPARAM,w.LPARAM)
        self.proc=callback(self.handler)
        self.old=u.SetWindowLongPtrW(w.HWND(hwnd),-4,self.proc)
        if self.old:self.visible=bool(notify(0,c.byref(self.data)))
    def refresh_language(self):
        if self.visible:
            self.data.szTip=tr('密笺 for Win · 单击打开，右键查看菜单')
            notify(1,c.byref(self.data))
    def menu(self,hwnd):
        menu=u.CreatePopupMenu()
        if not menu:return
        owner=w.HWND(hwnd)
        try:
            u.AppendMenuW(menu,0,1,tr('打开密笺'))
            u.AppendMenuW(menu,0,2,tr('设置与更新'))
            u.AppendMenuW(menu,0,5,'Sync now' if i18n.language=='en' else '立即同步')
            if self.can_lock:
                u.AppendMenuW(menu,0,4,'Lock now    Alt + L' if i18n.language=='en' else '立即锁定    Alt + L')
            u.AppendMenuW(menu,0x800,0,None)
            u.AppendMenuW(menu,0,3,tr('退出密笺'))
            pt=w.POINT()
            u.GetCursorPos(c.byref(pt))
            u.SetForegroundWindow(owner)
            # TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON
            choice=u.TrackPopupMenu(menu,0x182,pt.x,pt.y,0,owner,None)
            u.PostMessageW(owner,0,0,0)
            action={1:'open',2:'settings',3:'quit',4:'lock',5:'sync'}.get(choice)
            if action:self.events.put((action,None))
        finally:u.DestroyMenu(menu)
    def handler(self,hwnd,msg,wp,lp):
        if msg==0x8002 and lp==0x205:
            self.menu(hwnd);return 0
        if msg==0x8002 and lp==0x202:
            self.events.put(('open',None));return 0
        if msg==0x8002 and lp==0x405:
            self.events.put(('settings',None));return 0
        if msg==self.restart:
            self.visible=bool(notify(0,c.byref(self.data)));return 0
        return u.CallWindowProcW(self.old,hwnd,msg,wp,lp)
    def stop(self):
        if self.visible:notify(2,c.byref(self.data))
        self.visible=False
    def updated(self,version):
        bubble=IconData()
        bubble.cbSize=c.sizeof(bubble)
        bubble.hWnd=self.data.hWnd
        bubble.uID=self.data.uID
        bubble.uFlags=16
        bubble.dwInfoFlags=1
        bubble.szInfoTitle=tr('密笺 ')+version+tr(' 可用')
        bubble.szInfo=tr('点托盘图标，在「设置与更新」里安装新版。')
        notify(1,c.byref(bubble))
