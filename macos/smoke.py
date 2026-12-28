import sys, tempfile, tkinter as tk,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import App
import core,qrshare,notes,migration,keyshare
assert sys.platform=='darwin' and os.getenv('GITHUB_ACTIONS')=='true'
import mac_store
mac_store.account=b'isolated-source-test'
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    a,b=core.State(root/'a'),core.State(root/'b')
    token=core.card(b.me)
    a.add('小明',token,'lin@example.com')
    assert core.State(root/'a').book==a.book
    message='Mac 与 Windows ☕️'
    assert core.read(core.seal(message,token,a.me),b.me)[0]==message
    p='mijian testing password'
    assert notes.unlock(notes.lock(message,p,p),p)==message
    qrshare.export(root/'test.png',token)
    assert qrshare.read_file(root/'test.png')==token
    blob,pin=migration.pack(a,True)
    assert migration.unpack(blob,pin)['current']==a.data['key']
    r=tk.Tk()
    errors=[]
    def report(*args):
        import traceback
        traceback.print_exception(*args)
        errors.append(args)
    r.report_callback_exception=report
    app=App(r,a)
    for f in [app.home,app.contacts,app.mycard,app.settings,app.home]:
        f();r.update()
    app.compose('小明');r.update();app.writer.input_bar.close()
    app.demo();r.update()
    app.close()
    assert not errors
    print('PASS Keychain, contacts, messaging, notes, QR, migration, menu, shortcuts and Tk')
