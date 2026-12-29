"""整局模拟窗口。界面只处理进度和回执，战斗在独立工作进程里推进。"""
import json
import os
import tkinter as tk
from collections import Counter
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from time import perf_counter
from tkinter import filedialog, messagebox, ttk

from tools.axis_batch import (
    MODES,
    OUTCOMES,
    SAMPLING,
    actual_request,
    export_report,
    prepare_request,
    run_batch,
    sample_pairs,
    summarize,
)
from tools.axis_compare import compare, pending_reason, render, settled
from tools.axis_conditions_ui import condition_text, decision_text
from tools.axis_document import KINDS, save_document


def hp_text(hp, ratio):
    amount = f"{hp:,.1f}" if hp is not None else "—"
    return amount + (f"  ({ratio:.1%})" if ratio is not None else "")


def metric_text(rows, total):
    counts = Counter(r["outcome"] for r in rows)
    rate = f"{counts['win']/len(rows):.1%}" if rows else "—"
    return (f"通过 {counts['win']} / {len(rows)} 局   {rate}       失败 {counts['loss']}      "
            f"待核 {counts['unsettled']}      出错 {counts['error']}      进度 {len(rows)} / {total}")


def table(parent, headers):
    wrap = ttk.Frame(parent)
    wrap.pack(fill="both", expand=True)
    keys = [k for k, width in headers]
    tree = ttk.Treeview(wrap, columns=keys, show="headings", selectmode="browse", height=6)
    for key, width in headers:
        tree.heading(key, text=key, anchor="w")
        tree.column(key, width=width, minwidth=width, anchor="w")
    y = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    x = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
    tree.grid(row=0, column=0, sticky="nsew")
    y.grid(row=0, column=1, sticky="ns")
    x.grid(row=1, column=0, sticky="ew")
    wrap.rowconfigure(0, weight=1)
    wrap.columnconfigure(0, weight=1)
    for tag, fg in (("win", "#00664d"), ("loss", "#973a22"), ("error", "#b3261e"),
                    ("unsettled", "#886016"), ("fallback", "#996100"), ("triggered", "#145794")):
        tree.tag_configure(tag, foreground=fg)
    return tree


class BatchDialog:
    def __init__(self, panel):
        self.panel = panel
        self.win = win = tk.Toplevel(panel.root)
        win.title("整局模拟与首漏统计  ·  " + panel.source.title)
        win.transient(panel.root)
        win.geometry(f"{min(1110, win.winfo_screenwidth()-55)}x{min(730, win.winfo_screenheight()-95)}")
        win.minsize(900, 545)
        win.protocol("WM_DELETE_WINDOW", self.close)
        win.bind("<Destroy>", self.release_window)
        win.bind("<Escape>", lambda _: self.close())
        self.worker = None
        self.planning = False
        self.closing = False
        self.mail = Queue()
        self.cancel = Event()
        self.rows = {}
        self.current = None
        self.total = 0
        self.pool = None
        self.report = None
        self.method = tk.StringVar(win, value=SAMPLING["random"])
        self.mode = tk.StringVar(win, value=panel.axis_mode.get())
        self.count = tk.StringVar(win, value=panel.batch_count)
        self.workers = tk.StringVar(win, value=str(panel.batch_workers))
        self.summary = tk.StringVar(win, value="选择局数后开跑，每局从 F0 连续计算至关卡结算")
        self.hint = tk.StringVar(win)
        self.note = tk.StringVar(win, value="通过数按正式整局口径统计。待核、出错单列，保留在已完成局数中。")
        self.group = tk.StringVar(win, value="按实例")
        self.leak_note = tk.StringVar(win)
        self.details = tk.StringVar(win, value="选择下方一局，可查看条件和被拒绝的操作。")
        self.body = body = ttk.Frame(win, padding=(14, 12))
        body.pack(fill="both", expand=True)
        line = ttk.Frame(body)
        line.pack(fill="x")
        self.boxes = []
        for label, var, values, width in (
                ("运行轴", self.mode, list(MODES.values()), 9), ("种子", self.method, list(SAMPLING.values()), 13),
                ("局数", self.count, (), 7), ("并行", self.workers, (), 4)):
            ttk.Label(line, text=label).pack(side="left", padx=(0, 4))
            if values:
                box = ttk.Combobox(line, textvariable=var, values=values, state="readonly", width=width)
            else:
                box = ttk.Entry(line, textvariable=var, width=width)
            box.pack(side="left", padx=(0, 11))
            self.boxes.append(box)
        self.boxes[1].bind("<<ComboboxSelected>>", self.choose_sampling)
        self.run_button = ttk.Button(line, text="开始模拟", command=self.start, width=10)
        self.run_button.pack(side="left", padx=3)
        self.stop_button = ttk.Button(line, text="停止", state="disabled", command=self.stop, width=6)
        self.stop_button.pack(side="left", padx=3)
        self.solve_btn=ttk.Button(line,text="自动打图",command=self.auto_solve)
        self.solve_btn.pack(side="right")
        ttk.Label(body, textvariable=self.hint, foreground="#475569").pack(anchor="w", pady=(5, 7))
        self.bar = ttk.Progressbar(body, mode="determinate", maximum=1)
        self.bar.pack(fill="x")
        ttk.Label(body, textvariable=self.summary, font=("Microsoft YaHei UI", 12, "bold"),
                  foreground="#164f76").pack(anchor="w", pady=(7, 2))
        ttk.Label(body, textvariable=self.note, foreground="#475569").pack(anchor="w", pady=(0, 7))
        tabs = self.tabs = ttk.Notebook(body)
        tabs.pack(fill="both", expand=True)
        page = ttk.Frame(tabs, padding=6)
        tabs.add(page, text="  首漏汇总  ")
        controls = ttk.Frame(page)
        controls.pack(fill="x", pady=(0, 6))
        for text in ("按实例", "按敌种"):
            ttk.Radiobutton(controls, text=text, value=text, variable=self.group,
                            command=self.refresh_leaks).pack(side="left", padx=(0, 7))
        ttk.Label(controls, textvariable=self.leak_note).pack(side="left", padx=6)
        self.leaks = table(page, [("首漏敌人", 151), ("实例 / 敌人 ID", 205), ("路线", 47), ("局数", 48),
                                  ("通过 / 败 / 待核", 108), ("首漏帧范围", 120), ("平均余血", 145), ("示例局", 60)])
        self.leaks.bind("<<TreeviewSelect>>", self.select_leak)
        self.leaks.bind("<Double-1>", lambda _: self.view_run())
        self.games_page = page = ttk.Frame(tabs, padding=6)
        tabs.add(page, text="  逐局结果  ")
        self.games = table(page, [("局号", 51), ("结果", 52), ("结束帧", 60), ("生命", 48), ("漏", 38),
                                  ("首漏敌人", 130), ("首漏帧", 72), ("首漏余血", 134),
                                  ("战斗种子", 101), ("地图种子", 101), ("拒绝", 45)])
        self.games.bind("<<TreeviewSelect>>", self.select_game)
        self.games.bind("<Double-1>", lambda _: self.view_run())
        self.rules_page = page = ttk.Frame(tabs, padding=6)
        tabs.add(page, text="  本局条件与拒绝  ")
        self.rules = table(page, [("序号", 50), ("对象", 107), ("动作", 88), ("原定帧", 66), ("触发条件", 262),
                                  ("观察帧", 78), ("执行帧", 70), ("回执", 196)])
        ttk.Label(body, textvariable=self.details, wraplength=850, justify="left",
                  foreground="#273d50").pack(anchor="w", pady=8)
        foot = ttk.Frame(body)
        foot.pack(fill="x")
        self.results_buttons = []
        for title, cmd in (("定位到此局", self.view_run), ("本局回执", lambda: self.tabs.select(self.rules_page)),
                           ("导出实按轴", self.export_actions), ("保存报告 / CSV", self.export),
                           ("与原轴对照", self.compare_report), ("找下一手", self.next_plan)):
            widget = ttk.Button(foot, text=title, command=cmd, state="disabled")
            widget.pack(side="left", padx=(0, 6))
            self.results_buttons.append(widget)
        self.evaluate_plan = tk.BooleanVar(win, value=False)
        self.verify_box = ttk.Checkbutton(foot, text="同时验证", variable=self.evaluate_plan, state="disabled")
        self.verify_box.pack(side="left", padx=(0, 6))
        self.results_buttons.append(self.verify_box)
        ttk.Button(foot, text="关闭", command=self.close).pack(side="right")
        self.choose_sampling()
        if panel.last_report:
            self.finish(panel.last_report)
        win.grab_set()

    def auto_solve(self):
        if self.worker:
            return
        self.win.destroy()
        self.panel.auto_solve()

    def release_window(self, event):
        if event.widget is self.win:
            self.cancel.set()
            if getattr(self.panel,"batch",None) is self:
                self.panel.batch=None

    def choose_sampling(self, event=None):
        method = self.method.get()
        if method == SAMPLING["pool"] and event:
            path = filedialog.askopenfilename(parent=self.win, title="选择已有报告或种子对数组",
                                              filetypes=[("种子列表或批跑报告", "*.json")])
            if path:
                try:
                    self.pool = sample_pairs(self.panel.data, "pool", pool=json.loads(Path(path).read_bytes()))
                except (ValueError, OSError, KeyError, TypeError) as exc:
                    messagebox.showerror("种子未导入", str(exc), parent=self.win)
                    self.pool = None
            if not path or not self.pool:
                self.method.set(SAMPLING["random"])
                method = self.method.get()
        self.boxes[2].configure(state="disabled" if method in (SAMPLING["original"], SAMPLING["pool"]) else "normal")
        if method == SAMPLING["original"]:
            self.count.set("1")
            help_text = "仅复现这张轴保存的战斗种子和地图种子。"
        elif method == SAMPLING["pool"]:
            self.count.set(str(len(self.pool)))
            help_text = "使用导入的整组种子，顺序和局号不变。"
        else:
            if event:
                self.count.set(self.panel.batch_count)
            help_text = "每次开跑都重新抽取战斗和地图种子，批内种子对不重复。" if method == SAMPLING["random"] else (
                "固定请求中的地图种子，每次重抽战斗种子。")
        self.hint.set(help_text + "  整局忽略预览截止帧。帧数轴只按原定帧执行。")

    def start(self):
        if self.worker:
            return
        mode = next(k for k, v in MODES.items() if v == self.mode.get())
        method = next(k for k, v in SAMPLING.items() if v == self.method.get())
        try:
            count, workers = int(self.count.get()), int(self.workers.get())
            if not 1 <= workers <= 32 or not 1 <= count <= 100000:
                raise ValueError("请输入 1 到 100000 局，并行数为 1 到 32")
            prepare_request(self.panel.data, mode)
            pairs = sample_pairs(self.panel.data, method, count=count, pool=self.pool)
        except (ValueError, TypeError, KeyError) as exc:
            messagebox.showerror("无法开跑", str(exc), parent=self.win)
            return
        if method in ("random", "fixed_map"):
            self.panel.batch_count = str(count)
        self.panel.batch_workers = workers
        self.total = len(pairs)
        self.started = perf_counter()
        self.report = self.panel.last_report = None
        self.panel.show_summary()
        self.rows = {}
        self.current = None
        self.cancel.clear()
        for tree in (self.games, self.rules, self.leaks):
            tree.delete(*tree.get_children())
        self.summary.set(metric_text([], self.total))
        self.note.set(f"正在准备 {min(workers, self.total)} 个工作进程…")
        self.details.set("等待第一局结算…")
        self.leak_note.set("")
        self.bar.configure(value=0, maximum=self.total)
        for box in [*self.boxes, self.run_button, self.solve_btn, *self.results_buttons]:
            box.configure(state="disabled")
        self.stop_button.configure(state="normal")
        request, pack = self.panel.data, self.panel.pack
        # 工作线程只持有纯数据、队列与停止信号。Tk 控件由主线程创建和释放。
        cancel, mail = self.cancel, self.mail

        def work():
            try:
                report = run_batch(request, pack, pairs, workers, mode=mode, cancel=cancel,
                                   progress=lambda row: mail.put(("row", row)))
                report["sampling"] = method
                mail.put(("done", report))
            except Exception as exc:
                mail.put(("error", f"{type(exc).__name__} · {exc}"))

        self.worker = Thread(target=work, name="axis-batch", daemon=True)
        self.worker.start()
        self.poll()

    def poll(self):
        update = False
        while True:
            try:
                kind, value = self.mail.get_nowait()
            except Empty:
                break
            if kind == "row":
                self.add_game(value)
                update = True
            else:
                self.worker = None
                if self.closing:
                    if kind == "done":
                        self.panel.last_report = value
                        self.panel.show_summary(value)
                    self.win.destroy()
                    return
                self.enable()
                if kind == "error":
                    self.note.set("模拟中断 · " + value)
                    messagebox.showerror("模拟中断", value, parent=self.win)
                else:
                    self.finish(value)
                return
        if update:
            self.bar["value"] = len(self.rows)
            self.summary.set(metric_text(self.rows.values(), self.total))
            self.refresh_leaks()
        if not self.cancel.is_set():
            self.note.set(f"正在从 F0 独立计算 · 已用 {perf_counter() - self.started:.1f} 秒 · 停止可保留已完成的局")
        self.win.after(120, self.poll)

    def enable(self):
        self.run_button.configure(state="normal")
        self.solve_btn.configure(state="normal")
        self.stop_button.configure(state="disabled")
        for i, box in enumerate(self.boxes):
            box.configure(state="readonly" if i < 2 else "normal")
        self.method.set(SAMPLING["random"])
        self.count.set(self.panel.batch_count)
        self.choose_sampling()

    def stop(self):
        self.cancel.set()
        self.stop_button.configure(state="disabled")
        self.note.set("正在停止同组验证，保留原轴和提案，不比较未完成的种子组…" if self.planning
                      else "正在停止本批模拟，保留已返回的整局结果…")

    def close(self):
        if self.worker:
            self.stop()
            self.closing = True
        else:
            self.win.destroy()

    def add_game(self, row):
        i = row["index"]
        self.rows[i] = row
        leak = row.get("first_leak") or {}
        self.games.insert("", "end", iid=str(i), tags=(row["outcome"],),
            values=(i, OUTCOMES[row["outcome"]], row.get("through_frame", "—"), row.get("remaining_life", "—"),
                    len(row["leaks"]), leak.get("name", "—"), leak.get("frame", "—"),
                    hp_text(leak.get("hp"), leak.get("hp_ratio")), row["battle_random_seed"], row["map_random_seed"],
                    len(row.get("rejected", ()))))

    def finish(self, report):
        self.panel.last_report = self.report = report
        self.total = report["total_target_seeds"]
        self.games.delete(*self.games.get_children())
        self.rows = {}
        for row in report["runs"]:
            self.add_game(row)
        self.bar.configure(maximum=self.total, value=len(self.rows))
        self.summary.set(metric_text(self.rows.values(), self.total))
        state = "已停止" if report["early_stopped"] else "已完成"
        self.note.set(f"{state}  ·  {MODES[report['mode']]}  ·  {SAMPLING[report['sampling']]}  ·  "
                      f"{report['elapsed_sec']:.2f} 秒  ·  待核和出错均未计入通过。双击可定位至首漏前一帧。")
        self.panel.show_summary(report)
        self.refresh_leaks()
        if self.rows:
            for btn in self.results_buttons:
                btn.configure(state="normal")
            self.games.selection_set(str(min(self.rows)))
            self.select_game()
            if not report["first_leaks"]:
                self.tabs.select(self.games_page)
            else:
                self.tabs.select(0)
                self.leaks.selection_set(self.leaks.get_children()[0])
                self.select_leak()
        else:
            self.details.set("本批没有已完成的局。")

    def refresh_leaks(self):
        self.leaks.delete(*self.leaks.get_children())
        result = self.report or summarize(self.rows.values(), self.total)
        self.leak_note.set(f"有首漏 {result['first_leak_count']} 局  ·  无漏 {result['no_leak_count']} 局  ·  "
                           "每局只记第一只，同帧按引擎顺序")
        for entry in result["first_leaks" if self.group.get() == "按实例" else "first_leaks_by_enemy"]:
            lo, hi = entry["first_frame"], entry["last_frame"]
            span = str(lo) if lo == hi else f"{lo} – {hi}"
            counts = " / ".join(str(entry["outcomes"].get(k, 0)) for k in ("win", "loss", "unsettled"))
            self.leaks.insert("", "end", iid=str(entry["example"]),
                values=(entry["name"], entry["instance"] or entry["enemy"], ",".join(map(str, entry["routes"])),
                        entry["count"], counts, span, hp_text(entry["mean_hp"], entry["mean_hp_ratio"]), entry["example"]))

    def select_leak(self, event=None):
        selection = self.leaks.selection()
        if selection:
            self.games.selection_set(selection[0])
            self.games.see(selection[0])
            self.select_game()

    def select_game(self, event=None):
        selected = self.games.selection()
        if not selected or int(selected[0]) not in self.rows:
            return
        row = self.current = self.rows[int(selected[0])]
        through = row.get("through_frame")
        if self.report:
            for i in (0, 2):
                self.results_buttons[i].configure(state="normal" if through is not None and row["outcome"] != "error" else "disabled")
        leak = row.get("first_leak")
        reason = row.get("reason", "")
        if not settled(row) and row.get("outcome") != "error":
            reason = "机制待核 · " + pending_reason(row)
        msg = f"第 {row['index']} 局  ·  {OUTCOMES[row['outcome']]}  ·  战斗 {row['battle_random_seed']} / 地图 {row['map_random_seed']}"
        if leak:
            msg += (f"\n首漏 F{leak['frame']}  {leak['time']}  ·  {leak['name']}  {leak['instance']}  ·  "
                    f"路线 {leak['route']}  ·  余血 {hp_text(leak.get('hp'), leak.get('hp_ratio'))}")
        if reason:
            msg += "  ·  " + str(reason)[:140]
        self.details.set(msg)
        self.rules.delete(*self.rules.get_children())
        data = self.panel.data
        board = self.panel.source
        rules = {d["index"]: d for d in row.get("axis_decisions", [])}
        rejected = {d["index"]: d for d in row.get("rejected", [])}
        for i in sorted(rules.keys() | rejected.keys()):
            action = data["actions"][i]
            d = rules.get(i, rejected.get(i))
            uid = action["operator_id"]
            kind = action.get("kind", "deploy")
            status = decision_text(d, through if through is not None else -1, d.get("receipt"), True) if i in rules else d["reason"]
            self.rules.insert("", "end", tags=("loss" if i in rejected else d["status"],), values=(
                i + 1, board.names.get(uid, uid), KINDS.get(kind, kind), action["frame"],
                condition_text(action.get("when") if i in rules else None, board.names, board.enemy_names),
                d.get("observed", "—"), d.get("frame") if d.get("frame") is not None and through is not None and d["frame"] <= through else "—", status))
        if not rules and not rejected:
            self.rules.insert("", "end", values=("—", "无条件或拒绝记录"))

    def view_run(self):
        if (self.worker or not self.report or not self.current or self.current.get("through_frame") is None
                or self.current["outcome"] == "error"):
            return
        self.panel.replay_row(self.current, self.report["mode"])
        self.win.destroy()

    def export_actions(self):
        try:
            data = actual_request(self.report["request"], self.current)
            ext = ".arkmap" if self.panel.pack else ".json"
            path = filedialog.asksaveasfilename(parent=self.win, title="另存本局实际送出的固定帧输入",
                initialfile=f"第{self.current['index']}局-实按轴{ext}", defaultextension=ext,
                filetypes=[("自带地图的操作轴", "*.arkmap"), ("正式请求", "*.json")] if self.panel.pack else [("正式请求", "*.json")])
            if path:
                self.safe_output(path)
                save_document(path, data, self.panel.pack)
                self.note.set(f"实按轴已保存到 {path}")
        except (OSError, ValueError) as exc:
            messagebox.showerror("实按轴未保存", str(exc), parent=self.win)

    def safe_output(self, path):
        if any(Path(path).resolve() == p.resolve() for p in (self.panel.path, self.panel.pack, self.panel.sample) if p):
            raise ValueError("请选择新文件，避免覆盖当前操作轴或示例地图")

    def next_plan(self):
        if self.worker or not self.report:
            return
        if self.report.get("early_stopped"):
            messagebox.showerror("未完成整组", "请先跑完同一组开发种子。", parent=self.win)
            return
        evaluate = self.evaluate_plan.get()
        try:
            workers = int(self.workers.get()) if evaluate else 1
            if not 1 <= workers <= 32:
                raise ValueError()
        except ValueError:
            messagebox.showerror("未开始验证", "请输入 1 到 32 的并行数。", parent=self.win)
            return
        parent = filedialog.askdirectory(parent=self.win, title="选择保存位置，将在其中新建调轴实验目录")
        if not parent:
            return
        folder = Path(parent) / ("调轴实验-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        report, pack = self.report, self.panel.pack
        for box in [*self.boxes, self.run_button, self.solve_btn, *self.results_buttons]:
            box.configure(state="disabled")
        self.note.set("核对原轴并从 F0 复盘代表局，保留当前轴…")
        self.planning = True
        self.cancel.clear()
        cancel = self.cancel
        if evaluate:
            self.stop_button.configure(state="normal")
        mail = Queue()

        def work():
            try:
                from tools.axis_plan import render as show_plan
                from tools.axis_plan import save_plan
                info = save_plan(report, folder, pack=pack, evaluate=evaluate, workers=workers,
                                 cancel=cancel, progress=lambda n, total: mail.put(("progress", n, total)))
                mail.put(("done", show_plan(info), info))
            except Exception as exc:
                mail.put(("error", str(exc), None))

        def ready():
            try:
                while True:
                    kind, value, data = mail.get_nowait()
                    if kind != "progress":
                        text, info = value, data
                        break
                    if not cancel.is_set():
                        self.bar.configure(value=value, maximum=data)
                        self.note.set(f"正在验证原轴和所有候选 · 同组 {value}/{data} 对种子 · 可停止，原轴保留")
            except Empty:
                self.win.after(100, ready)
                return
            self.worker = None
            self.planning = False
            if self.closing:
                self.win.destroy()
                return
            self.enable()
            self.bar.configure(value=len(self.rows), maximum=self.total)
            for btn in self.results_buttons:
                btn.configure(state="normal")
            self.select_game()
            if kind == "error":
                self.note.set("复盘或验证未完成，请检查开发报告。")
                messagebox.showerror("未完成复盘", text, parent=self.win)
                return
            self.note.set("复盘已保存到 " + str(folder))
            win = tk.Toplevel(self.win)
            win.title("找下一手 · 开发组复盘")
            win.transient(self.win)
            win.geometry(f"{min(740, win.winfo_screenwidth()-65)}x{min(530, win.winfo_screenheight()-100)}")
            win.bind("<Escape>", lambda _: win.destroy())
            body = ttk.Frame(win, padding=14)
            body.pack(fill="both", expand=True)
            footer = ttk.Frame(body)
            footer.pack(side="bottom", fill="x", pady=(10, 0))
            if info["status"] == "cancelled":
                label = "已停止同组验证。原轴和候选仍在实验目录，未输出不完整对照。"
            elif any("result" in c for c in info["candidates"]):
                label = "同组验证完成，详见 comparison.md。保留原轴。候选需另抽新局复验才能评估新局表现。"
            elif info["candidates"]:
                label = "候选未试跑。导入新轴，用 original.json 复现种子表后对照，或勾选「同时验证」重新找下一手。"
            else:
                label = "保留原轴。原始报告与本次核查记录已写入实验目录。"
            ttk.Label(body, text=label, wraplength=630).pack(anchor="w", pady=(0, 10))
            bar = ttk.Scrollbar(body)
            bar.pack(side="right", fill="y")
            view = tk.Text(body, wrap="word", padx=12, pady=10, spacing3=5, borderwidth=0, yscrollcommand=bar.set)
            bar.configure(command=view.yview)
            view.insert("end", text.replace("# ", "").replace("#", ""))
            view.configure(state="disabled")
            view.pack(fill="both", expand=True)
            if hasattr(os, "startfile"):
                ttk.Button(footer, text="打开实验目录", command=lambda: os.startfile(folder)).pack(side="left")
            ttk.Button(footer, text="关闭", command=win.destroy).pack(side="right")
            win.grab_set()
            win.bind("<Destroy>", lambda e: self.win.grab_set() if e.widget == win and self.win.winfo_exists() else None)

        self.worker = Thread(target=work, name="axis-plan", daemon=True)
        self.worker.start()
        self.win.after(100, ready)

    def compare_report(self):
        path = filedialog.askopenfilename(parent=self.win, title="选择原轴的整局报告（当前批次为候选）",
                                          filetypes=[("原轴 JSON", "*.json")])
        if not path:
            return
        try:
            baseline = json.loads(Path(path).read_bytes())
            result = compare(baseline, self.report)
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            messagebox.showerror("无法对照", f"{exc}\n请先用原轴完整报告复现种子表，再运行候选。", parent=self.win)
            return
        win = tk.Toplevel(self.win)
        win.title("同局对照 · 原轴 → 当前批次")
        win.transient(self.win)
        win.geometry("735x475")
        area = ttk.Frame(win, padding=14)
        area.pack(fill="both", expand=True)
        ttk.Label(area, text=f"原轴　{Path(path).name}   ·   净胜要求通过、无漏怪、无已拒操作且作战范围已核。",
                  wraplength=680).pack(anchor="w", pady=(0, 8))
        bottom = ttk.Frame(area)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        view = tk.Text(area, wrap="word", padx=12, pady=10, spacing3=6, borderwidth=0)
        bar = ttk.Scrollbar(area, command=view.yview)
        bar.pack(side="right", fill="y")
        view.configure(yscrollcommand=bar.set)
        view.pack(fill="both", expand=True)
        view.insert("end", render(result))
        view.configure(state="disabled")

        def save():
            out = filedialog.asksaveasfilename(parent=win, title="保存同局对照与翻转种子", initialfile="同局对照",
                                               defaultextension=".json", filetypes=[("对照 JSON", "*.json")])
            if not out:
                return
            try:
                self.safe_output(out)
                if Path(out).resolve() == Path(path).resolve():
                    raise ValueError("请保留原轴的完整报告")
                from tools.axis_document import write_json
                write_json(out, result)
            except (OSError, ValueError) as exc:
                messagebox.showerror("对照未保存", str(exc), parent=win)

        ttk.Button(bottom, text="保存逐局对照", command=save).pack(side="left")
        ttk.Button(bottom, text="关闭", command=win.destroy).pack(side="right")
        win.grab_set()
        win.bind("<Destroy>", lambda e: self.win.grab_set() if e.widget == win and self.win.winfo_exists() else None)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self.win, title="导出首漏、种子和逐局报告",
            initialfile="整局模拟结果", defaultextension=".json", filetypes=[("完整报告", "*.json"), ("逐局表", "*.csv")])
        if path:
            try:
                self.safe_output(path)
                export_report(path, self.report)
                self.note.set(f"报告已保存到 {path}")
            except (OSError, ValueError) as exc:
                messagebox.showerror("报告未保存", str(exc), parent=self.win)
