"""Exercise private replies with disposable identities and a simulated clipboard."""
from pathlib import Path
import tempfile
import tkinter as tk
from unittest.mock import patch
from app import App
from core import State, card, seal, cipher, encode
from group_checks import button, children, reject, copy_controls, SimClipboard


def run():
    """Keep the synthetic pointer near the work-area centre for deterministic bar placement."""
    import ctypes as c, ctypes.wintypes as w
    from app_platform import d as platform_d
    point = w.POINT()
    platform_d.u.GetCursorPos(c.byref(point))
    platform_d.u.SetCursorPos(700, 500)
    try:
        _run()
    finally:
        platform_d.u.SetCursorPos(point.x, point.y)


def _run():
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
            copy_body_checks(app, me, a, root)
        finally:
            root.destroy()
        print('PASS private reply, draft preservation, recipient confirmation, contact save and cancellation, old key, self, copy body')


def copy_body_checks(app, me, a, root):
    """Private read-bar copy button across decrypt paths, keyboard/close/timer/lock and reply."""
    import inputbar, desktop, desktop_events
    sim = SimClipboard()
    saved_copy = app.copy
    with patch.object(inputbar.d, 'clipboard', side_effect=sim.read):
        try:
            app.copy = sim.copy
            me.commit(dict(me.data, read_seconds=0, message_font=19, auto=False))
            bodies = [
                '  中文开头 \n\nEnglish mixed ☕️🧪  \n',
                '  leading  \nline2\n\nlast line  ',
                'A' * 900 + '\n' + '密' * 600 + ' ☕️\n',
            ]
            total = 0
            for body in bodies:
                token = seal(body, card(me.me), a.me)
                assert len(token) <= 4096
                app.decrypt(token)
                root.update()
                btn, status = copy_controls(app.popup)
                assert status['text'] == '' and len(sim.writes) == total
                reader = next(w for w in children(app.popup) if isinstance(w, tk.Text))
                reader.tag_add('sel', '1.0', 'end-1c')
                desktop_events.copy(app, 'sentinel')
                before = desktop.clipboard(65536, strip=False)
                reader.event_generate('<<Copy>>')
                root.update()
                assert desktop.clipboard(65536, strip=False) == before
                assert len(sim.writes) == total
                btn.invoke()
                total += 1
                assert len(sim.writes) == total and sim.writes[-1] == body
                assert status['text'] == '已复制'
                assert sim.read(65536, strip=False).replace('\r\n', '\n') == body
                btn.invoke()
                total += 1
                assert len(sim.writes) == total and status['text'] == '已复制'
                assert button(app.popup, '回复 小林')
                app.popup.destroy()

            # No reply target ("to self"): copy button still present.
            self_body = '  给自己 ☕️\n\n第二行  '
            app.decrypt(seal(self_body, card(me.me), me.me))
            root.update()
            btn, status = copy_controls(app.popup)
            assert not any(isinstance(w, tk.Button) and '回复' in w['text'] for w in children(app.popup))
            btn.invoke()
            total += 1
            assert sim.writes[-1] == self_body and status['text'] == '已复制'
            app.popup.destroy()

            # Esc and manual close must not write plaintext.
            for closer in ('<Escape>', 'button'):
                app.decrypt(seal('关闭不复制', card(me.me), a.me))
                root.update()
                popup = app.popup
                btn, status = copy_controls(popup)
                assert status['text'] == ''
                if closer == '<Escape>':popup.event_generate('<Escape>')
                else:button(popup, '×').invoke()
                root.update()
                assert not popup.winfo_exists() and len(sim.writes) == total

            # Auto-read path driven by clipboard sequence and WeChat foreground.
            me.commit(dict(me.data, auto=True))
            auto_body = '  自动读信  \n第二行☕️\n'
            token = seal(auto_body, card(me.me), a.me)
            with (patch('desktop_events.u.GetClipboardSequenceNumber', return_value=app.last + 1),
                  patch('desktop_events.d.foreground', return_value=123),
                  patch('desktop_events.d.clipboard', return_value=token),
                  patch('inputbar.d.input_anchor', return_value=((700, 500), (0, 0, 1707, 1019))),
                  patch.object(app, 'tick')):
                desktop_events.tick(app)
            root.update()
            assert app.popup and app.popup.winfo_exists() and len(sim.writes) == total
            btn, status = copy_controls(app.popup)
            btn.invoke()
            total += 1
            assert sim.writes[-1] == auto_body and status['text'] == '已复制'
            app.popup.destroy()

            # Locked state: queued hot key does not decrypt or write plaintext.
            app.popup = None
            app.locked = True
            app.events.put(('hot', 'C'))
            with patch('desktop_events.u.GetClipboardSequenceNumber', return_value=app.last + 5):
                desktop_events.tick(app)
            assert app.popup is None and len(sim.writes) == total
            app.locked = False
            me.commit(dict(me.data, auto=False))

            # Copy then original reply action, without extra clipboard writes.
            reply_body = '  回复前复制  \n第二行\n'
            app.decrypt(seal(reply_body, card(me.me), a.me))
            root.update()
            btn, status = copy_controls(app.popup)
            btn.invoke()
            total += 1
            assert sim.writes[-1] == reply_body and status['text'] == '已复制'
            button(app.popup, '回复 小林').invoke()
            root.update()
            assert app.writer and app.writer.input_bar.token == card(a.me)
            assert len(sim.writes) == total
            app.writer.input_bar.cancel()

            # Clicking copy refreshes status and does not extend the read timer.
            me.commit(dict(me.data, read_seconds=1))
            timed_body = '  定时关闭前复制  \n'
            app.decrypt(seal(timed_body, card(me.me), a.me))
            root.update()
            popup = app.popup
            btn, status = copy_controls(popup)
            btn.invoke()
            total += 1
            assert sim.writes[-1] == timed_body and status['text'] == '已复制'
            assert popup.winfo_exists() and me.data['read_seconds'] == 1
            root.after(1200, root.quit)
            root.mainloop()
            assert not popup.winfo_exists()
        finally:
            app.copy = saved_copy
