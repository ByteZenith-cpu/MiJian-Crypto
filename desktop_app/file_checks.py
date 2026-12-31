"""File round trips and failure paths using disposable identities."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import tkinter as tk
from app import App
from core import State, card
from file_codec import CHUNK, LIMIT, Header, process, FileError, Cancelled
from group_checks import button, children
from migration import encode_backup


def run():
    with TemporaryDirectory() as temp:
        root=Path(temp)
        a,b=State(root/'a'),State(root/'b')
        a.add('小林',card(b.me))
        phrase='本地测试用长口令原文不上传2026'
        src=root/'中文文件.txt'
        for length in [0,1,CHUNK,CHUNK+11]:
            data=b'x'*length
            src.write_bytes(data)
            for peer in [None,card(b.me)]:
                packet=root/'test.mjf'
                process(src,packet,recipient=peer,phrase=phrase)
                target=root/'decoded'
                process(packet,target,decrypt=True,phrase=phrase,identities=(b.me,))
                assert target.read_bytes()==data
                target.unlink()
                packet.unlink()
        process(src,packet,recipient=card(b.me))
        old=b.me
        b.rotate(keep_old=True)
        process(packet,target,decrypt=True,identities=(b.me,old))
        assert target.read_bytes()==data
        target.unlink()
        try:process(packet,target,decrypt=True,identities=(a.me,))
        except FileError:pass
        else:raise AssertionError('wrong recipient')
        packet.unlink()
        process(src,packet,phrase=phrase)
        for bad in [packet.read_bytes()[:-1],packet.read_bytes()+b'x',packet.read_bytes()[:-1]+bytes([packet.read_bytes()[-1]^1])]:
            damaged=root/'bad.mjf'
            damaged.write_bytes(bad)
            try:process(damaged,target,decrypt=True,phrase=phrase)
            except FileError:pass
            else:raise AssertionError('damaged file accepted')
            assert not target.exists() and not list(root.glob('*.part'))
        try:process(packet,target,decrypt=True,phrase='incorrect password to test')
        except FileError:pass
        else:raise AssertionError('wrong password')
        try:process(packet,src,decrypt=True,phrase=phrase)
        except FileExistsError:pass
        else:raise AssertionError('overwrite')
        assert src.read_bytes()==data
        try:process(packet,target,decrypt=True,phrase=phrase,cancelled=lambda:True)
        except Cancelled:pass
        else:raise AssertionError('cancel')
        assert not target.exists()
        header=Header(b'P',LIMIT,b'a'*8,12,b'k'*80)
        assert header.total>LIMIT
        gui=tk.Tk()
        gui.withdraw()
        app=App(gui,a,True)
        app.demo()
        tutorial=gui.grab_current()
        gui.update()
        tutorial.event_generate('<Right>')
        gui.update()
        button(tutorial,'下一步').invoke()
        button(tutorial,'完成').invoke()
        window=app.files()
        dialog=gui.grab_current()
        with patch('file_window.filedialog.askopenfilename',return_value=str(packet)):
            window.zones[True].invoke()
        assert button(dialog,'解密并保存')['state']=='normal'
        from types import SimpleNamespace
        from tkinterdnd2 import COPY
        assert window.drop(SimpleNamespace(data='{'+src.as_posix()+'}'),False)==COPY
        assert window.source==src and not window.header
        assert window.zones[False].dnd_bind('<<Drop>>')
        gui.destroy()
        print('PASS MJF1 self, recipient, old key, empty file, multi-block, damage, cancel, overwrite, home tutorial')
