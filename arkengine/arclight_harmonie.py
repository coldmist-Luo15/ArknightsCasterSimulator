"""和弦 S2 在弧光中与卡尔顿共用阻挡、索敌、回技和移动状态。"""
from .attack_range import cached_box_contact, range_cells
from .caster_cast import run_committed_cast
from .caster_model import _assets
from .caster_start import resolve_cast_start
from .fixed import ONE
from .harmonie_live import WaterAura
from .harmonie_water import WaterAttacks, _water_assets
from .marcil_deploy import _birth
from .mostima_aura import set_period
from .skill_recovery import _divide, deploy_skill
from .volley_damage import _raw_f32


class ArclightHarmonie(WaterAura):
    def __init__(self, battle, actor):
        self.b, self.actor = battle, actor
        self.card = actor.card
        self.ev = _assets(battle.tables, self.card)
        self.bb = {r["key"]: r["value"] for r in self.ev["skill_blackboard"]}
        self.pulse, self.charge_key = _water_assets(self.ev)
        self.view = "Back" if actor.direction == "UP" else "Front"
        tile = battle.tiles[actor.row, actor.col]
        self.place = dict(actor.place, tile_z=tile["position"]["z"] - tile["locate_height_offset"])
        self.cells = tuple(range_cells(self.card["base_range"], self.place, battle.rows, battle.cols))
        self.born = battle.frame + _birth(battle.tables, self.card, self.ev, self.view)["born_exit_update"]
        self.clock = run_committed_cast(battle.tables, self.ev, horizon=0, facing=self.view,
                                        direction=actor.direction)["natural_end"]
        self.gauge, _ = deploy_skill(battle.tables, self.card, battle.frame)
        self.step = self.gauge.step
        self.recovery = battle.frame + 1
        self.attach = self.finish = None
        self.wet, self.dots, self.noted = set(), {}, set()
        self.pending_events = []
        self.attacks = self.new_mode(self.born, 0, False)
        self.final_power = None

    def new_mode(self, frame, stored, active):
        return WaterAttacks(self.b.tables, self.card, self.ev, self.place, self.view, self.cells,
                            frame, stored, self.charge_key, self.pending_events, active=active,
                            speed=self.b.attack_speed(self.actor))

    def log(self, kind, frame, **fields):
        self.b.log(kind, operator_id=self.actor.uid, **fields)

    def alive(self, key):
        return key in self.b.live

    def visible_dot_tick(self, key, frame):
        return frame + int(self.b.live[key].birth < self.actor.deployed_frame)

    def move_multiplier(self, enemy):
        return 1. + self.bb["move_speed"] if enemy.id in self.wet else 1.

    def control(self, key, frame, ratio):
        self.b.trace_control(self.b.live[key])

    def note(self, key, rule):
        if (key, rule) not in self.noted:
            self.noted.add((key, rule))
            self.log("rule_applied", self.b.frame, target=key, rule=rule)

    def rows(self):
        result = {}
        searching = self.b.frame == self.attacks.search
        for key, enemy in tuple(self.b.live.items()):
            if enemy.cursor.hidden:
                continue
            # Keep receivers for committed shots outside the aura. Checking stealth
            # can establish a block, so only query it during a real range search.
            targetable = (self.actor.alive and (searching or self.attacks.active)
                          and cached_box_contact(enemy.row, enemy.col, enemy.radius, self.cells)
                          and self.b.targetable(self.actor, enemy))
            result[key] = dict(position=(enemy.row, enemy.col), prefab=enemy.prefab,
                               birth_frame=enemy.birth, airborne=enemy.airborne, radius=enemy.radius,
                               blocked=key in self.b.block_assignments, is_blocking=False,
                               targetable=targetable, receiver_mount_rule=lambda rule, k=key: self.note(k, rule))
        return result

    def damage(self, frame, key, power, kind, **details):
        enemy = self.b.live.get(key)
        if enemy is None:
            return
        if kind == "water_damage":
            self.b.arts(self.actor, enemy, power, kind=kind)
        else:
            attack = self.b.attack(self.actor) if self.actor.alive else self.final_power
            blocked = key in self.b.block_assignments
            scale = self.attacks.blocked_scale if blocked and self.actor.alive else ONE
            self.b.arts(self.actor, enemy, attack, scale_raw=scale, kind="harmonie_" + details["packet"] + "_hit")

    def advance_attacks(self, rows, *, move_flights=True):
        hp = {k: self.b.live[k].hp for k in rows}

        def apply(frame, key, power, kind, **details):
            self.damage(frame, key, power, kind, **details)
            hp[key] = self.b.live[key].hp if key in self.b.live else 0

        def pick(keys, frame):
            return min(keys, key=lambda k: self.b.live[k].priority())

        self.attacks.advance(self.b.frame, rows, hp, pick, apply, move_flights=move_flights)
        for event in self.pending_events:
            self.b.events.append(dict(event, operator_id=self.actor.uid))
        self.pending_events.clear()

    def objects(self):
        frame = self.b.frame
        if not self.actor.alive and not self.attacks.projectiles:
            return
        if self.actor.alive:
            stopped = frame < self.recovery
            state = self.gauge.state
            set_period(state, _divide(ONE, _raw_f32(self.b.sp_rate(self.actor))), stopped=stopped)
            state.advance(self.step, stopped=stopped)
            self.attacks.set_speed(frame, self.b.attack_speed(self.actor))
            if self.attacks.active:
                self.water(frame, self.rows())
        if (frame == self.attacks.search or self.attacks.projectiles
                or self.attacks.pending and frame == self.attacks.pending[0]):
            self.advance_attacks(self.rows())

    def coroutines(self):
        frame = self.b.frame
        if not self.actor.alive or frame not in (self.attach, self.finish):
            return
        active = frame == self.attach
        prior = self.attacks
        self.attacks = self.new_mode(frame, prior.stored, active)
        self.attacks.projectiles = prior.projectiles
        self.attacks.face_sign = prior.face_sign
        self.log("water_mode_start" if active else "restore_default_mode", frame,
                 stored=prior.stored, retained_projectiles=len(prior.projectiles))
        if prior.awake_until and frame < prior.awake_until:
            self.attacks.search = frame
            self.advance_attacks(self.rows(), move_flights=False)
        if not active:
            self.detach()

    def press(self):
        frame = self.b.frame
        if self.attach is not None:
            self.log("skill_rejected", frame, reason="skill_active")
            return
        awake = self.attacks.awake_until is not None and frame < self.attacks.awake_until
        owner = "born" if frame < self.born else "attack" if awake else "idle"
        state = self.gauge.state
        cast = resolve_cast_start(self.b.tables, self.ev, frame=frame, sp=state.points,
                                  direction=self.actor.direction, facing=self.view, phase="after_tick",
                                  owner_state=owner)
        if cast["cast_frame"] is None:
            self.log("skill_rejected", frame, reason=cast["status"])
            return
        state.points = cast["sp_after"]
        self.attach = cast["spell_frame"]
        self.finish = cast["cast_frame"] + self.clock["end"]
        self.recovery = cast["cast_frame"] + self.clock["first_recovery_tick"]
        self.b.skill_started(self.actor, cast["cast_frame"])
        self.log("skill_pressed", frame, skill=2, mode_frame=self.attach, end_frame=self.finish)

    def detach(self):
        if self.attach is not None:
            self.log("water_auras_detached", self.b.frame, owners_losing_water=sorted(self.wet))
        self.wet.clear()
        self.dots.clear()
        self.attach = self.finish = None

    def close(self):
        self.final_power = self.b.attack(self.actor)
        self.attacks.pending = self.attacks.search = None
        self.detach()
