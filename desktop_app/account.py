"""Windows account UI. Network operations run in a cancellable process."""
import multiprocessing as mp
import time,secrets,tkinter as tk
from tkinter import messagebox as mb,simpledialog
from account_worker import worker
import cloud,network,migration,i18n
from message_codec import card, code
from contact_rules import contact_email
from i18n import lang as L
from transferwindow import button
from compact_widgets import FONT,WHITE,BLUE,INK,RED

def title():return L('我的账号','Account')
def stop(a):
    job=getattr(a,'cloud_job',None)
    if job:
        a.cloud_job=None
        process,pipe=job
        if process.is_alive():process.terminate()
        process.join(1)
        pipe.close()

def notify(a,msg):
    a.cloud_message=msg
    if a.page==title():show(a)

def persist(a,data):
    a.st.commit(data)

def start(a,op,done,data=None,**args):
    if a.locked:return
    if network.blocked:return notify(a,L('已禁止联网','Offline'))
    if getattr(a,'cloud_job',None):return
    ctx=mp.get_context('spawn')
    rx,tx=ctx.Pipe(False)
    data=data if data is not None else a.st.data.get('cloud',{})
    proc=ctx.Process(target=worker,args=(tx,i18n.language,op,data,args),daemon=True)
    proc.start()
    tx.close()
    a.cloud_job=(proc,rx)
    deadline=time.monotonic()+50
    def poll():
        if getattr(a,'cloud_job',None)!=(proc,rx):return
        if network.blocked or a.locked:return stop(a)
        if not rx.poll() and proc.is_alive() and time.monotonic()<deadline:
            a.r.after(150,poll)
            return
        try:
            ok,result=rx.recv() if rx.poll() else (False,L('操作超时','Timeout'))
        except EOFError:ok,result=False,L('操作中断','Interrupted')
        stop(a)
        if not ok and result=='legacy_backup':
            a.legacy_email=data['cloud']['email']
            return notify(a,L('旧备份请先在原电脑同步，或点「导入旧码」。','Sync on your original PC or import the legacy key.'))
        if not ok:return notify(a,result)
        try:done(result)
        except Exception:notify(a,L('无法保存，请检查磁盘和数据。','Could not save. Check data and disk.'))
    a.r.after(150,poll)
    a.cloud_message=L('处理中…','Working…')
    if hasattr(a,'cloud_label') and a.cloud_label.winfo_exists():a.cloud_label.config(text=a.cloud_message)

def run(a,restore=False,auto=False):
    c=a.st.data.get('cloud')
    if a.locked or network.blocked or not c:
        if not auto and not a.locked:show(a)
        return
    if auto and (not c.get('startup') or getattr(a,'cloud_started',False)):return
    a.cloud_started=True
    if time.time()-c.get('attempt',0)<60:return notify(a,L('两次同步请间隔 60 秒','Wait 60 seconds between syncs'))
    if getattr(a,'cloud_job',None):return
    if c.get('recovery') and not restore:
        if auto:return notify(a,L('请手动同步一次以升级旧备份','Sync manually to upgrade your backup'))
        if not mb.askyesno(title(),L('升级后，凭邮箱验证码即可在其他电脑恢复云端备份。云端服务可解密备份。继续？','After upgrading, email sign-in can restore this backup. The service can decrypt it. Continue?'),parent=a.r,default='no'):return
    if not restore and not any(c.get(k) for k in ('identity','book','groups')):
        return notify(a,L('请先选择同步内容','Select data to sync'))
    c['attempt']=time.time()
    a.st.save()
    original=cloud.fingerprint(a.st.data)
    def done(result):
        if original!=cloud.fingerprint(a.st.data):return notify(a,L('本机数据已变动，请重新同步','Local changes detected. Sync again'))
        if restore:
            blob,backup_key=result
            plan=migration.ImportPlan(a.st,blob,backup_key)
            if mb.askyesno(title(),L('请核对本机和云端安全码。恢复云端身份？','Check local and cloud codes. Restore identity?')+'\n\n'+code(card(a.st.me))+'\n→ '+plan.fingerprint,parent=a.r,default='no'):
                if not a.locked and original==cloud.fingerprint(a.st.data):
                    plan.commit(a.st)
                    a.clear_result()
                    return notify(a,L('身份已恢复。请重新同步。','Identity restored. Sync again.'))
            return notify(a,L('已取消','Cancelled'))
        updated=dict(a.st.data,book=result['book'],cloud=result['cloud'])
        if c.get('groups') and result.get('groups',{})!=a.st.data.get('groups',{}):
            if not mb.askyesno(title(),L('应用云端群名单变更？发送前请核对成员。','Apply group list changes? Verify members before sending.'),parent=a.r,default='no'):
                return notify(a,L('群名单未应用','Group changes not applied'))
            if a.locked or original!=cloud.fingerprint(a.st.data):return
            updated['groups']=result['groups']
        persist(a,updated)
        a.legacy_email=None
        if a.page==a.group_title():a.group_contacts()
        notify(a,L('同步完成','Synced'))
    snapshot={k:a.st.data[k] for k in ('key','book','cloud','previous','groups') if k in a.st.data}
    start(a,'restore' if restore else 'sync',done,snapshot,upgrade_legacy=not auto)

def startup(a):
    if not getattr(a,'locked',True) and a.st.data.get('cloud',{}).get('startup'):run(a,auto=True)

def show(a):
    if a.locked:return
    a.layout(title(),L('邮箱验证码登录 · 同步可选，默认关闭','Email code sign-in · Sync is opt-in'))
    p=a.panel()
    def line(text,color=INK):
        w=tk.Label(p,text=text,bg=WHITE,fg=color,font=(FONT,-14),wraplength=495,justify='left')
        w.pack(anchor='w',pady=3)
        return w
    def row():
        w=tk.Frame(p,bg=WHITE)
        w.pack(fill='x',pady=4)
        return w
    def btn(r,caption,fn,primary=False):
        w=button(r,caption,fn,primary)
        w.config(padx=8,pady=6)
        w.pack(side='left',padx=(0,6))
        return w
    c=a.st.data.get('cloud')
    a.cloud_label=line(L('已禁止联网','Offline') if network.blocked else getattr(a,'cloud_message',''),BLUE)
    if not c:
        line(L('邮箱','Email'))
        email=tk.Entry(p,font=(FONT,-16),bg='#EFF2FF',relief='flat')
        email.pack(fill='x',ipady=6)
        email.insert(0,getattr(a,'cloud_email',''))
        line(L('8 位验证码 · 10 分钟有效，请检查垃圾邮件','8-digit code · Valid for 10 minutes. Check spam.'))
        otp=tk.Entry(p,font=(FONT,-16),bg='#EFF2FF',relief='flat')
        otp.pack(fill='x',ipady=6)
        def login(request):
            try:
                mail=contact_email(email.get()).lower()
                if not mail:raise ValueError()
            except ValueError:return notify(a,L('请填写有效邮箱','Enter a valid email'))
            a.cloud_email=mail
            def signed(result):
                a.legacy_email=None
                persist(a,dict(a.st.data,cloud=dict(email=mail,token=result['token'],limit=result.get('limit'))))
                notify(a,L('已登录，请选择同步内容。','Signed in. Choose what to sync.'))
            def sent(_):
                a.resend_after=time.monotonic()+60
                notify(a,L('验证码已发送','Code sent'))
            if request:
                if getattr(a,'resend_after',0)>time.monotonic() or getattr(a,'cloud_job',None):return
                start(a,'request',sent,dict(email=mail))
            else:start(a,'login',signed,dict(email=mail),code=otp.get().strip())
        r=row()
        send=btn(r,L('获取验证码','Send code'),lambda:login(True))
        def tick():
            import math
            wait=math.ceil(getattr(a,'resend_after',0)-time.monotonic())
            active=bool(getattr(a,'cloud_job',None))
            send.config(state='disabled' if wait>0 or active else 'normal',
                        text=L('重新发送','Resend')+f' ({wait}s)' if wait>0 else L('获取验证码','Send code'))
            send.after(250,tick)
        tick()
        btn(r,L('登录 / 注册','Sign in'),lambda:login(False),True)
        line(L('验证邮件由 Brevo 发送。登录不公开公钥，也不自动上传本机数据。','Brevo delivers codes. Login does not publish keys or upload local data.'))
        return
    quota=c.get('limit')
    usage='%.2f MiB'%(c.get('size',0)/1048576) if 'size' in c else '—'
    line(c['email']+'   ·   '+usage+(' / %g MiB'%(quota/1048576) if quota else ''))
    line(L('上次同步  ','Last sync  ')+(time.strftime('%Y-%m-%d %H:%M',time.localtime(c['last'])) if c.get('last') else '—'))
    line(L('群聊只同步名单，不记录或上传聊天正文和草稿。','Only group lists sync, never chat text or drafts.'))
    import keyshare
    directory=row()
    btn(directory,L('分享和查找公钥','Share and find keys'),lambda:keyshare.hub(a))
    tk.Label(directory,text=L('登录不会自动发布 · ','Not auto-published · ')+keyshare.KEY_URL,bg=WHITE,fg=INK,font=(FONT,-13)).pack(side='left')
    def toggle(k,v):
        if v.get() and k=='identity':
            msg=L('包括当前和旧私钥。云端服务可解密备份，能登录你邮箱的人也能恢复私钥、冒充你或读取旧消息。确认加密上传？','The service can decrypt current and past private keys. Anyone with access to your email can restore them, impersonate you or read old messages. Upload?')
            if not mb.askyesno(title(),msg,parent=a.r,default='no'):
                v.set(False)
                return
        c[k]=v.get()
        a.st.save()
    for k,caption in [('startup',L('启动并解锁后同步','Sync on startup after unlock')),('book',L('通讯录','Contacts')),('groups',L('群聊名单','Group lists')),('identity',L('个人身份备份（含私钥）','Identity backup (private keys)'))]:
        v=tk.BooleanVar(p,c.get(k,False))
        tk.Checkbutton(p,text=caption,variable=v,command=lambda k=k,v=v:toggle(k,v),bg=WHITE,fg=RED if k=='identity' else INK,font=(FONT,-14)).pack(anchor='w')
    def recovery():
        value=simpledialog.askstring(title(),L('仅用于旧备份，请输入原来的 64 位恢复码','For legacy backups only. Enter the original 64-character key.'),show='*',parent=a.r)
        if not value:return
        try:
            if len(value)!=64 or len(bytes.fromhex(value))!=32:raise ValueError()
        except ValueError:return notify(a,L('恢复码格式不正确','Invalid recovery key'))
        a.st.commit(dict(a.st.data,cloud=dict(c,recovery=value.lower())))
        notify(a,L('已导入旧码，请点立即同步','Legacy key imported. Select Sync now.'))
    def leave(op):
        if getattr(a,'cloud_job',None):return
        if op=='delete' and not mb.askyesno(title(),L('删除全部云端备份并退出所有设备？本机数据与公开目录不变。','Delete all cloud backups and sign out everywhere? Local data and public directory remain.'),parent=a.r,default='no'):return
        def clear(_):
            data=dict(a.st.data)
            data.pop('cloud',None)
            persist(a,data)
            notify(a,'')
        if op in ('local','logout') and c.get('recovery') and not mb.askyesno(title(),L('退出会清除本机保存的旧恢复码。请先完成旧备份升级或另存旧码。继续退出？','Signing out removes the recovery key. Have you saved it?'),parent=a.r,default='no'):return
        if op=='local':clear(None)
        else:start(a,op,clear)
    r=row()
    btn(r,L('立即同步','Sync now'),lambda:run(a),True)
    if not c.get('recovery') and getattr(a,'legacy_email',None)==c['email']:btn(r,L('导入旧码','Legacy key'),recovery)
    btn(r,L('恢复云端身份','Restore identity'),lambda:run(a,True))
    r=row()
    btn(r,L('退出登录','Sign out'),lambda:leave('logout'))
    btn(r,L('退出其他设备','Sign out others'),lambda:start(a,'others',lambda _:notify(a,L('已退出其他设备','Other devices signed out'))))
    btn(r,L('删除云端备份','Delete cloud data'),lambda:leave('delete'))
    btn(r,L('本机退出','Local logout'),lambda:leave('local'))
    line(L('邮箱登录可恢复备份，云端服务可解密。关闭同步仍保留备份。','Email sign-in restores backups. The service can decrypt them. Disabling sync keeps backups.'))
