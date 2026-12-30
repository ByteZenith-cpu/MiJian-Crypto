"""Windows account UI. Network operations run in a cancellable process."""
import multiprocessing as mp
import time,secrets,tkinter as tk
from tkinter import messagebox as mb,simpledialog
from types import SimpleNamespace
import cloud,network,migration,i18n
from core import card,code,contact_email
from keyshare import lang as L
from transferwindow import button
from inputbar import FONT,WHITE,BLUE,INK,RED

def title():return L('我的账号','Account')
def worker(sender,language,op,data,args):
    i18n.set_language(language)
    try:
        if op in ('sync','restore'):
            st=SimpleNamespace(data=data,book=data['book'],me=migration.identity(data['key']))
            result=cloud.sync(st,op=='restore')
        else:result=cloud.request(op,data,**args)
        sender.send((True,result))
    except cloud.Problem as error:sender.send((False,str(error)))
    except Exception:sender.send((False,L('操作失败，请检查网络和服务配置。','Check network and service configuration.')))
    finally:sender.close()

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
    a.st._write(data)
    a.st.data=data
    a.st.book=data['book']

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
    if not c.get('recovery'):return notify(a,L('请先点「恢复码」，新电脑请输入原恢复码。','Set your recovery key first.'))
    if not restore and not any(c.get(k) for k in ('identity','groups','book','history')):
        return notify(a,L('请先选择同步内容','Select data to sync'))
    c['attempt']=time.time()
    a.st.save()
    original=cloud.fingerprint(a.st.data)
    def done(result):
        if original!=cloud.fingerprint(a.st.data):return notify(a,L('本机数据已变动，请重新同步','Local changes detected. Sync again'))
        if restore:
            plan=migration.ImportPlan(a.st,result,c['recovery'])
            if mb.askyesno(title(),L('请核对本机和云端安全码。恢复云端身份？','Check local and cloud codes. Restore identity?')+'\n\n'+code(card(a.st.me))+'\n→ '+plan.fingerprint,parent=a.r,default='no'):
                if not a.locked and original==cloud.fingerprint(a.st.data):
                    plan.commit(a.st)
                    a.clear_result()
                    return notify(a,L('身份已恢复。请重新同步。','Identity restored. Sync again.'))
            return notify(a,L('已取消','Cancelled'))
        if result.get('groups')!=a.st.data.get('groups') and a.st.data.get('groups'):
            if not mb.askyesno(title(),L('云端群名单发生变化。确认更新本机群聊？发信前请核对名单。','Apply cloud group changes? Verify members before writing.'),parent=a.r,default='no'):
                return notify(a,L('未应用群名单，请稍后重新同步','Roster changes not applied. Sync again later.'))
            if a.locked or original!=cloud.fingerprint(a.st.data):return
        persist(a,result)
        notify(a,L('同步完成','Synced'))
    start(a,'restore' if restore else 'sync',done,a.st.data)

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
    if c.get('save_error'):line(L('有记录未保存，请检查磁盘空间和权限。','History save failed. Check disk space and permissions.'),RED)
    def toggle(k,v):
        if v.get() and k in ('identity','history'):
            msg=L('包括当前和旧私钥。泄露可能导致身份被冒用、历史消息被读取。云端存储有风险。确认自愿加密上传？','Includes current and past private keys. Exposure risks impersonation and past messages. Accept cloud storage risk?') if k=='identity' else L('从现在起保存密笺加密和解密的正文，含未发送的加密草稿。仅在同步时加密上传。','Save text when encrypting or decrypting, including unsent encrypted drafts. Upload encrypted on sync.')
            if not mb.askyesno(title(),msg,parent=a.r,default='no'):
                v.set(False)
                return
        c[k]=v.get()
        a.st.save()
    for k,caption in [('startup',L('启动并解锁后同步','Sync on startup after unlock')),('book',L('通讯录','Contacts')),('groups',L('群聊名单','Group lists')),('history',L('聊天记录','Message history')),('identity',L('个人身份备份（含私钥）','Identity backup (private keys)'))]:
        v=tk.BooleanVar(p,c.get(k,False))
        tk.Checkbutton(p,text=caption,variable=v,command=lambda k=k,v=v:toggle(k,v),bg=WHITE,fg=RED if k=='identity' else INK,font=(FONT,-14)).pack(anchor='w')
    def recovery():
        if c.get('recovery'):
            return mb.showinfo(title(),L('请离线保管，勿分享。','Store offline. Never share.')+'\n'+c['recovery'],parent=a.r)
        new=mb.askyesnocancel(title(),L('首次使用？选“是”生成恢复码。换电脑请选择“否”，输入原恢复码。','First time? Yes generates a key. On another PC select No and enter your existing key.'),parent=a.r)
        if new is None:return
        value=secrets.token_hex(32) if new else simpledialog.askstring(title(),L('输入 64 位恢复码','Enter 64 hex characters'),show='*',parent=a.r)
        if not value:return
        try:
            if len(value)!=64 or len(bytes.fromhex(value))!=32:raise ValueError()
        except ValueError:return notify(a,L('恢复码格式不正确','Invalid recovery key'))
        if new and not mb.askokcancel(title(),L('请抄下并离线保存。丢失后无法找回。','Write down and store offline. Cannot be recovered.')+'\n\n'+value,parent=a.r):return
        c['recovery']=value.lower()
        a.st.save()
        notify(a,L('已设置，请妥善保管恢复码','Recovery key saved'))
    def leave(op):
        if getattr(a,'cloud_job',None):return
        if op=='delete' and not mb.askyesno(title(),L('删除全部云端备份并退出所有设备？本机数据与公开目录不变。','Delete all cloud backups and sign out everywhere? Local data and public directory remain.'),parent=a.r,default='no'):return
        def clear(_):
            data=dict(a.st.data)
            data.pop('cloud',None)
            persist(a,data)
            notify(a,'')
        if op in ('local','logout') and c.get('recovery') and not mb.askyesno(title(),L('退出会清除本机保存的恢复码。已单独保存恢复码？','Signing out removes the recovery key. Have you saved it?'),parent=a.r,default='no'):return
        if op=='local':clear(None)
        else:start(a,op,clear)
    r=row()
    btn(r,L('立即同步','Sync now'),lambda:run(a),True)
    btn(r,L('恢复码','Recovery key'),recovery)
    btn(r,L('恢复云端身份','Restore identity'),lambda:run(a,True))
    btn(r,L('查看记录','History'),lambda:history(a,c))
    r=row()
    btn(r,L('退出登录','Sign out'),lambda:leave('logout'))
    btn(r,L('退出其他设备','Sign out others'),lambda:start(a,'others',lambda _:notify(a,L('已退出其他设备','Other devices signed out'))))
    btn(r,L('删除云端备份','Delete cloud data'),lambda:leave('delete'))
    btn(r,L('本机退出','Local logout'),lambda:leave('local'))
    line(L('关闭同步不会删除备份。退出前请保管恢复码。本机退出不会撤销服务器会话。','Disabling sync keeps backups. Save recovery key before logout. Local logout leaves server sessions active.'))

def history(a,c):
    w,p=a.dialog(L('聊天记录','History'),550,440)
    w.grab_set()
    def clear():
        if not mb.askyesno(title(),L('清空本机聊天记录？启用聊天同步后，下次同步也会删除云端对应记录。','Clear local messages? Next history sync will remove matching cloud records.'),parent=w,default='no'):return
        a.st.data.get('cloud_history',{}).pop(c['email'],None)
        c.pop('save_error',None)
        a.st.save()
        w.destroy()
        show(a)
    button(p,L('清空记录','Clear history'),clear).pack(side='bottom')
    box=tk.Text(p,wrap='word',font=(FONT,-14))
    box.pack(fill='both',expand=True)
    for stamp,label,body,sent in sorted(a.st.data.get('cloud_history',{}).get(c['email'],{}).values()):
        box.insert('end',time.strftime('%Y-%m-%d %H:%M',time.localtime(stamp))+(' → ' if sent else ' ← ')+label+'\n'+body+'\n\n')
    box.config(state='disabled')
