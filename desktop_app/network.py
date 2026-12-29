"""Offline guard and update process. Optional directory calls live in keyshare."""
from i18n import tr
import i18n
import multiprocessing as mp
import threading
from pathlib import PureWindowsPath
import ctypes

OFFLINE='已禁止联网'
blocked=False

def guard(event,args):
    if not blocked:return
    if event in ('urllib.Request','http.client.connect','socket.getaddrinfo','socket.gethostbyname',
                 'socket.gethostbyaddr','socket.getnameinfo','socket.sendto','socket.sendmsg'):
        raise PermissionError(tr(OFFLINE))
    if event=='socket.connect':
        address=args[1]
        # Windows asyncio uses a loopback socket pair for local OCR callbacks.
        if not isinstance(address,tuple) or address[0] not in ('127.0.0.1','::1'):
            raise PermissionError(tr(OFFLINE))

def local_path(path):
    if not blocked:return
    import sys
    if sys.platform=='darwin':
        import os
        if not os.statvfs(os.path.dirname(os.path.abspath(path))).f_flag & 0x1000:
            raise PermissionError(tr('禁止联网时请选择本地磁盘或 U 盘'))
        return
    target=PureWindowsPath(path)
    if (not target.is_absolute() or len(target.drive)!=2 or
        ctypes.windll.kernel32.GetDriveTypeW(target.anchor) not in (2,3,6)):
        raise PermissionError(tr('禁止联网时请选择本地磁盘或 U 盘'))

def mac_release(base):
    import json,re,ssl,certifi,platform,urllib.request,upgrade
    req=urllib.request.Request('https://api.github.com/repos/'+upgrade.REPO+'/releases?per_page=30',
        headers={'User-Agent':'MiJian-macOS/'+base})
    with urllib.request.urlopen(req,context=ssl.create_default_context(cafile=certifi.where()),timeout=15) as r:
        releases=json.loads(r.read(2097152))
    choices=[]
    for release in releases:
        match=re.fullmatch(r'mac-v([0-9]+[.][0-9]+[.][0-9]+)(?:-beta[.]([0-9]+))?',release['tag_name'])
        if not match or release['draft']:continue
        if not any(a['name'] in ('MiJian-'+platform.machine()+'.dmg','MiJian-universal.dmg') for a in release['assets']):continue
        choices.append((upgrade.version(match[1]),int(match[2] or 1000000),release['tag_name']))
    if not choices:raise OSError()
    latest=max(choices)
    if latest[:2]>(upgrade.version(base),1):return latest[2]

def worker(pipe,base,language='zh'):
    i18n.set_language(language)
    import upgrade
    try:
        import sys
        if sys.platform=='darwin':
            tag=mac_release(base)
            pipe.send_bytes(b'mac:'+tag.encode() if tag else b'current')
            return
        item=upgrade.check(base,progress=lambda status:pipe.send_bytes(b'progress:'+status.encode('utf8')))
        if item is None:pipe.send_bytes(b'current')
        else:
            pipe.send_bytes(b'update')
            for data in item[1:]:pipe.send_bytes(data)
    except Exception as err:
        reason=str(err) if isinstance(err,ValueError) else tr('连接失败，请稍后重试')
        try:pipe.send_bytes(b'error:'+reason.encode('utf8')[:1024])
        except OSError:pass
    finally:pipe.close()

def receive(pipe,progress=None):
    import upgrade
    status=pipe.recv_bytes(2048)
    while status.startswith(b'progress:'):
        if progress:progress(status[9:].decode('utf8'))
        status=pipe.recv_bytes(2048)
    if status.startswith(b'mac:'):
        return tr('新版 ')+status[4:].decode('ascii'),None
    if status==b'current':return tr('已是最新版本  ')+upgrade.VERSION,None
    if status.startswith(b'error:'):return status[6:].decode('utf8',errors='replace'),None
    if status!=b'update':raise ValueError(tr('无效的更新响应'))
    m,s,p=(pipe.recv_bytes(n) for n in (8192,256,104857600))
    data=upgrade.verify(m,s,p)
    if upgrade.version(data['version'])<=upgrade.version(upgrade.VERSION):
        raise ValueError(tr('版本错误'))
    return tr('新版 ')+data['version']+tr(' 已下载，签名校验通过。'),(data,m,s,p)

class UpdateTask:
    def __init__(self,events):
        self.events=events
        self.process=None
        self.generation=0

    def start(self,base):
        if blocked:raise PermissionError(tr(OFFLINE))
        self.stop()
        generation=self.generation
        context=mp.get_context('spawn')
        rx,tx=context.Pipe(duplex=False)
        job=context.Process(target=worker,args=(tx,base,i18n.language),daemon=True)
        try:job.start()
        except Exception:
            rx.close()
            raise
        finally:tx.close()
        self.process=job
        def progress(status):
            if generation==self.generation:self.events.put(('progress',(generation,status)))
        def listen():
            try:result=receive(rx,progress)
            except Exception:result=(tr('更新检查已中断，请稍后重试'),None)
            finally:rx.close()
            if generation==self.generation:self.events.put(('checked',(generation,result)))
        threading.Thread(target=listen,daemon=True).start()

    def stop(self):
        self.generation+=1
        job=self.process
        if job is not None:
            if job.is_alive():job.terminate()
            job.join(timeout=1)
            if not job.is_alive():job.close()
            self.process=None
