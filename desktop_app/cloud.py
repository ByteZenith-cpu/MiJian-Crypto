"""Opt-in, encrypted Windows snapshots. No network access on import."""
import time, migration, secrets
from message_codec import card, public, encode, decode
from snapshot_codec import Problem, check, fingerprint, wrap, unwrap, dump, crypt
from sync_merge import local_data, merge
from sync_client import URL, request

class LegacyBackup(Problem):
    pass

def sync(st,restore=False,*,upgrade_legacy=False):
    c=st.data['cloud']
    c.pop('history',None)
    c.pop('save_error',None)
    c.get('base',{}).pop('history',None)
    options=[k for k in ('book','groups','identity') if c.get(k)]
    check(options or restore,'请先选择同步内容','Select data to sync')
    marker=fingerprint(["no-history",card(st.me),options,{k:v for k,v in local_data(st,c).items() if k in options}])
    cached=c.get('etag','') if not restore and c.get('marker')==marker else ''
    info=request('get',c,etag=cached,schema=3)
    check(info.get('schema')==3,'同步服务尚未升级，请稍后再试','Sync service needs an upgrade')
    c['limit']=info.get('limit')
    etag=info['etag']
    check(etag or not c.get('etag'),'云端已清空，请重新登录','Cloud cleared. Sign in again')
    legacy=info.get('legacy',False)
    if legacy:
        if not c.get('recovery'):raise LegacyBackup()
        check(upgrade_legacy or restore,'请手动同步一次以升级旧备份','Sync manually to upgrade your backup')
        key=c['recovery']
    elif etag:
        key=info['backupKey']
    else:
        key=secrets.token_hex(32)
    crypto=dict(email=c['email'],recovery=key)
    if etag and 'blob' not in info:
        check(not legacy and cached==etag,'请重新同步','Sync again')
        c.update(last=int(time.time()),size=info['size'])
        return st.data
    remote=unwrap(crypto,info['blob']) if etag else {}
    original=fingerprint(remote)
    remote={k:v for k,v in remote.items() if k in ('owner','book','groups','identity')}
    if restore:
        check('identity' in remote,'没有云端身份备份','No identity backup')
        blob=decode(remote['identity'])
        if not blob.startswith(migration.LOCKED):raise ValueError()
        return blob,key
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
            remote['identity']=encode(migration.encode_backup(st,False,'password',key))
        else:
            old=migration.unpack(decode(remote['identity']),key)
            check(old['current']==st.data['key'],'密钥已变化，请核对','Key changed. Verify first')
    if legacy or fingerprint(remote)!=original:
        info=request('put',c,etag=etag,blob=wrap(crypto,remote),schema=3,backupKey=key)
    c.pop('recovery',None)
    c.update(marker=fingerprint(['no-history',me,options,{k:v for k,v in local_data(st,c).items() if k in options}]),etag=info['etag'],size=info['size'],last=int(time.time()))
    return st.data
