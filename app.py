if __name__=='__main__':
    import multiprocessing
    multiprocessing.freeze_support()
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent/'desktop_app'))
from i18n import tr
import i18n
import sys,os,ctypes as c,threading,queue,time,tempfile,json
from pathlib import Path
import tkinter as tk
from tkinter import messagebox as mb,ttk
from PIL import Image,ImageTk
import qrcode,qrshare
MAC=sys.platform=='darwin'
if MAC:
    import mac_native as startup
    from mac_native import Tray
else:
    import applock
    import startup
    from tray import Tray
from core import State,card,code,seal,need,public,norm,encode,raw
if sys.platform=='darwin':import mac_native as d
else:import desktop as d
import inputbar
import shortcuts as sc
from keyeditor import Editor
from toolbar import Toolbar
from contactlist import ContactList
from recipient_scan import Selection
from notewindow import NoteWindow
from transferwindow import Transfer
import notes
import upgrade
import network
import keyshare
import account as cloud_ui
from version import VERSION
HERE=Path(__file__).resolve().parent
NAV='#263D66'; BLUE='#4163B6'; INK='#171E38'; GRAY='#53617A'; BG='#F2F4FA'; WHITE='#FFFFFF'
LIGHT='#EBF1FC'; FONT=inputbar.FONT
u=d if MAC else c.windll.user32
def start(fn):
    threading.Thread(target=fn,daemon=True).start()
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
    if MAC:d.activate()
    w.deiconify();w.lift();w.attributes('-topmost',True);w.focus_force()
    w.after(250,lambda:w.attributes('-topmost',False) if w.winfo_exists() else None)
def tray_thread(events,tray):
    try:tray.init()
    except Exception:pass
    events.put(('tray',tray.visible))
    msg=d.w.MSG()
    while u.GetMessageW(c.byref(msg),None,0,0)>0:
        u.DispatchMessageW(c.byref(msg))
class App:
    def __init__(self,r,state,test=False):
        i18n.set_language(state.data.get('language'))
        self.r=r;self.st=state;self.events=queue.Queue();self.tray=None
        self.shortcuts=sc.load(state.data);self.bindings=None;self.editor=None
        state.data.pop('box',None)
        if 'shortcuts' in state.data:state.data['shortcuts']=self.shortcuts.copy()
        self.writer=None;self.popup=None;self.busy=False;self.item=None;self.status=tr('等待检查');self.page=''
        self.updater=network.UpdateTask(self.events)
        self.start_check=None
        self.manual_update=False
        self.update_deadline=0
        self.status_label=None
        network.blocked=bool(state.data.get('offline',False))
        self.offline=tk.BooleanVar(r,value=network.blocked)
        if network.blocked:self.status=tr(network.OFFLINE)
        self.last=u.GetClipboardSequenceNumber();self.scanning=False
        self.img=Image.open(HERE/'logo.png');self.icon=ImageTk.PhotoImage(self.img.resize((48,48),Image.Resampling.LANCZOS))
        if MAC:
            center(r,960,660);r.minsize(900,620)
        else:
            r.iconbitmap(default=str(HERE/'logo.ico'));center(r,870,636);r.minsize(800,605)
        r.configure(bg=BG);r.protocol('WM_DELETE_WINDOW',self.minimize)
        self.locked=not MAC and 'app_lock' in state.data
        self.gate=None
        self.clip_sequence=u.GetClipboardSequenceNumber
        if self.locked:r.withdraw()
        else:self.build_shell()
        if not test:
            self.bindings=sc.Bindings(sc.NativeWindow(self.events),self.shortcuts)
            self.shortcuts=self.bindings.values.copy()
        self.memo=self.toolbar=self.result=None
        self.global_bar=tk.BooleanVar(r,value=state.data.get('global_bar',False))
        if self.locked:
            self.gate=applock.Gate(self)
            if '--startup' not in sys.argv and '--locked' not in sys.argv:self.gate.request()
        else:self.home()
        if test:return
        if not self.locked and '--updated' in sys.argv[1:]:
            self.status=tr('已更新到 ')+VERSION+tr('，密笺已自动重启。')
            self.settings()
        elif not self.locked and (self.st.book or '--startup' in sys.argv[1:]) and not self.bindings.missing():r.withdraw()
        self.toolbar=Toolbar(self)
        self.tray=Tray(self.events,HERE/'logo.ico')
        if not MAC:
            applock.register(self)
            start(lambda:tray_thread(self.events,self.tray))
        if not MAC:r.after(1800,lambda:cloud_ui.startup(self))
        r.after(30,self.tick)
        if not self.locked and '--updated' not in sys.argv[1:] and not network.blocked and self.st.data.get('updates'):
            self.start_check=r.after(4200,self.auto_check)
    def build_shell(self):
        r=self.r
        r.title(tr('密笺 for Win'))
        self.side=side=frame(r,NAV,width=188);side.pack(side='left',fill='y');side.pack_propagate(False)
        brand=frame(side);brand.pack(fill='x',pady=(32,38),padx=22)
        tk.Label(brand,image=self.icon,bd=0,bg=NAV).pack(side='left')
        text(brand,tr('密笺'),21 if i18n.language=='en' else 25,True,WHITE).pack(side='left',padx=12)
        self.nav={}
        for title,fn in [(tr('收发首页'),self.home),(tr('通讯录'),self.contacts),(self.group_title(),self.group_contacts),(tr('我的名片'),self.mycard),(tr('设置与更新'),self.settings)]+([] if MAC else [(cloud_ui.title(),lambda:cloud_ui.show(self))]):
            b=button(side,title,fn);b.configure(anchor='w',padx=19,pady=12);b.pack(fill='x',padx=14,pady=3);self.nav[title]=b
        if i18n.language=='zh':
            self.nav['设置与更新'].configure(text='设置与更新  /  EN',padx=11)
        text(side,('macOS β / ' if MAC else 'for Win   /   ')+VERSION,13,False,'#BBC3FF').pack(side='bottom',anchor='w',padx=28,pady=(6,25))
        ex=button(side,tr('退出密笺'),self.close);ex.configure(bg=NAV,fg='white');ex.pack(side='bottom',anchor='w',padx=12)
        self.net_button=tk.Checkbutton(side,text=tr('禁止联网'),variable=self.offline,command=self.set_network,
            bg=NAV,fg=WHITE,selectcolor=BLUE,activebackground=NAV,activeforeground=WHITE,
            font=(FONT,-15,'bold'),cursor='hand2',padx=6,pady=5)
        self.net_button.pack(side='bottom',anchor='w',padx=19,pady=(0,6))
        self.main=frame(r);self.main.pack(fill='both',expand=True,padx=30,pady=25)
    def change_language(self,event):
        language=('zh','en')[event.widget.current()]
        if language==i18n.language:return
        account=dict(self.st.data,language=language)
        try:self.st._write(account)
        except OSError:
            event.widget.current(int(i18n.language=='en'))
            mb.showerror(tr('无法保存语言设置'),tr('请检查磁盘和账户权限。'),parent=self.r)
            return
        self.st.data=account
        i18n.set_language(language)
        self.status=tr(network.OFFLINE) if network.blocked else tr('新版本已就绪' if self.item else '等待检查')
        self.main.destroy()
        self.side.destroy()
        self.build_shell()
        if self.toolbar:self.toolbar.refresh_language()
        if self.tray:self.tray.refresh_language()
        self.settings()

    def minimize(self):
        if self.tray and self.tray.visible:self.r.withdraw()
        else:self.r.iconify()
    def close(self):
        cloud_ui.stop(self)
        self.updater.stop()
        if self.bindings:self.bindings.close()
        if self.tray:self.tray.stop()
        self.r.destroy()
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
                if self.writer and v not in ('B','Q'):continue
                if v=='Q':self.scan_recipient()
                if v=='B':self.quick()
                if v=='C':self.decrypt()
                if v=='M':self.toggle_global_bar()
            if kind=='progress':
                generation,status=v
                if network.blocked or generation!=self.updater.generation:continue
                self.update_deadline=time.monotonic()+45
                self.status=status
                if self.status_label and self.status_label.winfo_exists():self.status_label.config(text=status)
            if kind=='checked':
                generation,result=v
                if network.blocked or generation!=self.updater.generation:continue
                self.updater.stop()
                self.busy=False;self.status,self.item=result
                manual,self.manual_update=self.manual_update,False
                ready=not (self.r.grab_current() or self.writer or self.memo or self.scanning
                           or (self.result and self.result.winfo_exists()) or (self.popup and self.popup.winfo_exists()))
                if self.item and not ready:self.status=tr('新版已就绪。请先处理草稿或收发窗口，再点「安装并重启」。')
                if self.page==tr('设置与更新'):self.settings()
                if self.item and manual and ready:
                    if self.install():return
                    continue
                if self.item and not self.r.winfo_viewable() and self.tray and self.tray.visible:
                    self.tray.updated(self.item[0]['version'])
                if self.item and ready and self.r.winfo_viewable() and mb.askyesno(tr('发现新版'),tr('密笺 ')+self.item[0]['version']+'\n'+self.item[0]['notes']+tr('\n\n更新包已验签。立即重启安装？'),parent=self.r):
                    if self.install():return
        if self.locked:return
        if self.busy and time.monotonic()>=self.update_deadline:
            self.cancel_update(tr('更新超时，请检查网络后重试。'))
        count=u.GetClipboardSequenceNumber()
        if count!=self.last:
            self.last=count
            if self.st.data['auto'] and not self.writer and not self.r.grab_current() and d.foreground():
                s=d.clipboard()
                if s.startswith(('MJA1.','MJK1.','MJG1.','MGC1.','MGC2.','MGC3.','🔐 密笺 · 加密群名片','🔐 密笺 · 群名单更新','🔑 密笺 · 成员换钥申请')):self.decrypt(s,True)
    def layout(self,name,sub):
        self.page=name
        for b in self.main.winfo_children():b.destroy()
        for key,b in self.nav.items():b.configure(bg='#405989' if name==key else NAV,fg=WHITE)
        text(self.main,name,27,True).pack(fill='x')
        text(self.main,sub,14,False,GRAY).pack(fill='x',pady=(4,18))
    def panel(self):
        box=frame(self.main,WHITE,padx=22,pady=17);box.pack(fill='x',pady=(0,14));return box
    def key_label(self,action):
        return sc.display(self.shortcuts[action])
    def edit_shortcuts(self):
        if self.editor:return focus(self.editor.win)
        if self.writer:return mb.showinfo(tr('请先处理草稿'),tr('请关闭输入栏后再更改快捷键。'),parent=self.r)
        self.editor=Editor(self)
    def configure_keys(self,values,repeat):
        sc.validate(values)
        if not MAC and self.st.data.get('app_lock') and 'Alt+L' in values.values():
            raise ValueError(applock.t('Alt + L 用于锁定密笺。','Alt + L locks MiJian.'))
        def persist():
            account=dict(self.st.data,shortcuts=values.copy(),repeat_write=repeat)
            self.st._write(account)
            self.st.data=account
        if self.bindings:self.bindings.apply(values,persist)
        else:persist()
        self.shortcuts=values.copy()
        if self.page==tr('收发首页'):self.home()
    def toggle_global_bar(self):
        enabled=not self.st.data.get('global_bar',False)
        account=dict(self.st.data,global_bar=enabled)
        try:self.st._write(account)
        except (OSError,ValueError):
            self.global_bar.set(not enabled)
            mb.showerror(tr('切换失败'),tr('无法保存加密栏设置，请检查账户权限。'),parent=self.r)
            return
        self.st.data=account
        self.global_bar.set(enabled)
        if self.toolbar:self.toolbar.refresh()
        if self.page==tr('收发首页'):self.home()
    def personal(self,token=None):
        if self.memo:
            self.memo.win.lift()
            return
        if self.writer:
            self.writer.lift()
            return
        if self.popup and self.popup.winfo_exists():self.popup.destroy()
        self.clear_result()
        self.memo=NoteWindow(self,token)
    def home(self):
        self.layout(tr('收发首页'),tr('开启全局加密栏后，邮件、浏览器等窗口上方也会显示「写信 / 读信」。'))
        p=self.panel()
        row=frame(p);row.pack(fill='x')
        switch=tr('关闭全局加密栏') if self.global_bar.get() else tr('开启全局加密栏')
        for title,action in [(switch,self.toggle_global_bar),(tr('给自己'),self.personal),(tr('读剪贴板'),self.decrypt),(tr('添加联系人'),self.add)]:
            control=button(row,title,action,action==self.toggle_global_bar)
            if i18n.language=='en':control.configure(font=(FONT,-13,'bold'),padx=5)
            control.pack(side='left',padx=(0,6))
        text(p,tr('给自己写信时设置专用口令。换设备后，复制密文并点「读信」。'),13,False,GRAY).pack(fill='x',pady=(10,0))
        p=self.panel()
        missing=self.bindings.missing() if self.bindings else []
        for key,title in sc.TITLES.items():
            title=tr(title)
            row=frame(p);row.pack(fill='x',pady=1)
            text(row,title,16,True).pack(side='left',pady=2)
            label=self.key_label(key)+(tr('  ·  已占用') if key in missing else '')
            if key=='Q' and self.bindings and self.bindings.scan_fallback:label+=tr('  ·  备用')
            badge=text(row,'   '+label+'   ',14,True,'#AD333B' if key in missing else BLUE,cursor='hand2')
            badge.configure(bg=LIGHT,pady=4);badge.pack(side='right')
            badge.bind('<Button-1>',lambda e:self.edit_shortcuts())
        tip=tr('写信栏「选联系人 → 框选群名、备注名或邮箱」') if 'Q' in missing or self.shortcuts['Q']==sc.OFF else self.key_label('Q')
        text(p,tr('用 ')+tip+tr(' 临时选人。写信默认沿用上次联系人。'),13,False,GRAY,wraplength=460).pack(fill='x',pady=(6,0))
        bar=frame(self.main);bar.pack(fill='x')
        for title,action in [(tr('自定义快捷键'),self.edit_shortcuts),(tr('单机体验'),self.demo)]:
            button(bar,title,action).pack(side='left',padx=(0,7))
        text(bar,tr('已保存 %d 位联系人')%len(self.st.book),13,False,GRAY).pack(side='right')
    def group_title(self):
        return keyshare.lang('群聊','Groups')

    def group_contacts(self):
        import groupview
        self.layout(self.group_title(),keyshare.lang('读信识别 MGC1 群名片、MGC2 完整名单更新和 MGC3 换钥申请。','Read an MGC1. invitation to save a group separately.'))
        row=frame(self.main);row.pack(fill='x',pady=(0,10))
        button(row,keyshare.lang('个人联系人','People'),self.contacts).pack(side='left')
        button(row,keyshare.lang('＋ 创建群聊','New group'),self.groups,True).pack(side='right')
        button(row,keyshare.lang('读取群名片','Read invitation'),self.decrypt).pack(side='right',padx=8)
        p=self.panel()
        listing=tk.Listbox(p,height=7,exportselection=False,font=(FONT,-16),bg='#F4F7FD',fg=INK,bd=0,highlightthickness=0)
        listing.pack(fill='x')
        groups=self.st.data.get('groups',{})
        keys=sorted(groups)
        detail=text(p,'',14,False,GRAY,wraplength=520)
        detail.pack(fill='x',pady=9)
        def selected():
            if listing.curselection():return keys[listing.curselection()[0]]
        def refresh(event=None):
            k=selected()
            if not k:
                detail.config(text=keyshare.lang('还没有群聊。创建群聊或复制朋友发来的群名片。','Create a group or read an invitation.'))
                return
            v=groups[k]
            owner=v.get('owner')
            source=(keyshare.lang('我是群主','Owner') if owner==card(self.st.me) else self.st.author(owner))+' · ' if owner else ''
            if v.get('pending'):source=keyshare.lang('待更新 · ','Pending · ')+source
            detail.config(text=source+groupview.summary(self.st,groupview.Group(k,v['cards'],v['limit'])))
        def choose(event=None):
            k=selected()
            if not k:return
            if self.writer:return self.writer.lift()
            v=groups[k]
            groupview.choose(self,lambda g:self.compose(g) if g else None,groupview.Group(k,tuple(v['cards']),v['limit']))
        for k in keys:
            v=groups[k]
            listing.insert('end',f"  {k}     {len(v['cards'])+1}/{v['limit']}   "+(f"V{v['rev']}  ·  {v['gid'][:8]}" if v.get('gid') else ''))
        if keys:listing.selection_set(0)
        listing.bind('<<ListboxSelect>>',refresh)
        listing.bind('<Double-1>',choose)
        refresh()
        if keys:
            import groupcard
            actions=frame(p);actions.pack(fill='x')
            button(actions,keyshare.lang('查看成员 / 写群信','Members / Write'),choose,True).pack(side='left')
            def manage():
                k=selected()
                if not k:return
                if groups[k].get('owner')==card(self.st.me):groupcard.resend(self,k)
                else:groupcard.start_request(self,k)
            manage_btn=button(actions,'',manage)
            manage_btn.pack(side='left',padx=6)
            def caption(event=None):
                k=selected()
                if not k:return
                manage_btn.config(text=keyshare.lang('重发当前完整名单','Resend roster') if groups[k].get('owner')==card(self.st.me) else keyshare.lang('申请更换我的公钥','Change my key'))
            listing.bind('<<ListboxSelect>>',caption,add='+')
            caption()

    def groups(self):
        if self.writer:
            self.writer.input_bar.groups()
            return
        import groupview
        groupview.choose(self,lambda group:self.compose(group) if group else None)

    def demo(self):
        self.decrypt(seal(tr('明天下午三点见面。☕️'),card(self.st.me),self.st.me))
    def contacts(self,selected=None):
        self.layout(tr('通讯录'),tr('输入姓名、拼音、首字母或邮箱查找联系人。双击联系人即可写信。'))
        row=frame(self.main);row.pack(fill='x',pady=(0,10))
        button(row,tr('＋ 添加联系人'),self.add,True).pack(side='right')
        button(row,keyshare.lang('邮箱查找','Find by email'),lambda:keyshare.show(self,True)).pack(side='right',padx=8)
        text(row,keyshare.lang('个人 ','People ')+str(len(self.st.book)),15,True).pack(side='left')
        button(row,self.group_title()+' '+str(len(self.st.data.get('groups',{}))),self.group_contacts).pack(side='left',padx=8)
        if not self.st.book:
            p=self.panel();text(p,tr('还没有联系人'),18,True).pack(anchor='w')
            text(p,tr('请好友打开「我的名片」，把 MJC1. 开头的文字发给你。'),14,False,GRAY).pack(anchor='w',pady=10);return
        results=self.panel()
        p=self.panel()
        details=text(p,'',14,True);details.pack(fill='x')
        hint=text(p,'',13,False,GRAY);hint.pack(fill='x',pady=(4,10))
        bar=frame(p);bar.pack(fill='x')
        def refresh(name):
            details.config(text=tr('安全码    ')+code(self.st.book[name]['card']) if name else tr('没有匹配的联系人，请换个关键词。'))
            verified=name and self.st.book[name]['verified']
            verify.config(text=tr('取消核对') if verified else tr('核对安全码'))
            hint.config(text=(tr('已与对方核对这张名片。更换公钥后需重新核对。') if verified else
                        tr('核对可选，未核对也能加密。建议通话比对对方「我的名片」安全码。')) if name else '')
            for b in bar.winfo_children():b.config(state='normal' if name else 'disabled')
        def who():return contacts.current()
        def change(remove=False):
            name=who();f=self.st.book[name]
            msg=tr('删除后需重新添加此名片。') if remove else (tr('取消已核对标记？') if f['verified'] else tr('请当面或通话，让对方打开「我的名片」并读出安全码。\n\n')+code(f['card'])+tr('\n\n每组都相同吗？尚未核对或有任何不同，请选「否」。'))
            if mb.askyesno(name,msg,parent=self.r,default='no'):
                if remove:
                    if self.st.last_recipient()==name:self.st.data.pop('last_recipient',None)
                    del self.st.book[name]
                else:f['verified']=not f['verified']
                self.st.save();self.contacts(name)
        for s,fn in [(tr('写信'),lambda:self.compose(who())),(tr('核对安全码'),change),(tr('更新名片'),lambda:self.update_card(who())),(tr('编辑'),lambda:self.add(who())),(tr('删除'),lambda:change(True))]:
            b=button(bar,s,fn,s==tr('写信'))
            b.pack(side='left',padx=(0,8))
            if fn is change:verify=b
        contacts=ContactList(results,self.st.book,self.compose,refresh,selected)
    def find_contact(self,done,query='',scanned=False):
        w,p=self.dialog(tr('搜索联系人'),540,428)
        w.grab_set()
        def finish(name=None):
            w.destroy()
            done(name)
        w.bind('<Escape>',lambda e:finish())
        w.protocol('WM_DELETE_WINDOW',finish)
        title=tr('按姓名、拼音、首字母或邮箱搜索')
        if scanned:title=tr('没有唯一匹配，请核对后选择') if query else tr('未识别到单行文字，请手动搜索')
        text(p,title,16,True).pack(fill='x',pady=(0,12))
        row=frame(p);row.pack(side='bottom',fill='x')
        confirm=button(row,tr('选择联系人'),lambda:contacts.accept(),True)
        confirm.pack(side='right')
        button(row,tr('取消'),finish).pack(side='right',padx=8)
        info=text(row,'',13,False,GRAY);info.pack(side='left')
        def refresh(name):
            confirm.config(state='normal' if name else 'disabled')
            info.config(text=tr('双击或按回车选择') if name else tr('没有匹配的联系人'))
        contacts=ContactList(p,self.st.book,finish,refresh,rows=9)
        if query:
            contacts.query.set(query)
            contacts.entry.selection_range(0,'end')
            contacts.entry.icursor('end')
    def dialog(self,title,width,height):
        w=tk.Toplevel(self.r);w.title(title);w.configure(bg=WHITE);center(w,width,height)
        w.resizable(False,False);w.bind('<Escape>',lambda e:w.destroy())
        b=frame(w,WHITE,padx=24,pady=20);b.pack(fill='both',expand=True)
        focus(w);return w,b
    def add(self,old=None,done=None):
        w,p=self.dialog(tr('编辑联系人') if old else tr('添加联系人'),540,506);w.grab_set()
        def finish(name=None):
            w.destroy()
            if done:done(name)
            elif name:self.contacts(name)
        w.bind('<Escape>',lambda e:finish())
        w.protocol('WM_DELETE_WINDOW',finish)
        text(p,tr('姓名或备注（框选时请使用相同的完整名称）'),15,True).pack(fill='x')
        name=field(p);name.focus_set()
        text(p,tr('电子邮箱（选填，仅用于查找联系人）'),15,True).pack(fill='x')
        email=tk.Entry(p,font=(FONT,-16),bg=BG,fg=INK,bd=0,insertbackground=BLUE)
        email.pack(fill='x',ipady=7,pady=(6,14))
        if old:email.insert(0,self.st.book[old].get('email',''))
        text(p,tr('联系人的 X25519 公钥或密笺名片'),15,True).pack(fill='x')
        token=field(p,3)
        if old:
            name.insert('1.0',old);token.insert('1.0',self.st.book[old]['card']);token.config(state='disabled')
        help_text=tr('输入 Base64 公钥、64 位十六进制公钥或 MJC1. 名片。请勿输入私钥。')
        msg=text(p,help_text,13,False,GRAY,wraplength=482);msg.pack(fill='x')
        def preview(*args):
            if not token.edit_modified():return
            token.edit_modified(False)
            value=token.get('1.0','end-1c').strip()
            if not value:return msg.config(text=help_text,fg=GRAY)
            try:msg.config(text=tr('安全码    ')+code(value),fg=BLUE)
            except Exception:msg.config(text=tr('请检查公钥或名片是否完整。'),fg='#AD333B')
        token.bind('<<Modified>>',preview)
        def save():
            try:
                key=norm(name.get('1.0','end-1c'))
                if old:self.st.edit_contact(old,key,email.get())
                else:self.st.add(key,token.get('1.0','end-1c'),email.get())
            except Exception as e:
                msg.config(text=str(e) if isinstance(e,ValueError) else tr('保存失败，请检查备注、公钥格式与磁盘权限'),fg='#AD333B')
                return
            finish(key)
        row=frame(p);row.pack(side='bottom',fill='x')
        button(row,tr('保存联系人'),save,True).pack(side='right')
        button(row,tr('取消'),finish).pack(side='right',padx=8)
        if not old:
            def paste_key():
                value=d.clipboard()
                if not value:return msg.config(text=tr('剪贴板中没有公钥或名片'),fg='#AD333B')
                token.delete('1.0','end');token.insert('1.0',value)
            def scan(clipboard=False):
                value=qrshare.load(w,clipboard)
                if value:
                    token.delete('1.0','end');token.insert('1.0',value)
                    name.focus_set()
            tools=frame(p);tools.pack(side='bottom',fill='x',pady=(0,10))
            button(tools,tr('粘贴公钥'),paste_key).pack(side='left')
            button(tools,keyshare.lang('识别二维码','Open QR image'),scan).pack(side='left',padx=8)
            button(tools,keyshare.lang('识别剪贴板','Scan clipboard'),lambda:scan(True)).pack(side='left')
    def mycard(self):
        self.layout(tr('我的名片'),tr('把这张公开名片发给好友，让对方可以给你加密写信。'))
        p=self.panel();token=card(self.st.me)
        qr=qrcode.make(token,box_size=5,border=4).get_image()
        self.qr=ImageTk.PhotoImage(qr);tk.Label(p,image=self.qr,bd=0,bg=WHITE).pack()
        text(p,tr('本机安全码    ')+code(token),15,True).pack(anchor='center',pady=(4,14))
        bar=frame(p);bar.pack()
        b=button(bar,tr('复制我的名片'),lambda:(self.copy(token),b.config(text=tr('名片已复制'))),True);b.pack(side='left')
        pub=encode(raw(self.st.me))
        k=button(bar,tr('复制我的公钥'),lambda:(self.copy(pub),k.config(text=tr('公钥已复制'))))
        k.pack(side='left',padx=(8,0))
        button(bar,tr('重置密钥'),self.reset_key).pack(side='left',padx=(8,0))
        if self.st.data.get('previous'):
            button(bar,tr('移除旧密钥'),self.forget_old).pack(side='left',padx=(8,0))
        foot=frame(self.main);foot.pack(fill='x')
        button(foot,tr('导入密钥'),lambda:self.transfer(True)).pack(side='left')
        export=button(foot,tr('导出密钥'),self.transfer)
        export.configure(fg='#B42318',activeforeground='#B42318')
        export.pack(side='left',padx=(8,0))
        button(foot,keyshare.lang('导出二维码','Save QR code'),lambda:qrshare.save(self.r,token)).pack(side='left',padx=8)
        button(foot,keyshare.lang('在线分享公钥','Share public key'),lambda:keyshare.show(self),True).pack(side='right')
    def transfer(self,importing=False):
        if self.writer or self.memo:return mb.showinfo(tr('请先处理草稿'),tr('请先关闭输入栏或备忘录。'),parent=self.r)
        Transfer(self,importing)
    def reset_key(self):
        if self.writer:return mb.showinfo(tr('请先处理草稿'),tr('请先关闭密笺输入栏。'),parent=self.r)
        if self.r.grab_current():return
        w,p=self.dialog(tr('重置密钥'),534,342);w.grab_set()
        text(p,tr('为这台电脑生成新名片'),21,True).pack(fill='x')
        text(p,tr('通讯录和设置会保留。重置后，请把新名片发给好友，让对方更新并重新核对安全码。'),15,False,INK,wraplength=475).pack(fill='x',pady=(10,12))
        keep=tk.BooleanVar(w,False)
        msg=text(p,'',14,False,'#AC3446',wraplength=475)
        def explain():
            msg.config(text=(tr('会保留原私钥。若怀疑私钥泄露，请取消勾选。新密钥无法保护已经泄露的旧消息。')
                             if keep.get() else tr('将移除本机当前和所有历史私钥。以前收到的密文将无法再用密笺解密。此操作无法撤销。')))
        tk.Checkbutton(p,text=tr('保留旧密钥，仅用来解密旧消息'),variable=keep,bg=WHITE,fg=INK,
                       activebackground=WHITE,font=(FONT,-15,'bold'),command=explain).pack(anchor='w')
        explain();msg.pack(fill='x',pady=(7,14))
        row=frame(p);row.pack(side='bottom',fill='x')
        def commit():
            warning=tr('旧密钥将保留在本机。') if keep.get() else tr('将移除全部旧密钥，旧密文将无法再读。')
            if not mb.askyesno(tr('确认重置密钥？'),warning+tr('\n\n确认生成新密钥并更换名片？'),default='no',parent=w):return
            try:self.st.rotate(keep_old=keep.get())
            except ValueError as e:return mb.showwarning(tr('无法重置'),str(e),parent=w)
            except Exception:return mb.showerror(tr('重置失败'),tr('未能保存新密钥，请检查磁盘和账户权限。'),parent=w)
            if self.popup and self.popup.winfo_exists():self.popup.destroy()
            w.destroy();self.mycard()
            mb.showinfo(tr('新名片已生成'),tr('请点「复制我的名片」，把新名片发给好友。请对方在通讯录中更新名片并通过电话或当面核对。'),parent=self.r)
        action=button(row,tr('重置密钥'),commit,True)
        action.config(bg='#AC3446');action.pack(side='right')
        button(row,tr('取消'),w.destroy).pack(side='right',padx=10)
    def forget_old(self):
        if not mb.askyesno(tr('移除全部旧密钥？'),tr('移除后，对应的旧消息将无法再解密。此操作无法撤销。\n当前名片和通讯录保持不变。'),default='no',parent=self.r):return
        try:self.st.forget_previous()
        except Exception:return mb.showerror(tr('移除失败'),tr('请检查磁盘和账户权限。'),parent=self.r)
        if self.popup and self.popup.winfo_exists():self.popup.destroy()
        self.mycard()
    def update_card(self,name):
        w,p=self.dialog(tr('更新联系人名片'),540,320);w.grab_set()
        text(p,tr('更新「')+name+tr('」的名片'),17,True,wraplength=480).pack(fill='x')
        text(p,tr('粘贴对方的新名片。保存后需重新核对安全码。'),14,False,GRAY).pack(fill='x',pady=6)
        token=field(p,3);token.focus_set()
        msg=text(p,tr('请先通过电话或当面确认好友确实更换了密钥。'),13,False,GRAY);msg.pack(fill='x')
        def save():
            try:
                new=self.st.replacement(name,token.get('1.0','end-1c'))
                old=self.st.book[name]['card']
                if not mb.askyesno(tr('确定更换名片？'),tr('旧安全码\n')+code(old)+tr('\n\n新安全码\n')+code(new)+tr('\n\n更新后会清除已核对标记。'),default='no',parent=w):return
                self.st.replace_card(name,new)
            except Exception:
                msg.config(text=tr('未保存，请检查名片是否有效、重复或与原名片相同。'),fg='#AD333B')
                return
            w.destroy();self.contacts(name)
        button(p,tr('检查新名片'),save,True).pack(anchor='e',pady=12)
    def scan_recipient(self):
        if self.scanning or self.r.grab_current() or self.memo:return
        if not self.st.book and not self.st.data.get('groups'):
            mb.showinfo(tr('通讯录为空'),tr('请先在通讯录添加联系人和公钥。邮箱可选填。'),parent=self.r)
            return
        if self.writer:
            self.writer.input_bar.open_picker(lambda done:Selection(self,done))
            return
        def compose(name):
            if name:
                if self.popup and self.popup.winfo_exists():self.popup.destroy()
                self.compose(name)
        Selection(self,compose)
    def quick(self):
        if self.toolbar:self.toolbar.hide()
        if self.writer and self.writer.winfo_exists():
            if self.st.data.get('repeat_write',True) and self.writer.focus_displayof() and self.writer.focus_displayof().winfo_toplevel()==self.writer:self.submit()
            else:self.writer.lift()
            return
        self.write_to(d.foreground())
    def write_to(self,h):
        if self.writer:return self.writer.lift()
        if self.popup and self.popup.winfo_exists():self.popup.destroy()
        inputbar.InputBar(self,h)
    def compose(self,name):
        if self.writer:self.writer.lift();return
        inputbar.InputBar(self,name=name)
    def decrypt(self,s=None,quiet=False):
        if self.toolbar:self.toolbar.hide()
        content=s if s is not None else d.clipboard(notes.MAX_TEXT)
        if not quiet and content.startswith(notes.PREFIX):
            self.personal(content)
            return
        content=content.replace('\r\n','\n')
        if content.strip().startswith(('MGC1.','MGC2.','MGC3.','🔐 密笺 · 加密群名片','🔐 密笺 · 群名单更新','🔑 密笺 · 成员换钥申请')):
            import groupcard
            groupcard.handle(self,content,quiet)
            return
        group=None
        try:
            if content.strip().startswith('MJG1.'):
                import groupview
                author,plain,group=groupview.open_message(self.st,content.strip())
            else:author,plain=self.st.decrypt(content)
        except Exception:
            if not quiet and content.strip().startswith('MJG1.'):
                mb.showwarning('MiJian',keyshare.lang('无法读群信。请确认你在收件名单中，密文完整且名片未更换。','Cannot open group message. Check membership, key and ciphertext.'))
                return
            if not quiet:mb.showwarning(tr('未能解密'),tr('请复制完整的 MJN1. 备忘录，或发给本机的 MJA1. / MJK1. 密文。'))
            return
        if not MAC:cloud_ui.cloud.record(self.st,content.strip(),author,plain,False)
        self.clear_result()
        if self.popup and self.popup.winfo_exists():self.popup.destroy()
        if content.strip().startswith('MJG1.'):author=keyshare.lang('群信 · ','Group · ')+author
        if group:
            self.popup=inputbar.read_bar(self,author,plain,d.foreground(),group)
        else:self.popup=inputbar.read_bar(self,author,plain,d.foreground())
    def auto_check(self):
        self.start_check=None
        if self.st.data.get('updates') and not network.blocked:self.check()
    def set_network(self):
        requested=self.offline.get()
        if requested:
            network.blocked=True
            cloud_ui.stop(self)
            if self.start_check:
                self.r.after_cancel(self.start_check)
                self.start_check=None
            self.updater.stop()
            self.busy=False
            self.item=None
            self.status=tr(network.OFFLINE)
        account=dict(self.st.data,offline=requested)
        try:
            self.st._write(account)
        except Exception:
            network.blocked=True
            self.offline.set(True)
            self.st.data['offline']=True
            mb.showerror(tr('未能保存联网设置'),tr('本次运行已禁止联网。请检查磁盘和权限，下次启动前请确认设置已保存。'),parent=self.r)
        else:
            self.st.data=account
            network.blocked=requested
            self.status=tr(network.OFFLINE) if requested else tr('等待检查')
        if self.page==tr('设置与更新'):self.settings()
    def settings(self):
        self.layout(tr('设置与更新'),tr('密笺 Windows  ')+VERSION+tr('    ·    公开测试通道'))
        links=frame(self.main)
        links.pack(side='bottom',fill='x')
        def browse(url):
            if network.blocked or self.offline.get():return
            import webbrowser
            webbrowser.open(url)
        notice=('Free official app. Report impersonation or deceptive sales.' if i18n.language=='en' else '密笺官方版永久免费。如遇冒充官方收费，请向平台举报卖家。')
        text(links,notice,13,False,GRAY,wraplength=540).pack(anchor='w')
        for zh,en,path in [('官方网站','Website',''),('隐私政策','Privacy','privacy'),('法律文件','Legal','legal')]:
            title=en if i18n.language=='en' else zh
            tk.Button(links,text=title+' ↗',command=lambda dest=path:browse('https://mijian.fun/'+(dest+'/' if dest else '')),
                      font=(FONT,-14,'underline'),cursor='hand2',fg=BLUE,bg=BG,bd=0,
                      state='disabled' if network.blocked else 'normal').pack(side='left',padx=(0,16))
        lang=frame(self.main)
        lang.place(relx=1,y=2,anchor='ne')
        text(lang,'Language',14,True).pack(side='left',padx=8)
        self.language_picker=ttk.Combobox(lang,values=('简体中文','English'),width=10,
            state='disabled' if self.busy else 'readonly',font=(FONT,-15))
        self.language_picker.current(int(i18n.language=='en'))
        self.language_picker.pack(side='left')
        self.language_picker.bind('<<ComboboxSelected>>',self.change_language)
        p=self.panel()
        def toggle(title,key):
            var=tk.BooleanVar(value=self.st.data[key])
            def save():
                self.st.data[key]=var.get();self.st.save()
            b=tk.Checkbutton(p,text=title,bg=WHITE,fg=INK,font=(FONT,-15,'bold'),variable=var,command=save,activebackground=WHITE)
            b.pack(anchor='w',pady=1)
        edit=button(p,tr('自定义快捷键'),self.edit_shortcuts)
        edit.place(relx=1.0,y=0,anchor='ne')
        if not MAC:
            lockbutton=button(p,applock.t('应用锁','App lock'),lambda:applock.configure(self))
            lockbutton.place(relx=1.0,y=50,anchor='ne')
        self.st.data.setdefault('toolbar',True)
        try:started=startup.enabled()
        except OSError:started=None
        self.startup_var=tk.BooleanVar(p,value=bool(started))
        def change_startup():
            try:startup.set_enabled(self.startup_var.get())
            except (OSError,ValueError) as err:
                self.startup_var.set(not self.startup_var.get())
                mb.showerror(tr('未修改开机自启'),str(err) if isinstance(err,ValueError) else tr('请检查 Windows 启动应用设置和账户权限。'),parent=self.r)
        cb=tk.Checkbutton(p,text=tr('开机自启 · 登录后在托盘运行') if started is not None else tr('开机自启 · 暂时无法读取'),
                 variable=self.startup_var,command=change_startup,bg=WHITE,fg=INK,activebackground=WHITE,
                 state='normal' if started is not None else 'disabled',font=(FONT,-15,'bold'))
        cb.pack(anchor='w',pady=1)
        toggle(tr('在微信显示密笺状态栏'),'toolbar')
        tk.Checkbutton(p,text=tr('全局加密栏 · 在微信以外的应用显示'),variable=self.global_bar,
                       command=self.toggle_global_bar,bg=WHITE,fg=INK,activebackground=WHITE,
                       font=(FONT,-15,'bold')).pack(anchor='w',pady=1)
        toggle(tr('微信在前台时，复制密文自动读信'),'auto')
        text(p,tr('开启后会检查微信在前台时变化的文本剪贴板。共享屏幕时建议关闭。'),13,False,GRAY,wraplength=515).pack(fill='x',pady=4)
        if network.blocked:
            p=self.panel()
            text(p,tr('已禁止联网'),18,True,BLUE).pack(fill='x')
            text(p,tr('已停止在线更新。启动时不会检查，也不能手动检查或安装在线更新。\n本地收发、备忘录和密钥迁移仍可使用。'),14,False,GRAY,wraplength=480).pack(fill='x',pady=10)
            text(p,tr('取消勾选左侧「禁止联网」可恢复。'),14,True).pack(fill='x')
            return
        if MAC:
            import webbrowser
            toggle(tr('启动时检查更新'),'updates')
            p=self.panel()
            text(p,keyshare.lang('macOS 测试版 · 手动更新','macOS beta · Manual updates'),16,True).pack(anchor='w')
            self.status_label=text(p,self.status,14,False,BLUE,wraplength=480)
            self.status_label.pack(anchor='w')
            button(p,tr('取消更新') if self.busy else keyshare.lang('检查更新','Check for updates'),self.cancel_update if self.busy else lambda:self.check(True)).pack(side='left',padx=(0,8))
            button(p,keyshare.lang('查看 Mac 下载与版本','Mac releases'),lambda:webbrowser.open('https://github.com/ByteZenith-cpu/MiJian-Crypto/releases') if not network.blocked else None).pack(side='left',pady=8)
            return
        toggle(tr('启动时检查更新'),'updates')
        p=self.panel();text(p,tr('在线更新'),18,True).pack(fill='x')
        self.status_label=text(p,self.status,14,False,BLUE,wraplength=470)
        self.status_label.pack(fill='x',pady=6)
        help_text=tr('有新版时，验签后自动安装并重启，保留身份和通讯录。')
        if self.busy and not self.manual_update:help_text=tr('正在后台检查。发现新版后会通知你确认安装。')
        text(p,help_text,14,False,GRAY).pack(fill='x')
        row=frame(p);row.pack(fill='x',pady=(10,0))
        if self.busy:
            if not self.manual_update:
                button(row,tr('有新版时自动安装并重启'),self.enable_install,True).pack(side='left',padx=(0,8))
            button(row,tr('取消更新'),self.cancel_update).pack(side='left')
        elif self.item:button(row,tr('安装并重启'),self.install,True).pack(side='left')
        else:button(row,tr('检查并更新'),lambda:self.check(True),True).pack(side='left')
    def enable_install(self):
        if self.busy and not network.blocked:
            self.manual_update=True
            self.settings()
    def cancel_update(self,status=None):
        if status is None:status=tr('已取消更新，可重新检查。')
        self.updater.stop()
        self.busy=self.manual_update=False
        self.status=status
        if self.page==tr('设置与更新'):self.settings()
    def check(self,force=False):
        if self.busy or network.blocked or self.offline.get():return
        if self.start_check:
            self.r.after_cancel(self.start_check)
            self.start_check=None
        self.manual_update=force
        self.item=None
        self.busy=True;self.status=tr('正在连接 GitHub，检查版本…')
        self.update_deadline=time.monotonic()+45
        try:self.updater.start(VERSION)
        except Exception:
            self.busy=False
            self.status=tr('无法启动更新检查，请稍后重试')
        if self.page==tr('设置与更新'):self.settings()
    def install(self):
        if network.blocked or self.offline.get() or not self.item:return
        if self.memo or self.writer or self.r.grab_current() or self.scanning:
            mb.showinfo(tr('请先完成写信'),tr('更新会重启密笺，请先处理草稿并关闭对话框。'));return
        if self.result and self.result.winfo_exists():
            mb.showinfo(tr('请先保存密文'),tr('请先保存密文，关闭密文窗口后再更新。'));return
        try:
            upgrade.install(self.item)
            self.close()
            return True
        except Exception as e:mb.showwarning(tr('更新失败'),str(e))
def main():
    if MAC:
        import fcntl,certifi
        from core import ROOT
        os.umask(0o077)
        os.environ['SSL_CERT_FILE']=certifi.where()
        ROOT.mkdir(parents=True,exist_ok=True)
        lock=(ROOT/'app.lock').open('a')
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        r=tk.Tk()
        try:st=State()
        except Exception:
            mb.showerror('MiJian','无法读取身份，请检查登录钥匙串。请勿删除原数据。\nCheck your login Keychain. Keep your account files.',parent=r)
            r.destroy();return
        sys.addaudithook(network.guard)
        app=App(r,st)
        r.createcommand('tk::mac::ReopenApplication',lambda:app.events.put(('open',None)))
        r.createcommand('tk::mac::Quit',lambda:app.events.put(('quit',None)))
        r.mainloop()
        return
    u.SetProcessDPIAware()
    if sys.argv[1:2]==['--replace']:
        try:upgrade.replace(sys.argv[2])
        except Exception:mb.showerror(tr('更新中断'),tr('无法完成替换，旧版仍可使用。请从项目主页下载新版。'))
        return
    if sys.argv[1:2]==['--selftest']:
        import checks
        checks.run();return
    kernel=c.windll.kernel32
    kernel.CreateMutexW.restype=c.c_void_p
    kernel.CloseHandle.argtypes=[c.c_void_p]
    for attempt in range(100 if '--locked' in sys.argv else 1):
        mutex=kernel.CreateMutexW(None,True,r'Local\MiJianDesktop')
        if not mutex:return
        if kernel.GetLastError()!=183:break
        kernel.CloseHandle(mutex)
        time.sleep(.05)
    else:
        if '--startup' not in sys.argv[1:]:u.MessageBoxW(None,tr('密笺正在运行，请从任务栏托盘打开。'),tr('密笺'),64)
        return
    r=tk.Tk()
    try:st=State()
    except Exception:
        mb.showerror(tr('身份不可用'),tr('请使用原 Windows 账号打开，勿删除本机数据。'),parent=r);r.destroy();return
    sys.addaudithook(network.guard)
    app=App(r,st);r.mainloop()
if __name__=='__main__':main()
