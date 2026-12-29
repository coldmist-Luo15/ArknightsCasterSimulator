"""Windows 面板上的自动选人和迭代修轴。实验快照与编辑中的操作轴分开。"""

from __future__ import annotations

import json
import os
import tkinter as tk
from concurrent.futures import CancelledError
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from tkinter import filedialog, messagebox, ttk

from tools.axis_batch import map_fingerprint, prepare_request
from tools.axis_compare import read_report
from tools.axis_document import FORMAT, load_document, save_document
from tools.axis_solve import solve
from tools.eval_seeds import fingerprint, read_json

INPUT = "按当前编队修轴"
DRAFT = "从内置图组队"
REFERENCE = "对照旧轴重新组队"
BLUE = "#1265a8"
INK = "#192e3f"
MUTED = "#526478"
AMBER = "#8b4b0c"
GREEN = "#126242"
QUICK = {"main_01-07": "1-7", "main_00-04": "0-4", "main_02-02": "2-2", "main_01-09": "1-9"}
PARAMS = (
    ("trials", "开发局数", 2),
    ("challenge", "全守补测", 0),
    ("confirm", "新局复验", 0),
    ("rounds", "修正轮数", 4),
    ("budget", "每版方案", 16),
    ("workers", "并行进程", 2),
)


def stage_options(doc, stage, config):
    """仅同一张图可以继承关卡特有的约束。不同地图不搬用词条。"""
    cfg = deepcopy(config) if config is not None else {}
    if not isinstance(cfg, dict):
        raise ValueError("选人配置须为 JSON 对象")
    if doc.get("stage_id") == stage:
        if "recal_rune_ids" in doc:
            if "recal_rune_ids" in cfg and set(cfg["recal_rune_ids"]) != set(doc["recal_rune_ids"]):
                raise ValueError("选人配置的词条与当前图不一致")
            cfg["recal_rune_ids"] = deepcopy(doc["recal_rune_ids"])
        if doc.get("excluded_operator_ids"):
            cfg["excluded"] = sorted(set(cfg.get("excluded", ())) | set(doc["excluded_operator_ids"]))
    return cfg


def blocked(summary):
    verdict = summary.get("acceptance", {})
    return (
        summary.get("challenge", {}).get("status") == "pending"
        or verdict.get("status") in ("regression", "unverified")
        or ("confirmation" in summary and not summary["confirmation"].get("verified"))
    )


def offered(root, version, summary, pack):
    """对照原摘要读取可另存的副本，不让手动改动的实验文件冒充已验收版本。"""
    if not summary.get("retained") or version not in ("V079", "V080"):
        raise ValueError("该版本没有可载入的保留轴")
    if blocked(summary):
        raise ValueError("补测或独立新局有退步、待核项，只供复盘")
    q = read_json(Path(root) / version / "retained.json")
    if fingerprint(q) != summary["retained"]["hash"] or map_fingerprint(pack) != summary.get("map_sha256"):
        raise ValueError("实验请求或地图包已变化，无法按原记录载入")
    return q, load_document(deepcopy(q), pack)


def _with_reports(params, cancel):
    """磁盘读取和压缩包解析均留在工作线程，不占用 Tk 的消息循环。"""
    options = dict(params)
    for k in ("exclude", "counterexamples"):
        paths = options.pop(k + "_paths", ())
        if paths:
            reports = []
            for path in paths:
                if cancel.is_set():
                    raise CancelledError()
                try:
                    reports.append(read_report(Path(path)))
                except (ValueError, OSError, EOFError) as exc:
                    raise ValueError(f"无法读取 {path}，{exc}") from exc
            options[k] = reports
    return options


def _job(folder, params, cancel, mail):
    # 只传纯数据，线程内不持有 Tk 对象。
    try:
        results = solve(
            folder,
            **_with_reports(params, cancel),
            cancel=cancel,
            progress=lambda v, k, n, total: mail.put(("tick", (v, k, n, total))),
        )
        mail.put(("finish", results))
    except CancelledError:
        mail.put(("stop", None))
    except Exception as exc:
        mail.put(("error", str(exc) or type(exc).__name__))


def _numbers(b):
    if not b:
        return "未运行"
    return f"{b['clean']} / {b['evaluated']}" if b["verified"] else "待核"


def _verdict(summary):
    if not summary.get("retained"):
        return "待核", MUTED
    if summary.get("acceptance", {}).get("status") == "regression":
        return "新局有退步", AMBER
    if summary.get("challenge", {}).get("status") == "pending":
        return "补测待核", AMBER
    if blocked(summary):
        return "新局待核", AMBER
    verify = summary.get("confirmation")
    if verify:
        if not verify["verified"]:
            return "新局待核", AMBER
        if verify["clean"] != verify["evaluated"]:
            return "新局未全守", AMBER
        if summary["status"] == "clean":
            return "两组全守", GREEN
        return "仅新局全守", AMBER
    return ("开发全守", BLUE) if summary["status"] == "clean" else ("未全守", AMBER)


class HistoryDialog:
    """选择历史报告时编辑临时副本，取消或关闭不影响上一次选择。"""

    def __init__(self, owner):
        self.owner = owner
        self.files = {Path(p): True for p in owner.counterexamples}
        self.files.update({Path(p): False for p in owner.exclude})
        top = self.win = tk.Toplevel(owner.win)
        top.title("历史反例与排除")
        top.transient(owner.win)
        top.geometry(f"{min(735, top.winfo_screenwidth() - 56)}x{min(478, top.winfo_screenheight() - 94)}")
        top.minsize(628, 395)
        top.bind("<Escape>", lambda e: top.destroy())
        top.bind(
            "<Destroy>",
            lambda e: owner.win.grab_set() if e.widget == top and owner.win.winfo_exists() else None,
        )
        card = ttk.Frame(top, style="Card.TFrame", padding=(16, 14))
        card.pack(fill="both", expand=True)
        ttk.Label(card, text="让上次的失败参与这次开发", style="Section.TLabel").pack(anchor="w")
        ttk.Label(
            card,
            text="反例须来自同图、同环境的完整批跑或实验。旧局重新计算，历史种子全部从新局排除。"
            "仅排除的报告不参与开发。",
            style="CardDim.TLabel",
            wraplength=582,
            justify="left",
        ).pack(anchor="w", pady=(4, 10))
        bar = ttk.Frame(card, style="Card.TFrame")
        bar.pack(fill="x")
        ttk.Button(bar, text="添加反例…", command=lambda: self.add(True)).pack(side="left")
        ttk.Button(bar, text="仅排除…", command=lambda: self.add(False)).pack(side="left", padx=6)
        ttk.Button(bar, text="移除所选", command=self.remove).pack(side="right")
        area = ttk.Frame(card, style="Card.TFrame")
        area.pack(fill="both", expand=True, pady=9)
        view = self.view = ttk.Treeview(
            area, show="headings", columns=("use", "file", "parent"), height=5, selectmode="extended"
        )
        for k, h, size in (("use", "用途", 110), ("file", "报告", 204), ("parent", "所在位置", 288)):
            view.heading(k, text=h, anchor="w")
            view.column(k, width=size, minwidth=96, stretch=k != "use", anchor="w")
        scroll = ttk.Scrollbar(area, orient="vertical", command=view.yview)
        view.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        view.pack(side="left", fill="both", expand=True)
        view.bind("<Delete>", lambda e: self.remove())
        view.bind("<<TreeviewSelect>>", self.update_path)
        self.path = tk.StringVar(top)
        text = ttk.Entry(card, textvariable=self.path, state="readonly")
        text.pack(fill="x", pady=(0, 10))
        bottom = ttk.Frame(card, style="Card.TFrame")
        bottom.pack(fill="x")
        ttk.Label(bottom, text="额外反例总上限", style="Card.TLabel").pack(side="left")
        self.limit = tk.StringVar(top, value=str(owner.case_limit))
        ttk.Entry(bottom, textvariable=self.limit, width=6, justify="right").pack(side="left", padx=6)
        ttk.Label(bottom, text="局", style="CardDim.TLabel").pack(side="left")
        ttk.Button(bottom, text="使用记录", command=self.save).pack(side="right")
        ttk.Button(bottom, text="取消", command=top.destroy).pack(side="right", padx=6)
        self.refresh()
        top.grab_set()

    def refresh(self):
        self.view.delete(*self.view.get_children())
        for i, (p, cases) in enumerate(self.files.items()):
            parent = str(p.parent)
            self.view.insert(
                "",
                "end",
                iid=str(i),
                values=(
                    "反例并排除" if cases else "仅排除",
                    p.name,
                    parent if len(parent) <= 40 else "…" + parent[-39:],
                ),
            )
        self.update_path()

    def update_path(self, event=None):
        selection = self.view.selection()
        if selection:
            self.path.set(str(list(self.files)[int(selection[0])]))
        else:
            self.path.set(f"已选 {len(self.files)} 份。可导入 .json 或 .json.gz，重复选择同一文件会更新用途。")

    def add(self, cases):
        paths = filedialog.askopenfilenames(
            parent=self.win,
            title="选择含逐局数据的完整报告" if cases else "新局排除这些记录用过的种子",
            filetypes=[("批跑和实验报告", "*.json *.json.gz")],
        )
        if paths:
            for p in paths:
                self.files[Path(p)] = cases
            self.refresh()

    def remove(self):
        previous = list(self.files)
        for i in self.view.selection():
            self.files.pop(previous[int(i)])
        self.refresh()

    def save(self):
        try:
            limit = int(self.limit.get())
            if limit < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("反例数量无效", "额外反例总上限请填写正整数。", parent=self.win)
            return
        self.owner.update_sources(
            [p for p, t in self.files.items() if t], [p for p, t in self.files.items() if not t], limit
        )
        self.win.destroy()


class SolveDialog:
    def __init__(self, panel):
        self.panel = panel
        self.orig = deepcopy(panel.data)
        self.pack = panel.pack
        self.mode = panel.mode_key()
        self.mail = Queue()
        self.cancel = Event()
        self.worker = self.result = self.folder = self.used_pack = None
        self.closing = False
        self.config = None
        self.exclude = []
        self.counterexamples = []
        self.case_limit = 8
        self.reference = None
        self.input_available = bool(self.orig.get("squad") and self.orig.get("format") != FORMAT)
        self.win = w = tk.Toplevel(panel.root)
        w.title("自动打图 · " + panel.source.title)
        w.transient(panel.root)
        w.geometry(f"{min(1040, w.winfo_screenwidth() - 48)}x{min(694, w.winfo_screenheight() - 80)}")
        w.minsize(846, 552)
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.bind("<Escape>", lambda e: self.close())
        w.bind("<Destroy>", self._destroy)
        self.route = tk.StringVar(w, value=INPUT if self.input_available else DRAFT)
        sid = self.orig.get("stage_id", "")
        self.stage = tk.StringVar(
            w, value=sid if sid and not self.pack and not sid.startswith("crisis_") else "main_01-07"
        )
        self.trim = tk.BooleanVar(w, value=False)
        self.delay_check = tk.BooleanVar(w, value=False)
        self.mixed_check = tk.BooleanVar(w, value=False)
        self.status = tk.StringVar(w, value="先核对当前图和预算，再选择保存位置。")
        self.message = tk.StringVar(w)
        self.origin = tk.StringVar(w)
        self.config_name = tk.StringVar(w, value="默认术师池")
        self.exclude_name = tk.StringVar(w, value="历史反例与排除…")
        self.can_reference = self.input_available and not self.pack and not sid.startswith("crisis_")
        self.reference_name = tk.StringVar(w, value="改用旧轴文件…" if self.can_reference else "选择旧轴文件…")
        self.values = {
            key: tk.StringVar(w, value=str(value if key != "workers" else min(panel.batch_workers, value)))
            for key, _, value in PARAMS
        }
        self.boxes = []
        self._layout()
        self.sync()
        w.grab_set()

    def _layout(self):
        w = self.win
        body = ttk.Frame(w, padding=(14, 12), style="App.TFrame")
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(1, weight=1)
        top = ttk.Frame(body, style="App.TFrame")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 9))
        ttk.Label(top, text="自动打图", style="Title.TLabel").pack(side="left")
        ttk.Label(top, textvariable=self.origin, style="AppDim.TLabel").pack(side="left", padx=16)
        left = ttk.Frame(body, padding=(12, 10), style="Card.TFrame")
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        self.src = ttk.Combobox(
            left,
            state="readonly",
            values=(INPUT, REFERENCE, DRAFT) if self.input_available else (DRAFT, REFERENCE),
            textvariable=self.route,
            width=22,
        )
        self.src.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.src.bind("<<ComboboxSelected>>", self.sync)
        self.stage_box = ttk.Combobox(left, textvariable=self.stage, values=list(QUICK), width=22)
        self.stage_box.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        source = self.reference_box = ttk.Frame(left, style="Card.TFrame")
        source.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.reference_btn = ttk.Button(source, textvariable=self.reference_name, command=self.choose_reference)
        self.reference_btn.pack(side="left", fill="x", expand=True)
        self.use_current = ttk.Button(source, text="用当前轴", width=8, command=self.reset_reference)
        if self.can_reference:
            self.use_current.pack(side="left", padx=(4, 0))
        self.pick = ttk.Button(left, textvariable=self.config_name, command=self.config_edit)
        self.pick.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.trim_box = ttk.Checkbutton(left, text="全守后再试精简技能", variable=self.trim)
        self.trim_box.grid(row=3, column=0, columnspan=2, sticky="w", pady=(7, 0))
        ttk.Label(left, textvariable=self.message, wraplength=216, justify="left", style="CardDim.TLabel").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 8)
        )
        ttk.Separator(left).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        for i, (key, label, _) in enumerate(PARAMS, 6):
            ttk.Label(left, text=label, style="Card.TLabel").grid(row=i, column=0, sticky="w", pady=2)
            e = ttk.Entry(left, textvariable=self.values[key], width=8, justify="right")
            e.grid(row=i, column=1, sticky="e", pady=2)
            self.boxes.append(e)
        self.exclusion = ttk.Button(left, textvariable=self.exclude_name, command=self.excludes)
        self.exclusion.grid(row=12, column=0, columnspan=2, sticky="ew", pady=(6, 5))
        timings = ttk.Frame(left, style="Card.TFrame")
        timings.grid(row=13, column=0, columnspan=2, sticky="nw", pady=(0, 6))
        self.delay_box = ttk.Checkbutton(timings, text="晚按 1–3 帧", variable=self.delay_check)
        self.delay_box.pack(side="left")
        self.mixed_box = ttk.Checkbutton(timings, text="交错 0–6 帧并查失守", variable=self.mixed_check)
        self.mixed_box.pack(side="left", padx=(7, 0))
        left.rowconfigure(13, weight=1)
        actions = ttk.Frame(left, style="Card.TFrame")
        actions.grid(row=14, column=0, columnspan=2, sticky="ew")
        self.start_btn = tk.Button(
            actions,
            text="开始并另存…",
            command=self.start,
            bg=BLUE,
            fg="white",
            activebackground="#0b4d81",
            activeforeground="white",
            borderwidth=0,
            padx=12,
            pady=6,
            font=("Microsoft YaHei UI", 9, "bold"),
            cursor="hand2",
        )
        self.start_btn.pack(side="left", fill="x", expand=True)
        self.stop_btn = ttk.Button(actions, text="停止", width=6, state="disabled", command=self.stop)
        self.stop_btn.pack(side="right", padx=(5, 0))

        right = ttk.Frame(body, padding=(12, 10), style="Card.TFrame")
        right.grid(row=1, column=1, sticky="nsew")
        ttk.Label(right, text="整局对照", style="Section.TLabel").pack(anchor="w")
        self.list = ttk.Treeview(
            right,
            show="headings",
            columns=("version", "cost", "tried", "dev", "confirm", "state"),
            height=2,
            selectmode="browse",
        )
        for k, title, width in zip(
            self.list["columns"],
            ("版本", "人数 / 手数", "已试", "开发全守", "新局全守", "结论"),
            (65, 100, 54, 86, 86, 108),
        ):
            self.list.heading(k, text=title)
            self.list.column(k, width=width, minwidth=45, anchor="center")
        self.list.pack(fill="x", pady=(7, 8))
        self.list.bind("<<TreeviewSelect>>", self.show)
        ttk.Label(right, text="保留轴与反例", style="Section.TLabel").pack(anchor="w", pady=(4, 3))
        area = ttk.Frame(right, style="Card.TFrame")
        area.pack(fill="both", expand=True)
        self.detail = tk.Text(
            area,
            height=7,
            width=44,
            borderwidth=0,
            wrap="word",
            highlightthickness=0,
            padx=4,
            pady=3,
            fg=INK,
            background="white",
            spacing3=4,
            selectbackground=BLUE,
            font=("Microsoft YaHei UI", 10),
        )
        sb = ttk.Scrollbar(area, command=self.detail.yview)
        self.detail.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.detail.pack(fill="both", expand=True, side="left")
        self.detail.tag_configure("title", font=("Microsoft YaHei UI", 11, "bold"), foreground=BLUE, spacing1=4)
        self.detail.tag_configure("warn", foreground=AMBER)
        self.detail.tag_configure("dim", foreground=MUTED, font=("Microsoft YaHei UI", 9))
        self.note(
            [
                ("title", "先看防线在哪里失守"),
                (
                    "",
                    "每次改动都用同一组战斗和地图种子从开局算到结算。"
                    "选中一个版本后，这里会列出首漏、实收时机和保留路径。",
                ),
                ("title", "继续改旧轴"),
                (
                    "",
                    "选择「对照旧轴重新组队」可开放换人。把上次完整报告加为反例，就会优先重跑丢掉原战果的局。",
                ),
                ("title", "复验用新局"),
                ("", "新局复验为 0 时，只汇报开发结果。冻结后再抽新种子，结果不会参与选轴。"),
                ("dim", "实验文件会另存。只有点击「载入副本」才会切换面板中的操作轴。"),
            ]
        )
        buttons = ttk.Frame(right, style="Card.TFrame")
        buttons.pack(fill="x", pady=(7, 0))
        self.open_btn = ttk.Button(buttons, text="实验目录", command=self.open_folder, state="disabled")
        self.open_btn.pack(side="left")
        self.view_btn = ttk.Button(buttons, text="选轴依据", command=self.review, state="disabled")
        self.view_btn.pack(side="left", padx=6)
        self.use_btn = ttk.Button(buttons, text="载入副本", command=self.use, state="disabled")
        self.use_btn.pack(side="right")
        self.bar = ttk.Progressbar(body, maximum=1)
        self.bar.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(9, 4))
        ttk.Label(body, textvariable=self.status, style="AppDim.TLabel", wraplength=795).grid(
            row=3, column=0, columnspan=2, sticky="w"
        )

    def note(self, lines):
        text = self.detail
        text.configure(state="normal")
        text.delete("1.0", "end")
        for tag, line in lines:
            text.insert("end", line + "\n", tag or ())
        text.configure(state="disabled")
        text.yview_moveto(0)

    def sync(self, event=None):
        busy = self.worker is not None
        mode = self.route.get()
        draft = mode == DRAFT
        compare = mode == REFERENCE
        if compare:
            if self.reference:
                label = f"旧轴    {self.reference.name}"
            elif self.can_reference:
                label = "当前轴    " + self.panel.source.title + "    " + self.panel.axis_mode.get()
            else:
                label = "选择内置图的完整操作请求"
        elif draft:
            label = "使用内置地图，支持关卡编号及 stage_id"
        else:
            label = self.panel.source.title + "    " + self.panel.axis_mode.get()
        self.origin.set(label if len(label) < 59 else label[:14] + "…" + label[-38:])
        self.src.configure(state="disabled" if busy else "readonly")
        for box, show in (
            (self.stage_box, draft),
            (self.pick, draft or compare),
            (self.reference_box, compare),
            (self.trim_box, mode == INPUT),
        ):
            box.grid() if show else box.grid_remove()
        self.use_current.configure(
            state="normal" if self.can_reference and self.reference and not busy else "disabled"
        )
        for w in (
            *self.boxes,
            self.stage_box,
            self.pick,
            self.reference_btn,
            self.exclusion,
            self.start_btn,
            self.trim_box,
            self.delay_box,
            self.mixed_box,
        ):
            w.configure(state="disabled" if busy else "normal")
        self.stop_btn.configure(state="normal" if busy else "disabled")
        self.message.set(
            {
                DRAFT: "比较站位和选人。术师池可设置必选、禁用、锁格和人数。",
                REFERENCE: "同版本重跑旧轴，允许换人。文件按原条件运行，保留原有地图约束。",
                INPUT: "保留编队、地图包和运行方式。精简只试删技能。",
            }[mode]
        )

    def choose_reference(self):
        path = filedialog.askopenfilename(
            parent=self.win, title="选择内置图的完整旧轴请求", filetypes=[("操作请求", "*.json *.json.gz")]
        )
        if path:
            self.reference = Path(path)
            self.reference_name.set("更换旧轴文件…")
            self.sync()

    def reset_reference(self):
        self.reference = None
        self.reference_name.set("改用旧轴文件…" if self.can_reference else "选择旧轴文件…")
        self.sync()

    def reference_options(self):
        if self.reference:
            try:
                q = read_report(self.reference)
            except EOFError as exc:
                raise ValueError("旧轴文件不完整") from exc
            mode = "conditional"
        elif self.can_reference:
            q, mode = self.orig, self.mode
        else:
            raise ValueError("请先选择内置图对应的旧轴 JSON，外部地图包可用「按当前编队修轴」")
        if (
            not isinstance(q, dict)
            or not isinstance(q.get("stage_id"), str)
            or not q.get("stage_id")
            or not isinstance(q.get("actions"), list)
            or q.get("end_frame") is not None
            or q.get("format")
        ):
            raise ValueError("请提供未指定截止帧的完整关卡请求，实验报告请加到历史反例")
        request = prepare_request(q, mode)
        stage = request["stage_id"]
        return dict(stage=stage, reference=request, config=stage_options(request, stage, self.config))

    def config_edit(self):
        top = tk.Toplevel(self.win)
        top.title("术师池与部署限制")
        top.transient(self.win)
        top.geometry("665x510")
        body = ttk.Frame(top, padding=14)
        body.pack(fill="both", expand=True)
        ttk.Label(
            body,
            text="默认在可自主行动的术师中选择。可修改下方 JSON，或载入已有配置。",
            foreground=INK,
            wraplength=595,
        ).pack(anchor="w")
        ttk.Label(
            body,
            text="必选 required 和禁用 excluded 填干员 ID 列表。锁格在 pool 的对应干员中加 row、col，"
            "可同时限定 direction。行列从 0 起，朝向用 UP、DOWN、LEFT、RIGHT。",
            wraplength=590,
            foreground=MUTED,
        ).pack(anchor="w", pady=(4, 8))
        box = tk.Text(
            body,
            undo=True,
            wrap="word",
            background="white",
            foreground=INK,
            padx=10,
            pady=8,
            font=("Consolas", 10),
            height=10,
        )
        box.pack(fill="both", expand=True)

        def fill(data):
            box.delete("1.0", "end")
            box.insert("1.0", json.dumps(data, indent=2, ensure_ascii=False))

        fill(self.config or {"min_operators": 1, "limit": 5, "beam": 12, "required": [], "excluded": []})

        def read():
            path = filedialog.askopenfilename(
                parent=top, title="选择术师池配置", filetypes=[("配置", "*.json")]
            )
            if path:
                try:
                    fill(read_json(Path(path)))
                except (ValueError, OSError) as exc:
                    messagebox.showerror("配置未读取", str(exc), parent=top)

        def use_current():
            from tools.axis_draft import LOADOUT

            roster = [{k: p[k] for k in (*LOADOUT, "operator") if k in p} for p in self.orig.get("squad", [])]
            if roster:
                fill({"pool": roster, "max_operators": len(roster)})

        def save():
            try:
                cfg = json.loads(box.get("1.0", "end-1c"))
                if not isinstance(cfg, dict):
                    raise ValueError("请使用配置对象")
                self.config = cfg or None
            except ValueError as exc:
                messagebox.showerror("配置未保存", str(exc), parent=top)
                return
            self.config_name.set("编辑自选术师池…" if self.config else "默认术师池")
            top.destroy()

        line = ttk.Frame(body)
        line.pack(fill="x", pady=(9, 0))
        ttk.Button(line, text="读取配置", command=read).pack(side="left")
        if self.input_available:
            ttk.Button(line, text="当前编队作候选", command=use_current).pack(side="left", padx=5)
        ttk.Button(line, text="恢复默认", command=lambda: fill({})).pack(side="left")
        ttk.Button(line, text="使用配置", command=save).pack(side="right")
        top.grab_set()
        top.bind("<Escape>", lambda e: top.destroy())
        top.bind(
            "<Destroy>", lambda e: self.win.grab_set() if e.widget == top and self.win.winfo_exists() else None
        )

    def excludes(self):
        return HistoryDialog(self)

    def update_sources(self, counterexamples, exclude, limit):
        self.counterexamples = list(counterexamples)
        self.exclude = list(exclude)
        self.case_limit = limit
        labels = []
        if self.counterexamples:
            labels.append(f"反例 {len(self.counterexamples)} 份")
        if self.exclude:
            labels.append(f"排除 {len(self.exclude)} 份")
        self.exclude_name.set(" · ".join(labels) + "…" if labels else "历史反例与排除…")

    def params(self):
        try:
            options = {k: int(v.get()) for k, v in self.values.items()}
        except ValueError as exc:
            raise ValueError("局数、轮数、方案与进程数均填写整数") from exc
        if (
            min(options["trials"], options["budget"]) < 1
            or min(options["rounds"], options["challenge"], options["confirm"]) < 0
            or not 1 <= options["workers"] <= 32
        ):
            raise ValueError("开发局数和方案数至少为 1，修正轮数、补测和新局数可为 0，进程数在 1 到 32 之间")
        if self.route.get() == INPUT:
            if not self.input_available:
                raise ValueError("请在面板中加入干员或使用从内置图组队")
            if self.orig.get("end_frame") is not None:
                raise ValueError("原轴指定了截止帧，请先移除 end_frame 后再做整局搜索")
            options.update(request=prepare_request(self.orig, self.mode), pack=self.pack, trim=self.trim.get())
        elif self.route.get() == REFERENCE:
            options.update(self.reference_options())
        else:
            stage = self.stage.get().strip()
            if not stage:
                raise ValueError("请填写内置关卡 ID 或编号")
            if stage.casefold() == self.orig.get("stage_id", "").casefold() or (
                not self.pack
                and getattr(self.panel.source, "scene", None)
                and stage.casefold() == str(self.panel.source.scene.stage.get("code", "")).casefold()
            ):
                stage = self.orig["stage_id"]
            options.update(stage=stage, config=stage_options(self.orig, stage, self.config))
        if self.delay_check.get():
            options["delays"] = [1, 2, 3]
        if self.mixed_check.get():
            options["mixed_delays"] = [1, 2, 3, 4, 5, 6]
            options["isolate_mixed"] = 66
        options.update(
            exclude_paths=tuple(self.exclude),
            counterexamples_paths=tuple(self.counterexamples),
            case_limit=self.case_limit,
        )
        return options

    def start(self):
        if self.worker:
            return
        try:
            options = self.params()
        except (ValueError, TypeError, KeyError, OSError) as exc:
            messagebox.showerror("无法开始打图", str(exc), parent=self.win)
            return
        parent = filedialog.askdirectory(parent=self.win, title="选择保存位置，将在其中新建打图实验目录")
        if not parent:
            return
        self.folder = Path(parent) / ("自动打图-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        self.used_pack = options.get("pack")
        self.result = None
        self.list.delete(*self.list.get_children())
        self.cancel.clear()
        self.mail = Queue()
        for b in (self.open_btn, self.view_btn, self.use_btn):
            b.configure(state="disabled")
        self.status.set("正在装载地图，逐批检查敌人路线和可用干员…")
        self.note(
            [
                ("title", "已保留面板中的原轴"),
                ("", "战前规划、候选轴和每轮整局结果会写到下方目录。"),
                ("dim", str(self.folder)),
            ]
        )
        self.bar.configure(mode="indeterminate")
        self.bar.start(35)
        self.worker = Thread(
            target=_job, args=(self.folder, options, self.cancel, self.mail), name="axis-solve", daemon=True
        )
        self.sync()
        self.worker.start()
        self.win.after(100, self.poll)

    def poll(self):
        try:
            while True:
                kind, value = self.mail.get_nowait()
                if kind == "tick":
                    if not self.cancel.is_set():
                        version, step, n, total = value
                        stage = {"复验": "新局复验", "晚按": "核对晚按", 0: "核对首版"}.get(
                            step, f"第 {step} 轮对照"
                        )
                        self.status.set(f"{version}    {stage}    已计算 {n} / {total} 组")
                        self.bar.stop()
                        self.bar.configure(mode="determinate", maximum=max(1, total), value=n)
                else:
                    self.worker = None
                    self.bar.stop()
                    self.bar.configure(mode="determinate", value=1 if kind == "finish" else 0, maximum=1)
                    self.sync()
                    if self.closing:
                        self.win.destroy()
                        return
                    if self.folder.is_dir():
                        self.open_btn.configure(state="normal")
                    if kind == "finish":
                        self.finish(value)
                    else:
                        msg = "已停止。" if kind == "stop" else "打图中断。" + value
                        self.status.set(msg)
                        lines = [("warn", msg), ("", "原有操作轴没有改动。")]
                        if self.folder.exists():
                            lines.append(("dim", "已完成的记录保存在 " + str(self.folder)))
                        self.note(lines)
                    return
        except Empty:
            self.win.after(100, self.poll)

    def finish(self, result):
        self.result = result
        self.status.set(f"{result['stage_id']}    记录保存到 {self.folder}")
        self.view_btn.configure(state="normal")
        first = None
        for version, r in result["versions"].items():
            b = r.get("retained")
            cost = f"{b['members']} / {b['actions']}" if b else "—"
            label, color = _verdict(r)
            self.list.tag_configure(color, foreground=color)
            self.list.insert(
                "",
                "end",
                iid=version,
                tags=(color,),
                values=(version, cost, r["unique"], _numbers(b), _numbers(r.get("confirmation")), label),
            )
            if first is None or not result["versions"][first].get("retained"):
                first = version
        if first:
            self.list.selection_set(first)
            self.list.focus(first)
            self.show()

    def selected(self):
        if self.result and self.list.selection():
            key = self.list.selection()[0]
            return key, self.result["versions"][key]
        return None, None

    def show(self, event=None):
        version, r = self.selected()
        self.use_btn.configure(state="disabled")
        if not r:
            return
        b = r.get("retained")
        lines = []
        if b:
            if not blocked(r):
                self.use_btn.configure(state="normal")
            c = r.get("confirmation")
            tag = "title" if _verdict(r)[1] in (BLUE, GREEN) else "warn"
            lines.append((tag, f"{version}    {_verdict(r)[0]}"))
            lines.append(("", f"开发组 {b['distinct']} 种战况。" + b["example"] + "。"))
            if trial := r.get("challenge"):
                lines.append((tag, trial["message"]))
            if c:
                lines.append((tag, f"新局 {c['distinct']} 种战况。" + c["example"] + "。"))
            else:
                lines.append(("dim", "尚未做独立新局复验。"))
            if verdict := r.get("acceptance"):
                lines.append((tag, f"通关 {verdict['passed']}/{verdict['total']}。" + verdict["message"]))
            change = r.get("new_pairs", r.get("direct"))
            if change:
                label = "新局对照" if r.get("new_pairs") else "开发对照"
                lines.append(
                    (
                        "",
                        f"{label}    救回 {change['rescued']}    改坏 {change['harmed']}    同过 {change['both_win']}    同败 {change['both_loss']}",
                    )
                )
            root = self.folder / version
            origin = r["origins"][b["hash"]]
            try:
                if c:
                    batches = read_report(root / "confirmation.json")["batches"]
                    data = batches.get("retained", batches["baseline"])
                else:
                    source = root / f"step-{origin['step']:02d}" / "result.json"
                    data = read_report(source)["batches"][origin["name"]]
                lines += hand_lines(data)
                if mix := r.get("mixed"):
                    lines.append(("title", "交错晚按 · 开发组"))
                    lines.append(
                        ("", f"{mix['complete']}/{len(mix['cases'])} 组全守，具体回执见 mixed/mixed.md。")
                    )
                    if diagnosis := mix.get("diagnosis"):
                        from .axis_isolate import describe

                        lines.extend(("", line) for line in describe(diagnosis))
                if delay := r.get("tolerance"):
                    lines.append(("title", "晚按检查 · 开发组"))
                    for key, d in delay["hands"].items():
                        label = "全队同时" if key == "all" else f"第 {key} 手 {d['actor']}"
                        lines.append(
                            (
                                "" if d["consecutive"] == 3 else "warn",
                                f"{label}    从晚按 1 帧起连续通过 {d['consecutive']} 帧",
                            )
                        )
                    lines.append(("dim", f"另跑 {delay['evaluations']} 局。实收不符或待核不计通过。"))
            except (ValueError, KeyError, OSError) as exc:
                lines.append(("warn", f"详细记录未读取，{exc}"))
        else:
            lines.append(("warn", "本版本没有可冻结的完整结果。"))
        history = self.result.get("history", {})
        if history.get("sources") or history.get("excluded"):
            chosen = history["selected"]
            lines.append(("title", "开发反例"))
            lines.append(
                (
                    "",
                    f"另跑 {len(chosen)} 局，其中 {sum(s['regression'] for s in chosen)} 局曾有退步，"
                    f"{sum(s['diagnostic'] for s in chosen)} 局只作诊断。新局排除全部 {len(history['retired'])} 对历史种子。",
                )
            )
            for s in chosen[:6]:
                reason = " · ".join(map(str, s["issue"]))
                lines.append(("dim", f"来源 {s['source']}    {s['batch']} 第 {s['index']} 局    {reason}"))
            if len(chosen) > 6:
                lines.append(("dim", "完整列表见 search_log.md。"))
        lines.append(("title", "各轮结果"))
        for step in r["steps"]:
            name = step["question"]
            first = step["results"]["baseline"]
            kept = next((x for x in step["results"].values() if x["hash"] == step["retained"]), None)
            desc = (
                "本轮未采纳"
                if not step.get("retained")
                else "保留此前版本"
                if kept is None
                else f"保留 {kept['members']} 人 {kept['actions']} 手，全守 {_numbers(kept)}"
            )
            lines.append(("", f"第 {step['step']} 轮    {name}"))
            lines.append(("dim", first["example"] + "。" + desc + "。"))
        lines.append(("dim", r["reason"] + "。"))
        self.note(lines)

    def review(self):
        try:
            text = (self.folder / "decision.md").read_text(encoding="utf8")
        except OSError as exc:
            messagebox.showerror("未能读取选轴依据", str(exc), parent=self.win)
            return
        top = tk.Toplevel(self.win)
        top.title("选轴依据 · " + self.result["stage_id"])
        top.geometry(f"{min(845, top.winfo_screenwidth() - 55)}x{min(614, top.winfo_screenheight() - 100)}")
        top.transient(self.win)
        box = tk.Text(
            top,
            wrap="word",
            background="white",
            foreground=INK,
            font=("Microsoft YaHei UI", 10),
            padx=16,
            pady=12,
            spacing3=3,
        )
        scroll = ttk.Scrollbar(top, command=box.yview)
        box.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        box.pack(fill="both", expand=True)
        box.tag_configure("head", foreground=BLUE, font=("Microsoft YaHei UI", 11, "bold"))
        for s in text.splitlines():
            box.insert("end", s.lstrip("# ").replace("**", "") + "\n", "head" if s.startswith("#") else ())
        box.configure(state="disabled")
        top.grab_set()
        top.bind("<Escape>", lambda e: top.destroy())
        top.bind(
            "<Destroy>", lambda e: self.win.grab_set() if e.widget == top and self.win.winfo_exists() else None
        )

    def open_folder(self):
        try:
            os.startfile(self.folder)
        except (AttributeError, OSError):
            self.status.set(str(self.folder))

    def use(self):
        version, r = self.selected()
        if self.worker or not r or not r.get("retained"):
            return
        try:
            # 面板中的未保存编辑自动保留为独立副本。新策略不继承原文件名。
            if fingerprint(self.panel.data) != fingerprint(self.orig):
                raise ValueError("面板中的原轴已经改变。请先另存当前编辑，再打开实验目录中的保留轴。")
            q, board = offered(self.folder, version, r, self.used_pack)
            path = self.folder / (
                "导入前-" + datetime.now().strftime("%H%M%S-%f") + (".arkmap" if self.pack else ".json")
            )
            save_document(path, self.orig, self.pack)
            self.panel.install(q, None, True, board)
            self.panel.status.set(f"已载入 {version} 副本。{_verdict(r)[0]}。导入前的操作保存在 {path}")
        except (ValueError, OSError, TypeError, KeyError) as exc:
            messagebox.showerror("保留轴未载入", str(exc), parent=self.win)
            return
        self.win.destroy()

    def _destroy(self, event):
        if event.widget == self.win:
            self.cancel.set()

    def stop(self):
        self.cancel.set()
        self.stop_btn.configure(state="disabled")
        self.status.set("正在停止计算，保留已完成的对照…")

    def close(self):
        if self.worker:
            self.closing = True
            self.stop()
        else:
            self.win.destroy()


def hand_lines(batch):
    from tools.axis_document import KINDS, coord
    from tools.axis_search_log import DIRECTIONS

    rows = batch["runs"]
    names = next((r["field"]["names"] for r in rows if r.get("field")), {})
    actual = [{o["index"]: o for o in r.get("field", {}).get("orders", ())} for r in rows]
    out = [("title", "实收时机")]
    for i, a in enumerate(batch["request"]["actions"]):
        uid = a.get("operator_id", "")
        label = names.get(uid, uid) + " " + KINDS.get(a.get("kind", "deploy"), a.get("kind", ""))
        if "row" in a and "col" in a:
            label += " " + coord(a["row"], a["col"]) + DIRECTIONS.get(a.get("direction"), "")
        frames = [x[i]["frame"] for x in actual if i in x and x[i]["receipt"] == "已执行"]
        time = f"F{min(frames)}" if frames else "未见实收"
        if len(set(frames)) > 1:
            time += f"–{max(frames)}"
        out.append(("" if frames else "dim", f"{i + 1}.  {label}    {time}    {len(frames)} / {len(rows)} 局"))
    return out
