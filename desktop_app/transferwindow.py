"""Explicit export and preview-before-import UI for a portable identity."""
from i18n import tr
import tkinter as tk
from tkinter import filedialog,messagebox as mb
from datetime import datetime
from pathlib import Path
from compact_widgets import label,INK,GRAY,WHITE,BLUE,FONT,RED
from message_codec import card, code
from migration import LOCKED,CLEAR,MAGIC,MAX_FILE,ImportPlan,read_file,export_file

def button(parent,title,fn,primary=False):
    return tk.Button(parent,text=title,command=fn,relief='flat',bd=0,padx=14,pady=8,
                     font=(FONT,-14,'bold'),cursor='hand2',activebackground='#DDE3FF',
                     bg=BLUE if primary else '#EBEEFF',fg=WHITE if primary else BLUE)

class Transfer:
    def __init__(self,app,importing=False):
        self.app=app
        self.win,self.panel=app.dialog(tr('导入密钥' if importing else '导出密钥'),564,480)
        self.win.grab_set()
        if importing:
            self.choose()
        else:
            self.home()

    def heading(self,title):
        for child in self.panel.winfo_children():child.destroy()
        label(self.panel,title,21,INK,True).pack(fill='x',pady=(0,9))

    def info(self,message,color=GRAY):
        label(self.panel,message,14,color,wraplength=510,justify='left').pack(fill='x',pady=(3,9))

    def home(self):
        self.heading(tr('导出密钥'))
        self.info(tr('文件含当前和历史私钥。泄露后他人可能冒用你的身份、解密旧消息。请勿发送给任何人。'),RED)
        self.contacts=tk.BooleanVar(self.win,False)
        self.accept=tk.BooleanVar(self.win,False)
        self.mode=tk.StringVar(self.win,'password')
        opts=dict(bg=WHITE,fg=INK,activebackground=WHITE,font=(FONT,-14))
        tk.Checkbutton(self.panel,text=tr('包含联系人（名片和邮箱，不含群聊）'),variable=self.contacts,**opts).pack(anchor='w')
        row=tk.Frame(self.panel,bg=WHITE)
        row.pack(fill='x',pady=6)
        for key,title in [('password',tr('加密导出（推荐）')),('plain',tr('不加密导出（高风险）'))]:
            tk.Radiobutton(row,text=title,value=key,variable=self.mode,command=self.toggle,**opts).pack(side='left')
        self.fields=[]
        for title in [tr('设置密码'),tr('确认密码')]:
            line=tk.Frame(self.panel,bg=WHITE)
            line.pack(fill='x',pady=3)
            label(line,title,14,INK).pack(side='left')
            field=tk.Entry(line,font=(FONT,-15),show='●',exportselection=False,bg='#EFF2FF',relief='flat',width=32)
            field.pack(side='right',ipady=5)
            self.fields.append(field)
        self.note=label(self.panel,'',14,RED,wraplength=500)
        self.note.pack(fill='x',pady=6)
        tk.Checkbutton(self.panel,text=tr('我已了解密钥泄露风险'),variable=self.accept,command=self.enable,**opts).pack(anchor='w')
        self.save=button(self.panel,tr('确认导出'),self.export,True)
        self.save.pack(side='bottom',anchor='e')
        self.toggle()

    def enable(self):
        self.save.config(state='normal' if self.accept.get() else 'disabled')

    def toggle(self):
        self.accept.set(False)
        self.enable()
        plain=self.mode.get()=='plain'
        for field in self.fields:
            field.delete(0,'end')
            field.config(state='disabled' if plain else 'normal')
        self.note.config(text=tr('任何拿到文件的人都能直接导入。不要存入网盘或邮箱。') if plain else tr('请使用 15 至 256 个字符的独立密码。忘记密码无法找回。'))

    def export(self):
        if not self.accept.get():return
        plain=self.mode.get()=='plain'
        password=self.fields[0].get()
        if plain:
            if not mb.askyesno(tr('不加密导出（高风险）'),self.note.cget('text'),default='no',parent=self.win):return
        elif not 15<=len(password)<=256 or password!=self.fields[1].get():
            return mb.showerror(tr('未导出'),tr('密码长度不符或两次输入不一致。'),parent=self.win)
        ext='.mjp' if plain else '.mjb'
        name='MiJian-'+datetime.now().strftime('%Y%m%d-%H%M%S')+ext
        path=filedialog.asksaveasfilename(parent=self.win,title=tr('导出密钥'),initialfile=name,
             defaultextension=ext,filetypes=[(tr('密笺迁移文件'),'*'+ext)])
        if not path:return
        try:export_file(self.app.st,path,self.contacts.get(),self.mode.get(),password)
        except Exception:
            return mb.showerror(tr('未导出'),tr('请检查文件大小、扩展名和写入权限，使用新文件名。'),parent=self.win)
        self.win.destroy()
        mb.showinfo(tr('导出密钥'),tr('已导出，请妥善保管文件。'),parent=self.app.r)

    def choose(self):
        path=filedialog.askopenfilename(parent=self.win,title=tr('导入密钥'),
                                        filetypes=[(tr('密笺迁移文件'),'*.mjb *.mjp')])
        if not path:return self.win.destroy()
        try:
            blob=read_file(path)
            if not 5<len(blob)<=MAX_FILE or not blob.startswith((CLEAR,LOCKED,MAGIC)):raise ValueError()
        except (ValueError,OSError):
            mb.showerror(tr('无法打开'),tr('请检查文件路径和文件格式。'),parent=self.win)
            return self.win.destroy()
        self.import_form(blob,Path(path).name)

    def import_form(self,blob,name):
        self.heading(tr('导入前先核对身份'))
        self.info(tr('已选择    ')+name[:55])
        if blob.startswith(CLEAR):
            self.info(tr('这是未加密文件，内容可能被修改。请核对安全码和联系人来源。'),RED)
        elif blob.startswith(LOCKED):
            self.info(tr('请输入导出时设置的密码。'))
        else:self.info(tr('输入旧电脑显示的迁移码。验证后先显示安全码，确认前不会修改本机密钥。'))
        self.entry=tk.Entry(self.panel,show='●',font=(FONT,-16),bg='#EFF2FF',
                            exportselection=False,relief='flat')
        if not blob.startswith(CLEAR):
            self.entry.pack(fill='x',ipady=8,pady=7)
            self.entry.focus_force()
        self.info(tr('请先备份本机密钥，只导入自己的文件。'),RED)
        self.message=label(self.panel,'',13,RED,wraplength=505)
        self.message.pack(fill='x')
        row=tk.Frame(self.panel,bg=WHITE)
        row.pack(side='bottom',fill='x')
        button(row,tr('返回'),self.win.destroy).pack(side='left')
        button(row,tr('核对安全码'),lambda:self.preview(blob),True).pack(side='right')
        self.entry.bind('<Return>',lambda e:self.preview(blob))
        self.win.after(300000,self.win.destroy)

    def preview(self,blob):
        try:plan=ImportPlan(self.app.st,blob,self.entry.get())
        except ValueError as err:
            self.message.config(text=str(err))
            return
        except Exception:
            self.message.config(text=tr('无法读取此迁移文件。当前账户未更改。'))
            return
        self.entry.delete(0,'end')
        detail=(tr('请与旧电脑「我的名片」上的安全码逐组核对。\n\n将使用的安全码\n')+plan.fingerprint+
                tr('\n\n当前安全码\n')+code(card(self.app.st.me))+
                tr('\n\n本机原有密钥会保留。合并后有 ')+str(len(plan.previous))+tr(' 把历史密钥，仅用于解密。')+
                tr('\n新增 ')+str(plan.added)+tr(' 位待核对联系人，跳过 ')+str(plan.skipped)+tr(' 项重复或冲突。')+
                tr('\n\n安全码与旧电脑一致，确认导入？'))
        if not mb.askyesno(tr('确认密钥迁移'),detail,default='no',parent=self.win):return
        try:plan.commit(self.app.st)
        except Exception:
            self.message.config(text=tr('无法保存，请检查磁盘及权限。当前身份未更改。'))
            return
        self.win.destroy()
        self.app.clear_result()
        self.app.mycard()
        mb.showinfo(tr('迁移完成'),tr('请试读旧消息，重新核对新导入的联系人。旧电脑和备份仍有解密能力，请妥善保管。'),parent=self.app.r)
