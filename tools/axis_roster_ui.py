"""在当前关卡 JSON 中编辑编队的两个小窗口。"""
import tkinter as tk
from tkinter import messagebox, ttk

from tools.axis_roster import EXTERNAL_NUMBERS, PROGRESS, Roster, external_defaults, roster_catalog


class RosterDialog:
    def __init__(self, parent, data, board, save):
        self.draft = Roster(data, board)
        self.save = save
        self.win = tk.Toplevel(parent)
        self.win.title("编辑编队")
        self.win.transient(parent)
        self.win.grab_set()
        self.win.geometry("530x415")
        frame = ttk.Frame(self.win, padding=12)
        frame.pack(fill="both", expand=True)
        self.count = tk.StringVar()
        ttk.Label(frame, textvariable=self.count).pack(anchor="w", pady=(0, 6))
        columns = ("name", "skill", "module")
        self.tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse", height=10)
        titles = ("干员", "费用", "再部署（帧）") if self.draft.external else ("干员", "技能", "模组")
        for col, title in zip(columns, titles):
            self.tree.heading(col, text=title, anchor="w")
            self.tree.column(col, width=115, anchor="w")
        scroll = ttk.Scrollbar(frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        buttons = ttk.Frame(frame)
        buttons.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(buttons, text="添加…", command=lambda: self.edit(None)).pack(side="left")
        ttk.Button(buttons, text="编辑…", command=self.edit_selected).pack(side="left", padx=3)
        ttk.Button(buttons, text="移出", command=self.remove).pack(side="left")
        ttk.Button(buttons, text="保存编队和操作轴", command=self.finish).pack(side="right")
        ttk.Button(buttons, text="取消", command=self.win.destroy).pack(side="right", padx=3)
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self.edit_selected())
        self.tree.bind("<Return>", lambda e: self.edit_selected())
        self.refresh()

    def refresh(self, active=None):
        self.tree.delete(*self.tree.get_children())
        d=self.draft
        self.count.set(f"当前编队　{len(d.ids)} 人")
        for uid in d.ids:
            row=d.record(uid)
            if d.external:
                values=(row["name"],row.get("cost","—"),row.get("redeploy_frames","—"))
            else:
                try:
                    card=d.loadout(uid,row)
                    module=card["module_info"]
                    values=(d.name(uid),f"S{card['skill']}" if card["skill"] else "无技能",
                            f"{module['typeIcon'].upper()} {card['module_level']}级" if module else "无模组")
                except (ValueError, KeyError):
                    values=(d.name(uid),row.get("skill","—"),row.get("module") or "—")
            self.tree.insert("", "end", iid=uid, values=values)
        if active in d.ids:
            self.tree.selection_set(active)
            self.tree.see(active)

    def edit_selected(self):
        if self.tree.selection():
            self.edit(self.tree.selection()[0])

    def edit(self, uid):
        OperatorDialog(self, uid)

    def remove(self):
        selected=self.tree.selection()
        if not selected:return
        uid=selected[0]
        if messagebox.askyesno("移出干员",f"移出{self.draft.name(uid)}，并清理该干员与所属召唤物的操作、逐帧记录，以及观察该干员的条件操作？",
                               parent=self.win):
            self.draft.remove(uid)
            self.refresh()

    def finish(self):
        try:
            if self.save(self.draft.data,self.win):self.win.destroy()
        except (ValueError, OSError, TypeError, KeyError) as e:
            messagebox.showerror("编队未保存",str(e),parent=self.win)


class OperatorDialog:
    def __init__(self, owner, uid):
        self.owner, self.draft, self.uid = owner, owner.draft, uid
        self.win = tk.Toplevel(owner.win)
        self.win.title("编辑干员" if uid else "添加干员")
        self.win.transient(owner.win)
        self.win.grab_set()
        self.win.resizable(False, False)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.body=ttk.Frame(self.win,padding=12)
        self.body.pack(fill="both",expand=True)
        self.vars={}
        self.fields={}
        self.next_row=0
        self.options=roster_catalog()
        self.by_name={v["name"]:k for k,v in self.options.items()}
        self.note=tk.StringVar()
        if self.draft.external:
            self.external_fields()
        else:
            self.native_fields()
        ttk.Label(self.body,textvariable=self.note,foreground="#8c332b",wraplength=330).grid(
            row=self.next_row,column=0,columnspan=2,sticky="w",pady=(5,0))
        buttons=ttk.Frame(self.body)
        buttons.grid(row=self.next_row+1,column=0,columnspan=2,sticky="e",pady=(6,0))
        ttk.Button(buttons,text="取消",command=self.close).pack(side="right")
        ttk.Button(buttons,text="确定",command=self.submit).pack(side="right",padx=4)
        self.win.bind("<Escape>",lambda e:self.close())
        self.win.bind("<Return>",lambda e:self.submit())

    def field(self, key, label, value="", *, choices=None, state=None):
        ttk.Label(self.body,text=label).grid(row=self.next_row,column=0,sticky="w",pady=3,padx=(0,10))
        var=tk.StringVar(value="" if value is None else str(value))
        if choices is None:
            widget=ttk.Entry(self.body,textvariable=var,width=32)
        else:
            widget=ttk.Combobox(self.body,textvariable=var,values=choices,width=30,state="readonly")
        if state:widget.configure(state=state)
        widget.grid(row=self.next_row,column=1,sticky="ew",pady=3)
        self.next_row+=1
        self.vars[key],self.fields[key]=var,widget
        return widget

    def native_fields(self):
        name=self.draft.name(self.uid) if self.uid else ""
        candidates=sorted(n for n,k in self.by_name.items() if k not in self.draft.ids)
        actor=self.field("name","干员",name,choices=[name] if self.uid else candidates)
        actor.bind("<<ComboboxSelected>>",lambda e:self.bind_equipment())
        self.field("skill","技能",choices=[])
        self.field("module","模组",choices=[])
        for k,label in zip(PROGRESS,("精英阶段","等级","潜能","技能等级","模组等级")):
            self.field(k,label)
        self.fields["module"].bind("<<ComboboxSelected>>",lambda e:self.module_state())
        self.fields["skill"].bind("<<ComboboxSelected>>",lambda e:self.skill_state())
        if self.uid:
            self.bind_equipment(self.draft.record(self.uid))

    def bind_equipment(self, row=None):
        uid=self.uid or self.by_name.get(self.vars["name"].get())
        if not uid or uid not in self.options:return
        opt=self.options[uid]
        self.skills={f"{s}  {name}":int(s[1:]) for s,name in opt["skills"].items()} or {"无技能":None}
        self.modules={"无模组":None,**{f"{s}  {m['name']}":m["id"] for s,m in opt["modules"].items()}}
        skill=next(iter(self.skills.values()))
        module=next((m for m in self.modules.values() if m),None)
        values=self.draft.loadout(uid, row if row is not None else dict(skill=skill,module=module))
        for k,mapping in (("skill",self.skills),("module",self.modules)):
            self.fields[k].configure(values=list(mapping))
            self.vars[k].set(next(label for label,code in mapping.items() if code==values[k]))
        for k in PROGRESS:
            self.vars[k].set(values[k] if values[k] is not None else "")
        self.skill_state()
        self.module_state()

    def module_state(self):
        present=self.modules.get(self.vars["module"].get()) is not None
        self.fields["module_level"].configure(state="normal" if present else "disabled")
        if not present:self.vars["module_level"].set("")

    def skill_state(self):
        present=self.skills.get(self.vars["skill"].get()) is not None
        self.fields["skill_level"].configure(state="normal" if present else "disabled")
        if not present:self.vars["skill_level"].set("")

    def external_fields(self):
        row=self.draft.record(self.uid) if self.uid else {}
        self.ground={"高台":["high"],"地面":["ground"],"高台和地面":["high","ground"]}
        terrain=row.get("terrain",["high"])
        key=next((k for k,v in self.ground.items() if set(v)==set(terrain)),None)
        if key is None:
            key="原地形";self.ground[key]=terrain
        self.field("name","干员名",row.get("name",""),choices=sorted(self.by_name),state="normal").bind(
            "<<ComboboxSelected>>",lambda e:self.match_external())
        self.field("id","单位 ID",self.uid or "",state="readonly" if self.uid else "normal")
        self.field("terrain","部署地形",key,choices=list(self.ground))
        for k,label in zip(EXTERNAL_NUMBERS,("部署费用","撤退返费","再部署（帧）","开技后冷却（帧）")):
            self.field(k,label,row.get(k))

    def match_external(self):
        uid=self.by_name.get(self.vars["name"].get())
        if not self.uid and uid:
            self.vars["id"].set(uid)
            for key,value in external_defaults(uid).items():
                self.vars[key].set(value)

    def submit(self):
        try:
            name=self.vars["name"].get().strip()
            if self.draft.external:
                uid=self.uid or self.vars["id"].get().strip() or self.by_name.get(name)
                values=dict(name=name,terrain=self.ground[self.vars["terrain"].get()])
                numbers=EXTERNAL_NUMBERS
            else:
                uid=self.uid or self.by_name.get(name)
                if not uid or not hasattr(self,"skills"):
                    raise ValueError("请先选择干员")
                values=dict(skill=self.skills[self.vars["skill"].get()],module=self.modules[self.vars["module"].get()])
                numbers=PROGRESS
            for k in numbers:
                raw=self.vars[k].get().strip()
                if raw and not raw.isdecimal():
                    raise ValueError("数值须为非负整数")
                if raw or self.draft.external:values[k]=int(raw) if raw else None
            self.draft.put(uid,values,new=self.uid is None)
        except (ValueError,KeyError,TypeError) as e:
            self.note.set(str(e));return
        self.owner.refresh(uid)
        self.close()

    def close(self):
        self.win.destroy()
        self.owner.win.grab_set()
