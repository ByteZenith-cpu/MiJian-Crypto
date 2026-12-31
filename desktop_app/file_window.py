"""File actions run in a worker thread. Only Tk's main thread touches controls."""
from pathlib import Path
import queue
import secrets
import threading
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import file_codec
from tkinterdnd2 import TkinterDnD, DND_FILES, COPY, REFUSE_DROP
import migration
from i18n import lang
from message_codec import code
from ui_widgets import BLUE, FONT, GRAY, INK, WHITE, button, frame, text


class FileWindow:
    def __init__(self, app):
        self.app = app
        self.win, panel = app.dialog(lang('文件加密与解密', 'Encrypt and decrypt files'), 600, 508)
        self.win.grab_set()
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.win.bind('<Escape>', self.close)
        self.win.bind('<Destroy>', self.destroyed)
        self.stop = threading.Event()
        self.events = queue.Queue()
        self.busy = False
        self.source = self.header = self.recipient = None
        last = app.st.last_recipient()
        if last:
            self.recipient = app.st.book[last]['card']
        self.mode = tk.StringVar(self.win, 'friend' if last else 'self')
        self.form = frame(panel)
        self.form.pack(fill='x')
        text(self.form, lang('文件加密与解密', 'File encryption'), 22, True).pack(anchor='w')
        text(self.form, lang('单个加密文件最多 1 GB。加解密在本机完成。', 'Up to 1 GB per encrypted file. Processing stays on this device.'), 14, False, GRAY).pack(anchor='w', pady=6)
        boxes = frame(self.form)
        boxes.pack(fill='x',pady=6)
        self.zones = {}
        try:
            TkinterDnD._require(self.win)
            can_drop = True
        except RuntimeError:
            can_drop = False
        for decrypt, title in [(False,lang('加密文件','Encrypt file')), (True,lang('解密文件','Decrypt file'))]:
            caption = title+'\n'+(lang('拖入或点击选择','Drop or choose') if can_drop else lang('点击选择','Choose file'))
            zone = tk.Button(boxes,text=caption,font=(FONT,-16,'bold'),bg='#EDF2FF',fg=BLUE,
                             relief='flat',bd=0,pady=16,cursor='hand2',command=lambda mode=decrypt:self.choose(mode))
            zone.pack(side='left',fill='x',expand=True,padx=4)
            self.zones[decrypt] = zone
            if can_drop:
                zone.drop_target_register(DND_FILES)
                zone.dnd_bind('<<Drop>>',lambda event,mode=decrypt:self.drop(event,mode))
        self.filename = text(self.form, lang('选择原文件或收到的 .mjf 文件', 'Choose a file or a received .mjf file'), 14, wraplength=510)
        self.filename.pack(anchor='w', pady=8)
        self.options = frame(self.form)
        self.options.pack(fill='x')
        self.mode_row = frame(self.options)
        for key, caption in [('self',lang('给自己','For me')), ('friend',lang('给好友','For a friend'))]:
            tk.Radiobutton(self.mode_row, text=caption, value=key, variable=self.mode, command=self.refresh,
                           font=(FONT,-15), bg=WHITE).pack(side='left',padx=(0,16))
        self.fields = []
        for title in (lang('文件口令','Passphrase'),lang('确认口令','Confirm')):
            row = frame(self.options)
            text(row,title,14).pack(side='left')
            entry = tk.Entry(row, show='●', font=(FONT,-15), bg='#EFF2FF', bd=0, exportselection=False)
            entry.pack(side='right',ipady=6,fill='x',expand=True,padx=(16,0))
            self.fields.append((row,entry))
        self.select = button(self.options, lang('选择联系人','Choose contact'), self.choose_contact)
        self.hint = text(self.options, '', 13, False, GRAY, wraplength=505)
        self.hint.pack(anchor='w', side='bottom', pady=6)
        footer = frame(panel)
        footer.pack(side='bottom',fill='x')
        self.run_button = button(footer,'',self.run,True)
        self.run_button.pack(side='right')
        self.cancel = button(footer,lang('关闭','Close'),self.close)
        self.cancel.pack(side='right',padx=8)
        self.progress = ttk.Progressbar(panel,maximum=100)
        self.progress.pack(side='bottom',fill='x',pady=8)
        self.status = text(panel,'',14,False,BLUE,wraplength=510)
        self.status.pack(side='bottom',fill='x')
        self.refresh()

    def destroyed(self, event):
        if event.widget == self.win:
            self.stop.set()

    def close(self, event=None):
        if self.busy:
            self.stop.set()
            self.status.config(text=lang('正在取消…','Cancelling…'))
        else:
            self.win.destroy()

    def drop(self,event,decrypt):
        paths=self.win.tk.splitlist(event.data)
        if self.busy or len(paths)!=1:
            self.status.config(text=lang('请一次拖入一个文件。','Choose one file at a time.'))
            return REFUSE_DROP
        return COPY if self.select_file(paths[0],decrypt) else REFUSE_DROP

    def choose(self,decrypt):
        path = filedialog.askopenfilename(parent=self.win)
        if path:self.select_file(path,decrypt)

    def select_file(self,path,decrypt):
        self.source = self.header = None
        self.filename.config(text=Path(path).name[:84])
        self.status.config(text='')
        self.progress['value'] = 0
        try:
            file_codec.local_path(path)
            with open(path,'rb') as stream:
                encrypted = stream.read(5) == file_codec.MAGIC
            if decrypt:
                self.header = file_codec.inspect(path)
            elif encrypted or Path(path).suffix.lower()=='.mjf':
                raise file_codec.FileError('encrypted')
            self.source = Path(path)
        except (OSError,ValueError):
            self.status.config(text=lang('无法读取文件或密文不完整。','Cannot read the file or incomplete ciphertext.'))
        self.refresh()
        return self.source is not None

    def choose_contact(self):
        if not self.app.st.book:
            messagebox.showinfo('MiJian',lang('请先在通讯录添加好友名片。','Add a contact first.'),parent=self.win)
            return
        def selected(name):
            self.win.grab_set()
            if name:
                self.recipient = self.app.st.book[name]['card']
                self.refresh()
        self.app.find_contact(selected)

    def refresh(self):
        for row, entry in self.fields:
            entry.delete(0,'end')
            row.pack_forget()
        self.mode_row.pack_forget()
        self.select.pack_forget()
        if not self.header:
            self.mode_row.pack(fill='x')
        personal = self.header.mode == b'S' if self.header else self.mode.get()=='self'
        if personal:
            for row, entry in self.fields[:1 if self.header else 2]:
                row.pack(fill='x',pady=4)
            hint = lang('输入加密时设置的口令。','Enter the original passphrase.') if self.header else lang('请设置独立口令，15 至 256 个字符。','Use a separate passphrase of 15–256 characters.')
        elif self.header:
            hint = lang('将使用本机当前及保留的旧私钥解密。','Uses your current and retained private keys.')
        else:
            self.select.pack(anchor='w',pady=4)
            name = self.app.st.contact_name(self.recipient)
            hint = name+' · '+code(self.recipient) if name else lang('只需好友的公钥，无需分享口令。','Only the recipient’s public key is needed.')
        self.hint.config(text=hint)
        for mode,zone in self.zones.items():
            selected = self.source and bool(self.header)==mode
            zone.config(bg=BLUE if selected else '#EDF2FF',fg=WHITE if selected else BLUE)
        self.run_button.config(text=lang('解密并保存','Decrypt and save') if self.header else lang('加密并保存','Encrypt and save'),
                               state='normal' if self.source else 'disabled')

    def run(self):
        if self.busy or not self.source:
            return
        phrase = self.fields[0][1].get()
        recipient = None
        identities = ()
        if self.header:
            if self.header.mode == b'P':
                identities = (self.app.st.me, *(migration.identity(k) for k in self.app.st.data.get('previous',[])))
            elif not phrase:
                return self.status.config(text=lang('请输入文件口令。','Enter the passphrase.'))
        elif self.mode.get()=='friend':
            recipient = self.recipient
            if not recipient or not self.app.st.contact_name(recipient):
                return self.status.config(text=lang('请选择有效联系人。','Select a valid contact.'))
        else:
            if phrase != self.fields[1][1].get():
                return self.status.config(text=lang('两次口令不一致。','Passphrases differ.'))
            try:
                file_codec.password(phrase)
            except ValueError as error:
                return self.status.config(text=str(error))
        if self.header:
            target = filedialog.askdirectory(parent=self.win,title=lang('选择解密后的保存文件夹','Choose output folder'))
        else:
            name = 'MiJian-'+secrets.token_hex(5)+'.mjf'
            target = filedialog.asksaveasfilename(parent=self.win,initialfile=name,defaultextension='.mjf',confirmoverwrite=False)
        if not target:
            return
        self.busy = True
        self.stop.clear()
        self.cancel.config(text=lang('取消','Cancel'))
        self.run_button.config(state='disabled')
        self.form.pack_forget()
        for _, field in self.fields:field.delete(0,'end')
        self.status.config(text=lang('正在处理文件…','Processing…'))
        self.progress['value'] = 0
        def task():
            try:
                original = file_codec.process(self.source,target,decrypt=bool(self.header),recipient=recipient,
                    identities=identities,phrase=phrase,directory=bool(self.header),cancelled=self.stop.is_set,
                    progress=lambda done,total:self.events.put(('progress',done*100/total)))
                self.events.put(('saved',Path(target)/original if self.header else Path(target)))
            except file_codec.Cancelled:
                self.events.put(('error',lang('已取消。','Cancelled.')))
            except FileExistsError:
                self.events.put(('error',lang('目标文件已存在，请换个名字。','Choose a new filename.')))
            except file_codec.FileError as error:
                messages={'size':lang('加密后超过 1 GB。','Encrypted file exceeds 1 GB.'),
                          'recipient':lang('本机没有对应私钥。','No matching private key.')}
                self.events.put(('error',messages.get(str(error),lang('文件损坏或口令不正确。','Damaged file or wrong passphrase.'))))
            except (OSError,ValueError):
                self.events.put(('error',lang('请检查文件、口令和保存权限。','Check the file, passphrase and permissions.')))
        threading.Thread(target=task,daemon=True).start()
        self.win.after(60,self.poll)

    def poll(self):
        while not self.events.empty():
            kind, data = self.events.get_nowait()
            if kind=='progress':
                self.progress['value'] = data
                continue
            self.busy = False
            self.cancel.config(text=lang('关闭','Close'))
            self.form.pack(fill='x',before=self.status)
            self.refresh()
            if kind=='saved':
                if self.recipient and not self.header and self.mode.get()=='friend':
                    try:self.app.st.remember(self.recipient)
                    except OSError:pass
                self.progress['value'] = 100
                self.status.config(text=lang('已保存 ','Saved ')+data.name[:80])
            else:
                self.status.config(text=data)
            return
        self.win.after(60,self.poll)
