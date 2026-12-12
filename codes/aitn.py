from .aitn_parser import AITNParser, AITNParseRes, AITNParseMetadata
import os
import pathlib
import tkinter as tk
import tkintertools as tkt # type: ignore
from tkinter import scrolledtext
from typing import Literal


AITNPath = pathlib.Path(__file__).parent.parent.absolute() / "./AITN/"
# print(AITNPath)

def Parse(file_path: str) -> AITNParseRes | Literal["格式不正确！"]:
    try:
        return AITNParser(file_path).parse()
    except Exception as _:
        return "格式不正确！"

class AITNViewer:
    def __init__(self, file_path: str, chapter: str):
        self.root = tkt.Tk()

        self.parent = tk.Frame(self.root)

        self.chapter = chapter
        ParserRes = Parse(file_path)
        if ParserRes == "格式不正确！":
            tk.Label(self.parent, text="格式不正确！").pack()
            self.parent.pack()
            self.root.mainloop()
            return
        else:
            self.Show(ParserRes)
    
    def Show(self, ParserRes: AITNParseRes):
        self.parent.pack()

        metadata: AITNParseMetadata = ParserRes['metadata']
        name: str = metadata['name']
        self.root.title(name)
        author: str = metadata['author']
        version: str = metadata['version']
        affiliation: str = metadata['affiliation']
        content: str = ParserRes['content']

        # 居中显示
        nameLbl = tk.Label(self.parent, text=f'{self.chapter}：{name}')
        nameLbl.pack()

        someF = tk.Frame(self.parent)
        someF.pack(fill=tk.Y, side=tk.LEFT)

        authorLbl = tk.Label(someF, text=f'作者：{author}')
        authorLbl.pack()

        versionLbl = tk.Label(someF, text=f'版本：{version}')
        versionLbl.pack()

        affiliationLbl = tk.Label(someF, text=f'隶属于：{affiliation}')
        affiliationLbl.pack()

        contentTxt = scrolledtext.ScrolledText(self.parent)
        contentTxt.insert(tk.INSERT, content)
        contentTxt.config(state='disabled')
        # 不用自动换行
        contentTxt.config(wrap='none')
        contentTxt.pack(side=tk.BOTTOM)

        self.root.mainloop()

class AITNChooser:
    def __init__(self, root: tkt.Tk):
        self.root = root

        self.parent = tk.Frame(self.root)
        self.parent.pack()

        self.AITNList = os.listdir(AITNPath)
        self.AITNList_tk = tk.Listbox(self.parent)
        for AITN in self.AITNList:
            self.AITNList_tk.insert(tk.END, AITN[:5])
        self.AITNList_tk.pack()
        # 每次点两次，也触发 self.Confirm
        self.AITNList_tk.bind("<Double-Button-1>", lambda _: self.Confirm())

        confirm_btn = tk.Button(self.parent, text="确定", command=self.Confirm)        
        confirm_btn.pack()

    def Confirm(self):
        AITN_: str = self.AITNList_tk.get(tk.ACTIVE) # type: ignore

        AITNFilePath = os.path.join(AITNPath, AITN_ + '.aitn') # type: ignore

        AITNViewer(AITNFilePath, AITN_) # type: ignore

def main():
    # print(Parse(os.path.join(AITNPath, "AITN0.aitn")))
    root = tkt.Tk(title="aithon 规范 查看器")
    AITNChooser(root)
    root.mainloop()
    pass
