"""Offline, independent test identities. No actual clipboard or account."""
import tempfile
from pathlib import Path
from core import State,card,code
from group_checks import reject
import groupcard as gc,groupview as gv

def save(st,name,item):
    account=dict(st.data,groups={name:item})
    st._write(account)
    st.data=account

def group(st):
    k,v=next(iter(st.data['groups'].items()))
    return gv.Group(k,tuple(v['cards']),v['limit'],v['gid'],v['rev'])

def run():
    with tempfile.TemporaryDirectory() as tmp:
        a,b,c,d,e,f=[State(Path(tmp)/str(i)) for i in range(6)]
        name='读书会'
        def publish(members):
            token,v=gc.invite(a,name,[card(s.me) for s in members],5,a.data.get('groups',{}).get(name,{}))
            save(a,name,v)
            return token
        def accept(st,t):
            gc.receive(st,t,lambda *args:True)
        first=publish([b,c,d,e])
        for s in [b,c,d,e]:accept(s,first)
        from recipient_scan import target
        for text in ('读书会','读 书 会（5）','读书会 (5)','读书会（4）','读书会 ( １２ )'):
            assert target(text,b)[0]==name
            assert target(text,b)[1]==group(b)
        for text in ('读书…','读书会\n其他'):
            assert target(text,b)[1] is None
        a.book[name]=dict(card=card(b.me),email='group@example.org')
        assert target(name,a)[1] is None
        assert target('GROUP@example.org',a)[1]==name
        a.book['小周']=a.book.pop(name)
        assert target('小 周',a)[1]=='小周'
        a.book.clear()
        print('PASS OCR group, count, ambiguous personal name, email, remark')
        old=gv.encrypt(b,group(b),'old')
        stale=group(c)
        v2=publish([b,c,d])
        v3=publish([b,c,d,f])
        v4=publish([b,c,d,f])
        future=gv.encrypt(a,group(a),'latest')
        assert gv.open_message(c,future)[2] is None
        reject(lambda:gv.encrypt(c,stale,'blocked'))
        for s in [b,c,d,f]:
            accept(s,v4)
            assert group(s).rev==4
        reject(lambda:accept(e,v4))
        reject(lambda:gv.encrypt(c,stale,'stale'))
        accept(c,v2)
        assert group(c).rev==4
        reply=gv.open_message(c,old)[2]
        assert reply.rev==4 and card(e.me) not in reply.others
        token=gv.encrypt(c,reply,'new')
        for st in [a,b,c,d,f]:assert gv.open_message(st,token)[1]=='new'
        reject(lambda:gv.open_message(e,token))
        for retain,person in [(True,b),(False,d)]:
            if person==d:accept(d,update)
            old_card=card(person.me)
            gid=group(a).gid
            a.commit(dict(a.data,group_aliases={gid:{old_card:'小周'}}))
            person.rotate(keep_old=retain)
            req=gc.request_change(person,next(iter(person.data['groups'].values())))
            assert req.startswith(gc.CHANGE_TEXT)
            reject(lambda:gc.inspect_request(f,req))
            inspection=gc.inspect_request(a,req)
            assert inspection[-1]==retain
            update=gc.approve_change(a,inspection)
            assert a.data['group_aliases'][gid]=={card(person.me):'小周'}
            assert old_card not in group(a).others
            reject(lambda:gc.inspect_request(a,req))
            reject(lambda:gc.approve_change(a,inspection))
            accept(person,update)
            assert gv.open_message(a,gv.encrypt(person,group(person),'ok'))[1]=='ok'
        accept(c,update)
        assert group(c).rev==6
        assert sorted(group(c).others)==sorted(card(s.me) for s in (a,b,d,f))
        fake,_=gc.invite(f,name,[card(c.me),card(b.me)],5,{'gid':group(c).gid,'rev':8})
        reject(lambda:accept(c,fake))
        print('PASS full V1 to V4, removed member, latest reply, old/new proof, lost key, replay, owner pinning')
