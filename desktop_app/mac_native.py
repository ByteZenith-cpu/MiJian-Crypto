"""macOS desktop services. Handle only registered shortcuts, never a keystroke stream."""
import ctypes as c
import io,os,sys,plistlib
from pathlib import Path
import AppKit as A
import objc
from i18n import tr

def activate():
    A.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)

def restore(pid):
    app=A.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    if app:app.activateWithOptions_(A.NSApplicationActivateIgnoringOtherApps)

def foreground():
    app=A.NSWorkspace.sharedWorkspace().frontmostApplication()
    if app and app.bundleIdentifier() in ('com.tencent.xinWeChat','com.tencent.WeChat'):
        return app.processIdentifier()

def active_work_area():
    s=A.NSScreen.screens()[0]
    rect=s.visibleFrame()
    x,y=rect.origin
    width,height=rect.size
    top=s.frame().size.height-y-height
    return tuple(map(int,(x,top,x+width,top+height)))

def area_at(x, y):
    return active_work_area()

def frame(pid):
    l,t,r,b=active_work_area()
    return l,t,r-l,b-t,96

def input_anchor(h=None):
    box=active_work_area()
    l,t,r,b=box
    return (max(l,(l+r)//2-250),b-70),box

def position_bar(win,anchor):
    win.update_idletasks()
    width,height=win.winfo_reqwidth(),win.winfo_reqheight()
    from bar_drag import Fixed
    if isinstance(anchor, Fixed):
        x,y=anchor.position(width,height)
    else:
        l,t,r,b=anchor[1]
        x=max(l,(l+r-width)//2)
        y=max(t+32,b-height-78)
    win.geometry(f'{width}x{height}+{x}+{y}')

def GetClipboardSequenceNumber():
    return A.NSPasteboard.generalPasteboard().changeCount()

def clipboard(limit=4096,*,strip=True):
    value=A.NSPasteboard.generalPasteboard().stringForType_(A.NSPasteboardTypeString)
    if not value or len(value)>limit:return ''
    return str(value).strip() if strip else str(value)

def copy(value):
    p=A.NSPasteboard.generalPasteboard()
    p.clearContents()
    if not p.setString_forType_(value,A.NSPasteboardTypeString):raise OSError('Pasteboard unavailable')

async def recognize(image):
    import Vision
    with objc.autorelease_pool():
        stream=io.BytesIO()
        image.save(stream,'PNG')
        req=Vision.VNRecognizeTextRequest.alloc().init()
        req.setRecognitionLanguages_(['zh-Hans','en-US'])
        req.setUsesLanguageCorrection_(False)
        raw=stream.getvalue()
        data=A.NSData.dataWithBytes_length_(raw,len(raw))
        job=Vision.VNImageRequestHandler.alloc().initWithData_options_(data,{})
        ok,_=job.performRequests_error_([req],None)
        if not ok:return ''
        return '\n'.join(str(c.string()) for result in req.results() for c in result.topCandidates_(1))

agent=Path.home()/'Library/LaunchAgents/fun.mijian.desktop.plist'
def enabled():return agent.is_file()
def set_enabled(value):
    if not value:
        agent.unlink(missing_ok=True)
        return
    if not getattr(sys,'frozen',False) or not sys.executable.startswith('/Applications/'):
        raise ValueError(tr('请先将密笺拖入应用程序文件夹。'))
    agent.parent.mkdir(exist_ok=True)
    tmp=agent.with_suffix('.tmp')
    tmp.write_bytes(plistlib.dumps(dict(Label='fun.mijian.desktop',ProgramArguments=[sys.executable,'--startup'],RunAtLoad=True)))
    tmp.replace(agent)

class MenuActions(A.NSObject):
    def choose_(self,sender):
        self.events.put(self.actions[sender.tag()])

class Tray:
    visible=True
    def __init__(self,events,icon):
        self.bar=A.NSStatusBar.systemStatusBar()
        self.item=self.bar.statusItemWithLength_(A.NSVariableStatusItemLength)
        self.item.button().setTitle_('密笺')
        self.target=MenuActions.alloc().init()
        self.target.events=events
        self.refresh_language()
    def refresh_language(self):
        self.menu=A.NSMenu.alloc().init()
        self.target.actions=[]
        for name,action in [('密笺',('open',None)),('写信',('hot','B')),('读信',('hot','C')),('框选姓名或邮箱写信',('hot','Q')),('开关全局加密栏',('hot','M')),('设置与更新',('settings',None)),('退出密笺',('quit',None))]:
            item=self.menu.addItemWithTitle_action_keyEquivalent_(tr(name),'choose:','')
            item.setTag_(len(self.target.actions))
            self.target.actions.append(action)
            item.setTarget_(self.target)
        self.item.setMenu_(self.menu)
    def stop(self):self.bar.removeStatusItem_(self.item)

carbon=c.CDLL('/System/Library/Frameworks/Carbon.framework/Carbon')
ptr=c.c_void_p
carbon.GetApplicationEventTarget.restype=ptr
target=carbon.GetApplicationEventTarget
class Pair(c.Structure):
    _fields_=[('kind',c.c_uint32),('value',c.c_uint32)]
callback=c.CFUNCTYPE(c.c_int,ptr,ptr,ptr)
def four(s):return int.from_bytes(s.encode(),'big')
codes=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',[0,11,8,2,14,3,5,4,34,38,40,37,46,45,31,35,12,15,1,17,32,9,13,7,16,6,29,18,19,20,21,23,22,26,28,25]))
codes.update({'F'+str(n):k for n,k in enumerate([122,120,99,118,96,97,98,100,101,109,103],1)})
codes['Enter']=36

class NativeWindow:
    def __init__(self,events):
        self.events=events
        self.keys={}
        self.handler=ptr()
        self.callback=callback(self.receive)
        event=Pair(four('keyb'),5)
        self.ready=not carbon.InstallEventHandler(ptr(target()),self.callback,1,c.byref(event),None,c.byref(self.handler))
    def receive(self,_,event,user):
        hot=Pair()
        if carbon.GetEventParameter(ptr(event),four('----'),four('hkid'),None,8,None,c.byref(hot)) or hot.kind!=four('MjKy'):return -9874
        self.events.put(('shortcut',hot.value))
        return 0
    def register(self,slot,value):
        import shortcuts
        if not self.ready:return False
        mods,k=shortcuts.split(value)
        mask=sum(v for m,v in [('Ctrl',4096),('Alt',2048),('Shift',512)] if m in mods)
        ref=ptr()
        if carbon.RegisterEventHotKey(codes[k],mask,Pair(four('MjKy'),slot),ptr(target()),0,c.byref(ref)):return False
        self.keys[slot]=ref
        return True
    def release(self,slot):carbon.UnregisterEventHotKey(self.keys.pop(slot))
    def close(self):
        if self.handler:carbon.RemoveEventHandler(self.handler)
