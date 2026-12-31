"""逐手选择观察对象、观察区间和动作。条件操作可在目标尚未就绪时预先编排。"""
import tkinter as tk
from tkinter import messagebox, ttk
from copy import deepcopy

from arkengine.action_timeline import DEPLOY_SIGNALS, HP_SIGNALS, MYSTIC_OPERATORS, SIGNALS, validate_when
from tools.axis_document import Choice, DIRECTIONS, KINDS, SUMMONS, action_at, coord, parse_coord

KINDS_UI = {**KINDS, "servant_withdraw": "撤退召唤物"}
BY_NAME = {name: key for key, (name, _) in SIGNALS.items()}


def condition_text(rule, names, enemies):
    if not rule:
        return "固定帧"
    tests = rule.get("all", rule.get("any"))
    parts = []
    for test in tests:
        k = test["type"]
        label = SIGNALS[k][0]
        if "actor" in test:
            who = names.get(test["actor"], test["actor"])
            label = label.replace("干员", who) if "干员" in label else who + " · " + label
        if "target" in test:
            label = label.replace("指定敌人", test["target"])
        if "targets" in test:
            label = label.replace("指定实例组", "、".join(test["targets"]))
        if "enemy" in test:
            label = label.replace("指定种类", enemies.get(test["enemy"], test["enemy"]))
        if "value" in test:
            label = label.replace(" %", "") + str(test["value"]) + ("%" if k in HP_SIGNALS else "")
        if "row" in test:
            label += " " + coord(test["row"], test["col"])
        parts.append(label)
    delay = rule.get("delay", 1)
    stable = rule.get("stable_frames", 1)
    hold = f" 连续 {stable} 帧" if stable > 1 else ""
    return (" 且 " if "all" in rule else " 或 ").join(parts) + hold + (f"  +{delay} 帧" if delay else "  同帧")


def decision_text(record, frame, receipt=None, ended=False):
    status = record["status"]
    if status == "waiting":
        return "未触发 · 已结算" if ended else "待触发"
    if status == "skipped":
        return f"F{record['observed']} 超时跳过"
    tag = "兜底" if status == "fallback" else "触发"
    when = record["frame"]
    if frame < when:
        return f"{tag} · F{when} " + ("未到已结算" if ended else "待执行")
    return f"F{when} {tag} · {receipt or '未确认'}"


def int_input(text, label):
    try:
        n = int(text)
    except ValueError:
        raise ValueError(f"{label}须为整数") from None
    if n < 0:
        raise ValueError(f"{label}不能小于 0")
    return n


class SignalRow:
    def __init__(self, parent, dialog, test):
        self.dialog = dialog
        self.line = ttk.Frame(parent)
        self.line.pack(fill="x", pady=3)
        self.line.columnconfigure(1, weight=1)
        self.signal = ttk.Combobox(self.line, state="readonly", width=23)
        self.available_signals()
        self.signal.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.signal.set(SIGNALS[test["type"]][0])
        self.subject = ttk.Combobox(self.line, width=29)
        self.subject.grid(row=0, column=1, sticky="ew", padx=(0, 6))
        self.value = ttk.Entry(self.line, width=8)
        self.value.grid(row=0, column=2, padx=(0, 6))
        self.place = ttk.Entry(self.line, width=7)
        self.place.grid(row=0, column=3, padx=(0, 6))
        ttk.Button(self.line, text="移除", width=5, command=self.remove).grid(row=0, column=4)
        self.signal.bind("<<ComboboxSelected>>", lambda _: self.refresh({}))
        self.refresh(test)

    def available_signals(self):
        blocked = {"not_stunned"} if self.dialog.board.shared else {"deploy_rejected", "carp_exposed"}
        if self.dialog.board.shared or not MYSTIC_OPERATORS.intersection(self.dialog.actors.values()):
            blocked.add("stored_energy")
        if self.dialog.kind.get() != KINDS_UI["skill"]:
            blocked.update(("enemy_in_base_range", "enemies_in_base_range"))
        self.signal.configure(values=[name for name, k in BY_NAME.items() if k not in blocked])

    def refresh(self, test):
        signal = BY_NAME[self.signal.get()]
        fields = SIGNALS[signal][1].split()
        d = self.dialog
        self.choices = {}
        key = next((k for k in ("actor", "enemy", "target", "targets") if k in fields), None)
        if key == "actor":
            self.choices = d.units if signal in DEPLOY_SIGNALS else d.actors
            if signal == "stored_energy":
                self.choices = {name: uid for name, uid in d.actors.items() if uid in MYSTIC_OPERATORS}
        elif key == "enemy":
            self.choices = d.species
        elif key == "target":
            self.choices = d.targets
        self.subject.configure(values=list(self.choices), state="normal" if key in ("target", "targets") else
                               "readonly" if self.choices else "disabled")
        selected = test.get(key, self.choices.get(d.who.get()) if key == "actor" else None)
        if key == "targets":
            selected = ",".join(selected or [])
        default = next(iter(self.choices), "")
        if key == "target" and d.suggested:
            default = d.suggested
        self.subject.set(next((text for text, ref in self.choices.items() if ref == selected), selected or default))
        for widget, enabled, value in (
            (self.value, "value" in fields, test.get("value", 30 if signal in HP_SIGNALS else 1)),
            (self.place, "cell" in fields, coord(test["row"], test["col"]) if "row" in test else d.location.get())):
            widget.configure(state="normal")
            widget.delete(0, "end")
            if enabled:
                widget.insert(0, str(value))
            else:
                widget.configure(state="disabled")

    def result(self):
        signal = BY_NAME[self.signal.get()]
        test = dict(type=signal)
        for field in SIGNALS[signal][1].split():
            if field == "value":
                test[field] = int_input(self.value.get(), "阈值")
            elif field == "cell":
                test["row"], test["col"] = parse_coord(self.place.get())
            elif field == "targets":
                test[field] = [s.strip() for s in self.subject.get().replace("，", ",").split(",")]
            else:
                text = self.subject.get().strip()
                test[field] = self.choices.get(text, text)
        return test

    def remove(self):
        self.dialog.rows.remove(self)
        self.line.destroy()


class ConditionDialog:
    def __init__(self, panel, index=None):
        self.panel, self.index = panel, index
        b = panel.source
        self.board = b
        self.actors = {b.names.get(k, k): k for k in b.squad_ids}
        self.units = dict(self.actors)
        if b.shared:
            self.units.update((b.names.get(k, k), k) for k in b.scene.recal.token_cards)
        choices = dict(b.enemy_choices)
        if panel.view:
            for enemy in panel.view.enemies:
                choices.setdefault(enemy["instance"], dict(name=enemy["name"], route="动态"))
        self.targets = {f"{key}  ·  {r['name']}  ·  路线 {r['route']}": key for key, r in choices.items()}
        self.species = {f"{name}  ·  {key}": key for key, name in b.enemy_names.items()}
        self.suggested = ""
        if panel.view:
            under = {e["instance"] for e in panel.view.enemies if e["cell"] == panel.cell}
            self.suggested = next((text for text, key in self.targets.items() if key in under), "")
        self.old = panel.data["actions"][index] if index is not None else {}
        prior = self.old.get("when", {})
        current = panel.choice()
        uid = self.old.get("operator_id") or (current.uid if current else self.units.get(panel.who.get()))
        who = next((n for n, k in self.units.items() if k == uid), next(iter(self.units)))
        kind = self.old.get("kind", "deploy") if self.old else "withdraw"
        if not self.old and current and current.kind == "servant_withdraw":
            kind = "servant_withdraw"
        self.win = win = tk.Toplevel(panel.root)
        win.transient(panel.root)
        win.title("新增条件操作" if index is None else f"第 {index + 1} 条 · 触发条件与动作")
        win.resizable(True, True)
        win.minsize(760, 485)
        win.geometry(f"{min(890, win.winfo_screenwidth()-50)}x{min(575, win.winfo_screenheight()-90)}")
        body = ttk.Frame(win, padding=(16, 12))
        body.pack(fill="both", expand=True)
        frame = self.old.get("frame", int(panel.frame.get()) if panel.frame.get().isdecimal() else 0)
        pos = (self.old["row"], self.old["col"]) if "row" in self.old else panel.cell
        self.location = tk.StringVar(win, value=coord(*pos) if pos is not None else "")
        self.who = tk.StringVar(win, value=who)
        self.kind = tk.StringVar(win, value=KINDS_UI.get(kind, kind))
        self.face = tk.StringVar(win, value=DIRECTIONS.get(self.old.get("direction"), panel.direction.get()))
        self.frame = tk.StringVar(win, value=str(frame))
        self.start = tk.StringVar(win, value=str(prior.get("start", frame)))
        self.end = tk.StringVar(win, value=str(prior.get("end") if prior.get("end") is not None else ""))
        self.delay = tk.StringVar(win, value=str(prior.get("delay", 1)))
        self.stable = tk.StringVar(win, value=str(prior.get("stable_frames", 1)))
        self.fallback = tk.StringVar(win, value="按原定帧" if prior.get("fallback") == "frame" else "跳过")
        self.logic = tk.StringVar(win, value="任一满足" if "any" in prior else "全部满足")

        def line(title, fields):
            box = ttk.LabelFrame(body, text=title, padding=(10, 6))
            box.pack(fill="x", pady=(0, 9))
            widgets = []
            for col, (label, var, options, width) in enumerate(fields):
                ttk.Label(box, text=label).grid(row=0, column=col, sticky="w")
                item = ttk.Combobox(box, state="readonly", values=options, textvariable=var, width=width) if options else (
                    ttk.Entry(box, textvariable=var, width=width))
                item.grid(row=1, column=col, sticky="ew", padx=(0, 8), pady=(3, 5))
                box.columnconfigure(col, weight=1)
                widgets.append(item)
            return widgets

        self.inputs = line("要执行的操作", [
            ("干员或装置", self.who, list(self.units), 13), ("操作", self.kind, list(KINDS_UI.values()), 12),
            ("操作格", self.location, None, 7), ("朝向", self.face, list(DIRECTIONS.values()), 5),
            ("原定帧（帧数轴）", self.frame, None, 12)])
        self.inputs[1].bind("<<ComboboxSelected>>", self.action_state)
        self.rows = []
        self.action_state()
        line("在本局首次满足条件时执行一次", [
            ("开始帧", self.start, None, 10), ("截止帧（可空）", self.end, None, 12),
            ("连续满足帧数", self.stable, None, 8), ("延迟帧数", self.delay, None, 7),
            ("超时处理", self.fallback, ["跳过", "按原定帧"], 11),
            ("多条件组合", self.logic, ["全部满足", "任一满足"], 11)])
        header = ttk.Frame(body)
        header.pack(fill="x")
        ttk.Label(header, text="观察条件", width=27).pack(side="left")
        ttk.Label(header, text="观察对象（敌人实例可手输）").pack(side="left")
        ttk.Label(header, text="数值          观察格                 ").pack(side="right")
        wrap = ttk.Frame(body)
        wrap.pack(fill="both", expand=True)
        canvas = tk.Canvas(wrap, height=90, highlightthickness=0)
        bar = ttk.Scrollbar(wrap, command=canvas.yview)
        bar.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side="left", fill="both", expand=True)
        self.entries = ttk.Frame(canvas)
        holder = canvas.create_window(0, 0, window=self.entries, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(holder, width=e.width))
        self.entries.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        for test in prior.get("all", prior.get("any", [dict(type="enemy_killed")])):
            self.add(test)

        def more():
            self.add(dict(type="deployed"))
            win.update_idletasks()
            canvas.yview_moveto(1)

        ttk.Button(body, text="＋ 添加并列条件", command=more).pack(anchor="w", pady=(4, 5))
        ttk.Label(body, text="0 帧在输入前判断，1 帧在帧末观察、下帧执行。普通图帧初操作和观察主动撤退至少延迟 1 帧。\n"
                  "实例组用逗号分隔 ID。击杀事件看当帧，已击杀含此前，漏敌不计。扣费后余费按观察时点估算，不含后续操作。",
                  foreground="#475569", wraplength=770).pack(fill="x", pady=(0, 8))
        buttons = ttk.Frame(body)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="改为固定帧", command=lambda: self.save(False)).pack(side="left")
        ttk.Button(buttons, text="保存条件操作", command=self.save).pack(side="right")
        ttk.Button(buttons, text="取消", command=win.destroy).pack(side="right", padx=6)
        win.bind("<Escape>", lambda _: win.destroy())
        win.bind("<Destroy>", self.release_window)
        win.grab_set()

    def release_window(self, event):
        if event.widget is self.win:
            self.rows.clear()
            if getattr(self.panel,"rule",None) is self:
                self.panel.rule=None

    def add(self, test):
        self.rows.append(SignalRow(self.entries, self, test))

    def action_state(self, event=None):
        for row in self.rows:
            row.available_signals()
        deploy = self.kind.get() in ("部署", "部署中继器")
        self.inputs[2].configure(state="normal" if deploy or self.kind.get() == "撤退召唤物" else "disabled")
        self.inputs[3].configure(state="readonly" if deploy else "disabled")

    def build(self, conditional):
        uid = self.units[self.who.get()]
        kind = next((k for k, name in KINDS_UI.items() if name == self.kind.get()), None)
        if not kind:
            raise ValueError("请选择可编辑的操作类型")
        if kind == "chant_stop" and uid != "char_4141_marcil":
            raise ValueError("停止吟唱只适用于玛露西尔")
        cell = None
        extra = {}
        if kind in ("deploy", "relay_deploy", "servant_withdraw"):
            cell = parse_coord(self.location.get())
            if cell not in self.board.grid:
                raise ValueError("操作格超出地图")
        if kind == "servant_withdraw" and uid not in SUMMONS:
            raise ValueError("请先选择召唤物所属的干员")
        if kind in ("relay_deploy", "relay_withdraw"):
            if uid != "char_4229_aphris":
                raise ValueError("中继器操作需要谬因")
            if kind == "relay_withdraw" and not self.old.get("relay"):
                raise ValueError("请先在地图上选择中继器、添加撤回操作，再为它设置条件")
            extra["relay"] = self.old.get("relay") or f"relay-{cell[0]}-{cell[1]}"
        if self.old.get("instance_id") and uid == self.old.get("operator_id"):
            extra["instance_id"] = self.old["instance_id"]
        face = next(k for k, name in DIRECTIONS.items() if name == self.face.get())
        draft = dict(actions=[deepcopy(self.old)] if self.old else [])
        action_at(draft, 0 if self.old else None, int_input(self.frame.get(), "原定帧"), cell,
                  Choice(uid, self.who.get(), kind, extra), face)
        action = draft["actions"][0]
        action.pop("when", None)
        if conditional:
            tests = [r.result() for r in self.rows]
            rule = {"start": int_input(self.start.get(), "观察开始帧"), "delay": int_input(self.delay.get(), "延迟"),
                    "all" if self.logic.get() == "全部满足" else "any": tests}
            if self.end.get().strip():
                rule["end"] = int_input(self.end.get(), "观察截止帧")
            stable = int_input(self.stable.get(), "连续满足帧数")
            if stable != 1:
                rule["stable_frames"] = stable
            if self.fallback.get() == "按原定帧":
                rule["fallback"] = "frame"
            action["when"] = rule
            validate_when(action, actors=self.board.squad_ids, devices=self.units.values(),
                          grid=self.board.grid, ordinary=not self.board.shared)
        return action

    def save(self, conditional=True):
        try:
            self.panel.commit_rule(self.index, self.build(conditional))
        except (ValueError, KeyError, TypeError, OSError) as exc:
            messagebox.showerror("操作未保存", str(exc), parent=self.win)
            return
        self.win.destroy()
