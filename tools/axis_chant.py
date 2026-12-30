"""在首次部署前用卡牌魔力与完整吟唱时钟估算爆炸。观察条件只读现场。"""

from collections import Counter, defaultdict
from functools import lru_cache
from math import ceil

from arkengine.caster_model import _assets
from arkengine.caster_start import resolve_cast_start
from arkengine.marcil_deploy import deployment_skill_gate
from arkengine.marcil_mana import entry_mana
from tools.axis_document import coord
from tools.placement_prior import load_profile, load_tables

MARCIL = "char_4141_marcil"


@lru_cache(maxsize=128)
def first_blasts(loadout, deploy, direction):
    t = load_tables("V079")
    card = load_profile(t, dict(loadout))
    evidence = _assets(t, card)
    face = "Back" if direction == "UP" else "Front"
    gate = deployment_skill_gate(
        t, card, deploy_frame=deploy, frame=deploy, facing=face, phase="after_tick", evidence=evidence
    )
    ready = gate["born_exit_frame"]
    mana = entry_mana(t, card, evidence, dict(frame=deploy), None)[0]
    cast = resolve_cast_start(
        t,
        evidence,
        frame=ready,
        phase="after_tick",
        sp=mana,
        facing=face,
        direction=direction,
        owner_state="idle",
    )
    offsets = tuple(e["frame"] - ready for e in cast["events"] if e["kind"] == "explosion_reach")
    return ready, mana, offsets


def best_chant(tasks, cells, ready, offsets, damage, early, *, until=None):
    """每一发命中的可行起吟帧是一个区间。以端点扫描，避免空等或把十发都算给残血目标。"""
    changes = defaultdict(Counter)
    fractions = {}
    for i, t in enumerate(tasks):
        for p, lo, hi in t.path:
            if p not in cells:
                continue
            for delay in offsets:
                start, end = max(ready, ceil(lo) - delay), ceil(hi) - delay
                if until is not None:
                    end = min(end, until - offsets[-1])
                if start >= end:
                    continue
                changes[start][i] += 1
                changes[end][i] -= 1
                fractions[i] = damage * max(0.05, 1 - t.res / 100) / max(1, t.total_hp)
    if not fractions:
        return None
    urgent = min(fractions, key=lambda i: (tasks[i].due, tasks[i].key))
    hits = Counter()
    best = None
    for at, changes_at in sorted(changes.items()):
        hits.update(changes_at)
        for i in changes_at:
            if not hits[i]:
                del hits[i]
        if not hits or (early and urgent not in hits):
            continue
        gains = {i: tasks[i].weight * min(1, hits[i] * fractions[i]) for i in hits}
        priority = (sum(gains.values()), len(gains), -at)
        if best is None or priority > best[0]:
            j = urgent if early else max(gains, key=lambda k: (gains[k], -tasks[k].due))
            best = priority, at, tasks[j], len(gains)
    if not best:
        return None
    _, at, target, count = best
    when, tile = next(
        (at + d, p) for d in offsets for p, lo, hi in target.path if p in cells and lo <= at + d < hi
    )
    return at, target, tile, when, count


def chant_window(station, frame, tasks, *, early=False, until=None, live=False):
    s = station.site
    ready, mana, offsets = first_blasts(tuple(sorted(station.pick.items())), frame, s.direction)
    if not offsets or not s.active:
        return []
    board = {v["key"]: v["value"] for v in s.card["skill_row"]["blackboard"]}
    match = best_chant(
        tasks,
        s.active,
        ready,
        offsets,
        s.card["panel_attributes"]["atk"] * board["atk_scale"],
        early,
        until=until,
    )
    if match is None:
        return []
    at, target, tile, hit, count = match
    # 技力门槛只反映实际魔力。要求连续在场且满足魔力条件，防止晚部署时在出生动画内按键。
    stable = max(1, ready - frame)
    rule = dict(
        start=at - stable + 1, delay=0, stable_frames=stable, all=[dict(type="sp_ready", actor=station.uid)]
    )
    note = (
        f"预计入场 {mana} 魔力。F{rule['start']} 起连续 {stable} 帧满足魔力要求，约 F{at} 开始完整吟唱。"
        f"预计 F{at + offsets[0]}–{at + offsets[-1]} 共 {len(offsets)} 次爆炸，可接触 {count} 只，"
        f"核对 F{hit} 的 {target.name} {target.key}（{coord(*tile)}）与后续落点。"
    )
    if live:
        rule = dict(start=at, delay=0, all=[dict(type="sp_ready", actor=station.uid)])
        note = (
            f"预计入场 {mana} 魔力。F{at} 起出生动画结束且魔力够即开始完整吟唱。"
            f"预计 F{at + offsets[0]}–{at + offsets[-1]} 共 {len(offsets)} 次爆炸，可接触 {count} 只，"
            f"核对 F{hit} 的 {target.name} {target.key}（{coord(*tile)}）与后续落点。"
        )
    return [
        dict(
            ready_est=ready,
            at_est=at,
            effect_est=at + offsets[0],
            mana_est=mana,
            contacts_est=count,
            blast_frames_est=[at + offset for offset in offsets],
            target=target.key,
            name=target.name,
            tile=coord(*tile),
            timing_note=note,
            duration=offsets[-1] - offsets[0] + 1,
            cycle=None,
            action=dict(kind="skill", operator_id=station.uid, frame=at, when=rule),
        )
    ]


@lru_cache(maxsize=192)
def chant_entry(loadout, deploy, direction):
    t = load_tables("V079")
    card = load_profile(t, dict(loadout))
    evidence = _assets(t, card)
    face = "Back" if direction == "UP" else "Front"
    born = deployment_skill_gate(
        t, card, deploy_frame=deploy, frame=deploy, facing=face, phase="after_tick", evidence=evidence
    )["born_exit_frame"]
    mana = entry_mana(t, card, evidence, dict(frame=deploy), None)[0]
    return born, mana


@lru_cache(maxsize=64)
def _short_offsets(loadout, direction):
    t = load_tables("V079")
    card = load_profile(t, dict(loadout))
    evidence = _assets(t, card)
    face = "Back" if direction == "UP" else "Front"
    mana = int(next(i["value"] for i in card["skill_row"]["blackboard"] if i["key"] == "mana_max"))

    def clock(**opts):
        return resolve_cast_start(
            t,
            evidence,
            frame=0,
            phase="after_tick",
            sp=mana,
            facing=face,
            direction=direction,
            owner_state="idle",
            chant_options=opts,
        )["events"]

    end = next(e["frame"] for e in clock() if e["kind"] == "main_chant_succeeded")
    hit = next(e["frame"] for e in clock(repress_frame=end) if e["kind"] == "explosion_reach")
    return end, hit


def short_chant(station, frame, tasks, *, until=None):
    """Prefer starting as late as possible for one early blast. Never cut the main chant."""
    s = station.site
    loadout = tuple(sorted(station.pick.items()))
    ready, mana = chant_entry(loadout, frame, s.direction)
    main, offset = _short_offsets(loadout, s.direction)
    bb = {v["key"]: v["value"] for v in s.card["skill_row"]["blackboard"]}
    if mana < bb["skill_cost_min_sp"]:
        return []
    match = best_chant(
        tasks,
        s.active,
        ready,
        (offset,),
        s.card["panel_attributes"]["atk"] * bb["atk_scale"],
        True,
        until=until,
    )
    if not match:
        return []
    at, target, tile, hit, count = match
    stop = at + main
    conditions = [dict(type="additional_chant", actor=MARCIL)]
    # Only use a cell visible at button time. Arrival at the future blast is an estimate.
    cell = next((p for p, lo, hi in target.path if lo <= stop < hi), None)
    if cell is not None:
        conditions.append(dict(type="enemy_at", target=target.key, row=cell[0], col=cell[1]))
    cut = dict(start=stop, delay=0, all=conditions)
    if until is not None:
        cut["end"] = until - (offset - main) - 1
    text = f"预计 F{at} 起吟，F{stop} 起等追加吟唱"
    if cell is not None:
        text += f"且 {target.name} {target.key} 在 {coord(*cell)}"
    text += f"才停止，约 F{hit} 在 {coord(*tile)} 命中。未等到则保留完整吟唱。"

    def row(kind, when, f):
        return dict(
            ready_est=ready,
            at_est=f,
            effect_est=hit,
            mana_est=mana,
            contacts_est=count,
            blast_frames_est=[hit],
            target=target.key,
            name=target.name,
            tile=coord(*tile),
            timing_note=text,
            duration=1,
            cycle=None,
            action=dict(kind=kind, operator_id=MARCIL, frame=f, when=when),
        )

    return [
        row("skill", dict(start=at, delay=0, all=[dict(type="sp_ready", actor=MARCIL)]), at),
        row("chant_stop", cut, stop),
    ]


@lru_cache(maxsize=64)
def familiar_threshold(loadout):
    """First legal deployment with enough mana for both summons, without allied recovery."""
    t = load_tables("V079")
    card = load_profile(t, dict(loadout))
    ev = _assets(t, card)
    board = {i["key"]: i["value"] for i in card["skill_row"]["blackboard"]}
    needed = 2 * int(board["skill_cost_min_sp"])
    if needed > board["mana_max"]:
        return None

    def enough(frame):
        return entry_mana(t, card, ev, dict(frame=frame), None)[0] >= needed

    lo, hi = 1, 1
    while not enough(hi):
        if hi >= 30 * 600:
            return None
        lo, hi = hi + 1, hi * 2
    while lo < hi:
        mid = (lo + hi) // 2
        if enough(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def familiar_window(pick, frame, direction):
    loadout = tuple(sorted(pick.items()))
    born, mana = chant_entry(loadout, frame, direction)
    t = load_tables("V079")
    ev = _assets(t, load_profile(t, pick))
    chant = resolve_cast_start(
        t,
        ev,
        frame=born,
        phase="before_coroutines",
        sp=mana,
        facing="Back" if direction == "UP" else "Front",
        direction=direction,
        owner_state="idle",
    )
    release = chant.get("spell_frame")
    if release is None:
        return []
    when = dict(start=0, delay=0, all=[dict(type="familiar_upgrade_ready", actor=MARCIL)])
    return [
        dict(
            ready_est=born,
            at_est=release,
            mana_est=mana,
            duration=0,
            cycle=None,
            timing_note=f"预计 F{frame} 入场 {mana} 魔力。首个使魔生效且余额足够再次召唤时才停，等自动升级。",
            action=dict(kind="skill", operator_id=MARCIL, frame=release, when=when),
        )
    ]


def live_windows(station, frame, tasks, *, early=False, until=None):
    if station.pick["skill"] == 2:
        threshold = familiar_threshold(tuple(sorted(station.pick.items())))
        if threshold is None or frame < threshold:
            return []
        return familiar_window(station.pick, frame, station.site.direction)
    regular = chant_window(station, frame, tasks, early=early, until=until, live=True)
    if early or not regular:
        rapid = short_chant(station, frame, tasks, until=until)
        if rapid and (not regular or rapid[0]["effect_est"] < regular[0]["effect_est"]):
            return rapid
    return regular


@lru_cache(maxsize=96)
def first_spell(loadout, direction, mana):
    t = load_tables("V079")
    ev = _assets(t, load_profile(t, dict(loadout)))
    chant = resolve_cast_start(
        t,
        ev,
        frame=0,
        phase="after_tick",
        sp=mana,
        facing="Back" if direction == "UP" else "Front",
        direction=direction,
        owner_state="idle",
    )
    return chant.get("spell_frame")


def upgrade_options(q, focus):
    """Try the earliest two-summon entry, leaving press and spending to the live gauge."""
    from copy import deepcopy

    pick = next((p for p in q["squad"] if p.get("operator_id") == MARCIL and p.get("skill") == 2), None)
    if not pick:
        return
    own = [(i, a) for i, a in enumerate(q["actions"]) if a.get("operator_id") == MARCIL]
    if len(own) != 1:
        return
    i, deploy = own[0]
    if deploy.get("kind", "deploy") != "deploy" or "when" not in deploy:
        return
    rule = deploy["when"]
    if "end" in rule or "all" not in rule:
        return
    threshold = familiar_threshold(tuple(sorted(pick.items())))
    if threshold is None:
        return
    changed = deepcopy(q)
    action = changed["actions"][i]
    delay = rule.get("delay", 1)
    start = max(rule.get("start", deploy["frame"]), threshold - delay)
    action["when"]["start"] = start
    action["frame"] = max(deploy["frame"], start + delay)
    data = familiar_window(pick, action["frame"], action["direction"])
    if not data:
        return
    plan = data[0]
    second = plan["at_est"] + 1 + (plan["at_est"] - plan["ready_est"])
    if second >= focus["until"]:
        return
    changed["actions"].append(plan["action"])
    changed["actions"].sort(key=lambda a: a["frame"])
    yield (
        f"familiar_{i}",
        changed,
        (
            plan["timing_note"]
            + f"预计 F{second} 升级，核对推迟部署的损失与射程、攻速、主目标眩晕带来的收益。"
        ),
    )
