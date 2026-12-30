from pathlib import Path
import tempfile,tkinter as tk
from unittest.mock import patch
from types import SimpleNamespace
import core,groupview,groupmail
from app import App

def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('unexpected success')

def children(parent):
    for w in parent.winfo_children():
        yield w
        yield from children(w)
def button(parent,title):
    return next(b for b in children(parent) if isinstance(b,(tk.Button,tk.Radiobutton)) and b['text']==title)

def run():
    with tempfile.TemporaryDirectory() as tmp:
        states=[core.State(Path(tmp)/str(i)) for i in range(11)]
        a,b,*_=states
        for n,s in enumerate(states[1:10]):a.add('群友'+str(n+1),core.card(s.me))
        cards=tuple(core.card(s.me) for s in states[1:10])
        from message_limits import capacity
        for budget in (2048,4096):
            for n in (0,3,5,10):
                body='x'*capacity(budget,n)
                if n:
                    token=groupmail.seal_group(body,cards[:n-1],a.me,10,meta=bytes(56))
                else:token=core.seal(body,cards[0],a.me)
                assert budget-4<len(token)<=budget and core.read(token,b.me)[0]==body
        print('PASS encoded size boundaries')
        for count,cap in ((3,5),(5,5),(6,10),(10,10)):
            body='群'*400
            token=groupmail.seal_group(body,cards[:count-1],a.me,cap)
            assert len(token)<=3300
            for person in states[:count]:
                assert person.decrypt(token)[1]==body
            reject(lambda:states[count].decrypt(token))
            _,text,roster=groupview.open_message(b,token)
            assert len(roster.others)==count-1 and roster.limit==cap
            reply=groupview.encrypt(b,roster,'收到！')
            for person in states[:count]:assert person.decrypt(reply)[1]=='收到！'
            reject(lambda:states[count].decrypt(reply))
            raw=bytearray(core.decode(token[5:]))
            for pos in (0,32,33,len(raw)//2,-33,-1):
                edited=raw.copy();edited[pos]^=1
                reject(lambda:a.decrypt('MJG1.'+core.encode(edited)))
        for bad in (cards[:1],cards[:5],cards[:1]*2,(cards[0],core.card(a.me))):
            reject(lambda:groupmail.seal_group('a',bad,a.me))
        import groupcard
        for limit in (5,10):
            label='读书会'+str(limit)
            invite,item=groupcard.invite(a,label,cards[:limit-1],limit,{})
            for person in states[1:limit]:
                before=person.book.copy()
                groupcard.receive(person,invite,lambda *x:False)
                groupcard.receive(person,invite,lambda *x:False)
                after=core.State(person.path.parent)
                assert after.book==before and len(after.data['groups'][label]['cards'])==limit-1
            reject(lambda:groupcard.receive(states[-1],invite,lambda *x:True))
            reject(lambda:groupcard.receive(b,invite[:-5]+'AAAAA',lambda *x:True))
            newer,_=groupcard.invite(a,label,cards[:2],limit,item)
            groupcard.receive(b,newer,lambda *x:False)
            assert b.data['groups'][label]['rev']==1
            groupcard.receive(b,newer,lambda *x:True)
            groupcard.receive(b,invite,lambda *x:True)
            assert b.data['groups'][label]['rev']==2
        b.rotate(keep_old=True)
        assert groupview.open_message(b,token)[2] is None
        r=tk.Tk();r.withdraw()
        app=App(r,a,True)
        app.group_contacts();r.update_idletasks()
        app.groups();r.update_idletasks()
        w=next(x for x in r.winfo_children() if isinstance(x,tk.Toplevel))
        button(w,'最多 10 人').invoke()
        for i in range(9):
            next(x for x in children(w) if isinstance(x,tk.Button) and x['text'].startswith('＋  群友')).invoke()
        button(w,'最多 5 人').invoke()
        assert button(w,'新建')['state']=='disabled'
        button(w,'最多 10 人').invoke()
        box=next(x for x in children(w) if x.winfo_class()=='TEntry')
        box.insert(0,'项目小组')
        with patch.object(groupcard,'show'):
            button(w,'新建').invoke()
        assert len(core.State(a.path.parent).data['groups']['项目小组']['cards'])==9
        r.update_idletasks()
        chosen=[]
        groupview.pick(app,chosen.append,True)
        r.update()
        picker=r.grab_current()
        button(picker,'选择').invoke()
        assert chosen[0].name=='项目小组' and len(chosen[0].others)==9
        button(app.main,'写群信').invoke()
        bar=app.writer.input_bar
        from bar_drag import Fixed
        from app_platform import d
        handle=next(x for x in children(bar.win) if isinstance(x,tk.Label) and x['text']=='密笺')
        r.update()
        with patch.object(d,'area_at',return_value=(0,0,1920,1080)):
            handle.event_generate('<ButtonPress-1>',x=20,y=10,rootx=bar.win.winfo_rootx()+20,rooty=bar.win.winfo_rooty()+10)
            handle.event_generate('<B1-Motion>',x=20,y=10,rootx=220,rooty=160)
            handle.event_generate('<ButtonRelease-1>',x=20,y=10,rootx=220,rooty=160)
            r.update()
            assert isinstance(bar.win.anchor,Fixed)
            assert core.State(a.path.parent).data['writer_position']==[200,150]
            bar.draft.insert('1.0','测试群信')
            bar.resize()
            assert (bar.win.winfo_rootx(),bar.win.winfo_rooty())==(200,150)
        bar.validate()
        app.copy=lambda s:None
        with patch.object(app,'clipboard_matches',return_value=True):
            bar.send()
        assert a.decrypt(bar.output.token)[1]=='测试群信'
        import inputbar
        a.data.update(read_seconds=0,message_font=30)
        popup=inputbar.read_bar(app,'测试','长信'*500,None)
        r.after(100,r.quit)
        r.mainloop()
        reader=next(x for x in children(popup) if isinstance(x,tk.Text))
        assert int(reader['height'])>2 and reader.yview()[1]<1
        reader.yview_moveto(1)
        assert reader.yview()[1]==1
        popup.destroy()
        app.decrypt(bar.output.token)
        with patch.object(d,'area_at',return_value=(0,0,1920,1080)):
            button(app.popup,'回复全群').invoke()
            r.update()
            assert app.writer.anchor.point==(200,150)
            app.writer.placement.reset()
            assert 'writer_position' not in a.data
        assert Fixed((-1200,950),(-1280,0,0,1024)).position(600,200)==(-1200,824)
        r.update_idletasks()
        r.destroy()
        print('PASS MJG1, 3/5/6/10 members, reply-all, outsiders, tamper, limits, history, GUI')
