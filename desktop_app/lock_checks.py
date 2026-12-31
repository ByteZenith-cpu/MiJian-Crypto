"""Windows-only tests. Only temporary identities and fake user consent."""
import tkinter as tk
from unittest.mock import patch,Mock
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
import applock, core, toolbar
from app import App

def run():
    with TemporaryDirectory() as tmp:
        state=core.State(Path(tmp))
        assert 'app_lock' not in state.data
        state.data.update(updates=False,app_lock=applock.create('test-only',True))
        state.save()
        state=core.State(Path(tmp))
        assert applock.matches(state.data['app_lock'],'test-only')
        assert not applock.matches(state.data['app_lock'],'incorrect')
        r=tk.Tk()
        r.withdraw()
        a=App(r,state,True)
        assert a.locked and not hasattr(a,'main')
        g=a.gate
        g.password.insert(0,'wrong')
        g.unlock()
        assert a.locked
        with patch.object(applock,'authenticate',side_effect=lambda w,cb:cb(False)):g.system()
        assert a.locked
        with patch.object(toolbar.d,'foreground',return_value=None):
            bar=SimpleNamespace(point=(0,0),target=None,hide=Mock(),app=a)
            for x,action in [(70,'B'),(120,'C'),(178,'files')]:
                toolbar.Toolbar.press(bar,SimpleNamespace(x=x))
                assert a.locked and g.action==action
                g.cancel()
                assert g.action is None
        a.bindings=Mock()
        a.bindings.missing.return_value=[]
        a.bindings.action.return_value='C'
        a.events.put(('shortcut',101))
        with patch.object(a,'decrypt') as read:
            a.tick()
            assert not read.called and g.action=='C'
            g.password.insert(0,'test-only')
            g.unlock()
            a.tick()
            read.assert_called_once()
        assert not a.locked
        a.settings()
        r.update_idletasks()
        a.offline.set(True)
        a.set_network()
        r.update_idletasks()
        def children(w):
            for b in w.winfo_children():
                yield b
                yield from children(b)
        links=[b for b in children(r) if isinstance(b,tk.Button) and '↗' in b['text']]
        assert len(links)==4 and any('用户协议' in b['text'] for b in links) and all(b['state']=='disabled' for b in links)
        a.events.put(('shortcut',applock.LOCK_SLOT))
        a.events.put(('lock',None))
        with patch.object(applock,'lock') as lock:
            a.tick()
            assert lock.call_count==2
        r.destroy()
        print('PASS lock, password, cancellation, floating buttons, shortcut resume, tray, offline links')
