"""从原轴的一组开发回放选取失守点，提出单手可证伪的改动，可直接跑完整同组对照。"""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import CancelledError
from copy import deepcopy
from functools import partial
from pathlib import Path

from arkengine.action_timeline import ActionTimeline
from arkengine.attack_range import RangeContacts, cached_box_contact, range_cells
from arkengine.opening_cards import tile_permits_card
from arkengine.ranged_operator_battle import RangedOperatorBattle
from arkengine.recal_battle import RecalBattle
from tools.axis_batch import map_fingerprint, prepare_request, sample_pairs
from tools.axis_compare import (
    clean,
    index_runs,
    pair,
    pending_reason,
    read_report,
    settled,
)
from tools.axis_document import coord, load_document, write_json
from tools.axis_experiment import (
    BASE,
    FORMAT,
    load_study,
    markdown,
    needs_review,
    run_study,
)
from tools.axis_followup import observe as observe_later_contact, waiting_orders
from tools.axis_rotation import observe_rotation, rotations, rotation_proposals
from tools.axis_storage import observe_storage, storage_proposals, storage_watch
from tools.axis_map import read_map, write_map
from tools.axis_review import ReplayRunner
from tools.axis_roster import Roster
from tools.eval_seeds import fingerprint
from tools.rolling_checkpoints import engine_revision
from tools.seed_simulation import Monitor

DIRECTIONS = {"RIGHT": "→", "UP": "↑", "LEFT": "←", "DOWN": "↓"}
FAMILIES = {"rotate": "原地转向", "skill": "看技力开技", "deploy": "按部署条件落地", "move": "换部署格"}


def select_batch(data, name=BASE, *, pack=None):
    if not isinstance(data, dict):
        raise ValueError("需要开发对照或批跑报告")
    if data.get("format") == FORMAT:
        if data.get("purpose") != "development" or name not in data["completed"]:
            raise ValueError("从完整开发组复盘，不能用独立复验或只初筛的候选改轴")
        batch = data["batches"][name]
        if data["pairs"] != batch["pairs"] or data["engine_revision"] != batch["engine_revision"]:
            raise ValueError("候选与原实验的抽样或引擎记录不符")
    elif data.get("format") == "arkskill.batch.v1" and name == BASE:
        batch = data
    else:
        raise ValueError("请选择面板完整批跑或开发实验报告")
    if batch.get("engine_revision") != engine_revision() or not batch.get("request_sha256"):
        raise ValueError("请用当前引擎与完整的原轴重新生成开发报告")
    if batch.get("map_sha256") != map_fingerprint(pack) or batch.get("screen_only"):
        raise ValueError("请提供完整开发报告，独立地图需用 --map 提供相同参数的地图包")
    return batch


def problem(row):
    """给整局失败按可核实的第一处现象分组，不把现象当成死因。"""
    leak = row.get("first_leak")
    first = min(row["rejected"], key=lambda a: a["frame"], default=None)
    if first and (not leak or first["frame"] <= leak["frame"]):
        return "rejected", first["index"], first["reason"]
    if leak:
        return "leak", leak["instance"]
    return "end", row.get("stop")


def _append(windows, f):
    if windows and windows[-1][1] == f - 1:
        windows[-1][1] = f
    else:
        windows.append([f, f])


def _ranges(board, request, *, tactical=False):
    """只旋转一次实际部署的本体普通射程，拒绝用它表示技能、折射或召唤物。"""
    grid = board.scene.level["mapData"]["map"]
    roster = Roster(request, board)
    counts = Counter(a.get("operator_id") for a in request["actions"] if a.get("kind", "deploy") == "deploy")
    cache = {}
    for i, a in enumerate(request["actions"]):
        uid = a.get("operator_id")
        if (
            a.get("kind", "deploy") != "deploy"
            or ("when" in a and not tactical)
            or counts[uid] != 1
            or uid not in board.squad_ids
            or a.get("direction") not in DIRECTIONS
        ):
            continue
        try:
            card = roster.loadout(uid, roster.record(uid))
            shapes = {}
            for d in DIRECTIONS:
                projection = RangeContacts()
                projection.deploy(board.t, card, dict(a, direction=d), len(grid), len(grid[0]))
                if "conditional" in projection.report["scope"]:
                    raise ValueError("模组范围未确定")
                shapes[d] = frozenset(projection.cells)
        except (ValueError, KeyError, TypeError, IndexError):
            # 不能确定该版本范围时不提出转向，继续核对时序。
            continue
        if tactical or len(set(shapes.values())) > 1:
            # 旧格边缘可能被裁掉。换位时从原范围表重算，不能平移裁切后的格子。
            cache[i] = (shapes, projection.report["range_id"])
    return cache


def _reserved(actions):
    """保留计划里涉及的格子，包括后续部署、装置、定点撤退以及观察条件。"""
    cells = Counter()
    for a in actions:
        rule = a.get("when", {})
        for x in (a, *rule.get("all", ()), *rule.get("any", ())):
            if "row" in x and "col" in x:
                cells[x["row"], x["col"]] += 1
    return cells


def _vacant(board, battle, action, reserved):
    """只读部署当帧的地块和占位。卡费、时点和部署顺序不变，受理与否仍由整局判定。"""
    uid = action["operator_id"]
    own = 1
    if "when" in action:
        from .axis_tactics import _can_move
        if not _can_move(action):
            return ()
        own+=1
    if reserved[action["row"], action["col"]] != own:
        return ()
    ordinary = isinstance(battle, RangedOperatorBattle)
    if ordinary:
        field = battle.orders.field
        card = field.initial["cards"][uid]
        overlap = getattr(battle, "overlap_at", None)
    cells = []
    for (r, c), tile in board.grid.items():
        if tile.banned or not tile.buildable or (r, c) in reserved:
            continue
        candidate = dict(action, row=r, col=c)
        if ordinary:
            if (r, c) in field.occupied or not tile_permits_card(card, board.scene.tile(r, c)):
                continue
            if overlap and overlap(candidate) is not None:
                continue
        else:
            # 本体已在原格。专项关卡先判禁格、装置和在场单位，再判卡片已部署。
            if battle.deployment_terms(candidate)[-1] != "card_unavailable":
                continue
        cells.append((r, c))
    return cells


def _following(row, focus):
    """原局首漏后，下一只漏敌和下一项已完成的击杀。同帧的目标一起保留。"""
    if not focus.get("target"):
        return {}
    result = {}
    leaks = {
        e["instance"]: e["frame"] for e in row["leaks"] if e.get("instance") and e.get("frame") is not None
    }
    for times in (leaks, row.get("killed_at", {})):
        tick = min((f for f in times.values() if f > focus["until"]), default=None)
        if tick is not None:
            result.update({k: f for k, f in times.items() if f == tick})
    return result


def _position(b, f, key):
    if isinstance(b, RecalBattle):
        e = b.live.get(key)
        if e is not None and not e.cursor.hidden and getattr(e, "objective", True):
            return e.row, e.col, e.radius
    elif key in b.world.active.get(f, ()) and b.alive(key):
        return (*b.world.positions[f][key], b.radii[key])
    return None


class _Watch(Monitor):
    """原轴逐帧只读。每次波次重排重建记录，只保留最终采用的时钟。"""

    def __init__(self, *args, evidence, actions, shapes, signals, focus, board, following,
                 tactical=False, deployed=None, waiting=(), cycles=()):
        super().__init__(*args)
        self.evidence = evidence
        self.actions, self.shapes, self.signals = actions, shapes, signals
        self.focus = focus
        self.board = board
        self.tactical = tactical
        self.deployed = deployed or {}
        self.waiting = waiting
        self.cycles = cycles
        self.reserved = _reserved(actions)
        self.following = following
        self.stop = max(following.values(), default=focus["until"])

    def new_battle(self, cls, tables, request, args):
        b = super().new_battle(cls, tables, request, args)
        self.evidence.clear()
        if isinstance(b, (RecalBattle, RangedOperatorBattle)):
            self.reader = ActionTimeline([], defaultdict(list), isinstance(b, RangedOperatorBattle))
            self.evidence.update(
                model=type(b).__name__,
                visible=[],
                ready={i: [] for i in self.signals},
                coverage={i: {d: [] for d in DIRECTIONS} for i in self.shapes},
                _vacant={},
                _path=defaultdict(list),
                _later={i: {k: [] for k in self.following} for i in self.shapes},
            )
            if self.tactical:
                self.evidence["skill_ready"] = {i: [] for i in self.shapes}
                if self.reader.ordinary and (watch := storage_watch(self.actions)):
                    self.evidence["storage"] = watch
                if self.cycles and self.reader.ordinary:
                    self.evidence["rotations"] = [dict(r) for r in self.cycles]
                if self.waiting:
                    self.evidence["later_contacts"] = [dict(w) for w in self.waiting]
                from .axis_relief import predecessor
                self.prereqs={i:predecessor(self.actions[i]) for i in self.shapes}
                self.former=set()
                self.evidence.update(presence={i:[] for i in self.shapes},return_ready={},blocked={},_journey=[])
        return b

    def after_frame(self, b, f):
        super().after_frame(b, f)
        evidence = self.evidence
        for rotation in evidence.get("rotations", ()):
            observe_rotation(rotation, b, f)
        if not evidence or f >= self.stop:
            return
        placed = b.orders.placed if self.reader.ordinary else b.operators
        if f > self.focus["until"] and self.waiting:
            for order in evidence["later_contacts"]:
                observe_later_contact(order, b, f, self.reader, placed)
        if f < self.focus["until"]:
            if "storage" in evidence:
                observe_storage(evidence["storage"],b,f,self.deployed)
            if self.tactical:
                self.former.update(placed)
            for i in self.shapes:
                action = self.actions[i]
                uid = action["operator_id"]
                if self.tactical:
                    history=evidence["presence"][i]
                    if uid in placed:
                        _append(history,f)
                    elif not history and self.prereqs[i] in self.former and self.prereqs[i] not in placed and i not in evidence["blocked"]:
                        if self.reader._matches(b,f,action["when"]["all"][0]):
                            evidence["blocked"][i]=f
                    elif history and i not in evidence["return_ready"]:
                        signal=dict(type="deployable",actor=uid,row=action["row"],col=action["col"])
                        if self.reader._matches(b,f,signal):
                            cost=b.orders.field.deployment_cost(uid) if self.reader.ordinary else b.deployment_terms(action)[2]
                            evidence["return_ready"][i]=dict(frame=f,cost=cost)
                if self.tactical and uid in placed and self.reader._matches(b, f, dict(type="sp_ready", actor=uid)):
                    _append(evidence["skill_ready"][i], f)
                if self.deployed.get(i,action["frame"]) == f and uid in placed:
                    available = _vacant(self.board, b, action, self.reserved)
                    if available:
                        evidence["_vacant"][i] = available
        for k, tick in self.following.items():
            if f >= tick or (pos := _position(b, f, k)) is None:
                continue
            for i in evidence["_vacant"]:
                if self.actions[i]["operator_id"] in placed:
                    evidence["_later"][i][k].append(pos)
        if f >= self.focus["until"]:
            return
        for i, signal in self.signals.items():
            if self.reader._matches(b, f, signal):
                _append(evidence["ready"][i], f)
        key = self.focus.get("target")
        if not key or (pos := _position(b, f, key)) is None:
            return
        _append(evidence["visible"], f)
        if self.tactical:
            evidence["_journey"].append((f,pos))
        for i, (shapes, _) in self.shapes.items():
            if self.actions[i]["operator_id"] not in placed:
                continue
            evidence["_path"][i].append((f, pos))
            for d, cells in shapes.items():
                if cached_box_contact(*pos, cells):
                    _append(evidence["coverage"][i][d], f)


def _signal(a):
    if "when" in a or a.get("phase", "after_tick") != "after_tick":
        return None
    if a.get("kind") == "skill":
        return dict(type="sp_ready", actor=a["operator_id"])
    if a.get("kind", "deploy") == "deploy":
        return dict(type="deployable", actor=a["operator_id"], row=a["row"], col=a["col"])
    return None


def _probe(batch, row, board, focus, *, tactical=False):
    q, p = batch["request"], pair(row)
    actions = q["actions"]
    gates = batch.get("milestones", [])
    signals = {
        i: s
        for i, a in enumerate(actions)
        if (i == focus.get("index") or focus.get("target") and a["frame"] >= focus["until"])
        and a.get("operator_id") in board.squad_ids
        and (s := _signal(a))
    }
    trace = {}
    shapes = _ranges(board, q, tactical=tactical) if focus.get("target") else {}
    runner = ReplayRunner(q, gates, digest=True, pack=board.pack)
    control = row if row.get("replay_sha256") else runner.run(row["index"], p)
    following = _following(control, focus) if shapes else {}
    probe = partial(
        _Watch,
        evidence=trace,
        focus=focus,
        actions=actions,
        signals=signals,
        board=board,
        shapes=shapes,
        following=following,
        waiting=waiting_orders(actions, control, focus, shapes, following) if tactical else (),
        cycles=tuple(rotations(actions,control,shapes)) if tactical and not board.shared else (),
        tactical=tactical,
        deployed={d["index"]:d.get("frame") for d in control.get("axis_decisions",())},
    )
    observed = runner.run(row["index"], p, monitor_factory=probe)
    if not settled(observed) or not settled(control):
        raise ValueError("现场取证未完成，" + pending_reason(observed if not settled(observed) else control))
    for key in (
        "outcome",
        "through_frame",
        "first_leak",
        "leaks",
        "rejected",
        "axis_decisions",
        "gates",
        "killed_at",
    ):
        if key in row and row[key] != observed.get(key):
            raise ValueError("原记录未复现 " + key)
    if (
        control["replay_sha256"] != observed["replay_sha256"]
        or fingerprint(runner.report) != observed["replay_sha256"]
    ):
        raise ValueError("取证前后正式回放摘要不一致，暂停提出改动")
    trace.update(digest=observed["replay_sha256"])
    if tactical and focus.get("target"):
        from .axis_tactics import exchange
        trace["exchange"] = exchange(runner.report.get("events",()),focus)
    return trace, observed, signals, shapes


def _relocate(q, board, trace, shapes, vacancies, paths, later):
    """原格接触不到，或转向后反复提前阵亡时，另试本次部署空着的格子。"""
    grid = board.scene.level["mapData"]["map"]
    best = None
    checked = 0
    for i, cells in vacancies.items():
        risk = trace.get("rotation_loss", {}).get("index") == i
        if not paths.get(i) or any(trace["coverage"][i].values()) and not risk:
            continue
        a = q["actions"][i]
        data = board.t.read("excel/range_table.json")[shapes[i][1]]
        for r, c in cells:
            for d in DIRECTIONS:
                changed = dict(a, row=r, col=c, direction=d)
                mask = frozenset(range_cells(data, changed, len(grid), len(grid[0])))
                windows = []
                for f, pos in paths[i]:
                    if cached_box_contact(*pos, mask):
                        _append(windows, f)
                checked += 1
                if not windows:
                    continue
                duration = _duration(windows)
                if best and duration < best[0][0]:
                    continue
                follow = {
                    k: sum(cached_box_contact(*pos, mask) for pos in trajectory)
                    for k, trajectory in later[i].items()
                }
                distance = abs(r - a["row"]) + abs(c - a["col"])
                lengths = list(follow.values())
                rank = (
                    duration,
                    sum(t > 0 for t in lengths),
                    min(lengths, default=0),
                    sum(lengths),
                    -windows[0][0],
                    -distance,
                    d == a["direction"],
                )
                if best is None or rank > best[0]:
                    best = rank, i, changed, windows, follow
    if best is None:
        return
    rank, i, changed, windows, follow = best
    trace["relocation"] = dict(index=i, checked=checked, windows=windows, follow=follow)
    a = q["actions"][i]
    if "when" in a:
        from .axis_tactics import _move
        changed=_move(a,(changed["row"],changed["col"]),changed["direction"])
    old = coord(a["row"], a["col"]) + DIRECTIONS[a["direction"]]
    new = coord(changed["row"], changed["col"]) + DIRECTIONS[changed["direction"]]
    extra = f"另看随后 {len(follow)} 个目标，能接触 {rank[1]} 个。" if follow else ""
    loss=trace.get("rotation_loss")
    if loss and loss["index"]==i:
        why=(f"{board.names[a['operator_id']]}在 {old} 转向{DIRECTIONS[loss['direction']]}，同部署的 {loss['count']} 局"
             f"最晚 F{loss['latest']} 阵亡，早于预计接触 F{loss['contact']}。")
    else:
        why=f"{board.names[a['operator_id']]}在 {old} 朝四个方向都够不到首漏目标。"
    why += (
        f"保留原部署顺序，换到 {new}。按原局路径可接触 {rank[0]} 帧，"
        f"首段 F{windows[0][0]}–{windows[0][1]}。{extra}整局核对部署、实际命中、承伤和后续队友的格子。"
    )
    yield "move", i, changed, why


def _duration(windows):
    return sum(b - a + 1 for a, b in windows)


def _ideas(q, board, focus, trace, signals):
    """每类最多一手。站位先验只提出方向，真正命中和换防代价由整局判定。"""
    actions = q["actions"]
    rotations = []
    for i, times in trace.get("coverage", {}).items():
        a = actions[i]
        old = a["direction"]
        d = max(times, key=lambda key: _duration(times[key]))
        gain = _duration(times[d]) - _duration(times[old])
        if gain > 0:
            rotations.append((gain, i, d))
    if rotations:
        gain, i, d = max(rotations, key=lambda x: x[0])
        a = actions[i]
        who = board.names[a["operator_id"]]
        start, end = trace["coverage"][i][d][0]
        reason = (
            f"{who}在 {coord(a['row'], a['col'])} 从 {DIRECTIONS[a['direction']]} 改为 {DIRECTIONS[d]}。"
            f"按原局路径，普攻范围多接触 {gain} 帧，首段 F{start}–{end}。"
            "验证能否在漏怪前打掉目标，并保住其他路线。几何接触不保证选中。"
        )
        yield "rotate", i, dict(a, direction=d), reason

    chosen = set()
    for i, signal in sorted(signals.items(), key=lambda x: actions[x[0]]["frame"]):
        a = actions[i]
        uid, kind, f = a["operator_id"], a.get("kind", "deploy"), a["frame"]
        if kind in chosen:
            continue
        rejected = focus.get("index") == i
        if rejected and (not focus.get("retry") or focus["until"] <= f):
            continue
        # 不把已有条件、二次上场或下一轮技能提前覆盖到本轮，避免产生交叉按键。
        related = [v for v in actions if v.get("operator_id") == uid and v is not a]
        if any("when" in v or v["frame"] == f for v in related):
            continue
        earlier = [v["frame"] for v in related if v["frame"] < f]
        later = [v["frame"] for v in related if v["frame"] > f]
        first = max(earlier, default=-1) + 1
        last = min([focus["until"], *later]) - 2
        if kind == "deploy":
            # 费用和部署位是全队共用的。单手修补不越过其他上场手，否则会把先手费用抢走。
            others = [
                v for v in actions if v is not a and v.get("kind", "deploy") in ("deploy", "relay_deploy")
            ]
            if any("when" in v or v["frame"] == f for v in others):
                continue
            first = max([first, *(v["frame"] for v in others if v["frame"] < f)])
            last = min([last, *(v["frame"] - 2 for v in others if v["frame"] > f)])
        if rejected:
            first = f
        else:
            last = min(last, f - 2)
        interval = next(
            (
                (max(lo, first), min(hi, last))
                for lo, hi in trace["ready"][i]
                if max(lo, first) <= min(hi, last)
            ),
            None,
        )
        if interval is None:
            continue
        # 等技力、可部署读玩家当下的信号。从前一手之后即开始观察，避免拿某个种子的就绪帧当硬编码。
        rule = dict(start=first, end=last, delay=1, all=[signal], fallback="skip" if rejected else "frame")
        who = board.names.get(uid, uid)
        verb = "技力足够后开技" if kind == "skill" else f"可部署时下在 {coord(a['row'], a['col'])}"
        fallback = "超时跳过，核对下一轮是否仍能按" if rejected else "没等到则按原帧，核对提前动用的费用和技力"
        reason = (
            f"{who}原定 F{f}，F{first}–{last} 观察，{verb}，满足后再等 1 帧。"
            f"原局首次可尝试 F{interval[0] + 1}。{fallback}。"
        )
        chosen.add(kind)
        yield kind, i, dict(a, when=rule), reason


def _gates(batch, row, board, focus, *, moving=False):
    gates = deepcopy(batch.get("milestones", []))
    taken = {g["name"] for g in gates}

    def add(name, **test):
        while name in taken:
            name += "·"
        gates.append(dict(name=name, **test))
        taken.add(name)

    def valid(k):
        return k in board.enemy_choices or board.dynamic_target(k)

    until = focus["until"]
    old = sorted((f, k) for k, f in row.get("killed_at", {}).items() if valid(k))
    earlier = [k for f, k in old if f < until]
    if earlier:
        add("先前已清目标", targets=earlier, by=until - 1, protect=True)
    if focus.get("index") is not None:
        a = batch["request"]["actions"][focus["index"]]
        add(
            "原被拒操作受理",
            input=dict(operator_id=a["operator_id"], kind=a.get("kind", "deploy")),
            **{"from": a["frame"], "by": max(a["frame"], until - 1)},
        )
    if focus.get("target") and valid(focus["target"]):
        add("首漏目标按期处理", targets=[focus["target"]], by=until)
    if focus.get("target"):
        if until:
            add("守住原有前段", at=until - 1, protect=True)
        add("守过首漏时点", at=until)
        later = [(f, k) for f, k in old if f > until]
        if later:
            add("保住随后一只", targets=[later[0][1]], by=later[0][0], protect=True)
        if moving:
            missed = {k: f for k, f in _following(row, focus).items() if k not in row["killed_at"] and valid(k)}
            if missed:
                add("换位后接住下一批漏敌", targets=list(missed), by=min(missed.values()))
    return gates


def plan(batch, *, pack=None, tactical=False, priority_pairs=(), history=()):
    select_batch(batch, pack=pack)
    records = index_runs(batch)
    rows = list(records.values())
    q = batch["request"]
    meta = dict(
        stage=batch["stage_id"],
        engine_revision=batch["engine_revision"],
        request_sha256=fingerprint(q),
        total=len(rows),
        clean=sum(clean(r) for r in rows),
        problems=[],
        candidates=[],
    )
    pending = [
        r
        for r in rows
        if not settled(r)
        or r.get("prefix_issue")
        or any(r.get("gates", {}).get(g["name"], {}).get("met") is None for g in batch.get("milestones", []))
    ]
    if pending:
        meta.update(
            status="pending",
            pending=len(pending),
            reason=pending_reason(pending[0]),
            sample=list(pair(pending[0])),
        )
        return meta, {}
    failures = [r for r in rows if not clean(r)]
    if not failures:
        meta.update(status="clean", reason="本组未见失守或输入被拒。保留原轴，另看新局或操作余量。")
        return meta, {}
    groups = Counter(map(problem, failures))
    meta["problems"] = [dict(key=list(k), count=n) for k, n in groups.most_common()]
    # 只改变取证顺序。统计、测试和验收始终保留整组，不能用小样本冒充完整开发池。
    priority = [r for r in failures if pair(r) in priority_pairs]
    if priority:
        meta["repair_pairs"] = [list(pair(r)) for r in priority]
    issue = Counter(map(problem, priority or failures)).most_common(1)[0][0]
    row = next(r for r in priority or failures if problem(r) == issue)
    meta["sample"] = list(pair(row))
    board = load_document(q, pack)
    leak = row.get("first_leak")
    if issue[0] == "leak":
        focus = dict(until=leak["frame"], target=issue[1], name=leak.get("name"), hp=leak.get("hp"))
        question = f"截至 F{focus['until']}（含当帧）能否处理{focus['name']} {issue[1]} 并保住后段？"
    elif issue[0] == "rejected":
        i = issue[1]
        failed = next(a for a in row["rejected"] if a["index"] == i)
        uid = failed["operator_id"]
        until = min(
            [(leak or {}).get("frame", row["through_frame"])]
            + [a["frame"] for a in q["actions"] if a.get("operator_id") == uid and a["frame"] > failed["frame"]]
        )
        retry = (
            failed["kind"] == "skill"
            and "技力不足" in failed["reason"]
            or failed["kind"] == "deploy"
            and any(s in failed["reason"] for s in ("费用不足", "部署位已满", "格子已占用", "部署卡不可用"))
        )
        focus = dict(until=until, index=i, frame=failed["frame"], reason=issue[2], retry=retry)
        question = f"第 {i + 1} 手 F{failed['frame']} {board.names.get(uid, uid)} {issue[2]}，能否赶在下次操作或失守前执行？"
    else:
        meta.update(status="manual", reason="结算无首漏也无拒绝记录，请核对关卡的特殊胜利目标。")
        return meta, {}
    trace, observed, signals, shapes = _probe(batch, row, board, focus, tactical=tactical)
    vacancies, paths = trace.pop("_vacant", {}), trace.pop("_path", {})
    later = trace.pop("_later", {})
    journey = trace.pop("_journey",[])
    if priority:
        question = f"先复查相对保留轴退步的 {len(priority)} 局，再比全部 {len(rows)} 局。" + question
    meta.update(focus=focus, question=question, trace=trace)
    variants = {}
    ideas = list(_ideas(q, board, focus, trace, signals))
    if tactical and history and vacancies:
        from .axis_followup import lost_rotation
        for name, i, changed, _ in ideas:
            if name=="rotate" and i in vacancies:
                first = trace["coverage"][i][changed["direction"]][0][0]
                loss = lost_rotation(q,i,changed,first,history)
                if loss:
                    trace["rotation_loss"] = loss
                break
    if vacancies and (not ideas or trace.get("rotation_loss")):
        ideas[:0]=list(_relocate(q, board, trace, shapes, vacancies, paths, later))
    meta["milestones"] = _gates(batch, observed, board, focus, moving="relocation" in trace)
    for name, i, changed, why in ideas:
        variant = deepcopy(q)
        variant["actions"][i] = changed
        try:
            load_document(variant, pack)
        except ValueError as exc:
            meta.setdefault("discarded",[]).append(dict(name=name,reason=str(exc)))
            continue
        variants[name] = variant
        meta["candidates"].append(
            dict(name=name, index=i, hypothesis=why, before=q["actions"][i], after=changed)
        )
    if tactical and focus.get("target"):
        from itertools import chain
        from .axis_tactics import proposals
        tactical_options = proposals(q,board,focus,trace,observed,shapes,paths,journey,vacancies) if journey else ()
        for name, variant, why in chain(tactical_options, rotation_proposals(q, board, trace), storage_proposals(q, board, trace, observed)):
            try:
                load_document(variant, pack)
            except ValueError as exc:
                meta.setdefault("discarded",[]).append(dict(name=name,reason=str(exc)))
                continue
            variants[name] = variant
            meta["candidates"].append(dict(name=name,hypothesis=why))
    if variants:
        meta.update(status="proposed", reason="在同组完整样本上检验每一手，原轴保留。")
    elif not trace.get("model"):
        meta.update(status="manual", reason="当前专项执行器没有逐帧观察接口，查实际攻击事件和替补人选。")
    elif issue[0] == "rejected":
        meta.update(
            status="manual", reason="未找到能说明本次拒绝已解除的就绪信号，先查目标条件、地块或上游资源。"
        )
    else:
        meta.update(
            status="manual", reason="未见能赶上的后续输入或更好的原地普攻朝向，优先查换位、接手人和上游留技。"
        )
    return meta, variants


def verdict(comparison):
    if comparison["clean"]["unverified"] or any(g["unverified"] for g in comparison["gates"]):
        return "有待核样本，先核实证据。"
    if comparison["net"] > 0:
        if comparison["clean"]["harmed"]:
            return "开发组净增，但有原净胜局丢失，先复盘改坏局。"
        if comparison["protected_losses"]:
            protected = [g for g in comparison["gates"] if g["name"] in comparison["protected_losses"]]
            if all(g.get("completed_later") == g["harmed"] for g in protected):
                return "开发组净增，受保护的旧击杀有延迟，结算前均已完成。另查延迟期间的承伤。"
            return "开发组净增，先核实受保护任务的损失。"
        return "开发组净增，冻结该分支后另取新局复验。"
    if comparison["net"] < 0:
        return "整局净损失，保留原轴，复盘改坏的样本。"
    if any(g["net"] > 0 for g in comparison["gates"]):
        return "局部改善，整局无净增，查看接手任务和新首漏。"
    return "没有整局净增，保留原轴，检查分工与站位。"


def render(meta):
    lines = ["# 选择下一手", "", f"{meta['stage']} · 开发组原轴净胜 {meta['clean']}/{meta['total']}。"]
    if meta.get("pending"):
        lines.append(f"有 {meta['pending']} 局待核，不据此生成改轴。")
    if meta["problems"]:
        lines.append("按第一次漏怪或更早的输入拒绝分组。")
        for item in meta["problems"][:5]:
            key = item["key"]
            label = (
                f"第 {key[1] + 1} 手 {key[2]}"
                if key[0] == "rejected"
                else f"首漏 {key[1]}"
                if key[0] == "leak"
                else f"特殊结算 {key[1]}"
            )
            lines.append(f"- {label} · {item['count']} 局")
    if meta.get("sample"):
        lines.extend(["", "复核样本为 " + "/".join(map(str, meta["sample"])) + "。"])
    if meta.get("question"):
        lines.append(meta["question"])
        hp = meta["focus"].get("hp")
        if hp is not None:
            lines.append(f"首漏剩余 {hp:,.1f} HP。")
        lines.append("从 F0 复算，开启观察前后整局回放摘要一致。")
    lines.extend(["", meta["reason"]])
    for c in meta["candidates"]:
        lines.extend(["", f"## {FAMILIES[c['name']]} · 只改第 {c['index'] + 1} 手", "", c["hypothesis"]])
        if result := c.get("result"):
            lines.append(
                f"同组净胜 {result['wins'][0]} → {result['wins'][1]}，救回 {result['rescued']}，"
                f"改坏 {result['harmed']}，待核 {result['unverified']}。{result['verdict']}"
            )
    if meta["candidates"]:
        lines.extend(
            [
                "",
                "候选只使用固定帧、部署方向和当前能观察的条件。目标余血与上一局结局只作复盘。",
                "若有未覆盖的下一波任务，补进 `study.json` 的 `milestones` 再比较。",
            ]
        )
    return "\n".join(lines) + "\n"


def save_plan(batch, folder, *, workers=1, evaluate=False, pack=None, cancel=None, progress=None):
    if folder.exists() or not 1 <= workers <= 32:
        raise ValueError("请选择新目录和 1–32 个工作进程")
    meta, variants = plan(batch, pack=pack)
    folder.mkdir(parents=True)
    write_json(folder / "original.json", batch)
    if variants:
        spec = dict(
            question=meta["question"],
            baseline="baseline.json",
            candidates=[],
            pairs=[list(x) for x in index_runs(batch)],
            milestones=meta["milestones"],
        )
        write_json(folder / "baseline.json", batch["request"])
        if pack:
            spec["map_sha256"] = batch["map_sha256"]
        for c in meta["candidates"]:
            key = c["name"]
            write_json(folder / f"{key}.json", variants[key])
            if pack:
                write_map(folder / f"{key}.arkmap", pack, variants[key])
            spec["candidates"].append(dict(name=key, request=f"{key}.json", hypothesis=c["hypothesis"]))
        write_json(folder / "study.json", spec)
        # 运行前落盘单步假设，故障时仍能按同一批种子复现。
        (folder / "search_log.md").write_text(render(meta), encoding="utf8")
        if evaluate:
            spec, requests, _ = load_study(folder / "study.json", pack=pack)
            pairs = list(index_runs(batch))
            if progress is not None:
                progress(0, len(pairs))
            try:
                result = run_study(
                    spec, requests, pairs, workers=workers, pack=pack, cancel=cancel, progress=progress
                )
            except CancelledError:
                meta.update(status="cancelled", reason="同组验证已停止，保留原轴和候选。未完成的组不作比较。")
            else:
                write_json(folder / "comparison.json", result)
                (folder / "comparison.md").write_text(markdown(result), encoding="utf8")
                for c in meta["candidates"]:
                    comparison = result["comparisons"][c["name"]]
                    c["result"] = dict(
                        wins=comparison["accepted_wins"], **comparison["clean"], verdict=verdict(comparison)
                    )
                meta["status"] = "pending" if needs_review(result) else "evaluated"
    write_json(folder / "plan.json", meta)
    (folder / "README.md").write_text(render(meta), encoding="utf8")
    return meta


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map", type=Path, help="原报告或请求配套的独立地图包 .arkmap")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--report", type=Path, help="已有完整开发对照或调轴面板批跑")
    source.add_argument("--request", type=Path, help="从一条完整关卡请求开始")
    p.add_argument("--candidate", help="以开发报告中某一候选为新对照，默认取原轴")
    p.add_argument("--trials", type=int, help="另抽开发双种子的局数，缺省取原请求种子")
    p.add_argument("--base", type=int)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--evaluate", action="store_true", help="对所有提出的假设跑同池完整对照")
    a = p.parse_args(argv)
    try:
        if a.output_dir.exists():
            raise ValueError("请指定未使用的输出目录")
        if a.request:
            if a.request.suffix.lower() == ".arkmap":
                if a.map:
                    raise ValueError("以 .arkmap 作为请求时已包含地图包")
                a.map = a.request
                raw = read_map(a.request)
            else:
                raw = read_report(a.request)
            if not isinstance(raw, dict) or not isinstance(raw.get("actions"), list):
                raise ValueError("请提供含 actions 的关卡请求")
            if raw.get("end_frame") is not None or a.candidate or a.trials is None and a.base is not None:
                raise ValueError("请提供无截帧的整局请求，抽样基数与 --trials 一起使用，候选名仅用于已有报告")
            q = prepare_request(raw)
            pairs = (
                sample_pairs(q, "random", a.trials, a.base)
                if a.trials is not None
                else sample_pairs(q, "original")
            )
            spec = dict(question="定位当前原轴的首个失守点", candidates=[], milestones=[])
            data = run_study(spec, {BASE: q}, pairs, workers=a.workers, pack=a.map)
        else:
            if a.trials is not None or a.base is not None:
                raise ValueError("原报告的开发池不能改抽样")
            data = read_report(a.report)
        batch = select_batch(data, a.candidate or BASE, pack=a.map)
        info = save_plan(batch, a.output_dir, workers=a.workers, evaluate=a.evaluate, pack=a.map)
        print(render(info))
        return int(info["status"] == "pending")
    except (ValueError, TypeError, KeyError, OSError, EOFError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
