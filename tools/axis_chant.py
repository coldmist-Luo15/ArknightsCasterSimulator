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


def chant_window(station, frame, tasks, *, early=False, until=None):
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
