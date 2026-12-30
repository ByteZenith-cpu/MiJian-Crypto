from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock
import core,cloud,migration,secrets,copy

def run():
    with TemporaryDirectory() as folder:
        path=Path(folder)
        a,b,c,d=[core.State(path/name) for name in 'abcd']
        key=secrets.token_hex(32)
        for st in (a,b):
            st.data['cloud']=dict(email='test@example.com',book=True,groups=True,history=True,identity=True)
        a.add('朋友',core.card(c.me),'friend@example.com')
        a.data['groups']={'测试群':dict(name='测试群',gid='a'*32,owner=core.card(a.me),rev=1,cards=[core.card(c.me),core.card(d.me)],limit=5,local=core.card(a.me))}
        a.data['cloud_history']={'test@example.com':{'old':'PRIVATE-TEXT'}}
        bucket={}
        def req(route,config,**data):
            if route=='get':
                r=dict(schema=3,etag=bucket.get('etag',''),size=len(bucket.get('blob','')))
                if 'backupKey' in bucket:r['backupKey']=bucket['backupKey']
                if data['etag']!=r['etag']:r.update(bucket)
                return r
            assert route=='put' and data['etag']==bucket.get('etag','')
            assert data['schema']==3
            bucket.pop('legacy',None)
            bucket.update(blob=data['blob'],etag=secrets.token_hex(16),backupKey=data['backupKey'])
            return dict(etag=bucket['etag'],size=len(data['blob']))
        with patch.object(cloud,'request',req):
            cloud.sync(a)
            assert a.data['key'] not in bucket['blob'] and 'friend' not in bucket['blob']
            etag=bucket['etag']
            cloud.sync(a)
            assert bucket['etag']==etag
            try:cloud.sync(b)
            except cloud.Problem:pass
            else:raise AssertionError('different identity')
            assert 'recovery' not in a.data['cloud'] and 'recovery' not in b.data['cloud']
            plan=migration.ImportPlan(b,*cloud.sync(b,True))
            plan.commit(b)
            cloud.sync(b)
            assert b.book==a.book and b.data['groups']==a.data['groups']
            assert 'cloud_history' not in b.data
            crypto=dict(email=a.data['cloud']['email'],recovery=bucket['backupKey'])
            snapshot=cloud.unwrap(crypto,bucket['blob'])
            assert set(snapshot)=={'book','groups','identity','owner'}
            assert 'PRIVATE-TEXT' not in str(snapshot)
            snapshot['groups']=a.data['groups']
            snapshot['history']={'old':'PRIVATE-TEXT'}
            bucket.update(blob=cloud.wrap(crypto,snapshot),etag='old-client')
            bucket.pop('backupKey')
            bucket['legacy']=True
            before=copy.deepcopy(bucket)
            # The worker receives a complete account snapshot, with the email under cloud.
            import account
            from types import SimpleNamespace
            ui=SimpleNamespace(locked=False,st=b,page='',r=Mock())
            channel=Mock()
            channel.poll.return_value=True
            channel.recv.return_value=(False,'legacy_backup')
            context=Mock()
            context.Pipe.return_value=(channel,Mock())
            with patch.object(account.mp,'get_context',return_value=context),patch.object(account.network,'blocked',False):
                account.run(ui)
                ui.r.after.call_args.args[1]()
            assert ui.legacy_email==b.data['cloud']['email']
            assert '导入旧码' in ui.cloud_message

            for bad_key in (None,key):
                if bad_key:b.data['cloud']['recovery']=bad_key
                try:cloud.sync(b,upgrade_legacy=True)
                except cloud.Problem:pass
                else:raise AssertionError('legacy backup overwritten')
                assert bucket==before
            b.data['cloud']['recovery']=crypto['recovery']
            try:cloud.sync(b)
            except cloud.Problem:pass
            else:raise AssertionError('automatic legacy migration')
            cloud.sync(b,upgrade_legacy=True)
            assert 'recovery' not in b.data['cloud']
            assert set(cloud.unwrap(crypto,bucket['blob']))=={'owner','book','groups','identity'}
            assert 'cloud_history' not in b.data
            b.data['groups']['测试群']['rev']=2
            cloud.sync(b)
            cloud.sync(a)
            assert a.data['groups']['测试群']['rev']==2
            a.data['cloud']['groups']=False
            a.data['groups']['测试群']['rev']=3
            cloud.sync(a)
            assert cloud.unwrap(crypto,bucket['blob'])['groups']['测试群']['rev']==2
            b.book.clear()
            cloud.sync(b)
            cloud.sync(a)
            assert not a.book
            for bad in (bucket['blob'][:-6]+'AAAAAA','MJS1.bad'):
                try:cloud.unwrap(crypto,bad)
                except cloud.Problem:continue
                raise AssertionError('tampered snapshot')
            print('PASS two devices, restore, identity mismatch, contacts, group sync without chat backup, deletes, tamper')
if __name__=='__main__':run()
