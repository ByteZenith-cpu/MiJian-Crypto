"""Opt-in, encrypted Windows snapshots. No network access on import."""
import hashlib,json,os,time,base64
from urllib.request import Request,build_opener
from urllib.error import HTTPError
from Crypto.Cipher import AES
from keyshare import NoRedirect,lang
from core import card,code,public,contact_email,encode,decode,norm
import migration,network

URL='https://sync.mijian.fun/'
class Problem(Exception):pass

def check(ok,zh,en):
    if not ok:raise Problem(lang(zh,en))

def request(path,c,**data):
    check(not network.blocked,'已禁止联网','Offline')
    from version import VERSION
    headers={'Content-Type':'application/json','User-Agent':'MiJian-Windows/'+VERSION,'Accept':'application/json'}
    if c.get('token'):headers['Authorization']='Bearer '+c['token']
    req=Request(URL+path,json.dumps(dict(email=c['email'],**data)).encode(),headers)
    try:
        with build_opener(NoRedirect()).open(req,timeout=15) as r:
            return json.load(r)
    except HTTPError as e:
        try:reason=json.loads(e.read(1024)).get('error')
        except Exception:reason=None
        if e.code==403 and reason!='code':
            raise Problem(lang('服务拒绝访问（403），请检查网络及 Cloudflare 规则','Access denied (403). Check network and Cloudflare rules')) from None
        errors={401:('登录过期，请重新登录','Session expired. Sign in again'),
                403:('验证码无效或过期','Invalid or expired code'),
                409:('其他设备刚刚更新，请一分钟后重试','Conflict. Retry in one minute'),
                429:('请求过于频繁，请稍后再试','Rate limited. Please wait'),
                507:('共享空间已满，请联系管理员','Shared storage full. Contact administrator'),
                413:('超过云端容量，原备份与本地记录均已保留','Cloud quota exceeded. Local data and prior backup retained.')}
        raise Problem(lang(*errors.get(e.code,('服务不可用，请检查部署和邮箱','Check service deployment and email')))) from None

def dump(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
def fingerprint(x):return hashlib.sha256(dump(x)).hexdigest()
def crypt(c,nonce):
    cipher=AES.new(bytes.fromhex(c['recovery']),AES.MODE_GCM,nonce=nonce)
    cipher.update(('MJS1.'+c['email']).encode())
    return cipher

def wrap(c,data):
    nonce=os.urandom(12)
    body,tag=crypt(c,nonce).encrypt_and_digest(dump(data))
    result='MJS1.'+encode(nonce+body+tag)
    return result

def unwrap(c,blob):
    try:
        if not blob.startswith('MJS1.'):raise ValueError()
        raw=base64.b64decode(blob[5:],validate=True)
        return json.loads(crypt(c,raw[:12]).decrypt_and_verify(raw[12:-16],raw[-16:]))
    except Exception:raise Problem(lang('恢复码不匹配或备份损坏，未覆盖数据','Wrong recovery key or damaged backup')) from None

def local_data(st,c):
    return dict(groups=st.data.get('groups',{}),book={n:dict(card=v['card'],email=v.get('email','')) for n,v in st.book.items()})

def merge(local,remote,base,kind):
    result={}
    for name in sorted(local.keys()|remote.keys()):
        a,b=local.get(name),remote.get(name)
        old=base.get(name)
        if a==b:value=a
        elif kind=='groups' and a and b:
            check(a['gid']==b['gid'] and a['owner']==b['owner'],'同名群冲突，请核对名单','Group name conflict')
            value,prior=sorted((a,b),key=lambda g:g['rev'],reverse=True)
            if value['rev']==prior['rev']:
                check(sorted(a['cards'])==sorted(b['cards']) and a['limit']==b['limit'] and a['name']==b['name'],'同版群名单冲突，请联系群主','Conflicting group roster')
                value=dict(value)
                for field in ('pending','known_rev'):
                    if field in prior:value[field]=max(value.get(field,0),prior[field])
            else:
                check(value['rev']>=max(prior.get('pending',0),prior.get('known_rev',0)),'请先读取群主最新名单','Read the latest roster first')
        elif old==fingerprint(a) or (not old and not a):value=b
        elif old==fingerprint(b) or (not old and not b):value=a
        else:raise Problem(lang('两台设备有冲突，请先核对：','Conflicting changes: ')+name[:48])
        if value is not None:
            if kind=='book':
                check(not a or a['card']==value['card'],'联系人公钥有变化，请手动核对','Contact key changed. Verify manually')
                if not (norm(name)==name and 0<len(name)<=48 and name.isprintable() and card(public(value['card']))==value['card']):raise ValueError()
                contact_email(value.get('email',''))
            result[name]=value
    return result

def sync(st,restore=False):
    c=st.data['cloud']
    c.pop('history',None)
    c.pop('save_error',None)
    c.get('base',{}).pop('history',None)
    options=[k for k in ('book','groups','identity') if c.get(k)]
    check(options or restore,'请先选择同步内容','Select data to sync')
    check(c.get('recovery'),'请先设置恢复码','Set recovery key first')
    marker=fingerprint(["no-history",card(st.me),options,{k:v for k,v in local_data(st,c).items() if k in options},c['recovery']])
    info=request('get',c,etag=c.get('etag','') if not restore and c.get('marker')==marker else '')
    c['limit']=info.get('limit')
    if info['etag'] and 'blob' not in info:
        c.update(last=int(time.time()),size=info['size'])
        return st.data
    etag=info['etag']
    check(etag or not c.get('etag'),'云端已清空，请重新登录','Cloud cleared. Sign in again')
    remote=unwrap(c,info['blob']) if etag else {}
    original=fingerprint(remote)
    remote={k:v for k,v in remote.items() if k in ('owner','book','groups','identity')}
    if restore:
        check('identity' in remote,'没有云端身份备份','No identity backup')
        blob=decode(remote['identity'])
        if not blob.startswith(migration.LOCKED):raise ValueError()
        return blob
    me=card(st.me)
    check(remote.get('owner',me)==me,'身份不同，请先恢复云端身份或导入原密钥','Different identity. Restore cloud identity or import the original keys')
    remote['owner']=me
    base=c.setdefault('base',{})
    for k,v in local_data(st,c).items():
        if k not in options:continue
        changes=merge(v,remote.get(k,{}),base.get(k,{}),k)
        if k=='book':
            cards=[f['card'] for f in changes.values()]
            check(me not in cards and len(set(cards))==len(cards),'联系人重复，请先合并','Duplicate contacts')
            st.data['book']=st.book={n:dict(f,verified=st.book.get(n,{}).get('verified',False)) for n,f in changes.items()}
        if k=='groups':
            check(len(changes)<=200 and len({g['gid'] for g in changes.values()})==len(changes),'群名单冲突，请先核对','Check duplicate group IDs')
            for g in changes.values():
                check(g.get('local')==me,'请先完成群换钥','Complete the group key change first')
                if g['limit'] not in (5,10) or not 2<=len(g['cards'])<g['limit'] or len(set(g['cards']))!=len(g['cards']) or me in g['cards']:raise ValueError()
                for token in g['cards']:public(token)
            st.data[k]=changes
        remote[k]=changes
        base[k]={name:fingerprint(value) for name,value in changes.items()}
    if 'identity' in options:
        if 'identity' not in remote:
            remote['identity']=encode(migration.encode_backup(st,False,'password',c['recovery']))
        else:
            old=migration.unpack(decode(remote['identity']),c['recovery'])
            check(old['current']==st.data['key'],'密钥已变化，请核对','Key changed. Verify first')
    if fingerprint(remote)!=original:
        info=request('put',c,etag=etag,blob=wrap(c,remote),schema=2)
    c.update(marker=fingerprint(['no-history',me,options,{k:v for k,v in local_data(st,c).items() if k in options},c['recovery']]),etag=info['etag'],size=info['size'],last=int(time.time()))
    return st.data
