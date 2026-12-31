"""夕。施法、地面生成和阻挡均以本局当前帧为准。"""

from .animated_attack_clock import (
    attack_animation,
    attack_interval,
    attack_interval_raw,
    single_spine_melee_timing,
    timing_from_release,
)
from .area_caster_skills import DUSK
from .attack_range import RangeContacts, range_cells
from .caster_cast import run_committed_cast
from .caster_special_start import resolve_special_start
from .caster_start import resolve_cast_start
from .elemental_casters import _board
from .eyja_ignition import ignition_circle_overlap
from .fixed import ONE, mul
from .necras_servants import tile_of
from .ranged_operator_battle import RangedOperatorBattle
from .skill_recovery import RecoveryTimer
from .squad_ranged import RangedMember
from .squad_summons import GroundSummons
from .volley_damage import _raw_f32


def ordered_tiles(center, direction):
    """Y 的点睛依次检查本格、面前、背后、左手和右手。"""
    row, col = center
    dr, dc = {"RIGHT": (0, 1), "LEFT": (0, -1), "UP": (1, 0), "DOWN": (-1, 0)}[direction]
    return (center, (row + dr, col + dc), (row - dr, col - dc), (row + dc, col - dr), (row - dc, col + dr))


def freeling_options(evidence):
    # The unfiltered centre selector is followed by ground deployment validation.
    options = next(
        a["fields"]["_options"]
        for a in evidence["character"]["components"]
        if a["script"] == "TileSelector" and a["path"] == "CommonAbility/SpawnToken/Trigger"
    )
    return dict(options, buildableType=1, checkHeightType=True, heightType=0)


class Freelings(GroundSummons):
    def __init__(self, owner, parts):
        super().__init__(owner)
        self.timing, self.offset = single_spine_melee_timing(
            owner.tables, self.token_id, self.prefab, self.base
        )
        self.area = owner.tables.read("excel/range_table.json")[self.phase["rangeId"]]
        self.duration = owner.ticks(_board(owner.card, 1, "2")["attack@tokenduration"])
        self.options = freeling_options(owner.ev)
        self.limit = 1
        self.link = None
        for part in (owner.card["module_phase"] or {}).get("parts", ()):
            if not part["isToken"]:
                continue
            for talent in part["addOrOverrideTalentDataBundle"]["candidates"] or ():
                bb = {p["key"]: p["value"] for p in talent["blackboard"]}
                if "sp" in bb:
                    self.link = bb
                    eq = parts["CommonAbility/SpawnToken_Eq/Trigger", "TileSelector"]
                    self.limit = eq["_maxNum"]
                    if eq["_filterType"] != 17 or self.limit != 2:
                        raise ValueError("夕的点睛选格规则与 V079 不符")

    def create(self, frame, pos, reason):
        t = self.spawn(frame, pos, frame + self.duration, reason)
        t["next_attack"] = frame + (ONE + self.b.step - 1) // self.b.step + 1
        t["cells"] = range_cells(self.area, t["placement"], self.b.scene["rows"], self.b.scene["cols"])
        if self.link:
            t["sp_timer"] = RecoveryTimer(_raw_f32(self.link["interval"]))

    def painting(self, frame, center, first, third):
        if first:
            count = 0
            cells = ordered_tiles(center, self.owner.placement["direction"]) if self.limit > 1 else (center,)
            for cell in cells:
                if self.legal(frame, cell, self.options):
                    self.create(frame, cell, "first_attack")
                    count += 1
                    if count == self.limit:
                        break
            self.owner.log("dusk_first_summon", frame, center=center, requested=self.limit, placed=count)
        if not third:
            return
        if uid := self.at.get(center):
            t = self.live[uid]
            gain = t["maximum"] - t["hp"]
            self.health(t, t["maximum"])
            t["expires"] = frame + self.duration
            self.owner.log(
                "freeling_refresh", frame, servant=uid, position=center, heal_q32=gain, expiry=t["expires"]
            )
        elif self.legal(frame, center, self.options):
            self.create(frame, center, "skill")
        else:
            self.owner.log("freeling_unavailable", frame, position=center)

    def advance(self, frame):
        owner = self.owner
        for uid, t in tuple(self.live.items()):
            born = t["placement"]["frame"]
            if frame <= born:
                continue
            if self.link and t["sp_timer"].advance(owner.step):
                old = owner.sp.points
                if not owner.sp_locked(frame):
                    owner.sp.points = min(owner.sp.maximum, old + int(self.link["sp"]))
                owner.log(
                    "freeling_sp", frame, servant=uid, sp=owner.sp.points, credited=owner.sp.points - old
                )
            if self.b.stunned(uid, frame):
                t["pending"] = None
                continue
            if t["pending"] and frame == t["pending"][0]:
                _, key = t["pending"]
                t["pending"] = None
                if owner.alive(key) and owner.world.receiver_at(key, frame):
                    owner.hit(frame, key, uid, self.atk, "freeling_hit")
            if frame < t["next_attack"]:
                continue
            held = self.b.blockers[uid].manager.blocked
            targets = [
                row
                for row in owner.pool(frame, t["cells"], observer_born=born)
                if not owner.arena.targets_by_key[row["id"]].airborne
            ]
            held_rows = [row for row in targets if row["id"] in held]
            if not targets:
                t["next_attack"] = frame + 3
                continue
            key = owner.world.wave.attack_order(
                [r["id"] for r in held_rows or targets], frame, observer_born=born
            )[0]
            t["pending"] = frame + self.timing.hit_delay, key
            t["next_attack"] = frame + self.timing.repeat_frames(owner.step)
            owner.log("freeling_attack", frame, servant=uid, target=key, hit_frame=t["pending"][0])


class SquadDusk(RangedMember, RangedOperatorBattle):
    uid = DUSK

    def configure(self, tables, request):
        self.parts = {
            (r["path"], r["script"]): r["fields"]
            for r in self.ev["character"]["components"]
            if r["active"] and r["enabled"]
        }
        self.ordinary = self.parts["Modes/Default/Body/Attack", "MultiMeleeAttack"]
        self.radius = self.parts["Modes/Default/Body/Attack/Selector", "CircleCollider2D"]["m_Radius"]
        self.summons = Freelings(self, self.parts)
        self.first_attack = True
        self.talent = _board(self.card, 0, "1")
        self.stacks = 0
        self.cast = self.due = None
        self.restore = self.unblock = self.attack_end = -1
        self.active = False

    def deploy(self, frame, place):
        super().deploy(frame, place)
        projection = RangeContacts()
        projection.deploy(self.tables, self.card, place, self.scene["rows"], self.scene["cols"])
        self.cells = projection.cells
        base, aspd = self.panel["baseAttackTime"], self.panel["attackSpeed"]
        period = attack_interval(base, aspd)
        self.normal = attack_animation(
            self.tables,
            self.ev,
            self.view,
            self.ordinary["_animKey"],
            period,
            self.step,
            self.ordinary["_maxAnimScale"],
        )[0]
        if self.slot == 1:
            self.skill_cells = self.cells
            self.splash = next(
                a["fields"]["m_Radius"]
                for a in self.ev["skill"]["components"]
                if a["script"] == "CircleCollider2D"
            )
            self.special = self.normal
            return
        self.clock = run_committed_cast(
            self.tables, self.ev, horizon=0, facing=self.view, direction=place["direction"]
        )["natural_end"]
        if self.slot == 2:
            attack = self.parts["Modes/S2/Body/Attack", "MeleeAttack"]
            period = attack_interval(base, aspd + self.bb["attack_speed"])
            self.special = timing_from_release(
                period, self.step, self.ticks(attack["_preDelay"]), period / ONE
            )
        else:
            attack = self.parts["Modes/S3/Body/Attack", "MultiMeleeAttack"]
            self.splash = self.parts["Modes/S3/Body/Attack/Selector", "CircleCollider2D"]["m_Radius"]
            period = attack_interval_raw(
                mul(_raw_f32(base), ONE + _raw_f32(self.bb["base_attack_time"])), _raw_f32(aspd)
            )
            hooks = self.parts["Modes/S3", "SimpleUnitAnimatorHooker"]["_replaceAnimPairs"]
            action = next(h["toAnimKey"] for h in hooks if h["fromAnimKey"] == attack["_animKey"])
            self.special = attack_animation(
                self.tables, self.ev, self.view, action, period, self.step, attack["_maxAnimScale"]
            )[0]

    def clear_owner(self):
        self.summons.close(self.frame)
        self.due = self.cast = None
        super().clear_owner()

    def sp_locked(self, frame):
        return self.cast is not None or frame < self.unblock

    def button(self, frame, action):
        if self.slot == 1 or self.sp_locked(frame) or self.sp.points < self.sp.cost:
            self.log("skill_rejected", frame, sp=self.sp.points, reason="sp_not_ready")
            return
        start = resolve_cast_start(
            self.tables,
            self.ev,
            frame=frame,
            phase=action.get("phase", "after_tick"),
            facing=self.view,
            direction=self.placement["direction"],
            sp=self.sp.points,
            owner_state="attack" if frame < self.attack_end else "idle",
        )
        if start["cast_frame"] is None:
            self.log("skill_rejected", frame, reason=start["status"])
            return
        self.due = None
        self.cast = start
        self.sp.points = start["sp_after"]
        self.restore = start["cast_frame"] + self.clock["end"]
        self.unblock = start["cast_frame"] + self.clock["first_recovery_tick"]
        self.events.extend(start["events"])

    def ordered(self, frame, mode):
        rows = {r["id"]: r for r in self.pool(frame, self.skill_cells if mode >= 2 else self.cells)}
        if not rows:
            return []
        keys = self.world.wave.attack_order(list(rows), frame, observer_born=self.generation)
        if mode == 3:
            keys = sorted(keys, key=lambda key: bool(self.world.stats[key].get("blocked")))
        return [rows[k] for k in keys]

    def tick(self, frame):
        if self.cast and frame == self.cast["spell_frame"]:
            self.active = True
            self.next_attack = frame + 1
            self.log("skill_mode", frame, skill=self.slot)
        if frame == self.restore:
            self.active = False
            self.due = self.cast = None
            self.next_attack = frame + 1
            self.log("restore_default_attack", frame)
        self.sp.advance(self.step, stopped=self.sp_locked(frame))
        if self.stunned(self.uid, frame):
            self.due = None
            return
        if frame < self.next_attack or self.cast and not self.active:
            return
        mode = self.slot if self.active else 0
        targets = self.ordered(frame, mode)
        if not targets:
            self.next_attack = frame + 3
            return
        if self.slot == 1 and self.sp.points >= self.sp.cost and frame >= self.unblock:
            start = resolve_special_start(
                self.tables,
                self.ev,
                frame=frame,
                phase="before_coroutines",
                source="before_attack",
                sp=self.sp.points,
            )
            if start["status"] != "replacement_registered":
                raise ValueError("夕 S1 未在本次攻击前完成替换")
            self.sp.points = start["sp_after"]
            self.events.extend(start["events"])
            self.arena.skill_started(self.actor, frame)
            self.unblock = frame + self.special.end_delay + 2
            mode = 1
        timing = self.special if mode else self.normal
        self.attack_end = frame + timing.end_delay
        self.next_attack = frame + timing.repeat_frames(self.step)
        self.due = frame + timing.hit_delay, mode, targets[0]["id"]
        self.log(
            "dusk_attack", frame, skill=mode, target=self.due[2], hit_frame=self.due[0], sp=self.sp.points
        )

    def hit(self, frame, key, source, power, kind, scale=ONE, **details):
        if not self.alive(key):
            return
        hit = self.arena.b.magic(
            frame,
            source,
            key,
            power,
            kind,
            operator_id=self.uid,
            source_card=self.card if source == self.uid else None,
            output_scale_q32=scale,
            **details,
        )
        if hit and not self.alive(key) and self.stacks < int(self.talent["max_stack_cnt"]):
            self.stacks += 1
            self.log("dusk_stack", frame, source=source, target=key, stacks=self.stacks)

    def resolve_attack(self, frame, mode, initial):
        targets = self.ordered(frame, mode)
        if not targets:
            self.log("dusk_no_target", frame, initial=initial, skill=mode)
            return
        # MultiMeleeAttack refreshes the input before spell. Keep S3's unblocked priority.
        primary = targets[0]
        center = tile_of((primary["row"], primary["col"]))
        if self.first_attack or mode == 3:
            self.summons.painting(frame, center, self.first_attack, mode == 3)
            self.first_attack = False
        if mode != 2:
            radius = self.splash if mode else self.radius
            targets = [primary] + [
                r
                for r in self.world.snapshot(frame)
                if r["id"] != primary["id"]
                and self.alive(r["id"])
                and ignition_circle_overlap(primary, r, radius, self.radii[r["id"]])
            ]
        for row in targets:
            key = row["id"]
            power = self.arena.attack(
                self.actor, bonus=self.stacks * self.talent["atk"] + (self.bb["atk"] if mode >= 2 else 0)
            )
            scale = ONE
            if mode == 1:
                power = mul(power, _raw_f32(self.bb["atk_scale"]))
            if mode == 2 and self.states[key].hp < mul(
                _raw_f32(self.world.stats[key]["hp"]), _raw_f32(self.bb["hp_ratio"])
            ):
                scale = _raw_f32(self.bb["damage_scale"])
            self.hit(
                frame,
                key,
                self.uid,
                power,
                f"dusk_s{mode}_hit" if mode else "ordinary_attack_hit",
                scale=scale,
                primary=primary["id"],
                center=center,
                output_ratio_q32=scale,
            )

    def after_frame(self, frame):
        if self.due and self.due[0] == frame:
            _, mode, initial = self.due
            self.due = None
            self.resolve_attack(frame, mode, initial)
        self.summons.advance(frame)
