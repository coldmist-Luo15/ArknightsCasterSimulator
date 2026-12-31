"""V079 nine-shot skill profile and live releases on the active combat random stream."""

from typing import NamedTuple

from .animated_attack_clock import attack_interval, timing_from_release
from .attack_range import circle_in_range
from .baked_mount import single
from .caster_first_spell import _selected_clip
from .elemental_projectiles import stationary_cast_mounts
from .fixed import ONE
from .mystic_timing import fixed_wait_frames
from .target_priority import native_box_candidates


class Barrage(NamedTuple):
    attack: dict
    pre: int
    gap: int
    count: int
    period: int
    movement: dict
    channel: dict
    track: dict
    loop_from: int
    end_from: int
    loop_seconds: float
    finish_seconds: float


def barrage_profile(tables, card, evidence, face):
    (atk,) = (
        p["fields"]
        for p in evidence["character"]["components"]
        if p["path"] == "Modes/S2/Body/Attack" and p["script"] == "MultiRangedAttack"
    )
    if (
        atk["_selectTargetTiming"] != 1
        or atk["_selectTargetSource"] != 1
        or atk["_animKey"]
        or atk["_alwaysIncludeTarget"]
        or atk["_waitForAttackEvent"]
        or atk["_waitAttackEventForAllAttacks"]
        or atk["_useMountGroup"]
        or atk["_limitToOneTargetAfterFirstRound"]
        or atk["_onlyFeedActiveBuffToFirstOne"]
        or atk["_onlyFeedActiveBuffToLastOne"]
        or atk["_castToFirstRoundTargetLocationsAtProjectileBirth"]
    ):
        raise ValueError("九连发的逐发索敌、蓄力及浮空弹配置发生变化")
    dt = tables.fixed_timestep()
    step = int(dt * ONE)
    panel = card["panel_attributes"]
    raw_period = attack_interval(panel["baseAttackTime"], panel["attackSpeed"])
    pre = fixed_wait_frames(single(atk["_preDelay"] / dt))
    gap = fixed_wait_frames(single(atk["_triggerDelta"] / dt))
    count = 1 + atk["_additionalTimes"]
    last_release = pre - 1 + (count - 1) * gap
    period = timing_from_release(raw_period, step, last_release, single(raw_period / ONE)).repeat_frames(step)
    parts = evidence["projectiles"][atk["_projectileKey"]]["logic"]["components"]
    (movement,) = (p["fields"] for p in parts if p["script"] == "AdvancedMovement")
    if movement["_delayAfterReached"] or any(p["script"] == "HitBehaviour" for p in parts):
        raise ValueError("九连发的命中回调和移动组件发生变化")
    (channel,) = (
        p["fields"]["_default"]
        for p in evidence["skill"]["components"]
        if p["script"] == "ThreePartChannelingAnimation"
    )
    begin, _ = _selected_clip(tables, evidence, channel["beginAnim"], face)
    finish, _ = _selected_clip(tables, evidence, channel["endAnim"], face)
    track = tables.read("bakemuzzledata/character/" + card["operator_id"] + "_defaultskin.json")[
        "bakedAnimDatas"
    ][face]["bakedMPDatas"][channel["loopAnim"]][str(atk["_mountPointType"])]
    first_loop = fixed_wait_frames(single(begin["duration"] / dt)) + 1
    before_end = (
        fixed_wait_frames(single(single(card["skill_row"]["duration"]) / dt))
        - fixed_wait_frames(single(finish["duration"] / dt))
        - 1
    )
    parts = evidence["character"]["components"]
    (mode_owner,) = (p["fields"] for p in parts if p["path"] == "Modes/S2" and p["script"] == "UnitMode")
    (ability,) = (p for p in parts if p["id"] == mode_owner["_attack"]["m_PathID"])
    (host,) = (p for p in parts if p["id"] == mode_owner["_attackTrigger"]["m_PathID"])
    (selector,) = (p for p in parts if p["id"] == atk["_selector"]["m_PathID"])
    if (
        ability["fields"] != atk
        or host["script"] != "SelectorTrigger"
        or host["path"] != selector["path"]
        or selector["script"] != "RandomSelector"
        or selector["fields"]["_selectNum"] != 1
        or host["fields"]["_keepTarget"]
        or host["fields"]["_minTargetNum"] != 1
    ):
        raise ValueError("九连发的宿主和逐发选择器引用或保留目标设置改变")
    loop, _ = _selected_clip(tables, evidence, channel["loopAnim"], face)
    return Barrage(
        atk,
        pre,
        gap,
        count,
        period,
        movement,
        channel,
        track,
        first_loop,
        before_end + 1,
        loop["duration"],
        finish["duration"],
    )


class Salvo:
    def __init__(self, owner):
        self.owner = owner
        self.spec = barrage_profile(owner.tables, owner.card, owner.ev, owner.view)
        self.rounds = {}

    def pick(self, rows):
        b = self.owner
        keyed = {r["id"]: r for r in rows}
        (key,) = b.rng.select_targets(native_box_candidates(b.world, keyed), 1)
        return keyed[key]

    def start(self, frame, rows):
        b = self.owner
        spec = self.spec
        before = b.rng.draws
        target = self.pick(rows)
        if target["col"] != b.placement["col"]:
            b.sign = 1 if target["col"] > b.placement["col"] else -1
        b.log("barrage_start", frame, target=target["id"], candidates=len(rows), draws=[before, b.rng.draws])
        for index in range(spec.count):
            self.rounds[frame + spec.pre - 1 + index * spec.gap] = (index + 1, b.sign, b.mode)
        b.next_attack = frame + spec.period

    def detach(self):
        if self.spec.attack["_interruptAbilityOnDetach"]:
            self.rounds.clear()

    def pose(self, frame, mode):
        s = self.spec
        age = frame - mode
        dt = self.owner.dt
        if age < s.loop_from:
            return s.channel["beginAnim"], single(max(0, age) * dt)
        if age >= s.end_from:
            return s.channel["endAnim"], min(s.finish_seconds, single((age - s.end_from) * dt))
        return s.channel["loopAnim"], single((age - s.loop_from) * dt) % s.loop_seconds

    def release(self, frame):
        if frame not in self.rounds:
            return
        b = self.owner
        s = self.spec
        index, sign, mode = self.rounds.pop(frame)
        # COROUTINES: previously emitted shots have already changed the receiver list.
        rows = [
            row
            for key in b.states
            if b.alive(key)
            and key not in getattr(b.world, "sleeping", ())
            and b.world.selectable(key, frame)
            and (row := b.world.receiver_at(key, frame)) is not None
            and circle_in_range(row["row"], row["col"], b.radii[key], b.skill_cells, box_query=True)
        ]
        if not rows:
            cancelled = 0
            for j in range(1, s.count - index + 1):
                cancelled += int(self.rounds.pop(frame + j * s.gap, None) is not None)
            b.log("no_target_at_spell", frame, round=index, cancelled_later_rounds=cancelled)
            return
        before = b.rng.draws
        enemy = self.pick(rows)
        key = enemy["id"]
        animation, time = self.pose(frame, mode)
        origin, _ = stationary_cast_mounts(
            b.tables,
            b.uid,
            dict(action=animation),
            b.placement,
            enemy,
            b.view,
            mount=s.attack["_mountPointType"],
            sample_seconds=time,
            caster_face_sign=sign,
        )
        projectile = s.attack["_projectileKey"]
        model = b.tables.flight_model(projectile)
        b.flights.append(
            dict(
                release_frame=frame,
                generation=b.generation,
                round=index,
                target=key,
                position=origin,
                motion=model["movement"],
                speed=s.movement["_speed"],
                expiry=frame + b.ticks(model["lifetime"]),
                projectile=projectile,
                power=b.power,
            )
        )
        b.log(
            "release",
            frame,
            round=index,
            target=key,
            projectile=projectile,
            animation=animation,
            muzzle_seconds=time,
            candidates=len(rows),
            draws=[before, b.rng.draws],
        )
