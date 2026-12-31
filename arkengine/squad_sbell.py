"""圣聆初雪在普通编队中沿用单人技能时钟，共用敌人、移动路线和伤害接收器。"""

from copy import copy
from types import SimpleNamespace

from .caster_prefabs import caster_prefab_evidence
from .damage import HP_EPSILON
from .phalanx_skills import SNOW, _aura_scale
from .sbell_live import FrozenSnowGoals, SbellSnowWave
from .sbell_stage import SnowCaster, snow_terrain
from .volley_damage import _raw_f32


class _SnowField(SbellSnowWave):
    def __init__(self, arena, battle, wave):
        super().__init__(battle, wave, set(), arena.events, [])
        self.b = arena.b
        self.incoming = self.b.world.incoming
        self.status_spans = self.b.request.get("enemy_status_resistance", ())
        self.routes = self.b.walks
        self.detours = set()
        if self.incoming:
            self.incoming.snow_control = self

    def route(self, key, frame):
        self.b.control(key, frame)
        return self.routes.get(key)

    def set_frozen(self, key, frame, until):
        super().set_frozen(key, frame, until)
        self.b.states[key].freeze_resistance = self.frozen_res

    def advance_status(self, frame):
        if self.status_spans or self.b.request.get("enemy_target_flags"):
            self.advance_resistance(frame)
        for key, until in tuple(self.frozen.items()):
            if frame >= until:
                self.b.states[key].freeze_resistance = 0
                self.wave.attrs[key]["resistance_q32"] = self.resistances[key]
                del self.frozen[key]

    def moving(self, key):
        return key in self.attracted or key in self.motions

    def motion(self, key, route, frame):
        if not self.moving(key) and key not in self.detours:
            return None
        forced, goal, fell = self.displacement(key, route, frame)
        if fell:
            self.b.states[key].hp = 0
            self.contacts.pop(key, None)
            self.attracted.pop(key, None)
            self.detours.discard(key)
            return None
        # A displaced unit may have to walk around a wall to regain its authored route.
        self.detours.add(key)
        nav = self.get_navigation() if self.wave.attrs[key]["ground"] else None
        return dict(temporary_goal=goal, forced_position=forced, navigation=nav)

    def apply_contact(self, key, cell, packet, members):
        if "hp_after_q32" not in packet:
            return super().apply_contact(key, cell, packet, members)
        contact = self.contacts[key]
        caster = self.caster
        if packet["kind"] == "snow_entry_arts":
            scale = contact.talent[contact.rules["enter_scale"]]
        else:
            scale = contact.skill[contact.rules["dot_scale"]]
        caster.deal(key, scale, packet["kind"], members or (), tile=cell)
        if self.wave.attrs[key]["hp_q32"] <= HP_EPSILON:
            self.contacts.pop(key, None)


class _Goals(FrozenSnowGoals):
    """蓝门上的冰封目标与干员、卡尔顿共用阻挡登记和敌方攻击。"""

    def __init__(self, live, world):
        super().__init__(live)
        self.world = world
        self.b = live.b

    def create(self, frame, row):
        super().create(frame, row)
        tile = row["row"], row["col"]
        state = self.tokens[tile]
        holder = state.get("holder", f"frozen_goal_{tile[0]}_{tile[1]}")
        self.holders[holder] = tile
        b = self.b
        b.blockers[holder] = state["search"]
        state["search"].holder = holder
        b.units[holder] = dict(
            summoner=SNOW,
            placement=dict(frame=frame, row=tile[0], col=tile[1]),
            maximum=state["hp"],
            hp=state["hp"],
            healable=False,
            radius=self.world.incoming.units[holder]["radius"] if self.world.incoming else 0,
        )
        self.world.defenses[holder] = state["defense"]
        self.world.resistances[holder] = state["res"]
        if not hasattr(b, "taunts"):
            b.taunts = {}
        if b.necras:
            b.necras.entity_order.append((holder, frame))
        b.taunts[holder] = -1
        b.log("frozen_goal_created", frame, operator_id=SNOW, holder=holder, tile=tile, hp_q32=state["hp"])

    def remove(self, tile, frame, cause):
        b = self.b
        holder = self.tokens[tile].get("holder", f"frozen_goal_{tile[0]}_{tile[1]}")
        search = b.blockers.pop(holder)
        for key in tuple(search.manager.blocked):
            b.melee_clocks.pop((holder, key), None)
            b.world.stats[key]["blocked"] = False
        super().remove(tile, frame, cause)
        self.holders.pop(holder, None)
        if b.necras:
            b.necras.recycle_at[frame+b.necras.recycle_delay].append((holder, b.units[holder]["placement"]["frame"]))
        b.units.pop(holder, None)
        b.taunts.pop(holder, None)
        self.world.defenses.pop(holder, None)
        self.world.resistances.pop(holder, None)

    def receive(self, frame, holder, source, loss):
        tile = self.holders[holder]
        after = max(0, self.tokens[tile]["hp"] - loss)
        if after <= HP_EPSILON:
            after = 0
        self.b.units[holder]["hp"] = after
        self.damaged(tile, source, frame, after, loss)
        return loss, after


class SquadSnow(SnowCaster):
    def __init__(self, arena, actor):
        self.arena, self.actor = arena, actor
        b = arena.b
        card = actor.card
        ev = caster_prefab_evidence(
            arena.tables,
            SNOW,
            card["skill"],
            skill_level=card["skill_level"],
            module_id=card["module"],
            module_level=card["module_level"],
        )
        battle = SimpleNamespace(tables=arena.tables, scene=arena.scene, card=card, evidence=ev)
        # Local range, observer frame and contact attributes. Positions and activity
        # always point at the ongoing battle, including teleports and blocked enemies.
        world = copy(b.world.receiver)
        world.events = arena.events
        wave = world.wave = copy(b.world.wave)
        wave.start = actor.deployed_frame
        wave.attrs = {k: dict(a) for k, a in wave.attrs.items()}
        live = b.snow_motion
        if live is None:
            b.snow_motion = live = _SnowField(arena, battle, wave)
        else:
            live.wave = wave
        live.caster = self
        goals = _Goals(live, world)
        super().__init__(battle, world, live, goals, arena.rng, *snow_terrain(arena.scene), actor.place)
        b.resolve_hp[SNOW] = self.receive
        self.defenses(arena.frame)
        self.log(arena.frame, "snow_field_created", tiles=len(self.snow), skill=self.slot)

    def log(self, frame, kind, **details):
        if kind == "skill_cast":
            self.arena.skill_started(self.actor, frame)
        details.setdefault("operator_id", SNOW)
        super().log(frame, kind, **details)

    def refresh(self):
        b = self.arena.b
        for key in self.wave.active[self.arena.frame]:
            state = b.states[key]
            a = self.wave.attrs[key]
            a["hp_q32"] = state.hp
            a["eligible"] = key not in b.world.sleeping and not b.invincible(key, self.arena.frame)

    def receive(self, frame, source, hp, loss, meta):
        if loss <= 0 or not self.alive:
            return hp
        self.refresh()
        after, result = self.blessing_result(frame, source, hp, loss, meta)
        self.blessing_status(frame, result)
        return after

    def deal(self, key, scale, kind, members, **data):
        target = self.arena.targets_by_key[key]
        active = self.active and self.slot == 3
        atk = self.arena.attack(self.actor, self.board.get("atk", 0) if active else 0)
        pen = _raw_f32(self.board.get("magic_resist_penetrate_fixed", 0)) if active else 0
        dealt = self.arena.arts(
            self.actor,
            target,
            atk,
            pen_raw=pen,
            scale_raw=_raw_f32(scale),
            kind=kind,
            output_raw=_aura_scale(self.card, len(members)),
            aura_members=members,
            **data,
        )
        self.wave.attrs[key]["hp_q32"] = self.arena.b.states[key].hp
        return dealt

    def resolve_area(self, frame, data, aura):
        scale = self.board["atk_scale" if self.slot == 1 else f"attack@atk_scale_s{self.slot}"]
        for key, hit in data["hits"].items():
            dealt = self.deal(key, scale, "sbell_area_arts", aura)
            if dealt and self.slot == 1 and self.arena.b.alive(key):
                self.apply_status(frame, key, hit)

    def press(self, phase="after_tick"):
        frame = self.arena.frame
        first = len(self.events)
        super().press(frame, phase)
        event = next(e for e in self.events[first:] if e["kind"] == "skill_button")
        reason = event.get("outcome")
        if reason not in (None, "discarded"):
            self.log(frame, "skill_rejected", reason=reason, skill=self.slot)
        else:
            self.log(frame, "skill_pressed", skill=self.slot, sp=event["sp"])

    def objects(self):
        self.refresh()
        self.tick(self.arena.frame)

    def coroutines(self):
        pass

    def close(self):
        self.alive = self.active = False
        self.arena.b.resolve_hp.pop(SNOW, None)
        self.snow.clear()
        self.live.contacts.clear()
        self.live.ineligible.clear()
        self.live.caster = None
        for tile in tuple(self.goals.tokens):
            self.goals.remove(tile, self.arena.frame, "caster_left")
