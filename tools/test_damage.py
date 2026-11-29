import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.damage import HP_EPSILON, ordinary_arts_hit
from arkengine.fixed import ONE, SIGN64


class OrdinaryArtsHitTests(unittest.TestCase):
    def test_binary_literals_and_resistance_branches(self):
        attack = 100 * ONE
        for resistance, damage in [
            (-1, 429496720000), (0, 429496720000), (25, 322122540000),
            (95, 21474836800), (130, 21474836800),
        ]:
            with self.subTest(resistance=resistance):
                hit = ordinary_arts_hit(attack_raw=attack, resistance_raw=resistance * ONE,
                                        hp_raw=200 * ONE)
                self.assertEqual(hit.damage_raw, damage)
                self.assertEqual(hit.hp_after_raw, 200 * ONE - damage)
                self.assertTrue(hit.alive_after)

    def test_health_write_and_life_predicate_boundaries(self):
        # At 100 RES the 5% literal gives exactly this raw damage for 1 ATK.
        damage = 214748368
        for before, after, alive in [
            (damage - 1, 0, False), (damage, 0, False),
            (damage + HP_EPSILON - 1, 0, False),
            (damage + HP_EPSILON, HP_EPSILON, False),
            (damage + HP_EPSILON + 1, HP_EPSILON + 1, True),
        ]:
            hit = ordinary_arts_hit(attack_raw=ONE, resistance_raw=100 * ONE, hp_raw=before)
            self.assertEqual((hit.hp_after_raw, hit.alive_after), (after, alive))

    def test_fractional_hits_stay_fractional_across_projectiles(self):
        hp = 4 * ONE
        for _ in range(3):
            hit = ordinary_arts_hit(attack_raw=ONE // 2, resistance_raw=25 * ONE, hp_raw=hp)
            self.assertEqual(hit.damage_raw, 1610612700)
            hp = hit.hp_after_raw
        self.assertEqual(hp, 4 * ONE - 3 * 1610612700)

    def test_reject_dead_invalid_and_overflowing_inputs(self):
        for attack, resistance, hp in [
            (-1, 0, ONE), (ONE, 0, 0), (ONE, 0, HP_EPSILON),
            (True, 0, ONE), (ONE, 0., ONE), (ONE, SIGN64, ONE),
            (SIGN64 - 1, 0, ONE),
        ]:
            with self.assertRaises(ValueError):
                ordinary_arts_hit(attack_raw=attack, resistance_raw=resistance, hp_raw=hp)
