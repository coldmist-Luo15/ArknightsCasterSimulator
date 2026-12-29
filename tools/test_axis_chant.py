"""魔力、爆炸时点和接触窗口必须来自同一套技能参数。"""

import unittest
from types import SimpleNamespace

from .axis_chant import MARCIL, best_chant, first_blasts

CELL = (2, 3)


def enemy(key, *path, due=50, weight=1, hp=1000):
    return SimpleNamespace(
        path=[(CELL, lo, hi) for lo, hi in path], due=due, weight=weight, res=0, total_hp=hp, key=key
    )


class ChantTests(unittest.TestCase):
    def test_deploy_and_first_ten_blasts(self):
        pick = dict(
            operator_id=MARCIL,
            elite=2,
            level=90,
            potential=6,
            skill=3,
            skill_level=10,
            module="uniequip_002_marcil",
            module_level=3,
        )
        self.assertEqual(
            first_blasts(tuple(sorted(pick.items())), 2132, "RIGHT"),
            (2163, 80, (464, 477, 490, 504, 517, 531, 544, 558, 571, 585)),
        )

    def test_hit_window_is_half_open_and_last_blast_must_precede_departure(self):
        enemy1 = enemy("a", (19.5, 20.5))
        args = ([enemy1], {CELL}, 5, (10, 20), 500, False)
        self.assertEqual(best_chant(*args, until=31), (10, enemy1, CELL, 20, 1))
        self.assertIsNone(best_chant(*args, until=30))
        self.assertIsNone(best_chant([enemy("b", (10, 15))], *args[1:]))

    def test_weighted_contacts_and_urgent_route(self):
        a = enemy("a", (15, 30), due=25, hp=100)
        b = enemy("b", (50, 70), weight=2)
        c = enemy("c", (50, 61), weight=0.5)
        args = ([a, b, c], {CELL}, 5, (10, 20), 500)
        self.assertEqual(best_chant(*args, False), (40, b, CELL, 50, 2))
        self.assertEqual(best_chant(*args, True), (5, a, CELL, 15, 1))
