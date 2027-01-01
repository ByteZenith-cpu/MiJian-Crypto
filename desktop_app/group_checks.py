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

def copy_controls(popup):
    from i18n import lang
    btn = button(popup, lang('复制正文', 'Copy text'))
    status = next(w for w in children(btn.master) if isinstance(w, tk.Label))
    return btn, status

class SimClipboard:
    """Simulate Win32 CF_UNICODETEXT with Tk's LF->CRLF conversion."""
    def __init__(self):
        self.writes = []
        self.data = ''
        self.copy_error = None
        self.read_error = None
        self.override = None
    def copy(self, text):
        if self.copy_error: raise self.copy_error
        self.writes.append(text)
        self.data = text.replace('\n', '\r\n') + '\0'
    def read(self, limit=4096, *, strip=True):
        if self.read_error: raise self.read_error
        raw = self.override if self.override is not None else self.data
        if len(raw.encode('utf-16-le')) > 2 * (limit + 8): return ''
        value = raw.partition('\0')[0]
        return value.strip() if strip else value

def copy_body_checks(app, a, b, cards, r):
    """Read-bar copy button: long/scrolled text, failures, languages, group decrypt and real clipboard."""
    import inputbar, i18n, groupmail
    from app_platform import d
    sim = SimClipboard()
    saved_copy, saved_lang = app.copy, i18n.language
    with patch.object(inputbar.d, 'clipboard', side_effect=sim.read):
        try:
            app.copy = sim.copy
            long_body = ('  开头  \n\n中文 English 123 ☕️🧪\n' * 220) + '  末尾行 \n'
            assert len(long_body) > 4096
            a.data.update(read_seconds=0, message_font=30)
            popup = inputbar.read_bar(app, '很长的发件人名称' * 8, long_body, None)
            r.after(100, r.quit)
            r.mainloop()
            btn, status = copy_controls(popup)
            assert status['text'] == '' and not sim.writes
            reader = next(w for w in children(popup) if isinstance(w, tk.Text))
            assert int(reader['height']) > 2 and reader.yview()[1] < 1
            reader.yview_moveto(1)
            reader.tag_add('sel', '1.5', '1.20')
            r.update()
            assert reader.yview()[1] == 1 and reader.tag_ranges('sel')
            btn.invoke()
            assert status['text'] == '已复制' and sim.writes == [long_body]
            assert sim.read(65536, strip=False).replace('\r\n', '\n') == long_body
            btn.invoke()
            assert sim.writes == [long_body, long_body] and status['text'] == '已复制'
            assert popup.winfo_exists() and reader.get('1.0', 'end-1c') == long_body
            assert status.winfo_reqwidth() + btn.winfo_reqwidth() + 20 <= popup.winfo_reqwidth()

            for error in (tk.TclError('simulated clipboard lock'), RuntimeError('simulated write error')):
                sim.copy_error = error
                before = len(sim.writes)
                btn.invoke()
                assert status['text'] == '未确认复制成功，请重试' and len(sim.writes) == before
                assert popup.winfo_exists()
                sim.copy_error = None
                btn.invoke()
                assert status['text'] == '已复制' and len(sim.writes) == before + 1
            sim.read_error = OSError('simulated read failure')
            before = len(sim.writes)
            btn.invoke()
            assert status['text'] == '未确认复制成功，请重试' and len(sim.writes) == before + 1
            sim.read_error = None
            sim.override = '其他内容'
            btn.invoke()
            assert status['text'] == '未确认复制成功，请重试'
            sim.override = None
            btn.invoke()
            assert status['text'] == '已复制'
            popup.destroy()
            sim.writes.clear()

            i18n.set_language('en')
            popup = inputbar.read_bar(app, 'Long sender name ' * 8, '  line one\n\nline two \n', None)
            r.update()
            btn, status = copy_controls(popup)
            assert btn['text'] == 'Copy text' and status['text'] == '' and not sim.writes
            btn.invoke()
            assert status['text'] == 'Copied' and sim.writes == ['  line one\n\nline two \n']
            sim.copy_error = tk.TclError('locked')
            btn.invoke()
            assert status['text'] == 'Copy not confirmed. Try again.'
            sim.copy_error = None
            btn.invoke()
            assert status['text'] == 'Copied'
            popup.destroy()
            i18n.set_language('zh')

            # Group message through the real decrypt entry, with a reply-all action.
            sim.writes.clear()
            import group_session
            group_body = '  群信测试 ☕️\n\n第二行 English  \n'
            item = a.data['groups']['项目小组']
            roster = group_session.Group('项目小组', tuple(item['cards']), item['limit'], item['gid'], item['rev'])
            app.decrypt(group_session.encrypt(a, roster, group_body))
            r.update()
            assert sim.writes == []
            popup = app.popup
            btn, status = copy_controls(popup)
            assert button(popup, '回复全群')
            btn.invoke()
            assert sim.writes == [group_body] and status['text'] == '已复制'
            assert popup.winfo_exists()
            anchor = popup.anchor
            with patch('inputbar.d.input_anchor', side_effect=AssertionError('reply used pointer')):
                button(popup, '回复全群').invoke()
                r.update()
            assert app.writer and app.writer.anchor == anchor
            app.writer.input_bar.cancel()
            # Group message without a usable roster: copy button still present, no reply-all.
            sim.writes.clear()
            no_group_body = '  无回复对象  \n第二行\n'
            app.decrypt(groupmail.seal_group(no_group_body, [core.card(a.me), cards[2]], b.me, 5))
            r.update()
            btn, status = copy_controls(app.popup)
            assert not any(isinstance(w, tk.Button) and w['text'] == '回复全群' for w in children(app.popup))
            btn.invoke()
            assert sim.writes == [no_group_body] and status['text'] == '已复制'
            # Invalid ciphertext: warning instead of a reader.
            app.popup.destroy()
            app.popup = None
            with patch('tkinter.messagebox.showwarning'):
                app.decrypt('MJA1.BAD')
            r.update()
            assert app.popup is None
            assert sim.writes == [no_group_body]
        finally:
            i18n.set_language('zh')
            app.copy = saved_copy

    # Real Windows clipboard and paste round-trip with synthetic text.
    import desktop
    app.copy = lambda value: App.copy(app, value)
    real_body = '  中文首行\n\n第二行 English ☕️\n尾行  \n'
    limit = max(65536, len(real_body.encode('utf-16-le')) // 2 + real_body.count('\n') + 8)
    try:
        app.decrypt(core.seal(real_body, core.card(a.me), b.me))
        r.update()
        btn, status = copy_controls(app.popup)
        assert status['text'] == ''
        btn.invoke()
        assert status['text'] == '已复制'
        assert desktop.clipboard().replace('\r\n', '\n') == real_body.strip()
        assert desktop.clipboard(limit, strip=False).replace('\r\n', '\n') == real_body
        r.deiconify()
        probe = tk.Text(r)
        probe.pack()
        probe.focus_force()
        r.update()
        probe.event_generate('<<Paste>>')
        r.update()
        assert probe.get('1.0', 'end-1c') == real_body
        probe.destroy()
        r.withdraw()
        # Existing strip default remains unchanged.
        assert desktop.clipboard(limit).replace('\r\n', '\n') == real_body.strip()
    finally:
        app.copy = saved_copy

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
        copy_body_checks(app, a, b, cards, r)
        r.update_idletasks()
        r.destroy()
        print('PASS MJG1, 3/5/6/10 members, reply-all, outsiders, tamper, limits, history, GUI')
