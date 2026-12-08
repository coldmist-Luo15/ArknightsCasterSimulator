"""Windows 离线调轴面板。python -m tools.axis_panel [请求.json]"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine import __version__
from tools.axis_document import (
    DIRECTIONS, FORMAT, KINDS, SUMMONS, action_at, coord, editable_document, frame_time, load_document, next_dp_time, write_json,
)
from tools.axis_library import import_stage, library_files, library_location
from tools.axis_roster_ui import RosterDialog

ASSETS = (Path(sys._MEIPASS) / "tools" if getattr(sys, "frozen", False)
          else Path(__file__).resolve().parent) / "panel_assets"
BG, CARD, INK, MUTED = "#f0f0f0", "#f7f7f7", "#202020", "#575b60"
ACCENT, DARK = "#245486", "#ffffff"
TERRAIN = {"ground": "#fafafa", "high": "#c8cbce", "all": "#e3e5e6", "void": "#a1a5a8"}
LABEL = {"ground":"地面", "high":"高台", "all":"全类型", "void":"空地"}
ARROWS = {"UP":"↑","DOWN":"↓","LEFT":"←","RIGHT":"→"}


def file_data(path):
    return json.loads(Path(path).read_bytes())


class Panel:
    def __init__(self, root, path=None, *, library=None):
        self.root = root
        root.title(f"arkskill {__version__} · 逐帧调轴")
        root.geometry("1060x720")
        root.minsize(850,615)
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
        if path:
            self.load_path(Path(path))
        if self.library_error:
            messagebox.showwarning("关卡存放器不可用", self.library_error, parent=root)
        root.bind("<Control-o>",lambda e:self.open())
        root.bind("<Control-s>",lambda e:self.save())
        root.bind("<Control-Shift-S>",lambda e:self.save(True))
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
        s.configure("TButton",padding=(6,2))
        s.configure("Treeview",rowheight=23)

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
        ttk.Button(top,text="导入 JSON",width=9,command=self.open).pack(side="left",padx=2)
        ttk.Button(top,textvariable=self.roster_label,width=10,command=self.edit_roster).pack(side="left",padx=2)
        for name,fn in (("编辑 JSON",self.json_editor),("保存",self.save),("另存为",lambda:self.save(True))):
            ttk.Button(top,text=name,width=8,command=fn).pack(side="left",padx=2)
        mid=ttk.Frame(root,style="App.TFrame",padding=(14,0,14,7)); mid.pack(fill="both",expand=True)
        mid.columnconfigure(0,weight=1); mid.rowconfigure(0,weight=1)
        left=ttk.Frame(mid,style="Card.TFrame",padding=8); left.grid(row=0,column=0,sticky="nsew",padx=(0,8))
        ttk.Label(left,textvariable=self.subtitle,style="Section.TLabel").pack(anchor="w",pady=(2,6),padx=3)
        self.canvas=tk.Canvas(left,background=DARK,highlightthickness=0,width=380,height=200)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.canvas.bind("<Button-1>",self.click)
        ttk.Label(left,text="白色  地面     灰色  高台     ╳  禁部署     ◆  召唤物     ◇  装置",style="CardDim.TLabel").pack(anchor="w",padx=3,pady=(5,0))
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
        bottom=ttk.Frame(root,style="Card.TFrame",padding=(10,5));bottom.pack(fill="x",padx=14)
        ttk.Label(bottom,text="操作轴",style="Section.TLabel").pack(anchor="w",pady=(0,3))
        wrap=ttk.Frame(bottom,style="Card.TFrame");wrap.pack(fill="x")
        columns=("frame","time","who","kind","tile","dir","status")
        self.tree=ttk.Treeview(wrap,columns=columns,show="headings",height=6,selectmode="browse")
        for k,name,width in zip(columns,("帧","时间","对象","操作","关联站位","朝向","回执"),(65,80,134,105,75,65,150)):
            self.tree.heading(k,text=name,anchor="w");self.tree.column(k,width=width,minwidth=36,anchor="w")
        scroll=ttk.Scrollbar(wrap,orient="vertical",command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");self.tree.pack(fill="x",expand=True)
        self.tree.bind("<<TreeviewSelect>>",self.pick)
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
        label="内置练习场"
        if self.path:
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
        files=filedialog.askopenfilenames(title="导入关卡 JSON",filetypes=[("JSON 文件","*.json")],parent=self.root)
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
            self.load_path(None)

    def save(self, choose=False):
        path=self.path
        if choose or not path:
            name=filedialog.asksaveasfilename(defaultextension=".json",initialfile=path.name if path else "我的操作轴.json",
                                                initialdir=path.parent if path else self.library,
                                                filetypes=[("JSON 文件","*.json")],parent=self.root)
            if not name: return False
            path=Path(name)
        try: write_json(path,self.data)
        except (ValueError,OSError) as e:
            messagebox.showerror("保存失败",str(e),parent=self.root);return False
        self.path=path;self.dirty=False;self.title();self.refresh_library();self.status.set(f"已保存  {path}");return True

    def edit_roster(self):
        RosterDialog(self.root,self.data,self.source,self.save_roster)

    def save_roster(self, data, parent):
        board=load_document(deepcopy(data))
        path=self.path
        if path is None:
            name=filedialog.asksaveasfilename(parent=parent,initialdir=self.library,initialfile="我的操作轴.json",
                                              defaultextension=".json",filetypes=[("JSON 文件","*.json")])
            if not name:return False
            path=Path(name)
        f=int(self.frame.get()) if self.frame.get().isdigit() else 0
        cell=self.cell
        write_json(path,data)
        self.install(data,path,False,board)
        self.cell=cell if cell in board.grid else None
        self.seek(f)
        return True

    def title(self):
        name=self.path.name if self.path else "未命名操作轴"
        self.root.title(f"{'● ' if self.dirty else ''}{name}  ·  arkskill {__version__} 逐帧调轴")

    def json_editor(self):
        win=tk.Toplevel(self.root);win.title("编辑地图与操作 JSON");win.geometry("780x560")
        box=tk.Text(win,undo=True,wrap="none",bg=DARK,fg=INK,insertbackground=INK,font=("Consolas",10))
        box.pack(fill="both",expand=True);box.insert("1.0",json.dumps(self.data,ensure_ascii=False,indent=2))
        def use():
            try: self.install(json.loads(box.get("1.0","end-1c")),self.path,True)
            except (ValueError,KeyError,TypeError,OSError,IndexError) as err:
                messagebox.showerror("JSON 未能应用",str(err),parent=win);return
            win.destroy()
        ttk.Button(win,text="应用 JSON",command=use).pack(side="right",padx=8,pady=5)
        ttk.Button(win,text="取消",command=win.destroy).pack(side="right");win.transient(self.root);win.grab_set()

    def install(self, data, path, dirty, source=None):
        data=editable_document(data)
        if source is None:source=load_document(deepcopy(data))
        self.cancel()
        self.source,self.data,self.path,self.dirty=source,data,path,dirty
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
        self.populating=True
        try:
            for item in self.tree.get_children():self.tree.delete(item)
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
                self.tree.insert("","end",iid=str(i),values=(f,frame_time(f),name,KINDS.get(kind,kind),spot,DIRECTIONS.get(a.get("direction"),"—"),""))
        finally:self.populating=False

    def pick(self,event=None):
        sel=self.tree.selection()
        if self.populating or not sel or self.row==int(sel[0]):return
        self.row=int(sel[0]);a=self.data["actions"][self.row];uid=a.get("operator_id")
        self.cell=self.linked_cells[self.row]
        self.direction.set(DIRECTIONS.get(a.get("direction"),"右"))
        self.who.set(SUMMONS.get(uid,uid) if a.get("kind")=="servant_withdraw" else self.source.names.get(uid,uid))
        self.preferred_kind=KINDS.get(a.get("kind","deploy"),"")
        self.what.set(self.preferred_kind);self.seek(a["frame"])

    def new(self):
        self.row=None;self.preferred_kind=None;self.tree.selection_remove(self.tree.selection());self.refresh()

    def click(self,e):
        if not getattr(self,"geometry",None):return
        x,y,size,rows=self.geometry
        pos=(rows-1-int((e.y-y)//size),int((e.x-x)//size))
        if pos in self.source.grid:
            self.cell=pos;self.draw();self.refresh()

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
        self.status.set(f"F{v.frame}   ·   {v.note}   ·   "+("该条操作前" if self.row is not None else "本帧操作后"))
        for i,a in enumerate(self.data["actions"]):
            self.tree.set(str(i),"status",v.receipts.get(i,"待执行" if a["frame"]>v.frame else "编辑中" if i==self.row else "—"))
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
        action_at(self.data,self.row,int(self.frame.get()),self.cell,c,d)
        self.changed()

    def delete(self):
        if self.row is not None:
            del self.data["actions"][self.row];self.changed()

    def changed(self):
        self.cancel();self.source=load_document(deepcopy(self.data));self.row=None;self.dirty=True;self.preferred_kind=None
        self.view=None;self.title();self.fill_tree();self.refresh()

    def draw(self):
        canvas=self.canvas;canvas.delete("all")
        if self.source is None:return
        grid=self.source.grid
        rows=max(r for r,c in grid)+1;cols=max(c for r,c in grid)+1
        width,height=canvas.winfo_width(),canvas.winfo_height()
        size=min((width-38)/cols,(height-32)/rows)
        if size<3:return
        x=(width-size*cols+16)/2;y=(height-size*rows-8)/2
        self.geometry=x,y,size,rows
        pieces={}
        if self.view:
            for p in self.view.pieces:pieces.setdefault(p.cell,[]).append(p)
        for (r,c),tile in grid.items():
            l=x+c*size;t=y+(rows-r-1)*size
            canvas.create_rectangle(l,t,l+size,t+size,fill=TERRAIN[tile.terrain],outline="#868b8e")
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
    root=tk.Tk()
    try: Panel(root,sys.argv[1] if len(sys.argv)>1 else None)
    except (OSError,ValueError,KeyError,TypeError) as err:
        messagebox.showerror("无法打开操作轴",str(err),parent=root);Panel(root)
    root.mainloop()


if __name__=="__main__":
    main()
