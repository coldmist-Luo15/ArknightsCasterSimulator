"""只在预排允许的同练度模组和实测窗口中挽回首漏。"""

import unittest
from copy import deepcopy
from types import SimpleNamespace

from tools.axis_finisher import finishing_options

UID = "char_472_pasngr"


def station(pick, at=(3, 2), direction="UP"):
    return SimpleNamespace(pick=pick, site=SimpleNamespace(at=at, direction=direction))


class FinisherTest(unittest.TestCase):
    def setUp(self):
        pick = dict(
            operator_id=UID, skill=3, skill_level=10, module="uniequip_002_pasngr", module_level=3, level=90
        )
        self.alt = dict(pick, module="uniequip_003_pasngr")
        self.context = dict(banks=[[station(pick)], [station(self.alt)]])
        self.button = dict(
            operator_id=UID,
            frame=2286,
            kind="skill",
            when=dict(
                start=0,
                delay=0,
                stable_frames=2,
                all=[dict(type="sp_ready", actor=UID), dict(type="enemy_at", target="another", row=6, col=2)],
            ),
        )
        self.place = dict(operator_id=UID, frame=632, row=3, col=2, direction="UP")
        self.q = dict(
            squad=[pick], actions=[self.place, self.button, dict(deepcopy(self.button), frame=4400)]
        )
        self.receipt = dict(index=1, status="triggered", frame=3137)
        self.batch = dict(
            request=self.q,
            runs=[dict(battle_random_seed=17, map_random_seed=51, axis_decisions=[self.receipt])],
        )
        self.trace = dict(
            skill_ready={0: [[1443, 2492]]},
            exchange=dict(
                hits=[
                    dict(frame=1868, actor=UID, target="leak", damage=806.4),
                    dict(frame=3000, actor=UID, target="leak", damage=9000),
                    dict(frame=1750, actor=UID, target="another", damage=8000),
                ]
            ),
        )
        self.meta = dict(sample=[17, 51], focus=dict(until=2493, target="leak", hp=131.2), trace=self.trace)

    def options(self):
        return [q for _, q, _ in finishing_options(self.batch, self.context, self.meta)]

    def test_pair_and_controls_preserve_other_inputs(self):
        original = deepcopy(self.q)
        both, equipment, early = self.options()
        self.assertEqual(original, self.q)
        self.assertEqual(both["squad"], [self.alt])
        self.assertEqual(equipment["actions"], original["actions"])
        self.assertEqual(early["squad"], original["squad"])
        self.assertEqual(both["actions"], early["actions"])
        expected = deepcopy(original["actions"])
        expected[1]["when"]["all"][1] = dict(type="enemies_in_base_range", value=1)
        self.assertEqual(early["actions"], expected)

    def test_ignore_locked_positions_other_levels_and_other_skills(self):
        self.context["banks"] = [
            [station(self.alt, (4, 2))],
            [station(self.alt, direction="LEFT")],
            [station(dict(self.alt, skill=2))],
            [station(dict(self.alt, level=80))],
            [station(dict(self.alt, module_level=1))],
        ]
        (early,) = self.options()
        self.assertEqual(early["squad"], self.q["squad"])
        self.button["when"]["start"] = 1200
        self.assertFalse(self.options())

    def test_do_not_infer_from_unrelated_or_late_damage(self):
        self.meta["focus"]["hp"] = 807
        self.assertFalse(self.options())
        self.meta["focus"]["hp"] = 800
        self.meta["sample"] = [17, 52]
        self.assertFalse(self.options())

    def test_button_already_used_or_no_ready_window(self):
        self.receipt["frame"] = 1500
        (equipment,) = self.options()
        self.assertEqual(equipment["actions"], self.q["actions"])
        self.receipt.update(status="waiting", frame=None)
        self.assertEqual(len(self.options()), 3)
        self.trace["skill_ready"] = {0: [[1900, 2400]]}
        self.assertEqual(len(self.options()), 1)
        self.q["actions"].append(dict(self.place, frame=3500))
        self.assertFalse(self.options())
