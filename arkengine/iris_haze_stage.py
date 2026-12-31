"""爱丽丝的储能与醒转、夜烟的攻击切态，共用普通关卡的受击者和战斗时钟。"""

from .animated_attack_clock import (
    AnimatedAttackClock, attack_interval, baked_attack_timing, projectile_timing, timed_attack, timing_from_release,
)
from .attack_range import range_cells
from .baked_mount import single
from .caster_cast import run_committed_cast
from .caster_equipment_traits import _trait_values
from .caster_first_spell import _selected_clip
from .caster_prefabs import caster_prefab_evidence
from .caster_start import resolve_cast_start
from .elemental_casters import _board
from .elemental_projectiles import ranged_shot_release
from .fixed import ONE, mul
from .marcil_deploy import _birth
from .module_effects import trait_board
from .morphs_dreams import innate_dream_resistance
from .mystic_cycle import baked_key_sample
from .mystic_timing import fixed_wait_frames
from .skill_recovery import _divide, deploy_skill
from .volley_damage import _raw_f32


def component(prefab, path, script):
    entry, = (c["fields"] for c in prefab["components"] if c["path"] == path and c["script"] == script)
    return entry


class Caster:
    def __init__(self, battle, card):
        self.b, self.card = battle, card
        self.uid = card["operator_id"]
        self.ev = caster_prefab_evidence(battle.tables, self.uid, card["skill"], skill_level=card["skill_level"],
                                         module_id=card["module"], module_level=card["module_level"])
        self.bb = {r["key"]: r["value"] for r in card["skill_row"]["blackboard"]}
        self.panel = card["panel_attributes"]
        self.base_power = _raw_f32(self.panel["atk"])
        self.generation = self.sp = None

    def attack_power(self):
        skill = _raw_f32(self.bb["atk"]) if getattr(self, "active", False) else 0
        return mul(self.base_power, ONE + getattr(self.b, "flame_bonus", 0) + skill)

    @property
    def power(self):
        return self.attack_power()

    def leave(self):
        self.generation = None

    def advance(self, frame):
        if self.generation is not None:
            self.sp.advance(self.b.step, stopped=frame < self.recover)
            self.tick(frame)

    def deploy(self, frame, place):
        b = self.b
        tile = b.world.tiles[place["row"], place["col"]]
        self.begin_deployment(frame, dict(place, tile_z=tile["position"]["z"]-tile["locate_height_offset"]),
                              b.scene["rows"], b.scene["cols"])

    def begin_deployment(self, frame, place, rows, cols):
        self.place = place
        self.view = "Back" if place["direction"] == "UP" else "Front"
        self.sign = -1 if place["direction"] == "LEFT" else 1
        self.cells = range_cells(self.card["base_range"], place, rows, cols)
        self.generation = frame
        self.gauge, _ = deploy_skill(self.b.tables, self.card, frame)
        self.sp = self.gauge.state
        self.ready = frame + _birth(self.b.tables, self.card, self.ev, self.view)["born_exit_update"] + 1
        self.search = self.ready
        self.attack_end = -1
        self.clock = self.cast_clock()
        self.spell = self.end = self.recover = -1

    def cast_clock(self):
        return run_committed_cast(self.b.tables, self.ev, horizon=0, facing=self.view,
                                  direction=self.place["direction"])["natural_end"]

    def log(self, frame, kind, **data):
        self.b.log(kind, frame, source=self.uid, **data)

    def change_max_hp(self, maximum):
        unit = self.b.units[self.uid]
        if unit["hp"] == unit["maximum"]:
            unit["hp"] = maximum
        else:
            unit["hp"] = _divide(mul(unit["hp"], maximum), unit["maximum"])
        unit["maximum"] = maximum
        if self.b.world.incoming:
            self.b.world.incoming.units[self.uid]["hp"] = unit["hp"]
        if self.uid == self.b.uid:
            self.b.world.hp = unit["hp"]
        return unit["hp"]

    def targets(self, frame):
        if getattr(self.b,"units",{}).get(self.uid,{}).get("stun_until",0)>frame:
            return {}
        rows = self.b.pool(frame, self.cells, observer_born=self.generation)
        return {r["id"]: r for r in rows if r["id"] not in self.b.world.sleeping}

    def aim(self, row):
        if row["col"] != self.place["col"]:
            self.sign = 1 if row["col"] > self.place["col"] else -1

    def shot(self, frame, release, row, projectile, clock, packet):
        self.b.pending.append(dict(source=self.uid, generation=self.generation, placement=self.place,
                                   view=self.view, sign=self.sign, target=row["id"], projectile=projectile,
                                   clock=clock, attack_frame=frame, release_frame=release, packet=packet,
                                   power=self.power))

    def cast(self, frame, action, *, has_target=True):
        if frame < self.end:
            self.log(frame, "skill_while_active", sp=self.sp.points)
            return None
        state = "born" if frame < self.ready-1 else "attack" if frame < self.attack_end else "idle"
        cast = resolve_cast_start(self.b.tables, self.ev, frame=frame, phase=action.get("phase","after_tick"),
                                  facing=self.view, direction=self.place["direction"], sp=self.sp.points,
                                  owner_state=state, triggerable=has_target)
        for event in cast["events"]:
            if event["frame"] <= frame and event["kind"] not in ("projectile_release", "active_buff_spell"):
                self.b.events.append(dict(event, source=self.uid))
        if cast["cast_frame"] is None:
            self.log(frame, "skill_rejected", reason=cast["status"] if has_target else "no_sleep_target", sp=self.sp.points)
            return None
        if getattr(self.b, "shared_board", None):
            self.b.shared_board.skill_started(self.b.shared_board.allies[self.uid], cast["cast_frame"])
        self.sp.points = cast["sp_after"]
        self.spell = cast["spell_frame"]
        if self.spell is None:
            self.spell = cast["cast_frame"]+self.clock["spell_frame"]-int(action.get("phase","after_tick") != "after_tick")
        # The first coroutine drains on the submit frame for INPUT, on the following tick for after_tick.
        offset = self.spell - self.clock["spell_frame"]
        self.end = offset + self.clock["end"]
        self.recover = offset + self.clock["first_recovery_tick"]
        return cast


def iris_wake_radius(ev, attack):
    """Bind the sleep projectile to the immediate, zero-delay stop collider it emits on finish."""
    missiles = ev["projectiles"][attack["_projectileKey"]]
    controller = component(missiles.get("logic") or missiles["base"], "", "SimpleProjectile")["_actionController"]
    buff, = (p for p in controller["_extraBuffsInTheEnd"] if p["buffKey"] == "iris_s_2[sleep]")
    event = ev["templates"][buff["templateKey"]]["eventToActions"]["ON_BUFF_FINISH"][-1]
    if ("+EmitProjectile," not in event["$type"] or event["_ev"] != "ON_HIT_OBJECT"
            or not event["_forceDealHitTarget"] or event["_projectileKey"]
            or buff["attributes"]["abnormalCombos"] not in ([0], ["SLEEPING"])):
        raise ValueError("爱丽丝睡眠结束时的发射条件不符")
    key, = (r["valueStr"] for r in buff["blackboard"] if r["key"] == "projectile")
    shot = ev["projectiles"][key]["base"]
    move = component(shot, "", "AttachToTarget")
    hit = component(shot, "", "HitBehaviour")
    body = component(shot, "", "SimpleProjectile")
    if (body["_randomDelayToBorn"] or not move["_immediatelyReach"] or move["_delayToStart"]
            or move["_delayTime"] or move["_extraDelayTime"] or not move["_stopIfTargetDead"]
            or not hit["_onlyCheckHitWhenStop"] or hit["_onlyCheckHitWhenReachTarget"]):
        raise ValueError("爱丽丝醒转弹体已不满足即时停弹条件")
    return component(shot, "", "CircleCollider2D")["m_Radius"]


class Iris(Caster):
    @property
    def stored_energy(self):
        return self.stored

    def __init__(self, battle, card):
        super().__init__(battle, card)
        char = self.ev["character"]
        self.attack = component(char, "Modes/Default/Body/Attack", "MultiChargeRangedAttack")
        self.charge = component(char, "Trait/ChargeAttack", "ChargeRangedAttack")
        self.skill = component(self.ev["skill"], "", "RangedAttack")
        unit = battle.tables.read("excel/character_table.json")[self.uid]
        self.capacity = int(trait_board(unit, card["module_phase"] or {}, card)["times"])
        self.stored_scale = _raw_f32(_board(card, 0, "1").get("atk_scale", 1))
        self.burst_scale = _raw_f32(self.bb["atk_scale"])
        self.radius = iris_wake_radius(self.ev, self.skill)
        self.immune = {k for k, row in battle.world.stats.items() if innate_dream_resistance(
            battle.tables, battle.world.scene.enemies[row["enemy_key"]], row["prefab"])[0]}
        self.dreams = {}

    @property
    def stored_power(self):
        return mul(self.power, self.stored_scale)

    @property
    def burst_power(self):
        return mul(self.power, self.burst_scale)

    def deploy(self, frame, place):
        super().deploy(frame, place)
        self.stored, self.charge_at = 0, None
        base, speed = self.panel["baseAttackTime"], self.panel["attackSpeed"]
        period = attack_interval(base, speed)
        self.charge_timing = timed_attack(self.b.tables, self.ev, self.view, self.attack["_chargeAnimKey"],
                                           base, speed, self.b.step)
        self.normal = ranged_shot_release(self.b.tables, self.ev, self.attack, attack_frame=0,
                                          attack_interval=period/ONE, facing=self.view)
        self.normal_timing = projectile_timing(self.normal, period, self.b.step)

    def can_sleep(self, key, frame):
        return (key not in self.immune and "SLEEP_IMMUNE" not in self.b.world.wave.flags.at(key, frame)
                and key not in self.b.world.sleeping
                and not (hasattr(self.b, "dreams") and key in self.b.dreams.active))

    def button(self, frame, action):
        rows = self.targets(frame)
        keys = [key for key in rows if self.can_sleep(key, frame)]
        cast = self.cast(frame, action, has_target=bool(keys))
        if cast is None:
            return
        keys = self.b.world.wave.attack_order(keys, frame, observer_born=self.generation)[:int(self.bb["max_target"])]
        self.aim(rows[keys[0]])
        self.b.cancel_pending(self.uid)
        self.attack_end = -1
        self.charge_at = None
        self.search = max(self.search, self.end+1)
        self.log(frame, "iris_sleep_targets", targets=keys, stored=self.stored)
        for key in keys:
            self.shot(frame, self.spell, rows[key], self.skill["_projectileKey"], cast["ability_clock"], "sleep")

    def tick(self, frame):
        if frame == self.end:
            self.log(frame, "iris_cast_end", first_recovery_tick=self.recover)
        if getattr(self.b,"units",{}).get(self.uid,{}).get("stun_until",0)>frame:
            self.charge_at = None
            return
        if self.charge_at == frame:
            self.stored += 1
            self.charge_at = None
            self.log(frame, "stored", energy=self.stored)
        if frame < self.search:
            return
        rows = self.targets(frame)
        if rows:
            key = self.b.world.wave.attack_order(list(rows), frame, observer_born=self.generation)[0]
            self.aim(rows[key])
            self.shot(frame, frame+self.normal["release_frame"], rows[key], self.attack["_projectileKey"],
                      self.normal["clock"], "primary")
            self.attack_end = frame+self.normal_timing.end_delay
            self.search = frame+self.normal_timing.repeat_frames(self.b.step)
            self.log(frame, "attack_start", target=key)
        elif self.stored < self.capacity:
            self.charge_at = frame+self.charge_timing.hit_delay
            self.attack_end = frame+self.charge_timing.end_delay
            self.search = frame+self.charge_timing.repeat_frames(self.b.step)
            self.log(frame, "charge_start", energy=self.stored)
        else:
            self.search = frame+3

    def hit(self, frame, key, shot):
        b = self.b
        if shot["packet"] != "sleep":
            b.magic(frame, self.uid, key, shot["power"], "projectile_hit", packet=shot["packet"])
            return
        if not self.can_sleep(key, frame):
            return
        duration = mul(_raw_f32(self.bb["sleep"]), _raw_f32(b.resistance(key, frame)))
        end = frame + (duration+b.step-1)//b.step
        self.dreams[key] = end, shot["generation"]
        b.sleep(frame, key, end)
        self.log(frame, "iris_sleep", target=key, until=end)

    def wake(self, frame, key, center):
        b = self.b
        self.log(frame, "iris_wake_burst", target=key, radius=self.radius)
        for target, pos in b.world.positions[frame].items():
            if target not in b.world.active[frame] or not b.alive(target) or target in b.world.sleeping:
                continue
            flags = b.world.wave.flags.at(target, frame)
            if flags.intersection(("INVINCIBLE", "TARGET_FREE", "DISAPPEARED", "TOWER_TARGET_FREE")):
                continue
            if (pos[0]-center[0])**2 + (pos[1]-center[1])**2 <= (self.radius+b.radii[target])**2:
                b.magic(frame, self.uid, target, self.burst_power, "iris_wake_hit", center=key)


class Haze(Caster):
    def __init__(self, battle, card):
        super().__init__(battle, card)
        self.talent = _board(card, 0, "1")
        self.penetration = _raw_f32(_trait_values(card).get("magic_resist_penetrate_fixed", 0))
        self.attacks = {}
        self.animations = {}
        char = self.ev["character"]
        for active, mode in ((False, "Default"), (True, "S2")):
            path = f"Modes/{mode}/Body/Attack"
            self.attacks[active] = component(char, path, "RangedAttack")
            self.animations[active] = component(char, path, "ThreePartOneshotAnimation")
        self.timing = {}

    def begin_deployment(self, frame, place, rows, cols):
        super().begin_deployment(frame, place, rows, cols)
        self.active = self.sequence = False
        self.timer = AnimatedAttackClock(self.gauge.step)

    def button(self, frame, action):
        cast = self.cast(frame, action)
        if cast and self.spell == frame:
            self.change_mode(frame, True)
        return cast

    def change_mode(self, frame, active):
        maximum = _raw_f32(self.panel["maxHp"])
        if active:
            maximum = mul(maximum, ONE+_raw_f32(self.bb["max_hp"]))
        hp = self.change_max_hp(maximum)
        self.active = active
        self.log(frame, "haze_skill_start" if active else "haze_skill_end", max_hp_q32=maximum,
                 source_hp_q32=hp, attack_q32=self.power, attack_speed=self.speed())

    def speed(self):
        return self.panel["attackSpeed"] + (self.bb["attack_speed"] if self.active else 0)

    def attack_timing(self, period, first):
        key = self.view, self.active, first, period
        if key not in self.timing:
            anim = self.animations[self.active]
            action = anim["_oneshotAnim"]
            loop, _ = _selected_clip(self.b.tables, self.ev, action, self.view)
            begin, _ = _selected_clip(self.b.tables, self.ev, anim["_beginAnim"], self.view)
            hit_key, = (e["seconds"] for e in loop["events"] if e["name"] == "OnAttack")
            lead = begin["duration"] if first else 0
            timing, speed = baked_attack_timing(period, self.gauge.step, lead+loop["duration"], lead+hit_key,
                                                 anim["_maxAnimScale"])
            if lead:
                # The begin coroutine waits in fixed updates. The baked clock restarts for Attack_Loop.
                lead_ticks = fixed_wait_frames(single(single(lead/speed)/self.b.dt))
                loop_ticks, _ = baked_key_sample(hit_key, speed, self.b.dt)
                timing = timing_from_release(period, self.gauge.step, lead_ticks+loop_ticks, timing.cast_duration/ONE)
            self.timing[key] = timing, dict(action=action, first_key_seconds=hit_key, playback_speed=speed)
        return self.timing[key]

    def attack_target(self, frame):
        rows = self.targets(frame)
        if rows:
            key = self.b.world.wave.attack_order(list(rows), frame, observer_born=self.generation)[0]
            return rows[key]

    def tick(self, frame):
        if frame == self.spell and not self.active:
            self.change_mode(frame, True)
        elif frame == self.end and self.active:
            self.change_mode(frame, False)
        if frame < self.search:
            return
        period = attack_interval(self.panel["baseAttackTime"], self.speed())
        if self.timer.cooldown is not None:
            ready = self.timer.ready_in_objects(frame, period)
            if not self.timer.finish_in_coroutines(frame) and not ready:
                return
        row = self.attack_target(frame)
        if row is None:
            self.sequence = False
            self.search = frame+3
            return
        self.aim(row)
        timing, clock = self.attack_timing(period, not self.sequence)
        release = self.timer.start(frame, timing)
        self.attack_end = frame+timing.end_delay
        self.shot(frame, release, row, self.attacks[self.active]["_projectileKey"], clock, "ordinary")
        self.log(frame, "attack_start", target=row["id"], skill_active=self.active, first_attack=not self.sequence,
                 release_frame=release)
        self.sequence = True

    def apply_mark(self, frame, key, state):
        if self.talent:
            duration = _raw_f32(self.talent["duration"])
            # ActionController.OnHitTarget applies AbilityAttachment before the projectile's damage actions.
            state.apply_resistance_mark(frame, self.uid, ONE+_raw_f32(self.talent["magic_resistance"]),
                                        duration, "haze_res_restored")
            self.log(frame, "haze_res_down", target=key, until=frame+(duration+self.gauge.step-1)//self.gauge.step,
                     res_delta=self.talent["magic_resistance"])

    def hit(self, frame, key, shot):
        live = self.generation == shot["generation"]
        if live:
            self.apply_mark(frame, key, self.b.states[key])
        power = self.power if live else shot["power"]
        self.b.magic(frame, self.uid, key, power, "projectile_hit", penetration=self.penetration if live else 0)
