"""普通图的主动索敌、阻挡、溅射与直接伤害均以本次操作为准。"""

import unittest
from collections import defaultdict
from types import SimpleNamespace

from arkengine.deployment import manual_protected
from arkengine.fixed import ONE
from arkengine.lin_incoming import HighlandCrossbows, _targets
from arkengine.ranged_operator_battle import RangedOperatorBattle


def receiver(frame, ordinary=True):
    return dict(
        manual_operator=ordinary,
        hp=5000 * ONE,
        placement=dict(row=1, col=1, frame=frame),
        radius=0.25,
        order=1,
        defense=0,
    )


class OrdinaryProtection(unittest.TestCase):
    def test_selection_both_sides_of_boundary_and_reentry(self):
        units = {"old": receiver(5), "new": receiver(45), "token": receiver(61, False)}

        def picked(frame, blocker=None):
            return _targets(units, frame, (1, 1), dict(radius=3, limit=2), {}, blocker)

        self.assertEqual(picked(61), ("old",))
        self.assertEqual(picked(74), ("token", "old"))
        self.assertEqual(picked(74, "new"), ("new", "token"))
        self.assertEqual(picked(75), ("token", "new"))
        units["old"]["placement"]["frame"] = 120
        self.assertEqual(picked(149), ("token", "new"))
        self.assertEqual(picked(150), ("old", "token"))
        self.assertFalse(manual_protected(dict(placement=dict(frame=149)), 150))

    def test_impact_window_applies_before_defense_or_damage_transfer(self):
        h = object.__new__(HighlandCrossbows)
        h.units = {"op": receiver(400), "device": receiver(400, False)}
        h.events = []
        h.blacksteel = None
        h.enemies = {"cannon": {"profile": {}}}
        h.pending = defaultdict(list)
        for frame in (400, 429, 430):
            h.pending[frame].extend([("cannon", uid, 300 * ONE) for uid in h.units])
            result = list(h.hits(frame, {}))
            self.assertEqual([uid for _, uid, _ in result], ["device"] if frame < 430 else ["op", "device"])
        self.assertEqual([e["frame"] for e in h.events], [400, 429])

    def test_vent_and_block_damage_use_the_same_boundary(self):
        seen = []
        unit = receiver(400)
        b = SimpleNamespace(
            uid="other",
            units={"op": unit},
            world=SimpleNamespace(incoming=None),
            log=lambda k, f, **data: seen.append((k, f)),
        )
        packet = SimpleNamespace(damage_raw=100 * ONE, hp_after_raw=4900 * ONE)
        for kind in ("heat_vent_ally_damage", "blocked_enemy_hit"):
            seen.clear()
            unit["hp"] = 5000 * ONE
            RangedOperatorBattle.receive_packet(b, 429, "op", "source", packet, True, kind)
            self.assertEqual(unit["hp"], 5000 * ONE)
            RangedOperatorBattle.receive_packet(b, 430, "op", "source", packet, True, kind)
            self.assertEqual(unit["hp"], 4900 * ONE)
            self.assertEqual(seen, [("deployment_protected", 429), (kind, 430)])
