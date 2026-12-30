"""Exercise private replies with disposable identities and a simulated clipboard."""
from pathlib import Path
import tempfile
import tkinter as tk
from unittest.mock import patch
from app import App
from core import State, card, seal, cipher, encode
from group_checks import button, children, reject


def run():
    with tempfile.TemporaryDirectory() as tmp:
        me, a, b, stranger = [State(Path(tmp)/name) for name in ('me','a','b','stranger')]
        me.add('小林', card(a.me))
        me.add('小周', card(b.me))
        me.book['小林']['verified'] = True
        root = tk.Tk()
        root.withdraw()
        app = App(root, me, True)
        sent = []
        app.copy = sent.append
        app.clipboard_matches = lambda value: value == sent[-1]

        def read_from(peer, caption):
            app.decrypt(seal('你好', card(me.me), peer.me))
            root.update()
            anchor = app.popup.anchor
            left = app.popup.winfo_rootx()
            with patch('inputbar.d.input_anchor', side_effect=AssertionError('Reply used the pointer position')):
                button(app.popup, caption).invoke()
                root.update()
            return anchor, left

        try:
            anchor, left = read_from(a, '回复 小林')
            bar = app.writer.input_bar
            assert bar.win.anchor == anchor and bar.win.winfo_rootx() == left
            assert bar.token == card(a.me) and me.book['小林']['verified']
            draft = '原来的草稿\n第二行'
            bar.draft.insert('1.0', draft)
            with patch('tkinter.messagebox.askyesno', return_value=False) as prompt:
                read_from(b, '回复 小周')
                prompt.assert_called_once()
            assert bar.win.anchor == anchor and bar.win.winfo_rootx() == left
            assert bar.token == card(a.me) and bar.draft.get('1.0','end-1c') == draft
            with patch('tkinter.messagebox.askyesno', return_value=True):
                read_from(b, '回复 小周')
            assert bar.token == card(b.me) and bar.draft.get('1.0','end-1c') == draft
            assert not sent
            bar.send()
            assert b.decrypt(sent[-1])[1] == draft
            reject(lambda: a.decrypt(sent[-1]))
            read_from(stranger, '添加联系人并回复')
            button(root.grab_current(), '取消').invoke()
            assert not app.writer and not me.contact_name(card(stranger.me))
            anchor, _ = read_from(stranger, '添加联系人并回复')
            dialog = root.grab_current()
            fields = [w for w in children(dialog) if isinstance(w, tk.Text)]
            assert fields[1]['state'] == 'disabled'
            assert fields[1].get('1.0','end-1c') == card(stranger.me)
            fields[0].insert('1.0','小林')
            button(dialog, '保存并回复').invoke()
            assert dialog.winfo_exists() and not app.writer
            assert me.book['小林']['card'] == card(a.me)
            fields[0].delete('1.0','end')
            fields[0].insert('1.0','小陈')
            button(dialog, '保存并回复').invoke()
            assert app.writer.anchor == anchor
            assert app.writer.input_bar.token == card(stranger.me)
            assert not me.book['小陈']['verified']
            assert State(me.path.parent).contact_name(card(stranger.me)) == '小陈'
            app.writer.input_bar.cancel()
            from bar_drag import Fixed
            me.commit(dict(me.data, writer_position=[120, 100]))
            with patch('inputbar.d.area_at', return_value=(0,0,1920,1080)):
                read_from(a, '回复 小林')
                assert isinstance(app.writer.anchor, Fixed)
                assert (app.writer.winfo_rootx(), app.writer.winfo_rooty()) == (120,100)
                app.writer.placement.menu.invoke(0)
                assert 'writer_position' not in me.data
                app.writer.input_bar.cancel()
            old = seal('旧信', card(me.me), a.me)
            me.rotate(keep_old=True)
            app.decrypt(old)
            with patch('tkinter.messagebox.askyesno', return_value=False) as prompt:
                button(app.popup,'回复 小林').invoke()
                prompt.assert_called_once()
            assert not app.writer
            keyboard = cipher(me.me.public_key(), None, 'MJK1.')
            anonymous = 'MJK1.' + encode(keyboard.enc + keyboard.seal(b'hello'))
            for token in (anonymous, seal('试读', card(me.me), me.me)):
                app.decrypt(token)
                assert not any(isinstance(w,tk.Button) and '回复' in w['text'] for w in children(app.popup))
        finally:
            root.destroy()
        print('PASS private reply, draft preservation, recipient confirmation, contact save and cancellation, old key, self')
