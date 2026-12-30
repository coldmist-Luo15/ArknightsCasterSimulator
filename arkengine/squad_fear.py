"""Ordinary stage fear temporarily steers the currently active route cursor."""

from .battle_random import BattleRandom
from .fear_navigation import CursorFearRoute, GroundFearNavigation
from .stage_route_cursor import ControlledRoute


class SquadFear:
    def __init__(self, battle):
        self.b = battle
        self.navigation = GroundFearNavigation(battle.world.scene, static_terrain=True)
        self.map_random = BattleRandom(battle.request.get("map_random_seed", 0), stream="map")
        self.routes = {}

    def apply(self, target, source, duration, buff_id):
        key, b = target.id, self.b
        w, f = b.world, b.frame
        if not duration or target.attr("fearedImmune") or not target.alive or b.invincible(key, f):
            return
        route = self.routes.get(key)
        if route is None:
            # Preserve the checkpoint, offset and velocity from a previous slow / root.
            b.control(key, f)
            walk = b.walks[key]
            if not isinstance(walk, ControlledRoute):
                walk = b.walks[key] = ControlledRoute(b.tables, w, key, f, 0, prior=walk)
            route = self.routes[key] = CursorFearRoute(
                b.tables, w, key, f, self.navigation, b.rng, self.map_random, walk=walk
            )
        route.motion.resistance_factor = b.resistance(key, f)
        route.apply(f, source, duration, buff_id)
        route.emit_events(b.events)
        if w.incoming and key in w.incoming.enemies:
            w.incoming.enemies[key].update(
                rerouted=True,
                fear_until=max((v["expiry"] for v in route.motion.buffs.values()), default=f),
                shot=None,
                hold_until=f,
            )

    def advance(self, key, frame, ratio, paused, cap):
        route = self.routes.get(key)
        if not route:
            return False
        b = self.b
        route.motion.resistance_factor = b.resistance(key, frame)
        route.advance(frame, move_ratio_delta=ratio, paused=paused, speed_cap=cap)
        route.emit_events(b.events)
        if not route.motion.buffs:
            # From the next frame the very same walk resumes its original orders.
            del self.routes[key]
        return True
