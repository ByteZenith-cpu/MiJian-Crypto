"""Opt-in directory. The subprocess receives only the exact request fields."""
from datetime import datetime
from version import VERSION
import math,json,multiprocessing as mp,re,time
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
import tkinter as tk
from tkinter import messagebox as mb
import network,i18n
from core import code,card,public,raw,encode

URL='https://api.mijian.fun/v1/'
def lang(zh,en):
    return en if i18n.language=='en' else zh

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def request(path,data):
    if network.blocked:raise PermissionError()
    import sys
    if sys.platform=='darwin':
        import os,certifi
        os.environ['SSL_CERT_FILE']=certifi.where()
    req=Request(URL+path,json.dumps(data).encode(),{'Content-Type':'application/json','User-Agent':'MiJian/'+VERSION})
    try:response=build_opener(NoRedirect()).open(req,timeout=12)
    except HTTPError as err:response=err
    with response:
        value=json.loads(response.read(2049))
        if not isinstance(value,dict):raise ValueError()
        if response.status!=200:return {'error':value.get('error','unavailable')}
        return value

def worker(pipe,path,data):
    try:pipe.send(request(path,data))
    except Exception:pipe.send({'error':'unavailable'})
    finally:pipe.close()

def verified_card(result,email):
    if result['email']!=email or not time.time()<result['expiry']<=time.time()+31*86400:raise ValueError()
    token=card(public(result['pub']))
    if encode(raw(public(token)))!=result['pub']:raise ValueError()
    return token

def valid_email(email):
    local,_,domain=email.partition('@')
    return bool(len(email)<=254 and re.fullmatch(r'[a-z0-9_+%.-]{1,64}',local)
                and not local.startswith('.') and not local.endswith('.') and '..' not in email
                and '.' in domain and all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',part)
                    for part in domain.split('.')))

def save_contact(st,email,token):
    if token==card(st.me):
        return None,lang('这是你自己的公钥，未添加。','This is your own key. Nothing added.')
    for name,person in st.book.items():
        if person.get('email','').lower()==email and person['card']!=token:
            return None,lang('该邮箱的公钥与本地记录不同，未覆盖。请通话核对后手动更新。','Key mismatch. Verify by phone before updating manually.')
    for name,person in st.book.items():
        if person['card']==token:
            return name,lang('已有相同公钥，保留原联系人：','Key already saved as ')+name
    name=email if len(email)<=48 else email[:22]+'…'+email[-25:]
    if name in st.book:
        return None,lang('已有同名联系人，未覆盖。请手动添加。','Name in use. Add manually.')
    st.add(name,token,email)
    return name,lang('已自动保存 · 未核对','Saved · Unverified')

def show(app,lookup=False):
    if network.blocked or app.offline.get():
        mb.showinfo('MiJian',lang('已禁止联网，仍可手动交换名片。','Offline mode is on. You can still exchange cards manually.'),parent=app.r)
        return
    Directory(app,lookup)

class Directory:
    def __init__(self,app,lookup):
        from app import button,text,frame,BLUE,GRAY,FONT
        self.lookup=lookup
        self.app=app
        self.pub=encode(raw(app.st.me))
        self.pending=self.job=self.pipe=self.timer=None
        title=lang('按邮箱查找','Find by email') if lookup else lang('在线分享公钥','Share public key')
        w,p=app.dialog(title,580,520 if lookup else 570)
        self.win=w
        w.grab_set()
        w.protocol('WM_DELETE_WINDOW',self.close)
        w.bind('<Escape>',lambda e:self.close())
        w.bind('<Destroy>',lambda e:self.cleanup() if e.widget==w else None)
        text(p,title,22,True).pack(anchor='w')
        hint=(lang('向 api.mijian.fun 查询完整邮箱。找到新公钥后将自动保存到本地通讯录。请通过电话核对安全码。','Search api.mijian.fun by exact email. New contacts are saved automatically. Compare the safety code by phone.')
              if lookup else lang('邮箱交由 Brevo 发送验证码。发布后，知道邮箱的人可查到你的公钥。重新发布将替换旧记录并重新计时。撤回或到期不影响已保存的副本。','Brevo delivers the code. Anyone who knows the email can look up the key. Publishing replaces any old key and restarts the 30 days. Saved copies remain after expiry or revocation.'))
        text(p,hint,14,False,GRAY,wraplength=510).pack(fill='x',pady=8)
        def entry(title):
            text(p,title,14,True).pack(anchor='w')
            field=tk.Entry(p,font=(FONT,-16),bg='#F0F3FF',relief='flat',bd=0)
            field.pack(fill='x',ipady=6,pady=(3,9))
            return field
        self.email=entry(lang('对方的完整邮箱','Contact email') if lookup else lang('我的邮箱','My email'))
        self.email.focus_set()
        self.actions=[]
        self.cooldown=None
        self.until=0
        if not lookup:
            row=frame(p);row.pack(fill='x',pady=(0,8))
            for action,title,side in [('publish',lang('获取发布 / 续期验证码','Publish / renew code'),'left'),
                                      ('revoke',lang('撤回公钥','Revoke key'),'right')]:
                control=button(row,title,lambda a=action:self.begin(a))
                control.pack(side=side)
                self.actions.append(control)
            self.check_expiry=button(row,lang('查到期日','Check expiry'),lambda:self.begin('lookup'))
            self.check_expiry.pack(side='left',padx=6)
            self.record=text(p,'',14,True,BLUE,wraplength=508)
            self.record.pack(fill='x')
            self.wait=text(p,'',13,False,GRAY)
            self.wait.pack(anchor='w')
            self.pin=entry(lang('邮件验证码（8 位，10 分钟有效）','Email code (8 digits, 10 minutes)'))
        else:
            control=button(p,lang('查找并保存','Find & save'),lambda:self.begin('lookup'))
            control.pack(anchor='w')
            self.actions.append(control)
        self.status=text(p,'',14,False,BLUE,wraplength=510)
        self.status.pack(fill='x',pady=5)
        foot=frame(p);foot.pack(side='bottom',fill='x')
        button(foot,lang('关闭','Close'),self.close).pack(side='left')
        self.submit=button(foot,lang('查看联系人','View contact') if lookup else lang('验证并发布 30 天','Verify & publish for 30 days'),self.finish,True)
        self.submit.pack(side='right')
        self.submit.config(state='disabled')
        self.address_text=tk.StringVar(w)
        self.email.config(textvariable=self.address_text)
        self.address_text.trace_add('write',lambda *args:self.invalidate())

        if not lookup:self.address_text.set(app.st.data.get('cloud',{}).get('email') or app.st.data.get('last_listing_mail',''))
        self.refresh_actions()

    def display_record(self):
        if self.lookup:return
        entry=self.app.st.data.get('listings',{}).get(self.address())
        message=''
        if entry:
            expiry=entry['expiry']
            days=math.ceil((expiry-time.time())/86400)
            if entry['pub']!=self.pub:
                message=lang('旧公钥记录，请重新发布','Previous key. Publish again.')
            elif days<=0:message=lang('已到期，请重新发布','Expired. Publish again.')
            elif days<=7:message=lang(f'剩 {days} 天，请及时续期',f'{days} day(s) left. Renew soon.')
            else:message=lang('到期时间','Expires')
            message=lang('本机记录 · ','Saved here · ')+message+' · '+datetime.fromtimestamp(expiry).strftime('%Y-%m-%d %H:%M')
        self.record.config(text=message)

    def remember(self,email,expiry=None):
        st=self.app.st
        records=dict(st.data.get('listings',{}))
        if expiry is None:records.pop(email,None)
        else:
            if type(expiry)!=int or not time.time()<expiry<=time.time()+31*86400:raise ValueError()
            records[email]=dict(pub=self.pub,expiry=expiry)
        account=dict(st.data,listings=records,last_listing_mail=email if expiry else next(reversed(records),''))
        try:st._write(account)
        except (OSError,ValueError):
            self.record.config(text=lang('本机记录保存失败，请重新查到期日。','Local save failed. Check expiry again.'))
            return
        st.data=account
        self.display_record()

    def refresh_actions(self):
        if self.cooldown:self.win.after_cancel(self.cooldown);self.cooldown=None
        left=max(0,math.ceil(self.until-time.monotonic()))
        for btn in self.actions:
            btn.config(state='normal' if valid_email(self.address()) and not left and not self.job else 'disabled')
        if hasattr(self,'wait'):
            self.check_expiry.config(state='normal' if not self.job and not self.pending and valid_email(self.address()) else 'disabled')
            self.wait.config(text=(lang('再次获取验证码还需 ','Request again in ')+str(left)+' s' if left else
                lang('每个邮箱 24 小时最多 5 封，发布与撤回共用。','Up to 5 emails per address in 24 hours, including revocations.')))
        if left:self.cooldown=self.win.after(1000,self.refresh_actions)

    def invalidate(self):
        self.display_record()
        self.refresh_actions()
        if self.pending and self.address()!=self.pending[0]:
            self.pending=None
            self.refresh_actions()
            self.submit.config(state='disabled')
        if not self.pending:
            self.status.config(text=lang('请填写完整邮箱，如 lin@example.com','Enter an email like lin@example.com') if self.address() and not valid_email(self.address()) else '')

    def address(self):return self.address_text.get().strip().lower()

    def begin(self,action):
        if self.job or (action!='lookup' and time.monotonic()<self.until):return
        email=self.address()
        if not valid_email(email):
            self.status.config(text=lang('请填写完整邮箱，如 lin@example.com','Enter an email like lin@example.com'));return
        if action=='revoke' and not mb.askyesno('MiJian',lang('向以下邮箱发送撤回验证码？','Send a revocation code to this address?')+'\\n'+email,parent=self.win):return
        self.pending=None
        self.submit.config(state='disabled')
        if action!='lookup':
            self.pin.delete(0,'end')
            self.submit.config(text=lang('验证并撤回','Verify & revoke') if action=='revoke' else lang('验证并发布 30 天','Verify & publish for 30 days'))
        self.send('lookup' if action=='lookup' else 'request',email,action)

    def finish(self):
        self.invalidate()
        if self.job or not self.pending:return
        email,action,value=self.pending
        if action=='lookup':
            self.close()
            self.app.contacts(value)
            return
        pin=self.pin.get().strip()
        if not re.fullmatch('[0-9]{8}',pin):
            self.status.config(text=lang('请输入 8 位验证码。','Enter the 8-digit code.'));return
        message=(lang('将撤回此邮箱当前的在线公钥。','Remove the current listing for this address?') if action=='revoke' else
            lang('将公开本机公钥 30 天，替换此邮箱之前的记录。','Publish this key for 30 days and replace any existing listing?')+'\n\n'+self.pub)
        if mb.askyesno('MiJian',email+'\n\n'+message,parent=self.win,default='no'):
            self.send('confirm',email,action,pin)

    def send(self,path,email,action,pin=None):
        if network.blocked or self.app.offline.get():return self.close()
        data={'email':email}
        if action!='lookup':data.update(action=action,pub=self.pub if action=='publish' else '')
        if pin:data['code']=pin
        ctx=mp.get_context('spawn')
        self.pipe,tx=ctx.Pipe(False)
        self.job=ctx.Process(target=worker,args=(tx,path,data),daemon=True)
        try:self.job.start()
        except Exception:
            self.job=None;self.stop()
            self.status.config(text=lang('无法发起请求。','Could not start the request.'));return
        finally:tx.close()
        self.refresh_actions()
        self.email.config(state='disabled')
        self.submit.config(state='disabled')
        self.status.config(text=lang('正在连接公钥目录…','Connecting to the directory…'))
        deadline=time.monotonic()+18
        def poll():
            self.timer=None
            if network.blocked or self.app.offline.get():return self.close()
            try:
                if not self.pipe.poll() and time.monotonic()<deadline:
                    self.timer=self.win.after(100,poll);return
                res=self.pipe.recv() if self.pipe.poll() else {}
            except (EOFError,OSError):res={}
            self.stop()
            self.refresh_actions()
            self.email.config(state='normal')
            if path=='confirm':self.submit.config(state='normal')
            try:self.result(path,email,action,res)
            except (TypeError,ValueError,KeyError,OverflowError,OSError):
                self.status.config(text=lang('目录暂不可用，请稍后重试。','Directory unavailable. Please try later.'))
        poll()

    def result(self,path,email,action,res):
        if 'error' in res:
            if path=='lookup' and not self.lookup and res['error']=='missing':
                self.remember(email)
            errors={'code':('验证码错误、过期或已使用。','Incorrect, expired or used code.'),
                    'missing':('未找到有效公钥。','No active key found.'),
                    'limit':('请求过于频繁或已达上限，请稍后再试。','Rate limit reached. Try later.'),
                    'email':('请检查邮箱格式。','Check the email address.'),
                    'mail':('邮件发送失败，请稍后重试。','Email delivery failed. Try later.')}
            self.status.config(text=lang(*errors[res['error']]))
            return
        if path=='lookup':
            token=verified_card(res,email)
            expiry=datetime.fromtimestamp(res['expiry']).strftime('%Y-%m-%d %H:%M')
            if not self.lookup:
                if res['pub']==self.pub:
                    self.remember(email,res['expiry'])
                    self.status.config(text=lang('公钥一致。','Public key matches.'))
                else:
                    self.remember(email)
                    self.status.config(text=lang('线上公钥与本机不同，请先核对。','Online key differs. Verify before publishing.'))
                return
            try:name,message=save_contact(self.app.st,email,token)
            except OSError:
                self.status.config(text=lang('本地保存失败，请检查磁盘权限。','Cannot save. Check disk permissions.'));return
            self.status.config(text=message+'\n'+code(token)+'\n'+lang('在线记录到期 ','Listing expires ')+expiry)
            if name:
                self.app.contacts(name)
                self.pending=(email,action,name)
                self.submit.config(state='normal')
            return
        elif path=='request' and res.get('sent') is True:
            self.until=time.monotonic()+60
            self.refresh_actions()
            message=lang('验证码已发送。未收到？请检查垃圾邮件文件夹。','Code sent. Check your spam or junk folder if missing.')
            self.pin.focus_set()
        elif path=='confirm' and res['action']==action:
            self.remember(email,None if action=='revoke' else res['expiry'])
            self.pin.delete(0,'end')
            self.pending=None
            self.refresh_actions()
            self.submit.config(state='disabled')
            self.status.config(text=lang('已撤回。','Listing removed.') if action=='revoke' else
                lang('已发布，有效至 ','Published until ')+datetime.fromtimestamp(res['expiry']).strftime('%Y-%m-%d %H:%M'))
            return
        else:raise ValueError()
        self.pending=(email,action,res)
        self.refresh_actions()
        self.status.config(text=message)
        self.submit.config(state='normal')

    def stop(self):
        if self.timer:self.win.after_cancel(self.timer);self.timer=None
        if self.job:
            if self.job.is_alive():self.job.terminate()
            self.job.join(.2)
            self.job=None
        if self.pipe:self.pipe.close();self.pipe=None

    def cleanup(self):
        if self.cooldown:self.win.after_cancel(self.cooldown);self.cooldown=None
        self.stop()

    def close(self):
        self.win.destroy()
