"""Shared controls for floating bars and compact dialogs."""
import sys
import tkinter as tk

BLUE='#4163B6'
INK='#131C40'
GRAY='#566280'
RED='#A62C3A'
WHITE='#FFFFFF'
FONT='PingFang SC' if sys.platform=='darwin' else 'Microsoft YaHei UI'

def label(parent,title,size=13,fg=GRAY,bold=False,**kw):
    return tk.Label(parent,text=title,font=(FONT,-size,'bold' if bold else 'normal'),
                    bg=WHITE,fg=fg,padx=0,pady=0,bd=0,anchor='w',**kw)
