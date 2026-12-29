"""调轴文件和外部逐帧地图。外部事件以输入 JSON 为准。"""
from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
import json
import os
from tempfile import NamedTemporaryFile

from arkengine.frames import FPS
from arkengine.action_timeline import validate_when
from arkengine.natural_cost import NaturalCostClock
from arkengine.opening_scene import PinnedTables
from tools.axis_map import write_map

MORPH = "char_4152_morphs"
DUSK = "char_2015_dusk"
NECRAS = "char_450_necras"
SUMMONS = {MORPH: "卡尔顿", DUSK: "小自在", NECRAS: "悲叹的仆役"}
DIRECTIONS = {"RIGHT": "右", "UP": "上", "LEFT": "左", "DOWN": "下"}
KINDS = {"deploy": "部署", "skill": "开技", "withdraw": "撤退", "servant_withdraw": "撤退",
         "relay_deploy": "部署中继器", "relay_withdraw": "撤回中继器", "chant_stop": "停止吟唱"}
FORMAT = "arkskill.panel.v1"


def number(value, label, low=0):
    if type(value) is not int or value < low:
        raise ValueError(f"{label}须为不小于 {low} 的整数")
    return value


def frame_time(frame):
    """30 帧时钟四舍五入到毫秒，跨分钟时保留完整关卡时间。"""
    total_ms = (number(frame, "逻辑帧") * 1000 + FPS // 2) // FPS
    minutes, within_minute = divmod(total_ms, 60_000)
    seconds, millis = divmod(within_minute, 1000)
    return f"{minutes:02}:{seconds:02}.{millis:03}"


def next_dp_time(bar, terminal=False):
    if terminal:
        return "已结算"
    if bar.get("stopped_at_cap"):
        return "回费暂停"
    period, phase = bar.get("cycle_length"), bar.get("frame_in_cycle")
    if period is None or phase is None or not 0 <= phase < period:
        return "下费时间未定"
    return f"距下费 {(period - phase) / FPS:.3f} 秒"


def coord(row, col):
    label = ""
    r = row + 1
    while r > 0:
        r, rem = divmod(r - 1, 26)
        label = chr(65 + rem) + label
    return f"{label}{col + 1}"


def parse_coord(text):
    import re
    match = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", text.strip().upper())
    if not match:
        raise ValueError("请填写地图坐标，例如 E8")
    row = 0
    for letter in match[1]:
        row = row * 26 + ord(letter) - 64
    return row - 1, int(match[2]) - 1


def action_at(data, index, frame, cell, choice, direction):
    """同对象同操作保留自定义字段；条件撤退按所属干员和格子重新绑定。"""
    actions = data["actions"]
    old = actions[index] if index is not None else {}
    same = (old.get("kind", "deploy"), old.get("operator_id")) == (choice.kind, choice.uid)
    action = dict(old) if same else ({"when": old["when"]} if "when" in old else {})
    action.update(frame=number(frame, "逻辑帧"), operator_id=choice.uid, kind=choice.kind)
    if data.get("format")==FORMAT or choice.kind in ("deploy","relay_deploy","servant_withdraw"):
        action.update(row=cell[0],col=cell[1])
    else:
        action.pop("row", None)
        action.pop("col", None)
    if data.get("format")!=FORMAT and choice.kind=="deploy":
        action.pop("kind")
    action.pop("servant", None)
    action.pop("instance_id", None)
    if choice.kind == "servant_withdraw":
        action["if_present"] = True
    if choice.kind in ("deploy", "relay_deploy"):
        if direction not in DIRECTIONS:
            raise ValueError("部署需要有效朝向")
        action["direction"] = direction
    action.update(choice.extra)
    if index is None:
        actions.append(action)
    else:
        actions[index] = action
    actions.sort(key=lambda a:a["frame"])


def write_json(path, data):
    path = Path(path)
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_text(raw, encoding="utf-8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def save_document(path, data, pack=None):
    if Path(path).suffix.lower() == ".arkmap":
        write_map(path, pack, data)
    elif Path(path).suffix.lower() == ".json":
        write_json(path, data)
    else:
        raise ValueError("文件名请使用 .json 或 .arkmap 扩展名")


def editable_document(data):
    if not isinstance(data, dict):
        raise ValueError("根节点需要 JSON 对象")
    if data.get("format") == "arkskill.map-reference.v1":
        raise ValueError("这是静态制图参考，请使用制图脚本生成 .arkmap 后导入")
    if data.get("format") == "arkskill.batch.v1":
        raise ValueError("这是整局报告。请在对应关卡按 F5，选「复现种子表」导入")
    if data.get("format") == FORMAT:
        return {"units": {}, "actions": [], **data}
    if isinstance(data.get("stage_id"), str) and not ("combat_scope" in data or "battle_outcome" in data):
        return {"squad": [], "actions": [], **data}
    return data


def load_document(data, pack=None):
    data = editable_document(data)
    if not isinstance(data.get("actions"), list):
        raise ValueError("缺少 actions 操作列表")
    for a in data["actions"]:
        if not isinstance(a, dict):
            raise ValueError("每条操作需要 JSON 对象")
        number(a.get("frame"), "操作帧")
    if data.get("format") == FORMAT:
        if any("when" in a for a in data["actions"]):
            raise ValueError("练习场只有外部帧记录，条件轴需要正式关卡地图")
        return ExternalMap(data)
    if isinstance(data.get("stage_id"), str) and isinstance(data.get("squad"), list):
        from tools.axis_native import NativeMap
        board = NativeMap(data, pack=pack)
        owners = set(board.squad_ids)
        if board.shared:
            owners.update(board.scene.recal.token_cards)
        for i, a in enumerate(data["actions"]):
            if "when" in a:
                try:
                    validate_when(a, actors=board.squad_ids, devices=owners, grid=board.grid, ordinary=not board.shared)
                    if a.get("operator_id") not in owners:
                        raise ValueError("条件动作的执行者不在编队或可用装置中")
                    if a.get("kind","deploy") in ("deploy","relay_deploy","servant_withdraw"):
                        if (a.get("row"), a.get("col")) not in board.grid:
                            raise ValueError("操作格缺失或超出地图")
                    rule = a["when"]
                    for test in rule.get("all", rule.get("any")):
                        if "enemy" in test and test["enemy"] not in board.enemy_names:
                            raise ValueError(f"本图没有该种类敌人 {test['enemy']}")
                        for key in test.get("targets", [test.get("target")]):
                            if key and key not in board.enemy_choices and not board.dynamic_target(key):
                                raise ValueError(f"找不到敌人实例 {key}，请从此图的实例列表选择")
                        if test["type"] == "carp_exposed":
                            from arkengine.dimo_scene import FISH, STAGE
                            key = test["target"]
                            if (board.stage != STAGE or
                                    board.enemy_choices.get(key, {}).get("enemy") != FISH and not key.endswith("/cai_fish")):
                                raise ValueError("出水完成只适用于涤墨的鱼实例")
                except ValueError as exc:
                    raise ValueError(f"第 {i + 1} 条操作 · {exc}") from exc
        return board
    raise ValueError("请打开含 stage_id、squad、actions 的模拟请求，或 arkskill.panel.v1 地图 JSON")


@dataclass(frozen=True)
class Tile:
    terrain: str
    banned: bool = False
    label: str = ""
    buildable: bool = True


@dataclass(frozen=True)
class Piece:
    key: str
    name: str
    cell: tuple
    kind: str
    owner: str = ""
    direction: str = ""
    unit: str = ""


@dataclass
class Choice:
    uid: str
    name: str
    kind: str
    extra: dict = field(default_factory=dict)
    conditional: bool = False


@dataclass
class View:
    frame: int
    grid: dict
    pieces: list
    bar: dict
    choices: list
    receipts: dict
    note: str = ""
    terminal: bool = False
    locks: dict = field(default_factory=dict)
    decisions: list = field(default_factory=list)
    enemies: list = field(default_factory=list)
    life: int | None = None
    kills: int | None = None


def cooldown_text(frame, ready):
    return f"部署不可用 · 再部署还需 {ready-frame} 帧，最早 F{ready}"


def conditional_choices(pieces, cell):
    owners = {p.unit or p.key for p in pieces if p.kind == "operator"}
    choices = [Choice(uid, name, "servant_withdraw", conditional=not any(
        p.kind == "summon" and p.owner == uid and p.cell == cell for p in pieces))
        for uid, name in SUMMONS.items() if uid in owners]
    return sorted(choices, key=lambda c:c.conditional)


def prefix(actions, frame, before):
    return [(i, a) for i, a in enumerate(actions) if i != before and
            (a["frame"] < frame or a["frame"] == frame and (before is None or i < before))]


def external_cost_period(data, tables):
    stage = data.get("stage_id")
    if stage == "crisis_v2_04-01" and any(k in data for k in ("crisis_rune_ids", "contract_ids", "rune_ids")):
        from arkengine.arclight_scene import load_scene
        return load_scene(tables, data).level["options"]["costIncreaseTime"]
    if stage == "level_recalrune_01-03" and "recal_rune_ids" in data:
        from arkengine.recal_scene import load_recal_scene
        return load_recal_scene(tables, stage, data["recal_rune_ids"]).level["options"]["costIncreaseTime"]
    if "dp_interval_seconds" in data:
        seconds = data["dp_interval_seconds"]
        if type(seconds) not in (float, int) or not 0 < seconds < float("inf"):
            raise ValueError("dp_interval_seconds 须为有限正数")
        return Fraction(str(seconds))
    return Fraction(number(data.get("dp_interval_frames", FPS), "回费周期", 1), FPS)


class ExternalMap:
    def __init__(self, data):
        self.data = data
        m = data["map"]
        self.title = m.get("name", "导入地图")
        grid = m["tiles"]
        if not grid or not grid[0] or any(len(row) != len(grid[0]) for row in grid):
            raise ValueError("map.tiles 须为非空矩形，从地图顶行填写")
        self.grid = {}
        for row, line in enumerate(reversed(grid)):
            for col, tile in enumerate(line):
                info = {"terrain": tile} if isinstance(tile, str) else tile
                if info.get("terrain") not in ("high", "ground", "all", "void"):
                    raise ValueError("地块 terrain 可用 high、ground、all、void")
                self.grid[row, col] = Tile(info["terrain"], bool(info.get("banned")), info.get("name", ""))
        for pos in m.get("banned", []):
            pos = self.position(pos)
            t = self.grid[pos]
            self.grid[pos] = Tile(t.terrain, True, t.label)
        self.units = data["units"]
        self.names = {k: u["name"] for k, u in self.units.items()}
        for uid, u in self.units.items():
            if u.get("kind") not in ("operator", "summon", "device"):
                raise ValueError(f"{uid} 缺少有效 kind")
            if u["kind"] == "summon" and u.get("owner") not in self.units:
                raise ValueError(f"{uid} 需要已声明的 owner")
            for key in ("cost", "refund", "redeploy_frames", "skill_cooldown_frames"):
                if key in u:
                    number(u[key], key)
        tables = PinnedTables()
        tables.begin_scene()
        self.clock_model = data.get("clock", {}).get("cost_model", "native_q32")
        self.seconds = external_cost_period(data, tables)
        self.timestep = tables.fixed_timestep()
        NaturalCostClock(self.seconds, self.timestep, self.clock_model)
        self.cap = number(data.get("dp_cap", 99), "费用上限")
        self.initial = number(data.get("initial_dp", 0), "初始费用")
        if self.initial > self.cap:
            raise ValueError("初始费用超过上限")
        self.events = defaultdict(list)
        for event in data.get("frames", []):
            self.events[number(event["frame"], "事件帧")].append(event)
            for s in event.get("spawn", []):
                self.position((s.get("row"), s.get("col")))
                if s["unit"] not in self.units:
                    raise ValueError(f"未定义的单位 {s['unit']}")
        self.limit = number(data.get("end_frame", max([300, *self.events, *(a["frame"] for a in data["actions"])])), "终止帧")

    def position(self, cell):
        pos = tuple(cell)
        if len(pos) != 2 or any(type(v) is not int for v in pos) or pos not in self.grid:
            raise ValueError(f"坐标超出地图 {pos}")
        return pos

    def view(self, frame, cell=None, before=None):
        frame = min(number(frame, "逻辑帧"), self.limit)
        live, ready, available, receipts = {}, {}, {}, {}
        actions = defaultdict(list)
        for i, a in prefix(self.data["actions"], frame, before):
            actions[a["frame"]].append((i, a))
        dp, last = self.initial, 0
        clock = NaturalCostClock(self.seconds, self.timestep, self.clock_model)

        def add(key, uid, pos, direction=""):
            u = self.units[uid]
            live[key] = Piece(key, u["name"], pos, u["kind"], u.get("owner", ""), direction, uid)

        def menu(pos, f, locks=None):
            if pos not in self.grid:
                return []
            tile = self.grid[pos]
            occupants = [p for p in live.values() if p.cell == pos]
            choices = []
            for uid, u in self.units.items():
                if u["kind"] == "summon":
                    continue
                present = next((p for p in live.values() if p.unit==uid),None)
                if present:
                    if present.cell == pos:
                        if u.get("withdraw", u["kind"] == "operator"):
                            choices.append(Choice(uid, u["name"], "withdraw"))
                        if ready.get(uid, self.limit+1) <= f:
                            choices.append(Choice(uid, u["name"], "skill"))
                        elif locks is not None and u["kind"]=="operator":
                            next_ready = ready.get(uid) or next((t for t in sorted(self.events) if t>f
                                and any(uid in e.get("ready",()) for e in self.events[t])),None)
                            locks[u["name"]] = (f"开技不可用 · 距记录的就绪帧 F{next_ready} 还差 {next_ready-f} 帧"
                                                 if next_ready else "开技不可用 · 此帧未记录就绪")
                elif ("cost" in u and not occupants and not tile.banned and tile.terrain != "void"
                      and (tile.terrain == "all" or tile.terrain in u.get("terrain", ["high"]))
                      and available.get(uid, 0) <= f and u["cost"] <= dp):
                    choices.append(Choice(uid, u["name"], "deploy"))
                elif locks is not None and "cost" in u:
                    if available.get(uid,0)>f:
                        locks[u["name"]]=cooldown_text(f,available[uid])
                    elif u["cost"]>dp:
                        locks[u["name"]]=f"部署不可用 · 现有 {dp} 费，还差 {u['cost']-dp} 费"
                    else:
                        locks[u["name"]]="部署不可用 · 格子被占用、禁部署或地形不符"
            choices.extend(conditional_choices(live.values(), pos))
            return choices

        def remove(key, f):
            p = live.pop(key, None)
            if p: ready.pop(p.unit, None)
            if p and p.kind == "operator":
                available[p.unit]=f+self.units[p.unit].get("redeploy_frames",0)
                for sub in [item.key for item in live.values() if item.owner == p.unit]:
                    live.pop(sub)

        # Empty stretches only advance the clock until the cap. External events precede player inputs.
        for f in sorted({frame, *(x for x in self.events if x <= frame), *actions}):
            if dp < self.cap:
                ticks = min(f-last, clock.credit_frame(self.cap-dp))
                dp = min(self.cap, dp + clock.advance_ticks(ticks))
            last = f
            for e in self.events.get(f, ()):
                for key in e.get("remove", ()):
                    remove(key,f)
                for s in e.get("spawn", ()):
                    add(s.get("id", s["unit"]), s["unit"], (s["row"], s["col"]), s.get("direction", ""))
                for uid in e.get("ready", ()):
                    ready[uid] = f
                for uid in e.get("not_ready", ()):
                    ready.pop(uid,None)
                for uid, tick in e.get("redeploy_ready_at",{}).items():
                    available[uid]=number(tick,"再部署就绪帧")
                if "dp" in e:
                    dp = number(e["dp"], "记录费用")
                    if dp > self.cap: raise ValueError("记录费用超过上限")
                if "dp_phase" in e:
                    clock.observe_phase(number(e["dp_phase"], "回费进度"))
            for i, a in actions.get(f, ()):
                uid, kind = a.get("operator_id"), a.get("kind", "deploy")
                placed=next((p for p in live.values() if p.unit==uid),None)
                pos = (a.get("row"), a.get("col")) if "row" in a else (placed.cell if placed else None)
                if kind == "servant_withdraw":
                    target = next((p for p in live.values() if p.kind == "summon" and p.owner == uid
                                   and p.cell == pos), None) if placed else None
                    if target:
                        remove(target.key,f)
                    receipts[i] = "已执行" if target else "跳过 · 该格无目标"
                    continue
                if not any(c.uid == uid and c.kind == kind for c in menu(pos, f)):
                    receipts[i] = "拒绝 · 此帧不可执行"
                    continue
                u = self.units[uid]
                if kind == "deploy":
                    dp -= u["cost"]
                    add(uid, uid, pos, a.get("direction", ""))
                elif kind == "withdraw":
                    remove(placed.key,f)
                    dp = min(self.cap, dp + u.get("refund", 0))
                    available[uid] = f + u.get("redeploy_frames", 0)
                elif kind == "skill":
                    ready.pop(uid, None)
                    if "skill_cooldown_frames" in u:
                        ready[uid] = f + u["skill_cooldown_frames"]
                receipts[i] = "已执行"
        bar = clock.bar(dp, self.cap)
        locks={}
        choices=menu(cell,frame,locks)
        return View(frame, self.grid, list(live.values()), bar, choices, receipts, "外部地图记录",locks=locks)
