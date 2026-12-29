"""沿用请求已装载的关卡与计算包，对既有轴做全图战前复核。"""

from collections import defaultdict
from types import SimpleNamespace

from arkengine.attack_range import RangeContacts
from tools.axis_document import coord
from tools.axis_motion import project
from tools.axis_roster import Roster
from tools.axis_routes import passage, threats
from tools.axis_search_log import DIRECTIONS, assignment, stamp
from tools.placement_prior import native_profiles, spawn_routes


def _catalog(board, groups):
    """显式列出依赖战斗决议的目标，含可弹出的多层形态。后代不沿用母体击杀结论。"""
    known = {instance for g in groups for instance in g["instances"]}
    buckets = defaultdict(list)
    for key, record in board.enemy_choices.items():
        if key in known:
            continue
        parent = key.split("/")[0]
        prefix = parent.split("-")
        if len(prefix) < 2 or not prefix[0][1:].isdigit() or not prefix[1][1:].isdigit():
            continue
        w, f = int(prefix[0][1:]), int(prefix[1][1:])
        route = f"路线 {record.get('route', '?')}" + (" 弹出" if parent != key else " 条件")
        buckets[w, f, route, record["enemy"], record["name"]].append(key)
    for (w, f, route, e, name), keys in buckets.items():
        groups.append(
            dict(
                wave=w,
                fragment=f,
                route=route,
                entry="待核",
                goal="待核",
                enemy=e,
                name=name,
                instances=keys,
                pressure=0,
                first_exit_est=None,
                last_exit_est=None,
            )
        )
    groups.sort(key=lambda g: (g["wave"], g["fragment"]))


def _assign(q, board, tasks):
    grid = board.scene.level["mapData"]["map"]
    roster = Roster(q, board)
    lines = []
    roles = defaultdict(list)
    for i, a in enumerate(q["actions"], 1):
        uid = a.get("operator_id", "")
        label = board.names.get(uid, uid)
        kind = a.get("kind", "deploy")
        when = "按现场条件" if "when" in a else "固定"
        at = f"- 第 {i} 手，原定 {stamp(a['frame'])} {when}，{label}"
        if kind != "deploy":
            verb = {"withdraw": "撤退", "skill": "开技", "chant_stop": "停止吟唱"}.get(kind, kind)
            lines.append(at + verb + "。")
            continue
        if not all(k in a for k in ("row", "col", "direction")):
            lines.append(at + "部署，格位待核。")
            continue
        tile = coord(a["row"], a["col"])
        lines.append(f"{at}部署至 {tile} 朝{DIRECTIONS.get(a['direction'], a['direction'])}。")
        if uid not in board.squad_ids:
            continue
        try:
            card = roster.loadout(uid, roster.record(uid))
            if card["branch"] == "phalanx":
                continue
            coverage = RangeContacts()
            coverage.deploy(board.t, card, a, len(grid), len(grid[0]))
            if "conditional" in coverage.report["scope"]:
                continue
        except (ValueError, KeyError, TypeError, IndexError):
            continue
        end = min(
            (
                b["frame"]
                for b in q["actions"]
                if b.get("operator_id") == uid and b.get("kind") == "withdraw" and b["frame"] > a["frame"]
            ),
            default=float("inf"),
        )
        for task in tasks:
            spans = [
                (cell, max(lo, a["frame"]), min(hi, end))
                for cell, lo, hi in task.path
                if cell in coverage.cells and hi > a["frame"] and lo < end
            ]
            if spans:
                roles[task.key].append(
                    dict(
                        name=label,
                        first=coord(*spans[0][0]),
                        last=coord(*spans[-1][0]),
                        from_est=spans[0][1],
                        until_est=spans[-1][2],
                        contact=sum(hi - lo for _, lo, hi in spans),
                    )
                )
    for choices in roles.values():
        choices.sort(key=lambda x: (-x["contact"], x["from_est"]))
    return dict(assignments=roles), lines


def request_brief(q, board):
    """不使用全局地图查找。词条、外部地图与 V080 请求都由当前文档提供。"""
    source = SimpleNamespace(scene=board.scene)
    notes = []
    tasks = []
    try:
        source.routes = spawn_routes(board.t, board.scene, 0, notes)
        source.enemies = native_profiles(board.t, board.scene)
        try:
            source.trajectories, extra = project(source, board.t, 0)
            notes.extend(extra)
        except (ValueError, KeyError) as exc:
            source.trajectories = {}
            notes.append(f"无干扰到达时间待核，{exc}")
        tasks = threats(source)
    except (ValueError, KeyError) as exc:
        notes.append(f"部分静态路线缺资料，按已装载的敌人目录逐只核查，{exc}")
    groups = passage(tasks)
    _catalog(board, groups)
    plan, lines = _assign(q, board, tasks)
    out = [
        f"## {board.title or board.stage} 原轴复核",
        "",
        "沿用原编队、条件、关卡与时钟。先核整局，再查首漏或拒绝。"
        "以下按原定部署时间、本体普通射程及无干扰路径估算。按接触时长推定分工，不预判命中、退场或召唤。"
        "条件出兵与后续形态需在回放中逐一核对，未见进场不计击杀。",
        "",
    ]
    if groups:
        hard = max(groups, key=lambda g: g["pressure"])
        out.extend(
            [
                f"优先核对 {hard['route']} 的 {hard['name']}，最早预计 {stamp(hard['first_exit_est'])} 到门。"
                f"{assignment(plan, hard['instances'][0])}。按原操作复核技能接力、返费、再部署、致命弹与下一发。",
                "",
                "|波·段|路线|敌人|数量|预计到门|首只主攻与接手|",
                "|---|---|---|---:|---|---|",
            ]
        )
        for g in groups:
            out.append(
                f"|{g['wave']}·{g['fragment']}|{g['route']} {g['entry']}→{g['goal']}|{g['name']}|"
                f"{len(g['instances'])}|{stamp(g['first_exit_est'])}–{stamp(g['last_exit_est'])}|"
                f"{assignment(plan, g['instances'][0])}|"
            )
    out.extend(["", *dict.fromkeys(notes), "", "### 原轴操作", "", *lines])
    return "\n".join(out) + "\n", dict(groups=groups, **plan, notes=notes)
