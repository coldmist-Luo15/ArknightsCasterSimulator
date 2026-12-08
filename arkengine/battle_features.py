"""Read-only checkpoint measurements on the two continuous battle clocks."""
from types import SimpleNamespace

from .fixed import ONE
from .recal_battle import Enemy
from .routes import compile_route
from .stage_route_cursor import stage_navigation


FEATURE_NAMES = ("frame_progress", "remaining_life", "dp", "deployed_operators",
                 "main_sp_ratio", "main_redeploy_frames", "live_enemies", "arts_effective_hp",
                 "nearest_1_distance", "nearest_1_hp_ratio", "nearest_2_distance", "nearest_2_hp_ratio",
                 "nearest_3_distance", "nearest_3_hp_ratio", "elite_boss_hp_ratio")


class _OrdinaryRoute:
    # Use the same navigation costs and ordered route commands as the H5-1 selector.
    leg_cost = Enemy.leg_cost
    route_costs = Enemy.route_costs
    remaining_distance = Enemy.remaining_distance

    def __init__(self, route, navigation):
        self.cursor = SimpleNamespace(route=route, navigation=navigation if route["motion_mode"] == "WALK" else None)
        self.legs = self.route_costs()
        self.sources = {c["source"]: i for i, c in enumerate(route["commands"])}

    def distance(self, world, key, frame, walk):
        pos = world.positions.get(frame, {}).get(key)
        index = getattr(getattr(walk, "cursor", walk), "index", None)
        birth = world.births[key]["frame"]
        tick = frame
        while index is None and tick >= birth:
            for _, event in reversed(world.history.get(tick, ())):
                if event["instance_id"] == key:
                    source = event.get("leg_source") or event.get("source")
                    if source in self.sources:
                        index = self.sources[source]
                        break
            tick -= 1
        self.cursor.index = min(index or 0, len(self.legs)-1)
        start = self.cursor.route["start"]
        self.cursor.position = pos or (start["row"], start["col"])
        return self.remaining_distance()


def enemy_health(battle):
    """Instance, type, rank, current HP, max HP of enemies actually born by this tick."""
    if hasattr(battle, "world"):
        return [(key, row["enemy_key"], row["level"], max(0, battle.states[key].hp/ONE), row["hp"])
                for key, row in battle.world.stats.items() if battle.world.births[key]["frame"] <= battle.frame]
    return [(e.id, e.key, e.level, max(0, e.hp/ONE), e.attr("maxHp")) for e in battle.enemies.values()
            if getattr(e,"objective",True)]


def final_remaining_effective_hp(battle):
    """Remaining / maximum arts-effective HP of all spawned enemies, including escapes."""
    remaining = capacity = 0.
    for key, _, _, hp, maximum in enemy_health(battle):
        resistance = battle.world.stats[key]["res"] if hasattr(battle, "world") else battle.enemies[key].res
        multiplier = 1/max(.05, 1-max(0., resistance)/100)
        remaining += min(hp, maximum)*multiplier
        capacity += maximum*multiplier
    return remaining/capacity if capacity else 0.


class CheckpointFeatures:
    def __init__(self, battle, primary=None):
        self.ordinary = hasattr(battle, "world")
        if self.ordinary:
            self.primary = primary or battle.uid
            self.navigation = stage_navigation(battle.world.scene)
            self.routes = {}
            births = battle.spawn_counts
        else:
            self.primary = primary or next(iter(battle.cards))
            births = battle.spawns
        self.last_spawn = max(births, default=0)

    def vector(self, battle, frame):
        uid = self.primary
        if self.ordinary:
            world, orders = battle.world, battle.orders
            sp = battle.external_sp_gauge(frame, uid) if uid in orders.placed else None
            gauge = sp[0] if sp else None
            life, dp, count = world.life, orders.field.dp, len(orders.placed)
            ready = orders.field.available_after.get(uid, 0)
            enemies = []
            for key, row in world.stats.items():
                if world.births[key]["frame"] > frame or not battle.alive(key):
                    continue
                birth = world.births[key]
                route_id = (birth["route_index"], row["enemy_key"])
                if route_id not in self.routes:
                    self.routes[route_id] = _OrdinaryRoute(compile_route(world.scene, *route_id), self.navigation)
                distance = self.routes[route_id].distance(world, key, frame, battle.walks.get(key))
                state = battle.states[key]
                resistance = state.effective_resistance(round(row["res"]*ONE) + state.res_add)/ONE
                enemies.append((distance, key, state.hp/ONE, row["hp"], resistance, row["level"]))
        else:
            actor = battle.operators.get(uid)
            skill = getattr(actor.handler, "gauge", None) if actor else None
            gauge = skill.state if skill else None
            life, dp = battle.life, battle.dp
            count = sum(a.uid in battle.cards for a in battle.operators.values())
            ready = battle.ready_at.get(uid, 0)
            enemies = [(e.remaining_distance(), e.id, e.hp/ONE, e.attr("maxHp"),
                        e.res + (battle.snow.resistance_delta(e, frame) if battle.snow else 0), e.level)
                       for e in battle.live.values() if getattr(e,"objective",True)]
        effective = sum(hp/max(.05, 1-max(0, res)/100) for _, _, hp, _, res, _ in enemies)
        elite = [(hp, maximum) for _, _, hp, maximum, _, rank in enemies if rank in ("ELITE", "BOSS")]
        near = [(dist, hp/maximum) for dist, _, hp, maximum, _, _ in sorted(enemies)[:3]]
        near.extend([(-1., 0.)] * (3-len(near)))
        return [min(1., frame/max(1, self.last_spawn)), life, dp, count,
                min(1., gauge.points/gauge.cost) if gauge and gauge.cost else 0., max(0, ready-frame),
                len(enemies), effective, *(v for pair in near for v in pair),
                sum(hp for hp, _ in elite)/sum(m for _, m in elite) if elite else 0.]
