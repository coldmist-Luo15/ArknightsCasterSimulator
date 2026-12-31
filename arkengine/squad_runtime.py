"""Run shared caster handlers on the ordinary stage's actual board and input clock."""

from collections.abc import Mapping
from math import floor

from .arclight_gallus import ArclightGallus
from .area_caster_skills import APHRIS
from .attack_range import cached_box_contact
from .caster_catalog import GALLUS
from .caster_drone_chain_mystic import GG, LAPPLAND
from .ceobe_live import CeobeRoots
from .elemental_casters import NYMPH
from .fixed import ONE, mul
from .harmonie_motion import BlockingMotion
from .hoolheyak_effects import LevitationField
from .nightmare_effects import RuptureField
from .passenger_live import ChainSlows
from .recal_aphris import AphrisCombat
from .recal_durin import DurinCombat
from .recal_goldenglow import GoldenglowCombat
from .recal_lappland import LapplandCombat
from .recal_logos import LOGOS, LogosCombat
from .recal_nymph import NymphCombat
from .recal_wolves import WolfCombat
from .squad_ebenholz import EBENHOLZ, SquadEbenholz
from .squad_ifrit import IFRIT, IfritEffects, SquadIfrit
from .squad_lin import LIN, SquadLin
from .squad_mantra import MANTRA, PalsyDecay, SquadMantra
from .squad_marcil import MARCIL, SquadMarcille
from .squad_mostima import MOSTIMA, SquadMostima, TimeField
from .squad_necras import SquadNecras
from .squad_qanik import SquadQanik
from .squad_blaze import SquadBlaze
from .squad_dusk import SquadDusk
from .squad_ranged import (
    RangedMember,
    SquadCarnelian,
    SquadCeobe,
    SquadHarmonie,
    SquadHoolheyak,
    SquadNightmare,
    SquadPassenger,
)
from .squad_sbell import SNOW, SquadSnow
from .squad_veen import SquadVeen
from .volley_damage import _raw_f32

DURIN = "char_501_durin"

HANDLERS = {
    **{(SquadDusk.uid, n): SquadDusk for n in (1, 2, 3)},
    **{(SquadBlaze.uid, n): SquadBlaze for n in (1, 2, 3)},
    **{(SquadVeen.uid, n): SquadVeen for n in (1, 2, 3)},
    (SquadQanik.uid, 2): SquadQanik,
    **{(SquadNecras.uid, n): SquadNecras for n in (1, 2, 3)},
    **{(SquadCarnelian.uid, n): SquadCarnelian for n in (1, 2, 3)},
    **{(SquadHarmonie.uid,n): SquadHarmonie for n in (1,2)},
    **{(SquadPassenger.uid,n): SquadPassenger for n in (2,3)},
    **{(SquadNightmare.uid, n): SquadNightmare for n in (1,2)},
    **{(SquadHoolheyak.uid, n): SquadHoolheyak for n in (2, 3)},
    **{(SquadCeobe.uid, n): SquadCeobe for n in (1, 2, 3)},
    **{(MARCIL, n): SquadMarcille for n in (1, 2, 3)},
    **{(IFRIT, n): SquadIfrit for n in (2, 3)},
    **{(MANTRA, n): SquadMantra for n in (2, 3)},
    **{(SNOW, n): SquadSnow for n in (1, 2, 3)},
    **{(LIN, n): SquadLin for n in (1, 2, 3)},
    (EBENHOLZ, 3): SquadEbenholz,
    (DURIN, None): DurinCombat,
    (GALLUS, None): ArclightGallus,
    **{(MOSTIMA, n): SquadMostima for n in SquadMostima.slots},
    **{(NYMPH, n): NymphCombat for n in (1, 2, 3)},
    (LAPPLAND, 1): LapplandCombat,
    (LAPPLAND, 2): LapplandCombat,
    (LAPPLAND, 3): WolfCombat,
    (LOGOS, 1): LogosCombat,
    (LOGOS, 2): LogosCombat,
    (LOGOS, 3): LogosCombat,
    (APHRIS, 1): AphrisCombat,
    (APHRIS, 2): AphrisCombat,
    (APHRIS, 3): AphrisCombat,
    **{(GG, n): GoldenglowCombat for n in (1, 2, 3)},
}


class Target:
    """A retained projectile follows an instance, never a copied position or HP bar."""

    def __init__(self, battle, key):
        self.b = battle
        self.id = key
        self.radius = battle.radii[key]
        attrs = battle.world.stats[key]
        self.key = attrs["enemy_key"]
        self.level = attrs["level"]
        self.prefab = attrs["prefab"]
        self.res = attrs["res"]
        self.raw_airborne = attrs.get("airborne", False)
        self.order = battle.world.births[key]["order"]
        self.slow_until = self.stun_until = 0
        self.slow_ratio = 0

    @property
    def alive(self):
        return self.b.alive(self.id) and self.id in self.b.world.active[self.b.frame]

    @property
    def hp(self):
        return self.b.states[self.id].hp

    @property
    def position(self):
        return self.b.world.positions[self.b.frame][self.id]

    @property
    def previous(self):
        return self.b.world.positions.get(self.b.frame - 1, {}).get(self.id)

    def priority(self):
        w=self.b.world
        keys=w.wave.attack_order([k for k in w.active[self.b.frame] if self.b.alive(k)],self.b.frame)
        return keys.index(self.id) if self.id in keys else len(keys)

    @property
    def silence(self):
        return self.b.states[self.id].silence

    @property
    def hp_locked(self):
        return self.b.invincible(self.id, self.b.frame)

    @property
    def airborne(self):
        return self.raw_airborne or self.b.states[self.id].airborne

    def attr(self, name):
        if name == "massLevel":
            return self.b.shared_board.mass(self.id)
        return self.b.world.scene.enemies[self.key]["attributes"][name]["m_value"]

    @property
    def tile_z(self):
        tile = self.b.world.tiles.get((floor(self.row + 0.5), floor(self.col + 0.5)))
        return tile["position"]["z"] - tile["locate_height_offset"] if tile else 0

    @property
    def cursor(self):
        return self

    @property
    def hidden(self):
        return (
            not self.alive
            or not self.b.world.selectable(self.id, self.b.frame)
            or self.id in self.b.world.sleeping
        )

    @property
    def row(self):
        return self.b.world.positions[self.b.frame][self.id][0]

    @property
    def col(self):
        return self.b.world.positions[self.b.frame][self.id][1]


class LiveTargets(Mapping):
    """Look up attached drones' targets without scanning future waves at every tick."""

    def __init__(self, board):
        self.board = board

    def __getitem__(self, key):
        target = self.board.targets_by_key[key]
        if not target.alive:
            raise KeyError(key)
        return target

    def __iter__(self):
        b = self.board.b
        return (k for k in self.board.targets_by_key if k in b.world.active[b.frame] and b.alive(k))

    def __len__(self):
        return sum(1 for _ in self)


class Ally:
    def __init__(self, board, uid, card):
        self.arena = board
        self.uid = self.key = uid
        self.card = card
        self.handler = None

    @property
    def alive(self):
        return self.uid in self.arena.b.orders.placed

    @property
    def place(self):
        b = self.arena.b
        entry = b.orders.placed[self.uid]
        if getattr(self, "_entry", None) is not entry:
            tile = b.world.tiles[entry["row"], entry["col"]]
            self._entry = entry
            self._place = dict(entry, tile_z=tile["position"]["z"] - tile["locate_height_offset"])
        return self._place

    row = property(lambda self: self.place["row"])
    col = property(lambda self: self.place["col"])
    direction = property(lambda self: self.place["direction"])
    deployed_frame = property(lambda self: self.place["frame"])


class SquadBoard:
    def __init__(self, battle):
        self.b = battle
        self.tables = battle.tables
        self.events = battle.events
        self.scene = battle.world.scene
        self.dt = battle.dt
        self.rng = battle.rng
        self.rows, self.cols = battle.scene["rows"], battle.scene["cols"]
        self.detached = []
        self.ground_summons, self.ground_serial = {}, {}
        self.late_events = {}
        self.harmonie_motion = BlockingMotion(battle) if SquadHarmonie.uid in battle.world.cards else None
        self.chain_slows = ChainSlows(self.tables) if SquadPassenger.uid in battle.world.cards else None
        self.mana_history = []
        self.carnelian_controls = {}
        self.binds = CeobeRoots(battle) if SquadCeobe.uid in battle.world.cards else None
        self.lift = (LevitationField(battle, SquadHoolheyak.uid)
                     if {SquadHoolheyak.uid, SquadQanik.uid}.intersection(battle.world.cards) else None)
        self.tiles = battle.world.tiles
        self.logos = self
        self.mantra = None
        self.cast_starts = {}
        self.receivers = battle.states
        self.event_offsets = {}
        self.base_res = battle.world.receiver.resistances.copy()
        if battle.world.incoming and any(
            p["operator_id"] == LOGOS and p["skill"] == 3 for p in battle.request["squad"]
        ):
            battle.world.incoming.live_projectiles = True
        self.targets_by_key = {key: Target(battle, key) for key in battle.states}
        self.allies = {uid: Ally(self, uid, card) for uid, card in battle.world.cards.items()}
        nightm = self.allies.get(SquadNightmare.uid)
        self.rupture = (RuptureField(battle, SquadNightmare.uid)
                        if nightm and (nightm.card["skill"] == 2 or battle.request.get("rupture_applications"))
                        else None)
        self.relays = set()
        self.live = LiveTargets(self)
        self.ifrit = IfritEffects(self) if IFRIT in self.allies else None
        self.time_field = TimeField(self) if MOSTIMA in self.allies else None
        self.palsy_decay = PalsyDecay(self) if MANTRA in self.allies else None
        if MANTRA in self.allies and battle.world.wave.flags:
            for event in battle.request.get("enemy_invisible", ()):
                uid = event["id"]
                if uid not in self.targets_by_key or event["start_frame"] > event["end_frame"]:
                    raise ValueError("隐匿状态需要实际目标和闭区间")
                battle.world.wave.flags.spans[uid].append(dict(event,flag="INVISIBLE"))
        if GALLUS in self.allies:
            from .caster_prefabs import caster_prefab_evidence
            from .gallus_stage import card_buffs

            ev = caster_prefab_evidence(self.tables, GALLUS, None)
            self.log("gallus_card_buffs", operator_id=GALLUS, buffs=card_buffs(ev, True))

    @property
    def frame(self):
        return self.b.frame

    @property
    def operators(self):
        return {uid: self.allies[uid] for uid in self.b.orders.placed}

    @property
    def dp(self):
        return self.b.orders.field.dp

    @dp.setter
    def dp(self, value):
        self.b.orders.field.dp = value

    def stunned(self, actor):
        return self.b.stunned(actor.uid, self.frame)

    def occupied(self):
        return self.b.orders.field.occupied

    def sync_relays(self, handler):
        cells = handler.active_relay_cells()
        self.occupied().difference_update(self.relays - cells)
        self.occupied().update(cells)
        self.relays = cells

    def log(self, kind, **data):
        self.b.log(kind, self.frame, **data)

    def skill_started(self, actor, frame):
        h = self.mantra
        if h is None or h.slot != 3 or h.closed or frame is None or actor is h.a:
            return
        if frame <= self.frame:
            h.grant(actor)
        else:
            self.cast_starts.setdefault(frame,{})[actor.uid] = actor.deployed_frame

    def pending_grants(self):
        for uid, deployed in self.cast_starts.pop(self.frame,{}).items():
            actor=self.allies[uid]
            if actor.alive and actor.deployed_frame == deployed:
                self.skill_started(actor,self.frame)

    def targetable(self, actor, target):
        return not target.cursor.hidden

    def global_targets(self, actor):
        return self.targets(actor, None)

    def drone_candidates(self, actor, cells):
        from .stage_channel import object_position_frame
        from .target_priority import native_box_candidates

        w = self.b.world
        pool = {t.id: t for t in self.targets(actor, cells)}
        for key in native_box_candidates(w, pool):
            tick = object_position_frame(
                w.births[key],
                self.frame,
                w.positions,
                w.active,
                key,
                observer_born=actor.deployed_frame,
                observer_phase="INPUT",
            )
            yield dict(id=key, moving=w.positions.get(tick - 1, {}).get(key) != w.positions[tick][key])

    def targets(self, actor, cells, tile_only=False):
        b = self.b
        cells = None if cells is None else frozenset(cells)
        rows = b.world.snapshot(self.frame, observer_born=actor.deployed_frame)
        keys = [
            r["id"]
            for r in rows
            if self.targets_by_key[r["id"]].alive
            and r["id"] not in b.world.sleeping
            and (
                (round(r["row"]), round(r["col"])) in cells
                if tile_only
                else cells is None or cached_box_contact(r["row"], r["col"], b.radii[r["id"]], cells)
            )
        ]
        return [
            self.targets_by_key[k]
            for k in b.world.wave.attack_order(keys, self.frame, observer_born=actor.deployed_frame)
        ]

    def attack(self, actor, bonus=0):
        return mul(
            _raw_f32(actor.card["panel_attributes"]["atk"]), ONE + self.b.flame_bonus + _raw_f32(bonus)
        )

    def attack_speed(self, actor, bonus=0):
        return max(10, min(600, actor.card["panel_attributes"]["attackSpeed"] + bonus))

    def sp_rate(self, actor):
        return 1 + (self.time_field.bonus(actor) if self.time_field else 0)

    def slow(self, target, ratio, until):
        if target.slow_until <= self.frame or ratio >= target.slow_ratio:
            target.slow_ratio, target.slow_until = ratio, until
            self.movement(target.id)

    def stun(self, target, ticks, start=None):
        if not target.alive or target.attr("stunImmune") or target.hp_locked:
            return False
        from math import ceil

        key, frame = target.id, self.frame
        start = frame if start is None else start
        end = start + ceil(ticks * self.b.resistance(key, frame))
        if end <= target.stun_until:
            return False
        target.stun_until = end
        incoming = self.b.world.incoming
        if incoming and key in incoming.enemies:
            incoming.stun(key, end)
        else:
            self.b.control(key, frame)
        self.log("enemy_stunned", target=key, until=end)
        return True

    def aura_targets(self, cells):
        from .target_priority import native_box_candidates

        w = self.b.world
        area = frozenset(cells)
        return [
            self.targets_by_key[key]
            for key in native_box_candidates(w, w.active[self.frame])
            if not self.targets_by_key[key].hidden
            and cached_box_contact(*w.positions[self.frame][key], self.b.radii[key], area)
        ]

    def execute(self, actor, target, loss):
        if not target.alive or self.b.invincible(target.id, self.frame):
            return False
        state = self.b.states[target.id]
        before = state.hp
        state.hp = max(0, before - loss)
        if not state.hp and getattr(state, "on_lethal", None):
            state.on_lethal(self.frame)
        self.log(
            "execution",
            operator_id=actor.uid,
            source=actor.uid,
            target=target.id,
            hp_before_q32=before,
            hp_after_q32=state.hp,
            damage_q32=before - state.hp,
        )
        return True

    @staticmethod
    def has_projectiles(handler):
        if isinstance(handler, SquadBlaze) and (handler.shells or handler.rings):
            return True
        if isinstance(handler, SquadVeen) and handler.marks:
            return True
        return any(getattr(handler, k, None) for k in ("shots", "blasts", "flights", "normal_funnel", "late", "tornadoes", "heals"))

    def step_projectiles(self):
        for handler in self.detached[:]:
            if isinstance(handler, GoldenglowCombat):
                handler.coroutines()
            else:
                handler.objects()
            if not self.has_projectiles(handler):
                self.detached.remove(handler)

    def incoming_damage(self, frame, uid, source, loss, damage_type, *, packet=None):
        a = self.allies.get(uid)
        if uid == SquadNightmare.uid and a and a.alive and a.handler and a.handler.dodged(frame, source, loss, damage_type):
            return 0
        if uid == DURIN and a and a.alive and a.handler and a.handler.evades(damage_type):
            self.log(
                "durin_evade", operator_id=uid, source=source, damage_type=damage_type, prevented_q32=loss
            )
            return 0
        lin = self.allies.get(LIN)
        if lin and lin.alive and lin.handler:
            return lin.handler.receive(uid, source, loss, packet or dict(damage_type=damage_type))
        return loss

    def after_walks(self):
        snow = self.allies.get(SquadQanik.uid)
        if snow and snow.alive and snow.handler:
            snow.handler.receiver_updates(self.frame)
        if self.late_events:
            self.events.extend(self.late_events.pop(self.frame, ()))
        if self.rupture:
            self.rupture.tick_distance(self.frame)
        if self.binds:
            self.binds.after(self.frame)
        if self.ifrit:
            self.ifrit.aura(self.allies[IFRIT].handler)

    def mass(self, key):
        row = self.b.world.stats[key]
        caster = self.allies.get(SquadHoolheyak.uid)
        if caster and caster.alive and caster.handler and caster.handler.mass:
            return caster.handler.mass.weight(row)
        return row["mass_level"]

    def advance_lift(self, frame):
        caster = self.allies.get(SquadHoolheyak.uid)
        if caster and caster.handler:
            caster.handler.cleanse(frame, "before_objects")
        self.lift.advance(frame)

    def before_incoming(self):
        if self.binds:
            self.binds.before(self.frame)
        if self.time_field:
            self.time_field.update_sp()
            self.time_field.before_walks(self.frame)
        if self.palsy_decay:
            self.palsy_decay.advance()
        carn = self.allies.get(SquadCarnelian.uid)
        if carn and carn.alive and carn.handler:
            carn.handler.before_incoming(self.frame)
        snow = self.allies.get(SNOW)
        if snow and snow.alive and snow.handler:
            snow.handler.defenses(self.frame)
        lin = self.allies.get(LIN)
        if lin and lin.alive and lin.handler:
            lin.handler.before_incoming()
        a = self.allies.get(LOGOS)
        if a and a.alive and a.handler:
            self.b.world.receiver.resistances[LOGOS] = _raw_f32(a.handler.defenses()[1])

    def projectile_scale(self, position):
        a = self.allies.get(LOGOS)
        if a and a.alive and a.handler and a.handler.field and a.handler.contains(position):
            return a.handler.board["projectile_move_scale"]
        return 1

    def eliminate(self, inside):
        incoming = self.b.world.incoming
        return incoming.eliminate(inside) if incoming else []

    def control_target(self, target):
        self.movement(target.id)

    def movement(self, key):
        t = self.targets_by_key[key]
        a = self.allies.get(LOGOS)
        factor = a.handler.move_multiplier(t) if a and a.alive and a.handler else 1
        wolf = self.allies.get(LAPPLAND)
        if wolf and wolf.alive and isinstance(wolf.handler, WolfCombat):
            factor *= wolf.handler.move_multiplier(t)
        if self.time_field:
            factor *= 1 + self.time_field.deltas.get(key,0)
        snow = self.b.snow_motion
        if snow and key in snow.contacts:
            factor *= 1 + snow.contacts[key].layers * snow.snow_slow / ONE
        if self.harmonie_motion:
            harmonie=self.allies[SquadHarmonie.uid].handler
            if harmonie and key in harmonie.wet:
                factor *= 1 + harmonie.bb["move_speed"]
        blaze = self.allies.get(SquadBlaze.uid)
        if blaze and blaze.handler and key in blaze.handler.dots and self.frame < blaze.handler.restore:
            factor *= 1 + blaze.handler.bb["move_speed"]
        if self.rupture:
            factor *= 1 + self.rupture.speed(key)
        sluggish = t.slow_ratio if self.frame < t.slow_until else 0
        if self.carnelian_controls and self.frame <= self.carnelian_controls.get(key, (-1, -1))[1]:
            sluggish = max(sluggish, -self.carnelian_sluggish)
        if self.chain_slows and self.chain_slows.active(key, self.frame):
            sluggish = max(sluggish, -self.chain_slows.ratio)
        ratio = (1 - sluggish) * factor - 1
        if ratio and (key not in self.b.walks or ratio != getattr(t, "last_ratio", None)):
            self.b.control(key, self.frame, ratio)
        t.last_ratio = ratio
        return ratio

    def apply_fear(self, target, source, duration, buff_id):
        from .squad_fear import SquadFear

        if not hasattr(self.b, "squad_fear"):
            self.b.squad_fear = SquadFear(self.b)
        self.b.squad_fear.apply(target, source, duration, buff_id)

    def receiver(self, target):
        state = self.receivers[target.id]
        self.event_offsets[target.id] = len(state.events)
        return state

    def _settle(self, target, state):
        assert self.receivers[target.id] is state
        self.emit_effects(target, self.event_offsets[target.id])
        self.event_offsets[target.id] = len(state.events)

    def on_dark(self, frame, key):
        owner = self.allies.get(NYMPH)
        if owner and owner.alive and owner.handler:
            owner.handler.dark_started(self.targets_by_key[key])

    def emit_effects(self, target, start):
        state = self.b.states[target.id]
        for e in state.events[start:]:
            if e["kind"] == "ordinary_hit":
                # CompanionCasters.magic already logged this hit under the skill's name.
                continue
            row = dict(e, target=target.id)
            if e["kind"] == "elemental_hp" and e.get("source") in ("mantra_s_3_overflow", "mantra_t_1", "mantra_projectile"):
                row["operator_id"] = MANTRA
            if e.get("source") == "ifrit_e_003_ele":
                row["operator_id"] = IFRIT
            self.b.events.append(row)
            if e["kind"] == "burst_start" and e["element"] == "DARK":
                self.on_dark(self.frame, target.id)
            if e.get("damage_q32") and hasattr(self.b, "after_ally_damage"):
                self.b.after_ally_damage(self.frame, target.id, e["damage_q32"])

    def talent_element(self, actor, target, amount):
        state = self.b.states[target.id]
        if state.burst == "DARK" and target.alive and not self.b.invincible(target.id, self.frame):
            start = len(state.events)
            state.apply_elemental_hp(self.frame, amount, source="logos_delta_talent", source_card=actor.card)
            self.emit_effects(target, start)

    def penetration(self, uid):
        host = self.allies.get(APHRIS)
        if not host or not host.alive or not host.handler or uid not in self.allies:
            return 0
        return _raw_f32(host.handler.penetration_at(self.allies[uid]))

    def arts(
        self, actor, target, attack_raw, pen_raw=0, scale_raw=ONE, kind="arts_hit", output_raw=ONE, **data
    ):
        if not target.alive:
            return 0
        hit = self.b.magic(
            self.frame,
            actor.uid,
            target.id,
            mul(attack_raw, scale_raw),
            kind,
            penetration=pen_raw,
            output_scale_q32=output_raw,
            **data,
            source_card=actor.card,
            operator_id=actor.uid,
        )
        if (
            hit
            and (actor.card["module_info"] or {}).get("typeIcon") in ("ccr-d", "msc-d")
            and actor.uid in (LOGOS, EBENHOLZ)
        ):
            state = self.b.states[target.id]
            start = len(state.events)
            state.apply_module_arts(self.frame, actor.card, hit["damage_q32"])
            self.emit_effects(target, start)
        return hit["damage_q32"] if hit else 0


class SquadActor:
    """One generation of an active card, sharing the host's orders, SP and cleanup."""

    def __init__(self, battle, card):
        self.arena = battle.shared_board
        uid = card["operator_id"]
        # The native wave lists receivers only for cards with a deployment order.
        # A bench card can still be referenced by a deployable/absent condition.
        if uid not in self.arena.allies:
            self.arena.allies[uid] = Ally(self.arena, uid, card)
        self.actor = self.arena.allies[uid]
        self.actor.card = card
        self.factory = HANDLERS[self.actor.uid, card["skill"]]
        self.generation = None
        # Necrass observes the unit registry from stage start, including recycle order.
        self.persistent = self.factory(self.arena, self.actor) if self.factory is SquadNecras else None

    @property
    def sp(self):
        gauge = getattr(self.actor.handler, "gauge", None)
        return gauge.state if gauge is not None else None

    @property
    def recover(self):
        h = self.actor.handler
        if isinstance(h, RangedMember):
            return h.member_recovery
        if self.actor.uid in (LOGOS, MANTRA):
            return h.recover
        return h.unblock if hasattr(h, "unblock") else h.recovery

    def deploy(self, frame, place):
        self.generation = frame
        if self.persistent is not None:
            self.actor.handler = self.persistent
            self.persistent.enter(frame, self.actor.place)
        else:
            self.actor.handler = self.factory(self.arena, self.actor)

    def sync(self):
        if self.actor.uid == APHRIS:
            self.arena.sync_relays(self.actor.handler)

    def leave(self):
        if self.generation is not None:
            self.actor.handler.close()
            if self.actor.uid == LOGOS:
                self.arena.b.world.receiver.resistances[LOGOS] = self.arena.base_res[LOGOS]
            if not self.persistent and self.arena.has_projectiles(self.actor.handler):
                self.arena.detached.append(self.actor.handler)
            self.sync()
            self.generation = None
            self.actor.handler = None

    def relay(self, action):
        if self.generation is None:
            self.arena.log(
                action["kind"] + "_rejected",
                operator_id=self.actor.uid,
                relay=action["relay"],
                reason="host_not_deployed",
            )
            return
        self.actor.handler.relay(action)
        self.sync()

    def button(self, frame, action):
        if self.actor.uid in (SNOW, IFRIT, MARCIL) or isinstance(self.actor.handler, RangedMember):
            self.actor.handler.press(action.get("phase", "after_tick"))
        else:
            self.actor.handler.press()
        self.sync()

    def advance(self, frame):
        if self.generation is not None:
            self.actor.handler.objects()
            self.sync()

    def coroutines(self):
        if self.generation is not None:
            self.actor.handler.coroutines()
            self.sync()
        elif self.persistent:
            self.persistent.after_frame(self.arena.frame)
