"""Three illustrated steps. The tutorial never sends a message or saves a contact."""
import tkinter as tk
from i18n import lang, tr
from ui_widgets import BLUE, FONT, GRAY, INK, WHITE, button, frame, text


def show(app):
    window, panel = app.dialog(lang('第一次使用', 'Getting started'), 592, 452)
    window.grab_set()
    pages = [
        (lang('分享我的名片', 'Share my card'),
         lang('打开「我的名片」，点「复制我的名片」。名片只含公钥，可以直接用微信或邮件明文发送。私钥请自己保管。',
              'Copy your card from My card. It contains your public key and can be sent openly by chat or email. Keep your private key to yourself.')),
        (lang('把好友加入通讯录', 'Add a friend'),
         lang('请好友把他的名片发给你。复制完整的 MJC1. 名片，点「添加联系人」，填好备注并粘贴公钥。保存后可通话核对安全码。',
              'Ask your friend for their card. Copy the entire MJC1. card, add a contact, enter a name and paste the card. Compare safety codes by phone.')),
        (lang('写信和读信', 'Write and read'),
         lang('点「写信」选好友，输入原文，点「加密复制」。在微信粘贴密文并发送。收到回复后，复制整条密文，点「读信」。',
              'Choose a friend in Write, type your message, then encrypt and copy. Paste the ciphertext into chat and send it. Copy the whole reply and select Read.'))
    ]
    index = 0
    start = None
    title = text(panel, '', 23, True)
    title.pack(anchor='w')
    canvas = tk.Canvas(panel, width=540, height=190, bg='#F0F4FF', highlightthickness=0)
    canvas.pack(pady=12)
    description = text(panel, '', 15, False, GRAY, wraplength=530)
    description.pack(fill='x')
    footer = frame(panel)
    footer.pack(side='bottom', fill='x')
    back = button(footer, lang('上一步', 'Back'), lambda: move(-1))
    back.pack(side='left')
    forward = button(footer, '', lambda: move(1), True)
    forward.pack(side='right')
    action = button(footer, '', lambda: act())
    action.pack(side='right', padx=8)
    dots = text(footer, '', 16, True, BLUE)
    dots.pack(side='left', padx=14)

    def draw():
        canvas.delete('all')
        title.config(text=pages[index][0])
        description.config(text=pages[index][1])
        dots.config(text=' '.join('●' if n == index else '○' for n in range(3)))
        back.config(state='normal' if index else 'disabled')
        forward.config(text=lang('完成', 'Finish') if index == 2 else lang('下一步', 'Next'))
        action.config(text=[tr('我的名片'), tr('添加联系人'), tr('写信')][index])
        def box(x, y, width, height, caption, primary=False):
            canvas.create_rectangle(x, y, x+width, y+height, fill=BLUE if primary else WHITE, outline='')
            canvas.create_text(x+width/2, y+height/2, text=caption, fill=WHITE if primary else INK,
                               font=(FONT, -15, 'bold'))
        if index == 0:
            box(34, 24, 208, 142, '')
            canvas.create_image(75, 64, image=app.icon)
            canvas.create_text(112, 65, anchor='w', text=tr('我的名片'), font=(FONT,-17,'bold'), fill=INK)
            box(56, 102, 164, 44, tr('复制我的名片'), True)
            box(300, 43, 204, 44, 'MJC1. …')
            box(300, 105, 204, 44, lang('直接发给好友', 'Send to your friend'), True)
            canvas.create_line(250, 95, 292, 95, arrow='last', fill=BLUE, width=3)
        elif index == 1:
            box(34, 40, 180, 42, lang('好友的名片', 'Friend’s card'))
            box(34, 92, 180, 42, 'MJC1. …')
            canvas.create_line(224, 95, 270, 95, arrow='last', fill=BLUE, width=3)
            box(280, 16, 224, 44, lang('备注   小林', 'Name   Lin'))
            box(280, 72, 224, 44, 'MJC1. …')
            box(280, 128, 224, 44, tr('保存联系人'), True)
        else:
            for x, label in [(24,tr('写信')), (200,lang('微信 / 邮件','Chat / Email')), (376,tr('读信'))]:
                box(x, 34, 140, 44, label, True)
            box(24, 94, 140, 60, lang('明天见！', 'See you!'))
            box(200, 94, 140, 60, 'MJA1. …')
            box(376, 94, 140, 60, lang('明天见！', 'See you!'))
            for x in (170,346):
                canvas.create_line(x, 124, x+24, 124, arrow='last', fill=BLUE, width=3)

    def move(direction):
        nonlocal index
        if index+direction == len(pages):
            window.destroy()
            return
        index = max(0, index+direction)
        draw()

    def act():
        window.destroy()
        if index == 0:
            app.mycard()
        elif index == 1:
            app.add()
        else:
            import groupview
            groupview.pick(app, lambda value: app.compose(value) if value else None)

    def press(event):
        nonlocal start
        start = event.x_root

    def release(event):
        nonlocal start
        if start is not None and abs(event.x_root-start) >= 45:
            move(1 if event.x_root < start else -1)
        start = None

    for widget in (canvas, description, title):
        widget.bind('<ButtonPress-1>', press)
        widget.bind('<ButtonRelease-1>', release)
    window.bind('<Left>', lambda event: move(-1))
    window.bind('<Right>', lambda event: move(1))
    draw()
