"""从合约整局记录提名替代部署。只看已结算的开发反例，候选不读取未来随机数。"""

from collections import Counter
from copy import deepcopy

from arkengine.area_caster_skills import APHRIS
from arkengine.caster_ranges import skill_range_cells
from tools.axis_document import coord, load_document
from tools.axis_solve import audit_options
from tools.eval_seeds import fingerprint
from tools.placement_prior import placements
from tools.rolling_checkpoints import engine_revision


def _tour(actions, row, uid, at):
    # 条件操作的实际在场时间和预设帧可能相差很多。只改有明确落地时刻的这一轮。
    resolved = {d["index"]: d.get("frame") for d in row.get("axis_decisions", ())}
    rejected = {d["index"] for d in row.get("rejected", ())}
    start = None
    for i, action in enumerate(actions):
        if action["operator_id"] != uid or i in rejected:
            continue
        f = resolved.get(i, action["frame"])
        if f is None or f > at:
            continue
        kind = action.get("kind", "deploy")
        if kind == "deploy":
            start = i
        if kind == "withdraw":
            start = None
    if start is None or "when" in actions[start]:
        return None
    group = [start]
    for i, action in enumerate(actions[start + 1 :], start + 1):
        if action["operator_id"] != uid:
            continue
        if action.get("kind", "deploy") in ("withdraw", "deploy"):
            return group, action["frame"]
        group.append(i)
    return group, None


def _delay(actions, group, until, delta):
    # 连同本次开技、部署中继及其撤退一起移，不跨原定撤退或再部署。
    if delta <= 0:
        return None
    moved = deepcopy(actions)
    for index in group:
        a = moved[index]
        if "when" in a:
            return None
        a["frame"] += delta
        if until is not None and a["frame"] >= until:
            return None
    return sorted(moved, key=lambda a: a["frame"])


def _sites(board, squad, actions, group):
    """按实际技能投影保留攻击走廊。场上盟友转向、动态格和 DP 均交回正式执行器。"""
    first = actions[group[0]]
    uid = first["operator_id"]
    pick = next(p for p in squad if p["operator_id"] == uid)
    own = first["row"], first["col"]
    relays = []
    for i in group[1:]:
        a = actions[i]
        if a["kind"] == "relay_withdraw":
            break
        if a["kind"] == "relay_deploy":
            relays.append({k: a[k] for k in ("row", "col", "direction", "relay")})
    reserved = {(a["row"], a["col"]) for a in relays}
    places = placements(board.t, board.scene, [pick], [])
    grid = board.scene.level["mapData"]["map"]

    def outline(site):
        if uid != APHRIS or not relays:
            return site.active or site.base
        cells = skill_range_cells(
            board.t,
            site.card,
            dict(
                rows=len(grid),
                cols=len(grid[0]),
                placement=dict(row=site.at[0], col=site.at[1], direction=site.direction),
                relays=relays,
                allied_turns=relays,
            ),
        )["cells"]
        return set(map(tuple, cells))

    original = next((s for s in places if s.at == own and s.direction == first["direction"]), None)
    if original is None:
        return
    field = outline(original)
    # 排除有明确在场时段的友军。动态撤退与实际拒绝仍在整局中另查。
    live = {}
    for a in actions:
        if a["frame"] > first["frame"] or a["operator_id"] == uid or "when" in a:
            continue
        kind = a.get("kind", "deploy")
        if kind == "deploy":
            live[a["operator_id"]] = (a["row"], a["col"])
        elif kind == "withdraw":
            live.pop(a["operator_id"], None)
    best = {}
    for s in places:
        if s.at == own or s.at in reserved or s.at in live.values():
            continue
        cells = outline(s)
        if reserved - cells or not cells & field:
            continue
        distance = abs(s.at[0] - own[0]) + abs(s.at[1] - own[1])
        score = len(cells & field), len(s.base & original.base), -distance, s.direction == first["direction"]
        if s.at not in best or score > best[s.at][0]:
            best[s.at] = score, s
    for score, s in sorted(best.values(), key=lambda v: v[0], reverse=True):
        moved = deepcopy(actions)
        moved[group[0]].update(row=s.at[0], col=s.at[1], direction=s.direction)
        yield (
            moved,
            f"改到 {coord(*s.at)} {s.direction}，技能投影重合 {score[0]}/{len(field)} 格。"
            + ("保留首组中继。" if relays else ""),
        )


def after_release(actions, group, until, context):
    """上一局已离手的法弹到达前收人。组内还有技能、中继或现场判断时保留原计划。"""
    loss = context["loss"]
    hit = context.get("lethal_hit") or {}
    shot = context.get("release") or {}
    uid = loss["operator_id"]
    if (
        not shot.get("source")
        or shot.get("target") != uid
        or shot["source"] != hit.get("source")
        or hit.get("kind") != "enemy_spell_hit"
        or shot.get("kind") != "enemy_spell_release"
    ):
        return
    frame = shot["frame"] + 1
    if frame >= loss["frame"] or any("when" in actions[i] or actions[i]["frame"] >= frame for i in group):
        return
    if not any(
        e.get("source") == shot["source"] and e.get("release_frame") == shot["frame"]
        for e in context.get("recent_locks", ())
    ):
        return
    moved = deepcopy(actions)
    if until is None:
        moved.append(dict(kind="withdraw", operator_id=uid, frame=frame))
    else:
        end = next((x for x in moved[group[-1] + 1 :] if x["operator_id"] == uid), None)
        if not end or end.get("kind") != "withdraw" or "when" in end or until <= frame:
            return
        end["frame"] = frame
    yield (
        sorted(moved, key=lambda x: x["frame"]),
        f"{shot['source']} 在 F{shot['frame']} 对本轮目标出弹，试 F{frame} 收人并核查后续转火。",
    )


def _alternatives(q, board, row):
    context = row["first_casualty"]
    event = context["loss"]
    uid, at = event["operator_id"], event["frame"]
    actions = q["actions"]
    tour = _tour(actions, row, uid, at)
    if not tour:
        return
    group, until = tour
    entered = actions[group[0]]["frame"]
    yield from after_release(actions, group, until, context)
    for firing in context.get("recent_locks", ()):
        for key, phrase in [("frame", "锁定"), ("release_frame", "出弹")]:
            if key not in firing:
                continue
            start = firing[key] + 1
            moved = _delay(actions, group, until, start - entered)
            if moved:
                yield moved, f"等 {firing['source']} 原{phrase}时刻后，F{start} 入场。本轮后续操作同步顺延。"
    yield from _sites(board, q["squad"], actions, group)


def prepare_rescue(request, evidence, *, budget):
    from .contract_search import rules_for

    if type(budget) is not int or budget < 1:
        raise ValueError("候选预算须为正整数")
    score = rules_for(request).selection(request)[1]["score"]
    q = audit_options(request)
    plan = evidence["plan"]
    if plan["engine_revision"] != engine_revision():
        raise ValueError("先用本版引擎重放旧轴再修复")
    name = next((k for k, h in plan["hashes"].items() if h == fingerprint(q)), None)
    if name is None:
        raise ValueError("战报并非本次请求的整局结果")
    data = evidence["results"][name]
    if data["selected_score"] != score or plan["stage_id"] != q["stage_id"]:
        raise ValueError("合约与战报不符")
    deaths = [r for r in data["runs"] if r.get("first_casualty") and not r.get("pruned")]
    if not deaths:
        raise ValueError("该战报没有可定位的首位阵亡")
    counts = Counter(d["first_casualty"]["loss"]["operator_id"] for d in deaths)
    board = load_document(q)
    inputs = {"baseline": q}
    candidates = []
    seen = {fingerprint(q["actions"])}
    for row in sorted(deaths, key=lambda r: -counts[r["first_casualty"]["loss"]["operator_id"]]):
        loss = row["first_casualty"]["loss"]
        for actions, why in _alternatives(q, board, row):
            code = fingerprint(actions)
            if code in seen:
                continue
            seen.add(code)
            item = dict(actor=loss["operator_id"], lost_at=loss["frame"], score=score, hypothesis=why)
            key = f"rescue_{len(candidates) + 1:03d}"
            try:
                trial = audit_options(dict(q, actions=actions))
            except ValueError as exc:
                item.update(status="blocked", reason=str(exc))
            else:
                item.update(key=key, status="ready")
                inputs[key] = trial
            candidates.append(item)
            if len(inputs) > budget:
                break
        if len(inputs) > budget:
            break
    if not candidates:
        raise ValueError("没有可移动的部署轮次或合法替代格")
    return dict(
        stage_id=q["stage_id"],
        score=score,
        budget=budget,
        candidates=candidates,
        rescue_sha256=fingerprint(evidence),
        source=name,
    ), inputs
