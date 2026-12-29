"""Windows 离线逐帧调轴与整局模拟。python -m tools.axis_panel [地图.arkmap | 请求.json]"""
if __name__ == "__main__":
    from multiprocessing import freeze_support
    freeze_support()

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine import __version__
from tools.axis_batch import MODES, batch_main, prepare_request, with_legacy_seed
from tools.axis_batch_ui import BatchDialog
from tools.axis_conditions_ui import ConditionDialog, condition_text, decision_text
from tools.axis_document import (
    DIRECTIONS, FORMAT, KINDS, SUMMONS, action_at, coord, editable_document, frame_time, load_document, next_dp_time, save_document,
)
from tools.axis_library import import_stage, library_files, library_location
from tools.axis_map import read_document, write_toolkit
from tools.axis_roster_ui import RosterDialog

ASSETS = (Path(sys._MEIPASS) / "tools" if getattr(sys, "frozen", False)
          else Path(__file__).resolve().parent) / "panel_assets"
BASE = ASSETS.parents[1]
HOME = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else BASE / "dist"
BG, CARD, INK, MUTED = "#ecf0f3", "#ffffff", "#192e3f", "#526478"
ACCENT, DARK = "#1265a8", "#ffffff"
TERRAIN = {"ground": "#fafafa", "high": "#c8cbce", "all": "#e3e5e6", "void": "#a1a5a8"}
LABEL = {"ground":"地面", "high":"高台", "all":"全类型", "void":"空地"}
ARROWS = {"UP":"↑","DOWN":"↓","LEFT":"←","RIGHT":"→"}


def file_data(path):
    return read_document(path)


class Panel:
    def __init__(self, root, path=None, *, library=None):
        self.root = root
        root.title(f"arkskill {__version__} · 逐帧调轴")
        root.geometry(f"{min(1220,root.winfo_screenwidth()-40)}x{min(832,root.winfo_screenheight()-90)}")
        root.minsize(957,645)
        root.configure(bg=BG)
        root.iconbitmap(default=str(ASSETS/"axis.ico"))
        self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix="axis")
        self.future = None
        self.timer = None
        self.closed = False
        self.source = self.view = self.cell = self.row = self.path = None
        self.data = {}
        self.dirty = False
        self.busy = False
        self.turn = 0
        self.frame = tk.StringVar(value="0")
        self.who, self.what, self.direction = (tk.StringVar() for _ in range(3))
        self.preferred_kind=None
        self.direction.set("右")
        self.status = tk.StringVar()
        self.dp = tk.StringVar(value="—")
        self.ruler = tk.StringVar()
        self.elapsed = tk.StringVar(value="—")
        self.next_dp = tk.StringVar(value="—")
        self.subtitle = tk.StringVar()
        self.selection = tk.StringVar(value="点选地图格")
        self.notice = tk.StringVar()
        self.mode = tk.StringVar(value="新增操作")
        self.library = Path(library) if library is not None else library_location()
        sample = HOME / "示例地图.arkmap"
        self.sample = sample if sample.is_file() else BASE / "examples/axis-arclight.json"
        self.pack = self.last_report = self.preview = None
        self.batch_count = "10"
        self.batch_workers = min(6, max(1, (os.cpu_count() or 2) // 2))
        self.axis_mode = tk.StringVar(value=MODES["conditional"])
        self.axis_hint = tk.StringVar()
        self.battle_info = tk.StringVar()
        self.overlay = tk.BooleanVar(value=True)
        self.map_info = tk.StringVar()
        self.stage_label = tk.StringVar()
        self.roster_label = tk.StringVar()
        self.positions = {}
        self.stage_paths = {}
        self.library_error = ""
        try:
            self.library.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            self.library_error = f"无法创建关卡存放器 {self.library}（{e}）"
        self._style()
        self._layout()
        self.install(file_data(ASSETS/"example.json"), None, False)
        self.cell = (1,2)
        self.seek(65)
        if path or self.sample.is_file():
            self.load_path(Path(path) if path else self.sample)
        if self.library_error:
            messagebox.showwarning("关卡存放器不可用", self.library_error, parent=root)
        root.bind("<Control-o>",lambda e:self.open())
        root.bind("<Control-s>",lambda e:self.save())
        root.bind("<Control-Shift-S>",lambda e:self.save(True))
        root.bind("<F5>", lambda e:self.simulate() if root.grab_current() is None else None)
        root.bind("<F6>",lambda e:self.auto_solve() if root.grab_current() is None else None)
        root.protocol("WM_DELETE_WINDOW",self.close)

    def _style(self):
        s=ttk.Style(self.root)
        s.theme_use("vista" if "vista" in s.theme_names() else "clam")
        normal=("Microsoft YaHei UI",9)
        self.root.option_add("*Font",normal)
        s.configure(".",font=normal)
        for name,bg in (("App",BG),("Card",CARD)):
            s.configure(name+".TFrame",background=bg)
            s.configure(name+".TLabel",background=bg,foreground=INK)
            s.configure(name+"Dim.TLabel",background=bg,foreground=MUTED)
        s.configure("Title.TLabel",background=BG,foreground=INK,font=("Microsoft YaHei UI",12,"bold"))
        s.configure("Section.TLabel",background=CARD,foreground=INK,font=("Microsoft YaHei UI",10,"bold"))
        s.configure("Cost.TLabel",background=CARD,foreground=INK,font=("Consolas",13,"bold"))
        s.configure("Accent.TLabel",background=CARD,foreground=ACCENT,font=("Microsoft YaHei UI",9,"bold"))
        s.configure("Hint.TLabel",background=CARD,foreground=MUTED,font=("Microsoft YaHei UI",9))
        s.configure("TButton",padding=(6,2))
        s.configure("Treeview",rowheight=24)

    def _layout(self):
        root=self.root
        top=ttk.Frame(root,style="App.TFrame",padding=(18,9)); top.pack(fill="x")
        ttk.Label(top,text="逐帧调轴",style="Title.TLabel").pack(side="left")
        ttk.Label(top,text=f"  arkskill  {__version__}",style="AppDim.TLabel").pack(side="left",padx=7)
        ttk.Label(top,text="关卡库",style="AppDim.TLabel").pack(side="left",padx=(8,3))
        self.stage_picker=ttk.Combobox(top,state="readonly",textvariable=self.stage_label,width=23,
                                       postcommand=self.refresh_library)
        self.stage_picker.pack(side="left",fill="x",expand=True,padx=(0,3))
        self.stage_picker.bind("<<ComboboxSelected>>", self.switch_stage)
        ttk.Button(top,text="导入地图",width=9,command=self.open).pack(side="left",padx=2)
        ttk.Button(top,textvariable=self.roster_label,width=10,command=self.edit_roster).pack(side="left",padx=2)
        for name,fn in (("编辑 JSON",self.json_editor),("保存",self.save),("另存为",lambda:self.save(True))):
            ttk.Button(top,text=name,width=8,command=fn).pack(side="left",padx=2)
        ttk.Button(top,text="AI 制图",width=8,command=self.map_help).pack(side="left",padx=2)
        runbar=ttk.Frame(root,style="Card.TFrame",padding=(11,6))
        runbar.pack(fill="x",padx=14,pady=(0,7))
        ttk.Label(runbar,text="运行方式",style="Section.TLabel").pack(side="left",padx=(0,10))
        self.mode_box=ttk.Combobox(runbar,state="readonly",values=list(MODES.values()),width=9,textvariable=self.axis_mode)
        self.mode_box.pack(side="left")
        self.mode_box.bind("<<ComboboxSelected>>",self.change_mode)
        self.sim_btn=tk.Button(runbar,text="整局模拟  F5",command=self.simulate,background=ACCENT,foreground="white",
                               activebackground="#0b4d81",activeforeground="white",borderwidth=0,padx=16,pady=5,
                               font=("Microsoft YaHei UI",9,"bold"),cursor="hand2")
        self.sim_btn.pack(side="right")
        self.solver_btn=ttk.Button(runbar,text="自动打图  F6",command=self.auto_solve)
        self.solver_btn.pack(side="right",padx=7)
        self.reset_seed_btn=ttk.Button(runbar,text="返回原种子",command=self.reset_preview)
        ttk.Label(runbar,textvariable=self.axis_hint,style="Accent.TLabel",anchor="w").pack(side="left",padx=13,fill="x",expand=True)
        mid=ttk.Frame(root,style="App.TFrame",padding=(14,0,14,7)); mid.pack(fill="both",expand=True)
        mid.columnconfigure(0,weight=1); mid.rowconfigure(0,weight=1)
        left=ttk.Frame(mid,style="Card.TFrame",padding=8); left.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        head=ttk.Frame(left,style="Card.TFrame")
        head.pack(fill="x",pady=(2,6),padx=3)
        ttk.Label(head,textvariable=self.subtitle,style="Section.TLabel").pack(side="left")
        ttk.Label(head,textvariable=self.battle_info,style="Accent.TLabel").pack(side="right")
        self.canvas=tk.Canvas(left,background=DARK,highlightthickness=0,width=380,height=200)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.canvas.bind("<Button-1>",self.click)
        self.canvas.bind("<Motion>",self.hover)
        self.canvas.bind("<Leave>",lambda e:self.map_info.set(""))
        legend=ttk.Frame(left,style="Card.TFrame")
        legend.pack(fill="x",padx=3,pady=(4,0))
        ttk.Checkbutton(legend,text="显示敌人",variable=self.overlay,command=self.draw).pack(side="right")
        ttk.Label(legend,text="白色  地面     灰色  高台     ╳  禁部署     ◆  召唤物     ◇  装置",style="CardDim.TLabel").pack(side="left")
        ttk.Label(left,textvariable=self.map_info,style="Hint.TLabel",anchor="w",width=1).pack(fill="x",padx=3)
        side=ttk.Frame(mid,style="Card.TFrame",padding=(13,10));side.grid(row=0,column=1,sticky="nsew")
        side.columnconfigure(1,weight=1)
        ttk.Label(side,text="逻辑帧",style="Section.TLabel").grid(row=0,column=0,sticky="w")
        ttk.Label(side,text="部署费用",style="CardDim.TLabel").grid(row=0,column=1,sticky="w",padx=(10,0))
        ttk.Label(side,text="关卡时间",style="CardDim.TLabel").grid(row=0,column=2,sticky="w",padx=(10,0))
        fbox=ttk.Frame(side,style="Card.TFrame");fbox.grid(row=1,column=0,sticky="ew",pady=3)
        ttk.Button(fbox,text="−",width=2,command=lambda:self.bump(-1)).pack(side="left")
        self.frame_box=ttk.Entry(fbox,textvariable=self.frame,width=8,justify="center")
        self.frame_box.pack(side="left",padx=2)
        ttk.Button(fbox,text="+",width=2,command=lambda:self.bump(1)).pack(side="left")
        money=ttk.Frame(side,style="Card.TFrame"); money.grid(row=1,column=1,sticky="ew",padx=(10,0))
        ttk.Label(money,textvariable=self.dp,style="Cost.TLabel").pack(side="left")
        self.bar=ttk.Progressbar(money,length=66); self.bar.pack(side="left",padx=6)
        ttk.Label(side,textvariable=self.ruler,style="CardDim.TLabel").grid(row=2,column=1,sticky="w",padx=(10,0))
        ttk.Label(side,textvariable=self.elapsed,style="Cost.TLabel").grid(row=1,column=2,sticky="w",padx=(10,0))
        ttk.Label(side,textvariable=self.next_dp,style="CardDim.TLabel",width=-16).grid(row=2,column=2,sticky="w",padx=(10,0))
        self.slider=ttk.Scale(side,from_=0,to=360,command=self.slide)
        self.slider.grid(row=3,column=0,columnspan=3,sticky="ew",pady=(6,8))
        self.frame.trace_add("write",self.frame_changed)
        ttk.Separator(side).grid(row=4,column=0,columnspan=3,sticky="ew",pady=(0,7))
        ttk.Label(side,textvariable=self.mode,style="Section.TLabel").grid(row=5,column=0,sticky="w")
        ttk.Label(side,textvariable=self.selection,style="CardDim.TLabel").grid(row=5,column=1,columnspan=2,sticky="e")
        for row,title,var in ((6,"操作对象",self.who),(7,"操作",self.what),(8,"朝向",self.direction)):
            ttk.Label(side,text=title,style="Card.TLabel").grid(row=row,column=0,sticky="w",pady=3)
            combo=ttk.Combobox(side,state="readonly",textvariable=var,width=17)
            combo.grid(row=row,column=1,columnspan=2,sticky="ew",pady=3)
            if row==6: self.actor=combo; combo.bind("<<ComboboxSelected>>",self.change_actor)
            elif row==7: self.kind=combo; combo.bind("<<ComboboxSelected>>",self.change_kind)
            else: self.face=combo;combo.configure(values=list(DIRECTIONS.values()))
        ttk.Label(side,textvariable=self.notice,style="CardDim.TLabel",wraplength=300).grid(row=9,column=0,columnspan=3,sticky="w",pady=(5,3))
        buttons=ttk.Frame(side,style="Card.TFrame");buttons.grid(row=10,column=0,columnspan=3,sticky="ew",pady=3)
        self.apply_btn=ttk.Button(buttons,text="添加操作",command=self.apply)
        self.apply_btn.pack(side="left")
        ttk.Button(buttons,text="新增模式",command=self.new).pack(side="left",padx=4)
        self.del_btn=ttk.Button(buttons,text="删除此条",command=self.delete);self.del_btn.pack(side="left")
        # 在地图给右栏留出的高度内展示快捷入口，小屏幕仍可用底部的筛选。
        side.rowconfigure(11,weight=1)
        spare=ttk.Frame(side,style="Card.TFrame")
        spare.grid(row=11,column=0,columnspan=3,sticky="nsew")
        self.shortcuts=ttk.Frame(spare,style="Card.TFrame")
        self.quick_title=tk.StringVar()
        ttk.Separator(self.shortcuts).pack(fill="x",pady=(5,6))
        ttk.Label(self.shortcuts,textvariable=self.quick_title,style="Accent.TLabel").pack(anchor="w",pady=(0,3))
        self.quick=tk.Listbox(self.shortcuts,selectmode="browse",exportselection=False,activestyle="none",
                              borderwidth=0,highlightthickness=0,bg=CARD,fg=INK,selectbackground="#d8ebf9",
                              selectforeground="#134672",cursor="hand2")
        qscroll=ttk.Scrollbar(self.shortcuts,orient="vertical",command=self.quick.yview)
        self.quick.configure(yscrollcommand=qscroll.set)
        qscroll.pack(side="right",fill="y")
        self.quick.pack(fill="both",expand=True)
        self.quick.bind("<<ListboxSelect>>", self.jump_rule)
        self.quick.bind("<Double-1>", lambda e:self.jump_rule(e,edit=True))
        self.quick.bind("<Return>", lambda e:self.jump_rule(edit=True))
        spare.bind("<Configure>",self.show_shortcuts)
        bottom=ttk.Frame(root,style="Card.TFrame",padding=(10,5));bottom.pack(fill="x",padx=14)
        toolbar=ttk.Frame(bottom,style="Card.TFrame")
        toolbar.pack(fill="x",pady=(0,4))
        ttk.Label(toolbar,text="操作轴",style="Section.TLabel").pack(side="left",padx=(0,10))
        self.rule_btn=ttk.Button(toolbar,text="＋ 条件操作",command=lambda:self.conditions(None))
        self.rule_btn.pack(side="left")
        self.edit_rule_btn=ttk.Button(toolbar,text="编辑触发条件",command=lambda:self.conditions(self.row))
        self.edit_rule_btn.pack(side="left",padx=5)
        self.only_rules=tk.BooleanVar(value=False)
        self.filter_btn=ttk.Checkbutton(toolbar,text="仅看条件",variable=self.only_rules,command=self.filter_tree)
        self.filter_btn.pack(side="left",padx=(0,4))
        self.tree_hint=tk.StringVar()
        ttk.Label(toolbar,textvariable=self.tree_hint,style="CardDim.TLabel",width=1).pack(side="left",fill="x",expand=True,padx=6)
        wrap=ttk.Frame(bottom,style="Card.TFrame");wrap.pack(fill="x")
        columns=("no","frame","time","who","kind","tile","dir","when","status")
        self.tree=ttk.Treeview(wrap,columns=columns,show="headings",height=6 if root.winfo_screenheight()>=860 else 4,selectmode="browse")
        self.tree.tag_configure("condition",background="#e7f3fb",foreground="#144b74")
        for k,name,width in zip(columns,("序号","原定帧","时间","对象","操作","站位","朝向","触发条件","回执"),(38,60,84,104,80,50,46,220,175)):
            self.tree.heading(k,text=name,anchor="w");self.tree.column(k,width=width,minwidth=36,anchor="w")
        scroll=ttk.Scrollbar(wrap,orient="vertical",command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");self.tree.pack(fill="x",expand=True)
        self.tree.bind("<<TreeviewSelect>>",self.pick)
        self.tree.bind("<Double-1>",lambda e:self.conditions(int(self.tree.identify_row(e.y))) if self.tree.identify_row(e.y) else None)
        self.tree.bind("<Escape>",lambda e:self.new())
        ttk.Label(root,textvariable=self.status,style="AppDim.TLabel",padding=(16,4)).pack(fill="x")

    def confirm(self):
        if not self.dirty: return True
        result=messagebox.askyesnocancel("未保存的修改","保存当前操作轴？",parent=self.root)
        return self.save() if result else result is not None

    def refresh_library(self):
        try:
            files=library_files(self.library)
        except OSError:
            files=[]
        self.stage_paths={"内置练习场":None, **{p.name:p for p in files}}
        if self.sample.is_file():
            self.stage_paths={"示例 · 滞空焦点 815":self.sample,**self.stage_paths}
        label="内置练习场"
        if self.path == self.sample:
            label="示例 · 滞空焦点 815"
        elif self.path:
            label=self.path.name
            if self.path.parent.resolve()!=self.library.resolve():
                label=f"外部 · {label}"
                self.stage_paths[label]=self.path
        self.stage_picker.configure(values=list(self.stage_paths))
        self.stage_label.set(label)

    def remember_position(self):
        try: self.positions[self.path]=(max(0,int(self.frame.get())),self.cell)
        except ValueError: pass

    def load_path(self, path, data=None, board=None):
        try:
            self.remember_position()
            self.install(file_data(path or ASSETS/"example.json") if data is None else data, path, False, board)
            f,cell=self.positions.get(path,(65,(1,2)) if path is None else (0,None))
            self.cell=cell if cell in self.source.grid else None
            self.seek(f)
            return True
        except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError) as err:
            self.refresh_library()
            messagebox.showerror("打开关卡失败",str(err),parent=self.root)
            return False

    def switch_stage(self, event=None):
        dest=self.stage_paths.get(self.stage_label.get())
        if dest==self.path:return
        if self.confirm():
            self.load_path(dest)
        else:
            self.refresh_library()

    def open(self):
        files=filedialog.askopenfilenames(title="导入地图或操作轴",filetypes=[("地图包与操作轴","*.arkmap *.json"),
            ("独立地图包","*.arkmap"),("JSON 文件","*.json")],parent=self.root)
        if not files or not self.confirm():return
        first=None
        errors=[]
        for path in files:
            try:
                item=import_stage(path,self.library)
                if first is None:first=item
            except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError) as err:
                errors.append(f"{Path(path).name} · {err}")
        if first:self.load_path(*first)
        else:self.refresh_library()
        if errors:messagebox.showerror("部分关卡未导入","\n".join(errors),parent=self.root)

    def example(self):
        if self.confirm():
            self.load_path(self.sample)

    def destination(self, parent, choose=False):
        if not choose and self.path and self.path.resolve() != self.sample.resolve():
            return self.path
        ext = ".arkmap" if self.pack else ".json"
        files = [("正式请求或练习场", "*.json")]
        if self.pack:
            files.insert(0, ("地图和操作轴", "*.arkmap"))
        name = filedialog.asksaveasfilename(defaultextension=ext, initialdir=self.library, parent=parent,
            initialfile=self.path.name if self.path and self.path != self.sample else "我的操作轴" + ext, filetypes=files)
        if not name:
            return None
        path = Path(name)
        if path.resolve() == self.sample.resolve():
            raise ValueError("请使用新的文件名，保留原始示例地图")
        return path

    def save(self, choose=False):
        try:
            path = self.destination(self.root, choose)
            if not path:
                return False
            save_document(path, self.data, self.pack)
            if path.suffix.lower()==".arkmap":
                self.pack = path
        except (ValueError,OSError) as e:
            messagebox.showerror("保存失败",str(e),parent=self.root);return False
        self.path=path;self.dirty=False;self.title();self.refresh_library();self.status.set(f"已保存  {path}");return True

    def edit_roster(self):
        RosterDialog(self.root,self.data,self.source,self.save_roster)

    def save_roster(self, data, parent):
        path = self.destination(parent)
        if not path:return False
        board=load_document(deepcopy(data), self.pack)
        f=int(self.frame.get()) if self.frame.get().isdigit() else 0
        cell=self.cell
        save_document(path,data,self.pack)
        if path.suffix.lower() == ".arkmap":
            board.pack = path
        self.install(data,path,False,board)
        self.cell=cell if cell in board.grid else None
        self.seek(f)
        return True

    def title(self):
        name=self.path.name if self.path else "未命名操作轴"
        self.root.title(f"{'● ' if self.dirty else ''}{name}  ·  arkskill {__version__} 逐帧调轴与模拟")

    def map_help(self):
        win=tk.Toplevel(self.root)
        win.title("交给 AI 生成独立地图包")
        win.geometry(f"800x{min(660, win.winfo_screenheight()-100)}")
        box=tk.Text(win, wrap="word", font=("Microsoft YaHei UI",10), padx=16,pady=12)
        bar=ttk.Scrollbar(win,command=box.yview)
        box.configure(yscrollcommand=bar.set)
        buttons=ttk.Frame(win,padding=8)
        buttons.pack(side="bottom",fill="x")
        bar.pack(side="right",fill="y")
        box.pack(fill="both",expand=True)
        try:
            text = (BASE / "prompts/生成调轴地图.md").read_text(encoding="utf-8")
        except OSError as exc:
            win.destroy()
            messagebox.showerror("未找到制图提示词",str(exc),parent=self.root)
            return
        box.insert("1.0",text)
        box.configure(state="disabled")
        def copy_prompt():
            win.clipboard_clear()
            win.clipboard_append(text)
            copy_button.configure(text="已复制")
        def export_kit():
            name=filedialog.asksaveasfilename(parent=win,title="导出 AI 制图资料",defaultextension=".zip",
                initialfile="arkskill-map-kit.zip",filetypes=[("制图资料","*.zip")])
            if not name:
                return
            try:
                write_toolkit(name,BASE)
                export_button.configure(text="已导出制图包")
            except (ValueError,OSError) as exc:
                messagebox.showerror("制图包未保存",str(exc),parent=win)
        copy_button=ttk.Button(buttons,text="复制提示词",command=copy_prompt)
        copy_button.pack(side="right")
        export_button=ttk.Button(buttons,text="导出制图包",command=export_kit)
        export_button.pack(side="right",padx=6)
        ttk.Label(buttons,text="把提示词和制图包交给 AI，再指定关卡、词条和编队。").pack(side="left")
        win.transient(self.root)

    def mode_key(self):
        return next(k for k, v in MODES.items() if v == self.axis_mode.get())

    def show_summary(self, report=None):
        if self.data.get("format") == FORMAT:
            self.axis_hint.set("练习场仅回放外部记录。请导入正式地图或切换到示例。")
        elif report:
            from tools.axis_compare import review_counts
            counts = review_counts(report["runs"])
            self.axis_hint.set(f"上批 · {MODES[report['mode']]}  可核通过 {counts['passed']} / {report['evaluated_seeds']} 局"
                               f"    全守 {counts['clean']}    有首漏 {report['first_leak_count']}"
                               f"    待核 {counts['pending']}    出错 {counts['errors']}")
        else:
            count = sum("when" in a for a in self.data["actions"])
            text = f"{count} 条条件" if self.mode_key()=="conditional" else f"暂不使用 {count} 条条件"
            self.axis_hint.set(f"{len(self.data['actions'])} 手  ·  {text}  ·  开跑默认重抽战斗和地图种子")

    def auto_solve(self):
        from tools.axis_solver_ui import SolveDialog
        self.solver=SolveDialog(self)

    def simulate(self):
        if self.data.get("format")==FORMAT:
            return
        if not self.data.get("squad"):
            messagebox.showinfo("请先编队","从编队中加入干员，再进行整局模拟。",parent=self.root)
            return
        self.batch = BatchDialog(self)

    def conditions(self, index):
        if self.data.get("format")==FORMAT:
            return
        if not self.data["squad"]:
            messagebox.showinfo("请先编队","请先添加干员。",parent=self.root)
            return
        self.rule = ConditionDialog(self, index)

    def commit_rule(self,index,action):
        data=deepcopy(self.data)
        actions=data["actions"]
        if index is None:
            actions.append(action)
        else:
            actions[index]=action
        actions.sort(key=lambda a:a["frame"])
        self.changed(data)
        self.seek(action["frame"])
        self.tree.see(str(next(i for i,a in enumerate(actions) if a is action)))

    def preview_source(self, mode, preview):
        req=prepare_request(self.data, mode, full=False)
        if preview:
            req=with_legacy_seed(req,preview["battle_random_seed"])
            req.update(battle_random_seed=preview["battle_random_seed"], map_random_seed=preview["map_random_seed"])
            req.pop("end_frame",None)
            req.setdefault("scene_model","caster_combat")
        return load_document(req, self.pack)

    def change_mode(self, event=None):
        if self.data.get("format")==FORMAT:
            return
        mode=self.mode_key()
        self.source=self.preview_source(mode,self.preview)
        self.view=None
        self.show_summary(self.last_report)
        self.fill_tree()
        self.row=None
        self.preferred_kind=None
        self.refresh()

    def reset_preview(self):
        self.preview=None
        self.reset_seed_btn.pack_forget()
        self.change_mode()
        self.seek(int(self.frame.get()) if self.frame.get().isdigit() else 0)

    def replay_row(self, row, mode):
        self.preview=row
        self.axis_mode.set(MODES[mode])
        self.change_mode()
        self.reset_seed_btn.pack(side="right",padx=7,before=self.sim_btn)
        self.slider.configure(to=max(18000,row["through_frame"]))
        leak=row.get("first_leak")
        self.cell=None
        frame=max(0,leak["frame"]-1) if leak else row["through_frame"]
        self.seek(frame)
        # 只滚动到首漏前最近的输入，不选中它，避免进入临时去掉该手的编辑预览。
        actual={d["index"]:d.get("frame") for d in row.get("axis_decisions",())}
        previous=[(f,i) for i,a in enumerate(self.data["actions"])
                  if (f:=actual.get(i,a["frame"])) is not None and f<=frame and self.tree.exists(str(i))]
        if previous:
            self.tree.see(str(max(previous)[1]))

    def json_editor(self):
        win=tk.Toplevel(self.root);win.title("编辑地图与操作 JSON");win.geometry("780x560")
        box=tk.Text(win,undo=True,wrap="none",bg=DARK,fg=INK,insertbackground=INK,font=("Consolas",10))
        box.pack(fill="both",expand=True);box.insert("1.0",json.dumps(self.data,ensure_ascii=False,indent=2))
        def use():
            try: self.changed(json.loads(box.get("1.0","end-1c")))
            except (ValueError,KeyError,TypeError,OSError,IndexError) as err:
                messagebox.showerror("JSON 未能应用",str(err),parent=win);return
            win.destroy()
        ttk.Button(win,text="应用 JSON",command=use).pack(side="right",padx=8,pady=5)
        ttk.Button(win,text="取消",command=win.destroy).pack(side="right");win.transient(self.root);win.grab_set()

    def install(self, data, path, dirty, source=None):
        data=editable_document(data)
        pack=path if path and path.suffix.lower()==".arkmap" else None
        if source is None:source=load_document(deepcopy(data),pack)
        self.cancel()
        self.source,self.data,self.path,self.dirty=source,data,path,dirty
        self.pack = getattr(source, "pack", None)
        self.last_report = self.preview = None
        self.reset_seed_btn.pack_forget()
        self.axis_mode.set(MODES["conditional" if any("when" in a for a in data["actions"]) else "fixed"])
        external=data.get("format")==FORMAT
        self.mode_box.configure(state="disabled" if external else "readonly")
        self.sim_btn.configure(state="disabled" if external else "normal")
        self.rule_btn.configure(state="disabled" if external else "normal")
        self.only_rules.set(False)
        self.show_summary()
        self.map_info.set("")
        self.battle_info.set("")
        self.row=self.cell=self.view=None
        self.preferred_kind=None
        self.subtitle.set(source.title)
        size=sum(u["kind"]=="operator" for u in data["units"].values()) if data.get("format")==FORMAT else len(data["squad"])
        self.roster_label.set(f"编队 {size} 人")
        self.refresh_library()
        self.slider.configure(to=source.limit if source.limit is not None else max(18000,max((a["frame"] for a in data["actions"]),default=0)))
        self.title();self.fill_tree();self.seek(0);self.draw()

    def cancel(self):
        self.turn+=1
        if self.timer is not None:
            self.root.after_cancel(self.timer);self.timer=None
        if self.future is not None: self.future.cancel()

    def refresh(self):
        self.cancel()
        self.apply_btn.state(["disabled"])
        self.actor.configure(state="disabled",values=())
        self.kind.configure(state="disabled",values=())
        self.next_dp.set("—")
        try: f=int(self.frame.get())
        except ValueError: f=-1
        if f < 0:
            self.view=None;self.elapsed.set("—");self.dp.set("—");self.ruler.set("");self.bar["value"]=0
            self.notice.set("请输入非负整数帧")
            return
        self.elapsed.set(frame_time(f))
        self.notice.set("正在读取此帧…")
        self.dp.set("…");self.bar["value"]=0;self.ruler.set("")
        self.timer=self.root.after(75,self.compute)

    def compute(self):
        self.timer=None
        seq=self.turn
        f=int(self.frame.get())
        self.status.set(f"正在计算 F{f}…")
        future=self.pool.submit(self.source.view,f,self.cell,self.row)
        self.future=future
        def poll():
            if self.closed or seq!=self.turn: return
            if not future.done(): self.root.after(35,poll);return
            try: self.show(future.result())
            except Exception as e:
                self.view=None;self.draw();self.dp.set("—");self.ruler.set("")
                self.notice.set("此帧无法计算");self.status.set(str(e));self.actor.configure(values=())
                self.who.set("");self.what.set("");self.apply_btn.state(["disabled"])
        poll()

    def seek(self,f):
        maximum=self.source.limit
        if maximum is not None: f=min(f,maximum)
        f=max(0,int(f));self.busy=True
        if f>float(self.slider.cget("to")): self.slider.configure(to=f)
        self.frame.set(str(f));self.slider.set(f);self.busy=False;self.refresh()

    def frame_changed(self,*_):
        if self.busy: return
        try: f=int(self.frame.get())
        except ValueError: self.refresh();return
        if f<0: self.refresh();return
        self.seek(f)

    def slide(self,value):
        if not self.busy: self.seek(round(float(value)))

    def bump(self,n):
        try: self.seek(int(self.frame.get())+n)
        except ValueError: self.seek(0)

    def fill_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.quick.delete(0, "end")
        self.quick_indices=[]
        self.populating=True
        self.edit_rule_btn.configure(state="disabled")
        self.tree_hint.set("双击一条操作，可把固定帧改成条件触发" if self.data.get("format")!=FORMAT else "外部帧记录")
        try:
            on_map={}
            self.linked_cells={}
            for i,a in sorted(enumerate(self.data["actions"]),key=lambda t:t[1]["frame"]):
                uid=a.get("operator_id","");kind=a.get("kind","deploy");f=a["frame"]
                name=SUMMONS.get(uid,uid) if kind=="servant_withdraw" else self.source.names.get(uid,uid)
                pos=(a["row"],a["col"]) if "row" in a and "col" in a else on_map.get(uid)
                self.linked_cells[i]=pos
                spot=coord(*pos) if pos is not None else "—"
                if kind=="deploy" and pos is not None:on_map[uid]=pos
                if kind=="withdraw":on_map.pop(uid,None)
                rule=a.get("when")
                text=condition_text(rule,self.source.names,getattr(self.source,"enemy_names",{}))
                if rule:
                    self.quick_indices.append(i)
                    tests=rule.get("all",rule.get("any"))
                    first=tests[0]
                    brief=condition_text({"all":[first],"delay":rule.get("delay",1)},
                                         self.source.names,self.source.enemy_names)
                    key=first.get("target")
                    if key in self.source.enemy_choices:
                        brief=brief.replace(key,self.source.enemy_choices[key]["name"])
                    if len(tests)>1:
                        brief+=f" 等{len(tests)}项"
                    self.quick.insert("end",f"{i+1:>2}  F{f}  {name}{KINDS.get(kind,kind)}   {brief}")
                if rule and self.mode_key()=="fixed":
                    text="停用 · "+text
                if not rule and self.only_rules.get():
                    continue
                self.tree.insert("","end",iid=str(i),tags=("condition",) if rule else (),values=(
                    i+1,f,frame_time(f),name,KINDS.get(kind,kind),spot,DIRECTIONS.get(a.get("direction"),"—"),text,""))
            self.filter_btn.configure(state="normal" if self.quick_indices else "disabled")
            self.quick_title.set(f"条件操作  {len(self.quick_indices)}   ·   单击定位，双击编辑")
            self.show_shortcuts()
        finally:self.populating=False

    def show_shortcuts(self,event=None):
        if self.quick_indices and self.shortcuts.master.winfo_height()>=82:
            self.shortcuts.place(relwidth=1,relheight=1)
        else:
            self.shortcuts.place_forget()

    def filter_tree(self):
        self.fill_tree()
        self.new()

    def jump_rule(self,event=None,*,edit=False):
        if edit and event and self.quick_indices:
            pos=self.quick.nearest(event.y)
            bounds=self.quick.bbox(pos)
            if not bounds or not bounds[1]<=event.y<bounds[1]+bounds[3]:
                return
            self.quick.selection_clear(0,"end")
            self.quick.selection_set(pos)
        if not self.quick.curselection():
            return
        i=self.quick_indices[self.quick.curselection()[0]]
        self.tree.selection_set(str(i))
        self.tree.see(str(i))
        self.pick()
        if edit:
            self.conditions(i)

    def pick(self,event=None):
        sel=self.tree.selection()
        if self.populating or not sel or self.row==int(sel[0]):return
        self.row=int(sel[0]);a=self.data["actions"][self.row];uid=a.get("operator_id")
        self.quick.selection_clear(0,"end")
        if self.row in self.quick_indices:
            j=self.quick_indices.index(self.row)
            self.quick.selection_set(j)
            self.quick.see(j)
        if self.data.get("format")!=FORMAT:
            self.edit_rule_btn.configure(state="normal")
            rule=a.get("when")
            self.tree_hint.set((f"观察 F{rule.get('start',a['frame'])} 至 " +
                (f"F{rule['end']}" if 'end' in rule else "结算") + "  ·  " +
                condition_text(rule,self.source.names,self.source.enemy_names) +
                ("  ·  超时按原帧" if rule.get("fallback")=="frame" else "  ·  超时跳过"))
                if rule else "固定帧操作，点「编辑触发条件」设置观察窗口")
        self.cell=self.linked_cells[self.row]
        self.direction.set(DIRECTIONS.get(a.get("direction"),"右"))
        self.who.set(SUMMONS.get(uid,uid) if a.get("kind")=="servant_withdraw" else self.source.names.get(uid,uid))
        self.preferred_kind=KINDS.get(a.get("kind","deploy"),"")
        self.what.set(self.preferred_kind);self.seek(a["frame"])

    def new(self):
        self.row=None;self.preferred_kind=None;self.tree.selection_remove(self.tree.selection());self.refresh()
        self.quick.selection_clear(0,"end")
        self.edit_rule_btn.configure(state="disabled")
        self.tree_hint.set("")

    def click(self,e):
        if not getattr(self,"geometry",None):return
        x,y,size,rows=self.geometry
        pos=(rows-1-int((e.y-y)//size),int((e.x-x)//size))
        if pos in self.source.grid:
            self.cell=pos;self.draw();self.refresh()

    def hover(self,e):
        if not self.view or not getattr(self,"geometry",None):
            return
        x,y,size,rows=self.geometry
        pos=(rows-1-int((e.y-y)//size),int((e.x-x)//size))
        if pos not in self.view.grid:
            self.map_info.set("")
            return
        targets=[v for v in self.view.enemies if v["cell"]==pos]
        objects=[p.name for p in self.view.pieces if p.cell==pos]
        self.map_info.set("  ·  ".join([coord(*pos),*objects,*[
            f"{t['name']}  {t['instance']}  余血 {t['hp']:,.1f}" for t in targets]]))

    def show(self,v):
        self.view=v
        if v.frame!=int(self.frame.get()) and v.terminal:
            self.busy=True;self.frame.set(str(v.frame));self.slider.set(v.frame);self.busy=False
        self.dp.set(str(v.bar.get("dp","—")))
        self.elapsed.set(frame_time(v.frame))
        self.next_dp.set(next_dp_time(v.bar, v.terminal))
        length=v.bar.get("cycle_length",0);phase=v.bar.get("frame_in_cycle",0)
        self.bar["maximum"]=max(1,length-1)
        self.bar["value"]=self.bar["maximum"] if v.bar.get("stopped_at_cap") else phase
        self.ruler.set("费用已满" if v.bar.get("stopped_at_cap") else f"{phase} / {length-1} 帧" if length else "相位未记录")
        mode="新增操作" if self.row is None else f"编辑第 {self.row+1} 条"
        self.mode.set(mode);self.apply_btn.configure(text="添加操作" if self.row is None else "更新此条")
        self.del_btn.state(["disabled"] if self.row is None else ["!disabled"])
        title="点选地图格"
        if self.cell:
            t=v.grid[self.cell];title=f"{coord(*self.cell)}  {LABEL[t.terrain]}"+(" · 禁部署" if t.banned else " · 不可部署" if not t.buildable else "")
        self.selection.set(title)
        self.battle_info.set(f"生命 {v.life}   ·   击杀 {v.kills}   ·   在场敌人 {len(v.enemies)}" if v.life is not None else "")
        note="该条操作前" if self.row is not None else "本帧操作后"
        if self.row is not None and "when" in self.data["actions"][self.row] and self.mode_key()=="conditional":
            note="编辑预览 · 暂不执行选中条件操作"
        if self.preview:
            note+=f"   ·   第 {self.preview['index']} 局  {self.preview['battle_random_seed']} / {self.preview['map_random_seed']}"
            if self.preview.get("first_leak"):
                leak=self.preview["first_leak"]
                note+=f"   ·   首漏 F{leak['frame']}  {leak['name']}  {leak['instance']}"
        self.status.set(f"F{v.frame}   ·   {v.note}   ·   "+note)
        decisions={d["index"]:d for d in v.decisions}
        for i,a in enumerate(self.data["actions"]):
            if self.only_rules.get() and "when" not in a:
                continue
            status=v.receipts.get(i,"待执行" if a["frame"]>v.frame else "编辑中" if i==self.row else "—")
            if i in decisions:
                status=decision_text(decisions[i],v.frame,v.receipts.get(i),v.terminal)
            self.tree.set(str(i),"status",status)
        names=list(dict.fromkeys([*(c.name for c in v.choices),*v.locks]))
        if self.row is not None and not self.who.get():
            action=self.data["actions"][self.row]
            original=SUMMONS.get(action.get("operator_id")) if action.get("kind")=="servant_withdraw" else None
            if original in names:self.who.set(original)
        missing_summon = self.who.get() in SUMMONS.values() and self.who.get() not in names
        if self.row is not None and self.who.get() and self.who.get() not in names and not missing_summon:
            names.append(self.who.get())
        self.actor.configure(state="readonly",values=names)
        if self.who.get() not in names:self.who.set(names[0] if names and self.row is None else "")
        self.kinds();self.draw()

    def kinds(self):
        if not self.view:return
        choices=[c for c in self.view.choices if c.name==self.who.get()]
        labels=list(dict.fromkeys(KINDS[c.kind] for c in choices))
        self.kind.configure(state="readonly",values=labels)
        if self.preferred_kind:
            self.what.set(self.preferred_kind if self.preferred_kind in labels else "")
        elif self.what.get() not in labels:
            self.what.set(labels[0] if labels else "")
        self.selected()

    def change_actor(self,event):
        self.preferred_kind=None
        self.kinds()

    def change_kind(self,event):
        self.preferred_kind=self.what.get()
        self.selected()

    def choice(self):
        if self.view:
            return next((c for c in self.view.choices if c.name==self.who.get() and KINDS[c.kind]==self.what.get()),None)

    def selected(self):
        c=self.choice()
        self.face.configure(state="readonly" if c and c.kind in ("deploy","relay_deploy") else "disabled")
        self.apply_btn.state(["!disabled"] if c else ["disabled"])
        self.notice.set(self.view.locks.get(self.who.get()) or ("条件撤退 · 该格无对应召唤物时跳过" if c and c.kind=="servant_withdraw" else
                        "当前格无可用操作" if not c and self.cell else "点选地图格以查看可执行操作" if not c else ""))

    def apply(self):
        c=self.choice()
        if not c or self.apply_btn.instate(["disabled"]):return
        d=next((k for k,v in DIRECTIONS.items() if v==self.direction.get()),"RIGHT")
        draft=deepcopy(self.data)
        try:
            action_at(draft,self.row,int(self.frame.get()),self.cell,c,d)
            self.changed(draft)
        except (ValueError,KeyError,TypeError) as exc:
            messagebox.showerror("操作未更新",str(exc),parent=self.root)

    def delete(self):
        if self.row is not None:
            data=deepcopy(self.data)
            del data["actions"][self.row]
            self.changed(data)

    def changed(self,data):
        f=int(self.frame.get()) if self.frame.get().isdigit() else 0
        cell=self.cell
        self.install(data,self.path,True,load_document(deepcopy(data),self.pack))
        self.cell=cell if cell in self.source.grid else None
        self.seek(f)

    def draw(self):
        canvas=self.canvas;canvas.delete("all")
        if self.source is None:return
        grid=self.view.grid if self.view else self.source.grid
        rows=max(r for r,c in grid)+1;cols=max(c for r,c in grid)+1
        width,height=canvas.winfo_width(),canvas.winfo_height()
        size=min((width-38)/cols,(height-32)/rows)
        if size<3:return
        x=(width-size*cols+16)/2;y=(height-size*rows-8)/2
        self.geometry=x,y,size,rows
        pieces={}
        if self.view:
            for p in self.view.pieces:pieces.setdefault(p.cell,[]).append(p)
        enemies={}
        if self.view and self.overlay.get():
            for target in self.view.enemies:
                enemies.setdefault(target["cell"],[]).append(target)
        for (r,c),tile in grid.items():
            l=x+c*size;t=y+(rows-r-1)*size
            fill={"红门":"#fbe6e0","蓝门":"#dbeeff","压力板":"#fff0d0","滑轨":"#f1e7d4"}.get(tile.label,TERRAIN[tile.terrain])
            canvas.create_rectangle(l,t,l+size,t+size,fill=fill,outline="#929fa9")
            if c==0: canvas.create_text(l-9,t+size/2,text=coord(r,0)[:-1],fill=MUTED,font=("Consolas",9))
            if r==0: canvas.create_text(l+size/2,t+size+8,text=c+1,fill=MUTED,font=("Consolas",9))
            if tile.banned:
                canvas.create_line(l+4,t+4,l+size-4,t+size-4,fill="#a16666")
                canvas.create_line(l+size-4,t+4,l+4,t+size-4,fill="#a16666")
            present=pieces.get((r,c),[])
            if present:
                p=present[-1];symbol={"operator":"","summon":"◆","device":"◇"}.get(p.kind,"")
                text=p.name if size>=48 else p.name[:3]
                canvas.create_text(l+size/2,t+size*.53,text=symbol+text,fill=INK,
                                   font=("Microsoft YaHei UI",max(7,min(10,int(size/(max(len(text),2)+1)*.79))),"bold"))
                canvas.create_text(l+size-5,t+5,anchor="ne",text=ARROWS.get(p.direction,""),fill=INK,font=("Consolas",9))
            elif tile.label:
                canvas.create_text(l+size/2,t+size/2,text=tile.label,fill=INK,font=("Microsoft YaHei UI",8))
            foes=enemies.get((r,c),[])
            if foes and size>=16:
                lead=foes[0]
                if self.preview and self.preview.get("first_leak"):
                    key=self.preview["first_leak"]["instance"]
                    lead=next((e for e in foes if e["instance"]==key),lead)
                    if lead["instance"]==key:
                        canvas.create_rectangle(l+2,t+2,l+size-2,t+size-2,outline="#cd3d22",width=3)
                x1,y1=l+3,t+3
                dia=min(size*.40,16)
                canvas.create_oval(x1,y1,x1+dia,y1+dia,fill="#b33425",outline="")
                if dia>=10:
                    canvas.create_text(x1+dia/2,y1+dia/2,text=str(len(foes)),fill="white",font=("Consolas",8,"bold"))
                if lead["max_hp"]:
                    hp=max(0,min(1,lead["hp"]/lead["max_hp"]))
                    canvas.create_rectangle(l+4,t+size-6,l+size-4,t+size-3,fill="#c5cccf",outline="")
                    canvas.create_rectangle(l+4,t+size-6,l+4+(size-8)*hp,t+size-3,fill="#b33425",outline="")
            if (r,c)==self.cell:
                canvas.create_rectangle(l+1,t+1,l+size-1,t+size-1,outline=ACCENT,width=3)
        if self.cell and self.view:
            objs=[p.name+ARROWS.get(p.direction,"") for p in self.view.pieces if p.cell==self.cell]
            if objs:
                t=grid[self.cell]
                self.selection.set(f"{coord(*self.cell)}  {LABEL[t.terrain]}  "+ " / ".join(objs))

    def close(self):
        if not self.confirm():return
        self.closed=True;self.cancel();self.pool.shutdown(wait=False,cancel_futures=True);self.root.destroy()


def main():
    if sys.argv[1:2] == ["--solve"]:
        from tools.axis_solve import main as solve_main
        raise SystemExit(solve_main(sys.argv[2:]))
    if sys.argv[1:2] == ["--plan"]:
        from tools.axis_plan import main as plan_main
        raise SystemExit(plan_main(sys.argv[2:]))
    if "--simulate" in sys.argv[1:]:
        raise SystemExit(batch_main(sys.argv[1:]))
    root=tk.Tk()
    try: Panel(root,sys.argv[1] if len(sys.argv)>1 else None)
    except (OSError,ValueError,KeyError,TypeError) as err:
        messagebox.showerror("无法打开操作轴",str(err),parent=root);Panel(root)
    root.mainloop()


if __name__=="__main__":
    main()
