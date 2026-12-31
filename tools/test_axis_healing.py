"""治疗排轴使用实际生命、可选目标及回放中已经错过的就绪区间。"""

import unittest
from copy import deepcopy
from types import SimpleNamespace

from arkengine.action_timeline import validate_when
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables

from .axis_tactics import healing_options
from .test_nightmare_team import NIGHTM, ncase


class HealingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = PinnedTables()

    def test_require_enough_living_targets_and_skill_action(self):
        q = ncase(1, end=2280)
        gate = dict(type="enemies_in_base_range", value=1)
        q["actions"][1]["when"]["all"].append(gate)
        rec = run_caster_stage(self.t, q)["axis_decisions"][-1]
        self.assertEqual(rec["frame"], 2041)
        gate["value"] = 2
        self.assertEqual(run_caster_stage(self.t, q)["axis_decisions"][-1]["status"], "waiting")
        with self.assertRaises(ValueError):
            validate_when(dict(q["actions"][1], kind="withdraw"), ordinary=True)
        gate["value"] = 0
        with self.assertRaises(ValueError):
            validate_when(q["actions"][1], ordinary=True)

    def test_only_spend_an_unexecuted_charge_on_observed_injury(self):
        uid = NIGHTM
        q = ncase(1)
        q["actions"][1]["when"] = dict(
            start=0,
            delay=0,
            all=[dict(type="sp_ready", actor=uid), dict(type="enemy_at", target="late", row=1, col=2)],
        )
        base = deepcopy(q)
        board = SimpleNamespace(t=self.t, shared=False, squad_ids=[uid])
        hit = dict(frame=1710, damage=500, hp_after=700, target=uid)
        trace = dict(
            presence={0: [[500, 1950]]},
            skill_ready={0: [[1550, 1950]]},
            exchange=dict(incoming=[hit], defeated=[dict(frame=1951, actor=uid)]),
        )
        order = dict(index=1, status="waiting")
        row = dict(axis_decisions=[order])

        def options():
            return list(healing_options(q, board, trace, row, {0: None}))

        ((name, variant, _),) = options()
        self.assertEqual(q, base)
        self.assertEqual(name, "heal_on_attack_1")
        a = variant["actions"][1]
        self.assertEqual((a["frame"], a["when"]["start"]), (1710, 1550))
        self.assertEqual(
            a["when"]["all"],
            [
                dict(type="sp_ready", actor=uid),
                dict(type="operator_hp", actor=uid, value=49),
                dict(type="enemies_in_base_range", value=1),
                dict(type="not_stunned", actor=uid),
            ],
        )
        validate_when(a, ordinary=True)
        for hp in (750, 0):
            hit["hp_after"] = hp
            self.assertEqual(options(), [])
        hit["hp_after"] = 700
        order["status"] = "triggered"
        self.assertEqual(options(), [])
        order["status"] = "waiting"
        q["actions"][1]["when"]["start"] = 511
        self.assertEqual(options(), [])
