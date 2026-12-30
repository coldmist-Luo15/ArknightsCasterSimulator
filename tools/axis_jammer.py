"""用整局锁定、致命弹和地图卡的实际范围提出干扰部署。"""

from copy import deepcopy

from arkengine.attack_range import range_cells
from arkengine.natural_cost import NaturalCostClock
from arkengine.recal_device import FROST
from arkengine.recal_scene import DEVICE, H5_STAGES
from tools.placement_prior import load_tables

from .axis_document import coord
from .axis_draft import deployment_frame


def _positions(scene, card):
    grid = scene.level["mapData"]["map"]
    for r, row in enumerate(grid):
        for c in range(len(row)):
            if scene.tile(r, c)["buildableType"] in card["buildable"]:
                shape = range_cells(card["range"], dict(row=r, col=c, direction="UP"), len(grid), len(row))
                yield (r, c), shape


def _value(cells, tasks, rows, at, scene):
    fatal = shots = ice = overlap = 0
    intent = []
    for r in rows:
        until = (r.get("first_leak") or {}).get("frame", r["through_frame"])
        for shot in r.get("field", {}).get("attacks", ()):
            t = tasks.get(shot["source"])
            f = shot["frame"]
            if not t or f <= at or f > until:
                continue
            if "disarmed_immune" in scene.recal.enemy_buffs.get(t.enemy, {}):
                continue
            if not any(lo <= f < hi and pos in cells for pos, lo, hi in t.path):
                continue
            shots += 1
            if any((p.get("hit") or {}).get("hp_after") == 0 for p in shot.get("releases", ())):
                fatal += 1
                intent.append(f"{t.key} F{f}")
        for t in tasks.values():
            end = min(until, r.get("killed_at", {}).get(t.key, until))
            if end <= at:
                continue
            ticks = sum(max(0, min(end, hi) - max(at, lo)) for pos, lo, hi in t.path if pos in cells)
            if t.enemy == FROST and not scene.enemies[t.enemy].get("silenceImmune", {}).get("m_value"):
                ice += ticks
            if any(t.key == leak["instance"] for leak in r["leaks"]):
                overlap += ticks
    return (fatal, shots, overlap, ice), intent


def propose(batch, context):
    """保留已有部署的费用。按已发生的锁定和击杀窗口排序，实际减速与干扰由整局判定。"""
    q = batch["request"]
    if not context or q["stage_id"] not in H5_STAGES:
        return []
    board = context["board"]
    scene = board.scene
    card = scene.recal.token_cards.get(DEVICE)
    if not card:
        return []
    deploys = {i: a for i, a in enumerate(q["actions"]) if a.get("kind", "deploy") == "deploy"}
    count = sum(a["operator_id"] == DEVICE for a in deploys.values())
    if count >= card["initial_count"]:
        return []
    opts = scene.level["options"]
    cost = int(card["panel"]["cost"])
    if cost > opts["maxCost"]:
        return []
    relays = {i: a for i, a in enumerate(q["actions"]) if a.get("kind") == "relay_deploy"}
    booked = {(a["row"], a["col"]) for a in (*deploys.values(), *relays.values())}
    costs = {bank[0].uid: bank[0].site.cost for bank in context["banks"] if bank[0].pick in q["squad"]}
    costs[DEVICE] = cost
    if any(a["operator_id"] not in costs for a in deploys.values()):
        return []
    rows = batch["runs"]
    last = max(
        (
            o["frame"]
            for r in rows
            for o in r.get("field", {}).get("orders", ())
            if (o["index"] in deploys or o["index"] in relays) and o.get("frame") is not None
        ),
        default=0,
    )
    spent = sum(costs[a["operator_id"]] for a in deploys.values())
    if relays:
        from .axis_aphris import APHRIS, _stock

        owner = next((b[0] for b in context["banks"] if b[0].uid == APHRIS and b[0].pick in q["squad"]), None)
        if not owner:
            return []
        spent += len(relays) * _stock(load_tables("V079"), owner.site.card).cost
        last = max(last, *(a["frame"] for a in relays.values()))
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    at = deployment_frame(timer, opts["initialCost"], spent + cost, last)
    tasks = {
        t.key: t for t in context["tasks"] if "drone" in (scene.enemies[t.enemy]["enemyTags"]["m_value"] or ())
    }
    choices = []
    for cell, shape in _positions(scene, card):
        if cell in booked:
            continue
        rank, intent = _value(shape, tasks, rows, at + 2, scene)
        if not any(rank):
            continue
        choices.append(((*rank, -board.estimated_exposure.get(cell, 0)), cell, intent))
    if not choices:
        return []
    result = []
    for n, (rank, cell, intent) in enumerate(sorted(choices, reverse=True)[:2]):
        r, c = cell
        hand = dict(
            kind="deploy",
            operator_id=DEVICE,
            frame=at,
            row=r,
            col=c,
            direction="UP",
            when=dict(start=last, delay=1, all=[dict(type="deployable", actor=DEVICE, row=r, col=c)]),
        )
        v = deepcopy(q)
        v["actions"].insert(
            next((i for i, a in enumerate(v["actions"]) if a["frame"] > at), len(v["actions"])), hand
        )
        why = (
            f"{coord(*cell)} 预留 {cost} 费，预计 F{at} 部署第 {count + 1} 台干扰装置。"
            f"按路径预估覆盖原先 {rank[1]} 次锁定，致命弹 {rank[0]} 次。"
        )
        if intent:
            why += "先查 " + "、".join(dict.fromkeys(intent[:3])) + "，再看装置承伤和下次锁定。"
        result.append((f"jammer_{n + 1}", v, why))
    return result


def intercept(plan, form, board, tasks):
    """按无人机进入我方普攻区之前的滞空时间布设手牌，不把两台的重叠范围算两次。"""
    scene = board.scene
    rule = getattr(scene, "recal", None)
    card = rule.token_cards.get(DEVICE) if rule else None
    if not card:
        return
    opts = scene.level["options"]
    unit_cost = int(card["panel"]["cost"])
    if unit_cost > opts["maxCost"]:
        return
    allies = {s.site.at for s, _, _ in form.members}
    reach = set().union(*(s.site.base for s, _, _ in form.members))
    available = [(p, set(shape)) for p, shape in _positions(scene, card) if p not in allies]
    spans = []
    for t in tasks:
        tags = scene.enemies[t.enemy]["enemyTags"]["m_value"] or ()
        if not t.ranged or "drone" not in tags or "disarmed_immune" in rule.enemy_buffs.get(t.enemy, {}):
            continue
        for p, lo, hi in t.path:
            if p in reach:
                break
            if hi > lo:
                spans.append((p, lo, hi))
    if not spans:
        return
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    covered = set()
    last = form.members[-1][1]
    for _ in range(card["initial_count"]):
        if plan["slots"] + card["slots"] + sum(scene.predefine_slot_costs.values()) > opts["characterLimit"]:
            break
        at = deployment_frame(timer, opts["initialCost"], plan["cost"] + unit_cost, last)
        trials = []
        for pos, shape in available:
            gain = sum(max(0, hi - max(lo, at)) for p, lo, hi in spans if p in shape and p not in covered)
            if gain > 0:
                trials.append((gain, -board.estimated_exposure.get(pos, 0), pos, shape))
        if not trials:
            break
        gain, _, (r, c), shape = max(trials)
        covered.update(shape)
        available = [(p, area) for p, area in available if p != (r, c)]
        hand = dict(
            kind="deploy",
            operator_id=DEVICE,
            frame=at,
            row=r,
            col=c,
            direction="UP",
            when=dict(
                start=at - 1,
                delay=1,
                all=[
                    dict(type="deployable", actor=DEVICE, row=r, col=c),
                    dict(type="deployed_once", actor=form.members[-1][0].uid),
                ],
            ),
        )
        plan["request"]["actions"].append(hand)
        plan["cost"] += unit_cost
        plan["slots"] += card["slots"]
        plan["tactics"].append(
            f"预计 F{at}，等 {unit_cost} 费够在 {coord(r, c)} 放干扰装置，"
            f"按无阻挡轨迹逐架累计，新增覆盖约 {gain / 30:.1f} 秒。核对装置被毁后的下一次锁定。"
        )
        last = at
