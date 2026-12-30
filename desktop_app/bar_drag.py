"""Manual placement for floating bars. Save once per drag, never on motion."""
from typing import NamedTuple
import tkinter as tk
from tkinter import messagebox
from i18n import lang


class Fixed(NamedTuple):
    point: tuple
    bounds: tuple

    def position(self, width, height):
        x, y = self.point
        left, top, right, bottom = self.bounds
        return (max(left, min(x, right-width)),
                max(top, min(y, bottom-height)))


class Placement:
    def __init__(self, app, window, platform, key, automatic):
        self.app = app
        self.window = window
        self.platform = platform
        self.key = key
        self.automatic = automatic if not isinstance(automatic, Fixed) else None
        self.start = None
        self.moved = False
        self.menu = tk.Menu(window, tearoff=False)
        self.menu.add_command(label=lang('恢复自动定位', 'Restore automatic position'),
                              command=self.reset)
        saved = app.st.data.get(key)
        if isinstance(saved, list) and len(saved) == 2 and all(type(v) is int and abs(v)<100000 for v in saved):
            window.anchor = Fixed(tuple(saved), platform.area_at(*saved))

    def bind(self, *widgets):
        for widget in widgets:
            widget.configure(cursor='fleur')
            widget.bind('<ButtonPress-1>', self.press)
            widget.bind('<B1-Motion>', self.move)
            widget.bind('<ButtonRelease-1>', self.release)
            widget.bind('<Button-3>', self.show_menu)

    def show_menu(self, event):
        self.menu.tk_popup(event.x_root, event.y_root)

    def press(self, event):
        self.start = (event.x_root, event.y_root, self.window.winfo_rootx(), self.window.winfo_rooty())
        self.moved = False

    def move(self, event):
        if self.start is None:
            return
        px, py, x, y = self.start
        dx, dy = event.x_root-px, event.y_root-py
        if not self.moved and max(abs(dx), abs(dy)) < 4:
            return
        self.moved = True
        area = self.platform.area_at(event.x_root, event.y_root)
        self.window.anchor = Fixed((x+dx, y+dy), area)
        self.platform.position_bar(self.window, self.window.anchor)

    def release(self, event):
        if self.start is None:
            return
        self.start = None
        if self.moved:
            point = (self.window.winfo_rootx(), self.window.winfo_rooty())
            self.window.anchor = Fixed(point, self.window.anchor.bounds)
            self.save(list(point))

    def reset(self):
        if self.save(None):
            self.window.anchor = self.automatic or self.platform.input_anchor()
            self.platform.position_bar(self.window, self.window.anchor)

    def save(self, point):
        account = dict(self.app.st.data)
        if point is None:
            account.pop(self.key, None)
        else:
            account[self.key] = point
        try:
            self.app.st.commit(account)
        except OSError:
            messagebox.showwarning('MiJian', lang('未能保存窗口位置，请检查磁盘权限。',
                                               'Could not save window position.'), parent=self.window)
            return False
        return True
