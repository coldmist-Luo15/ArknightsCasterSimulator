"""Run shared caster handlers on the ordinary stage's actual board and input clock."""

from .area_caster_skills import APHRIS
from .attack_range import cached_box_contact
from .fixed import ONE, mul
from .recal_aphris import AphrisCombat
from .volley_damage import _raw_f32

HANDLERS = {(APHRIS, 2): AphrisCombat, (APHRIS, 3): AphrisCombat}


class Target:
    """A retained projectile follows an instance, never a copied position or HP bar."""

    def __init__(self, battle, key):
        self.b = battle
        self.id = key
        self.radius = battle.radii[key]
        self.slow_until = 0
        self.slow_ratio = 0

    @property
    def alive(self):
        return self.b.alive(self.id) and self.id in self.b.world.active[self.b.frame]

    @property
    def row(self):
        return self.b.world.positions[self.b.frame][self.id][0]

    @property
    def col(self):
        return self.b.world.positions[self.b.frame][self.id][1]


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
        return self.arena.b.orders.placed[self.uid]

    row = property(lambda self: self.place["row"])
    col = property(lambda self: self.place["col"])
    direction = property(lambda self: self.place["direction"])
    deployed_frame = property(lambda self: self.place["frame"])


class SquadBoard:
    def __init__(self, battle):
        self.b = battle
        self.tables = battle.tables
        self.scene = battle.world.scene
        self.targets_by_key = {key: Target(battle, key) for key in battle.states}
        self.allies = {uid: Ally(self, uid, card) for uid, card in battle.world.cards.items()}
        self.relays = set()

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
        # The handler itself records the button outcome and cast events.
        pass

    def targets(self, actor, cells, tile_only=False):
        b = self.b
        cells = frozenset(cells)
        rows = b.world.snapshot(self.frame, observer_born=actor.deployed_frame)
        keys = [
            r["id"]
            for r in rows
            if b.alive(r["id"])
            and r["id"] not in b.world.sleeping
            and (
                (round(r["row"]), round(r["col"])) in cells
                if tile_only
                else cached_box_contact(r["row"], r["col"], b.radii[r["id"]], cells)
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
        return 1

    def slow(self, target, ratio, until):
        if target.slow_until <= self.frame or ratio >= target.slow_ratio:
            target.slow_ratio, target.slow_until = ratio, until
            self.b.control(target.id, self.frame, -ratio)

    def penetration(self, uid):
        host = self.allies.get(APHRIS)
        if not host or not host.alive or not host.handler or uid not in self.allies:
            return 0
        return _raw_f32(host.handler.penetration_at(self.allies[uid]))

    def arts(self, actor, target, attack_raw, pen_raw=0, scale_raw=ONE, kind="arts_hit"):
        if not target.alive:
            return 0
        hit = self.b.magic(
            self.frame,
            actor.uid,
            target.id,
            mul(attack_raw, scale_raw),
            kind,
            penetration=pen_raw,
            operator_id=actor.uid,
        )
        return hit["damage_q32"] if hit else 0


class SquadActor:
    """One generation of an active card, sharing the host's orders, SP and cleanup."""

    def __init__(self, battle, card):
        self.arena = battle.shared_board
        self.actor = self.arena.allies[card["operator_id"]]
        self.actor.card = card
        self.factory = HANDLERS[self.actor.uid, card["skill"]]
        self.generation = None

    @property
    def sp(self):
        return self.actor.handler.gauge.state

    @property
    def recover(self):
        return self.actor.handler.recovery

    def deploy(self, frame, place):
        self.generation = frame
        self.actor.handler = self.factory(self.arena, self.actor)

    def sync(self):
        if self.actor.uid == APHRIS:
            self.arena.sync_relays(self.actor.handler)

    def leave(self):
        if self.generation is not None:
            self.actor.handler.close()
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
