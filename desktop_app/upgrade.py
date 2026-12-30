"""Signed HTTPS update channel. No account required."""
from i18n import tr
import hashlib,os,sys,json,base64,tempfile,shutil,subprocess as sp,time,re
from pathlib import Path
from Crypto.Signature import eddsa
from Crypto.PublicKey import ECC
from message_codec import need
from local_storage import ROOT, protect
import network
from version import VERSION
from trust import VERIFY_KEY
REPO='ByteZenith-cpu/MiJian-Crypto'
BASE='https://raw.githubusercontent.com/'+REPO+'/windows-beta/'
def require_online():
    need(not network.blocked,tr(network.OFFLINE))
    path=ROOT/'account.dpapi'
    if path.exists():
        account=json.loads(protect(path.read_bytes(),True))
        need(not account.get('offline',False),tr(network.OFFLINE))
RELEASE='https://github.com/'+REPO+'/releases/'
def download(name,limit,progress=None,release=None):
    require_online()
    import urllib.request as request
    import urllib.error as error
    from http.client import HTTPException
    mirror=RELEASE+('download/v'+release if release else 'latest/download')+'/'+name
    raw=BASE+name
    if not release:raw+='?check='+str(int(time.time()))
    for index,url in enumerate((raw,mirror)):
        require_online()
        if index and progress:progress(tr('连接较慢，正在切换到 GitHub Releases…'))
        try:
            req=request.Request(url,headers={'User-Agent':'MiJian-Windows/'+VERSION,'Cache-Control':'no-cache'})
            with request.urlopen(req,timeout=18) as response:
                need(response.geturl().startswith('https://'),tr('不安全的更新地址'))
                data=bytearray()
                last=-1
                while len(data)<=limit:
                    block=response.read1(min(128*1024,limit+1-len(data)))
                    if not block:break
                    data.extend(block)
                    if release and progress:
                        percent=min(100,len(data)*100//limit)
                        if percent!=last:
                            progress(tr('正在下载 ')+release+'  ·  '+str(percent)+'%')
                            last=percent
                if not data or (release and len(data)<limit):raise OSError(tr('文件不完整'))
                need(len(data)<=limit,tr('更新文件大小异常'))
                return bytes(data)
        except (error.URLError,OSError,HTTPException):pass
    raise ValueError(tr('无法下载 ')+name+tr('，请检查 GitHub 连接后重试'))
def version(v):
    need(re.fullmatch(r'\d{1,5}\.\d{1,5}\.\d{1,5}',v),tr('版本错误'))
    return tuple(map(int,v.split('.')))
def verify(manifest,sig,payload=None):
    try:
        eddsa.new(ECC.import_key(VERIFY_KEY),'rfc8032').verify(manifest,base64.b64decode(sig))
        obj=json.loads(manifest)
        need(obj['app']=='mijian-windows-x64')
        version(obj['version'])
        if payload is not None:
            need(len(payload)==obj['size'] and hashlib.sha256(payload).hexdigest()==obj['sha256'])
        return obj
    except Exception as e:raise ValueError(tr('更新签名或完整性校验失败，已拒绝安装')) from e
def check(base=VERSION,force=False,progress=None):
    require_online()
    manifest=download('version.json',8192,progress)
    if progress:progress(tr('正在获取并验证版本签名…'))
    sig=download('version.sig',256,progress)
    obj=verify(manifest,sig)
    if version(obj['version'])<=version(base):return None
    need(0<obj['size']<=104857600,tr('更新包大小异常'))
    if progress:progress(tr('发现新版 ')+obj['version']+tr('，正在连接下载…'))
    payload=download('MiJian.exe',obj['size'],progress,obj['version'])
    if progress:progress(tr('下载完成，正在校验安装包…'))
    verify(manifest,sig,payload)
    return obj,manifest,sig,payload
def install(item):
    require_online()
    need(getattr(sys,'frozen',False),tr('源码运行时不能自动替换，请使用打包版'))
    obj,m,s,p=item;verify(m,s,p)
    target=Path(sys.executable)
    need(target.name=='MiJian.exe',tr('请使用安装版或将免安装程序恢复为 MiJian.exe 后再更新'))
    need(os.access(target.parent,os.W_OK),tr('请将程序移到可写目录'))
    tmp=Path(tempfile.mkdtemp(prefix='upgrade-',dir=ROOT))
    update=tmp/'MiJian.exe';update.write_bytes(p)
    (tmp/'version.json').write_bytes(m);(tmp/'version.sig').write_bytes(s)
    verify(m,s,update.read_bytes())
    sp.Popen([str(update),'--replace',str(target)],env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'))
def replace(dest):
    require_online()
    binary=Path(sys.executable);folder=binary.parent
    need(folder.parent.resolve()==ROOT.resolve() and folder.name.startswith('upgrade-'))
    payload=binary.read_bytes()
    data=verify((folder/'version.json').read_bytes(),(folder/'version.sig').read_bytes(),payload)
    need(data['version']==VERSION)
    target=Path(dest).resolve()
    need(target.name=='MiJian.exe' and target.is_file() and target!=binary)
    stage=target.with_suffix('.'+os.urandom(6).hex()+'.new')
    with stage.open('xb') as file:file.write(payload)
    for _ in range(120):
        try:os.replace(stage,target);break
        except PermissionError:time.sleep(.25)
    else:raise OSError(tr('程序未退出，请手动下载新版'))
    sp.Popen([str(target),'--updated'],env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'))
