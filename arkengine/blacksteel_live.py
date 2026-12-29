"""不义之财在正式连续关卡的对象、弹道及协程接点。"""

from dataclasses import dataclass

from .blacksteel_cliff import Cliff
from .blacksteel_energy import Energy
from .blacksteel_field import AXE, BOMBER, DRONE, SHIELD, BlacksteelField
from .blacksteel_threats import _within_steal_radius
from .caster_prefabs import _prefab
from .damage import HP_EPSILON, ordinary_arts_hit
from .device_timeline import _pulse_contact, vent_clocks
from .enemy_speed import move_attribute, movement_cap
from .fixed import ONE
from .lin_incoming import CLIFF, ENERGY_GUNNERS
from .mystic_cycle import baked_key_sample
from .skill_recovery import RecoveryTimer
from .volley_damage import _raw_f32

VENT = "trap_124_eradio"
BANDITS = frozenset(("enemy_1353_esabr", "enemy_1353_esabr_2"))
THIEVES = frozenset(("enemy_1354_eghost", "enemy_1354_eghost_2"))
SUPPORTED = ENERGY_GUNNERS | BANDITS | THIEVES | {AXE, SHIELD, BOMBER}
UNHANDLED = "base_receiver_and_route_without_special_enemy_actions"


@dataclass
class Charge:
    ready: int
    cooldown: int
    release_delay: int
    duration: int
    board: dict
    release: int | None = None
    until: int | None = None
    timer: RecoveryTimer | None = None


def charge_profile(battle, key):
    w = battle.world
    row = w.stats[key]
    prefab = row["prefab"]
    skills = w.scene.enemies[row["enemy_key"]]["skills"]
    (skill,) = (s for s in skills if s["prefabKey"] == "AddEnergy")
    board = {v["key"]: v["value"] for v in skill["blackboard"]}
    data = _prefab(battle.tables, "enemies", prefab)
    parts = {c["script"]: c["fields"] for c in data["components"] if c["path"] == "Skills/AddEnergy"}
    ability = parts["AnimatedActionToOwnerAbility"]
    (buff,) = ability["_activeBuffs"]
    if (
        len(skills) != 1
        or skill["spCost"]
        or not parts["EnemySkill"]["_ignoreSilence"]
        or "AlwaysTrigger" not in parts
        or not ability["_allowNoTarget"]
        or ability["_preDelay"]
        or not ability["_waitForAttackEvent"]
        or ability["_cooldownKey"] != "duration"
        or ability["_timeMode"] != 1
        or buff["templateKey"] != "enemy_egun_s_1"
        or not buff["waitFirstTriggerInterval"]
        or buff["triggerLifeType"] != 2
        or not any(
            c["script"] == "SelfSelector" and c["path"] == "Skills/AddEnergy/Selector"
            for c in data["components"]
        )
    ):
        raise ValueError("匪帮射手辐射充能的触发、选择或间隔与 V079 不符")
    (view,) = (c["fields"] for c in data["components"] if c["script"] == "SingleSpineAnimator")
    (clip,) = (c for c in view["_animations"] if c["animKey"] == ability["_animKey"])
    baked = battle.tables.read(f"bakemuzzledata/enemy/{prefab}.json")["bakedAnimDatas"]["Default"]
    event = baked["bakedEvents"][clip["animName"]]
    delay, _ = baked_key_sample(event["eventTime"][event["events"].index("OnAttack")], clip["speed"], battle.dt)
    return Charge(
        w.births[key]["frame"] + battle.ticks(skill["initCooldown"]),
        battle.ticks(skill["cooldown"]),
        delay,
        battle.ticks(board["duration"]),
        board,
    )


def attach_blacksteel(battle):
    w = battle.world
    if not any(u["inst"]["characterKey"] == VENT for u in w.scene.predefines) and not any(
        r["prefab"] in SUPPORTED or r["prefab"] in (DRONE, CLIFF) for r in w.stats.values()
    ):
        return None
    return Blacksteel(battle)


class Blacksteel:
    def __init__(self, battle):
        self.b = battle
        w = battle.world
        self.vents = vent_clocks(battle.tables, w.scene)
        self.slow = {}
        self.thieves = {k for k, r in w.stats.items() if r["prefab"] in THIEVES}
        self.charges = {
            k: charge_profile(battle, k) for k, r in w.stats.items() if r["prefab"] in ENERGY_GUNNERS
        }
        handled = [k for k, r in w.stats.items() if r["prefab"] in SUPPORTED]
        self.energy = Energy(battle, handled)
        self.field = BlacksteelField(battle, self.energy)
        self.bosses = {k: Cliff(battle, k) for k, r in w.stats.items() if r["prefab"] == CLIFF}
        self.armor = {}
        if w.incoming:
            w.incoming.blacksteel = self
            w.incoming.attack_ratio = self.attack_ratio
        for i, (alias, clock) in enumerate(self.vents.items()):
            self.install_vent(alias, clock, i - len(self.vents))
        # Only clear the fallback of the actual instances supported in this battle.
        w.assumptions[:] = [
            e
            for e in w.assumptions
            if e["rule"] != UNHANDLED
            or (
                e.get("target") not in self.energy.cells
                and e.get("target") not in self.field.sources
                and e.get("target") not in self.bosses
            )
        ]
        for key in handled:
            w.note_mount(key, w.births[key]["frame"], "blacksteel_live_energy_and_actions")

    def install_vent(self, alias, clock, order):
        b = self.b
        w = b.world
        pos = clock.unit["position"]
        w.note_mount(alias, 0, "heat_vent_objects_then_coroutines")
        if not w.incoming:
            return
        base = b.tables.device_table("excel/character_table.json")[VENT]["phases"][0]["attributesKeyFrames"][0][
            "data"
        ]
        shape = b.tables._component_fields(
            "[uc]tokens",
            VENT,
            ("m_Radius", "m_Offset", "m_Enabled"),
            "vent_receiver",
            component_type="CircleCollider2D",
        )
        if not shape["m_Enabled"] or any(shape["m_Offset"].values()):
            raise ValueError("喷口受击碰撞体发生变化")
        w.receiver.defenses[alias] = _raw_f32(base["def"])
        w.receiver.resistances[alias] = _raw_f32(base["magicResistance"])
        w.incoming.units[alias] = dict(
            placement=dict(frame=0, **pos),
            hp=_raw_f32(base["maxHp"]),
            defense=w.receiver.defenses[alias],
            order=order,
            taunt=base["tauntLevel"],
            radius=shape["m_Radius"],
            offset=(0.0, 0.0, 0.0),
        )
        w.incoming.move_holder(alias, **pos)
        w.note_mount(alias, 0, "heat_vent_root_hit_mount")

    def credit(self, frame, alias, source, loss, kind):
        entry = self.vents[alias].credit(frame, "after_objects")
        self.b.log(
            "heat_vent_hit",
            source=source,
            holder=alias,
            incoming_kind=kind + "_hit",
            cancelled_q32=loss,
            damage_q32=0,
            **entry,
        )

    def attack_ratio(self, key):
        ratio = self.energy.attack_ratio(key)
        if key in self.bosses:
            ratio += self.bosses[key].attack_ratio(self.b.frame)
        return ratio

    def block_free(self, key, frame):
        return key in self.thieves or key in self.bosses and self.bosses[key].resting(frame)

    def defense(self, uid, frame, base):
        if uid not in self.armor:
            return base
        unit = self.b.units.get(uid)
        gen = unit["placement"]["frame"] if unit else None
        return max(
            0, base + sum(amount for start, end, amount in self.armor[uid] if start == gen and frame < end)
        )

    def defense_on_impact(self, frame, source, uid, base):
        unit = self.b.units.get(uid)
        if source in self.bosses and unit:
            board = self.bosses[source].board
            end = frame + self.b.ticks(board["reduce_def.duration"])
            entry = (unit["placement"]["frame"], end, _raw_f32(board["reduce_def.def"]))
            self.armor.setdefault(uid, []).append(entry)
            self.b.log(
                "cliff_defense_down",
                frame,
                source=source,
                holder=uid,
                until=end,
                before_q32=base,
                after_q32=self.defense(uid, frame, base),
            )
        return self.defense(uid, frame, base)

    def stun(self, uid, frame, source, ticks):
        b = self.b
        unit = b.units[uid]
        if uid in b.world.cards and b.world.cards[uid]["panel_attributes"].get("stunImmune"):
            return
        unit["stun_until"] = max(unit.get("stun_until", 0), frame + ticks)
        # Keep already launched shots, DP and skill recovery. Only interrupt pending attacks.
        b.pending[:] = [p for p in b.pending if p.get("source") != uid]
        if unit.get("summoner"):
            unit["pending"] = None
        if uid == b.uid and hasattr(b, "windup"):
            b.windup = None
        if not unit.get("summoner") and uid not in getattr(b, "actors", {}) and not hasattr(b, "kaltons"):
            b.world.note_mount(uid, frame, UNHANDLED)
        b.log("cliff_stun", frame, source=source, holder=uid, until=unit["stun_until"])

    def try_charge(self, frame, key, state):
        charge = self.charges.get(key)
        if charge is None or frame < charge.ready:
            return False
        charge.release = frame + charge.release_delay
        charge.until = charge.release + charge.duration
        charge.ready = charge.until + charge.cooldown
        state.update(hold_until=charge.until, ready=charge.until)
        self.b.world.note_mount(key, frame, "egun_charge_on_ready_attack_first_interval_after_event")
        self.b.log(
            "egun_charge_start",
            frame,
            source=key,
            release_frame=charge.release,
            until=charge.until,
            ready=charge.ready,
        )
        return True

    def advance_charge(self, frame, key, charge):
        b, w = self.b, self.b.world
        state = w.incoming.enemies[key]
        prior = w.positions.get(frame - 1, {})
        if not b.alive(key) or key not in w.active.get(frame - 1, ()) or key not in prior:
            charge.release = charge.timer = None
            return
        if charge.release is not None:
            if (
                frame <= max(state.get("sleep_until", -1), state.get("fear_until", -1))
                or state["hold_until"] < charge.until
            ):
                charge.release = None
                charge.ready = frame + charge.cooldown
                state["ready"] = frame
                state["hold_until"] = max(
                    frame, state.get("sleep_until", -1) + 1, state.get("fear_until", -1) + 1
                )
                b.log("egun_charge_cancelled", frame, source=key, ready=charge.ready)
                return
            if frame == charge.release:
                charge.release = None
                charge.timer = RecoveryTimer(_raw_f32(charge.board["interval"]))
                b.log("egun_charge_apply", frame, source=key, until=charge.until)
            return
        if charge.timer.advance(b.step):
            targets = []
            for other in self.energy.cells:
                if (
                    other in w.active[frame - 1]
                    and b.alive(other)
                    and other in prior
                    and _within_steal_radius(prior[key], prior[other], charge.board["range_radius"])
                ):
                    targets.append(other)
                    self.energy.change(frame, other, charge.board["add_count"], key)
            b.log("egun_charge_pulse", frame, source=key, targets=targets)
        if frame >= charge.until:
            charge.timer = None
            b.log("egun_charge_end", frame, source=key)

    def objects(self, frame):
        self.field.periodic(frame)
        self.energy.start_frame(frame)
        for alias, clock in self.vents.items():
            if clock.advance(frame):
                self.b.log("heat_vent_start", frame, source=alias, until=frame + clock.end)
        for boss in self.bosses.values():
            boss.objects(frame, self.vents)
        for uid, entries in tuple(self.armor.items()):
            unit = self.b.units.get(uid)
            entries[:] = [r for r in entries if frame < r[1] and unit and unit["placement"]["frame"] == r[0]]
            if not entries:
                del self.armor[uid]
        for key, charge in self.charges.items():
            if charge.release is not None or charge.timer is not None:
                self.advance_charge(frame, key, charge)

    def speed_cap(self, key, frame, walk, ratio):
        slow = self.slow.get(key)
        if slow is None or frame > slow[0]:
            return None
        route = walk.route
        return movement_cap(
            move_attribute(route["base_move_speed"], ratio_delta=ratio + slow[1]),
            route["level_move_multiplier"],
        )

    def coroutines(self, frame):
        self.energy.coroutines(frame)
        self.field.aura(frame)
        for alias, clock in self.vents.items():
            pulse, ended = clock.channel(frame)
            if pulse:
                self.pulse(frame, alias, clock)
            if ended:
                self.b.log("heat_vent_end", frame, source=alias)

    def pulse(self, frame, alias, clock):
        b, w = self.b, self.b.world
        board = clock.board
        # Take the geometric snapshot once. A servant created by this very pulse is too late.
        foes = []
        allies = []
        for key, row in w.stats.items():
            if (
                key not in w.active[frame]
                or key not in w.positions[frame]
                or not b.alive(key)
                or key in getattr(w, "sleeping", ())
                or not w.selectable(key, frame)
            ):
                continue
            pos = w.positions[frame][key]
            contact = _pulse_contact(
                dict(
                    id=key,
                    row=pos[0],
                    col=pos[1],
                    radius=b.radii[key],
                    eligible=True,
                    ground=not row.get("airborne"),
                ),
                clock.cells,
                board,
            )
            if contact:
                foes.append(key)
        for uid, unit in b.units.items():
            p = unit["placement"]
            if unit["hp"] <= HP_EPSILON or p["frame"] >= frame:
                continue
            ground = w.scene.tile(p["row"], p["col"])["heightType"] == "LOWLAND"
            if _pulse_contact(
                dict(
                    id=uid,
                    side="ally",
                    row=p["row"],
                    col=p["col"],
                    radius=unit["radius"],
                    ground=ground,
                    eligible=True,
                ),
                clock.cells,
                board,
            ):
                allies.append(uid)
        b.log("heat_vent_pulse", frame, source=alias, targets=foes, holders=allies)
        for key in foes:
            if not b.alive(key):
                continue
            state = b.states[key]
            res = _raw_f32(w.stats[key]["res"]) + state.res_add
            packet = state.receive_ordinary(
                frame, source=alias, damage_type="arts", attack_q32=_raw_f32(board["value"]), mitigation_q32=res
            )
            damage = packet["damage_q32"]
            if key in self.bosses and damage > 0 and b.alive(key):
                self.bosses[key].vent(frame)
            b.log(
                "heat_vent_damage",
                frame,
                source=alias,
                target=key,
                damage_q32=damage,
                hp_after_q32=state.hp,
                resistance_q32=res,
            )
            if damage > 0 and hasattr(b, "after_ally_damage"):
                b.after_ally_damage(frame, key, damage)
            if not b.alive(key):
                continue
            life = int(board["buff_time"] * ONE)
            end = frame + (life + b.step - 1) // b.step
            through = max(end, self.slow.get(key, (frame,))[0])
            self.slow[key] = (through, board["move_speed"])
            if key not in b.walks:
                b.control(key, frame)
            b.log("heat_vent_slow", frame, source=alias, target=key, through=through, ratio=board["move_speed"])
            self.energy.change(frame, key, board["energy"], alias, phase="COROUTINES")
        for uid in allies:
            unit = b.units.get(uid)
            if not unit or unit["hp"] <= HP_EPSILON:
                continue
            packet = ordinary_arts_hit(
                attack_raw=_raw_f32(board["value"]),
                hp_raw=unit["hp"],
                resistance_raw=w.receiver.resistances[uid],
            )
            b.receive_packet(frame, uid, alias, packet, True, "heat_vent_ally_damage")
