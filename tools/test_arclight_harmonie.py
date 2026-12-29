"""和弦同场技能、储能、重力攻速与水域回归。"""
import unittest

from arkengine.arclight_battle import ArclightBattle
from arkengine.arclight_scene import STAGE
from arkengine.five_star_skills import HAMONI
from tools.seed_simulation import tables_for


class HarmonieTests(unittest.TestCase):
    @staticmethod
    def battle(*, withdraw=None, cast=True):
        card = dict(operator_id=HAMONI, skill=2, skill_level=10, level=80, elite=2,
                    potential=6, module="uniequip_002_hamoni", module_level=3)
        actions = [dict(frame=390, operator_id=HAMONI, row=4, col=10, direction="UP")]
        if cast:
            actions.append(dict(frame=705, operator_id=HAMONI, kind="skill"))
        if withdraw is not None:
            actions.append(dict(frame=withdraw, operator_id=HAMONI, kind="withdraw"))
        q = dict(scene_model="caster_combat", stage_id=STAGE, battle_random_seed=17,
                 map_random_seed=51, crisis_rune_ids=[], squad=[card], actions=actions)
        return ArclightBattle(tables_for(q), q)

    def test_stored_shots_slow_and_expiry(self):
        b = self.battle()
        b.advance(950)
        handler = b.operators[HAMONI].handler
        self.assertFalse(b.unresolved)
        self.assertEqual(handler.attacks.capacity, 4)
        self.assertEqual([e["frame"] for e in b.events if e["kind"] == "charge_start"][:2], [422, 543])
        self.assertEqual([e["packet"] for e in b.events if e["kind"] == "projectile_release"
                          and e.get("operator_id") == HAMONI], ["primary", "stored", "stored"])
        entry, = [e for e in b.events if e["kind"] == "water_enter"]
        self.assertEqual(entry["frame"], 903)
        self.assertFalse(entry["primary_eligible"])
        self.assertEqual(handler.move_multiplier(b.live[entry["target"]]), .4)
        ticks = [e for e in b.events if e["kind"] == "water_damage"]
        self.assertEqual([e["frame"] for e in ticks], [904, 933])
        self.assertAlmostEqual(ticks[0]["damage"], 175, places=4)
        b.advance(1606)
        self.assertFalse(handler.wet or handler.dots)
        self.assertFalse(handler.attacks.active)
        self.assertEqual([e["frame"] for e in b.events if e["kind"] == "water_auras_detached"], [1605])
        self.assertFalse(any(e["kind"] == "attack_start" and e.get("operator_id") == HAMONI
                             and 706 <= e["frame"] <= 1605 for e in b.events))

    def test_withdraw_restores_movement_and_removes_damage(self):
        b = self.battle(withdraw=925)
        b.advance(924)
        h = b.operators[HAMONI].handler
        key, = h.wet
        b.advance(930)
        self.assertNotIn(HAMONI, b.movement_auras)
        self.assertFalse(h.wet or h.dots)
        self.assertEqual(h.move_multiplier(b.live[key]), 1.)
        b.advance(1030)
        self.assertFalse(any(e["kind"] == "water_damage" and e["frame"] > 925 for e in b.events))

    def test_released_projectiles_survive_retreat(self):
        b = self.battle(withdraw=686, cast=False)
        b.advance(735)
        first, = [e for e in b.events if e["kind"] == "harmonie_primary_hit"]
        self.assertEqual(first["frame"], 690)
        self.assertGreater(first["damage"], 0)
        self.assertFalse(any(e["kind"] == "harmonie_stored_hit" for e in b.events))


if __name__ == "__main__":
    unittest.main()
