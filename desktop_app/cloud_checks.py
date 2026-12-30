from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import core,cloud,migration,secrets,copy

def run():
    with TemporaryDirectory() as folder:
        path=Path(folder)
        a,b,c,d=[core.State(path/name) for name in 'abcd']
        key=secrets.token_hex(32)
        for st in (a,b):
            st.data['cloud']=dict(email='test@example.com',book=True,groups=True,history=True,identity=True,recovery=key)
        a.add('朋友',core.card(c.me),'friend@example.com')
        a.data['groups']={'测试群':dict(name='测试群',gid='a'*32,owner=core.card(a.me),rev=1,cards=[core.card(c.me),core.card(d.me)],limit=5,local=core.card(a.me))}
        a.data['cloud_history']={'test@example.com':{'old':'PRIVATE-TEXT'}}
        bucket={}
        def req(route,config,**data):
            if route=='get':
                r=dict(etag=bucket.get('etag',''),size=len(bucket.get('blob','')))
                if data['etag']!=r['etag']:r.update(bucket)
                return r
            assert route=='put' and data['etag']==bucket.get('etag','')
            bucket.update(blob=data['blob'],etag=secrets.token_hex(16))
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
            plan=migration.ImportPlan(b,cloud.sync(b,True),key)
            plan.commit(b)
            cloud.sync(b)
            assert b.book==a.book and b.data['groups']==a.data['groups']
            assert 'cloud_history' not in b.data
            snapshot=cloud.unwrap(a.data['cloud'],bucket['blob'])
            assert set(snapshot)=={'book','groups','identity','owner'}
            assert 'PRIVATE-TEXT' not in str(snapshot)
            snapshot['groups']=a.data['groups']
            snapshot['history']={'old':'PRIVATE-TEXT'}
            bucket.update(blob=cloud.wrap(a.data['cloud'],snapshot),etag='old-client')
            cloud.sync(b)
            assert set(cloud.unwrap(b.data['cloud'],bucket['blob']))=={'owner','book','groups','identity'}
            assert 'cloud_history' not in b.data
            b.data['groups']['测试群']['rev']=2
            cloud.sync(b)
            cloud.sync(a)
            assert a.data['groups']['测试群']['rev']==2
            a.data['cloud']['groups']=False
            a.data['groups']['测试群']['rev']=3
            cloud.sync(a)
            assert cloud.unwrap(a.data['cloud'],bucket['blob'])['groups']['测试群']['rev']==2
            b.book.clear()
            cloud.sync(b)
            cloud.sync(a)
            assert not a.book
            for bad in (bucket['blob'][:-6]+'AAAAAA','MJS1.bad'):
                try:cloud.unwrap(a.data['cloud'],bad)
                except cloud.Problem:continue
                raise AssertionError('tampered snapshot')
            print('PASS two devices, restore, identity mismatch, contacts, group sync without chat backup, deletes, tamper')
if __name__=='__main__':run()
