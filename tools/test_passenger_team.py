"""异客条件轴的两次充能、雷暴、孤卒和混队回技。"""

import unittest
from copy import deepcopy

from arkengine.action_timeline import resolved_actions
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from tools.axis_probe import stage_request as probe_request
from tools.test_passenger_carnelian_harmonie import PASSENGER, stage_request
from tools.test_squad_mostima import MOSTIMA, mostima


def aura_case(m=None, leave=None, n="002"):
    member = ("pasngr", 2, True, (6, 9, "RIGHT"), f"uniequip_{n}_pasngr")
    q = probe_request([mostima(3, m), member] if m else [member], 2980)
    q["clock"]["fragment_start_frame"] = 3400
    q["actions"] = [a for a in q["actions"] if a["kind"] == "deploy" or a["operator_id"] != MOSTIMA]
    p = next(a for a in q["actions"] if a["kind"] == "deploy" and a["operator_id"] == PASSENGER)
    p.pop("when")
    p["frame"] = 1680
    if leave:
        q["actions"].append(dict(operator_id=MOSTIMA, frame=leave, kind="withdraw"))
    q["actions"].sort(key=lambda a: a["frame"])
    return q


def pe(r, *kinds):
    return [e for e in r["events"] if e["kind"] in kinds]


def psig(r):
    return [
        {k: v for k, v in e.items() if k != "operator_id"}
        for e in pe(
            r,
            "attack_start",
            "ordinary_attack_start",
            "cast_commit",
            "isolation_changed",
            "projectile_release",
            "ordinary_projectile_release",
            "chain_impact",
            "ordinary_chain_impact",
            "storm_hit",
            "storm_pulse",
            "empty_storm_pulse",
            "skill_mode_ended",
            "storm_sluggish_detached",
            "sluggish_applied",
        )
    ]


def condition(n, m):
    q = stage_request(PASSENGER, n, m)
    q["scene_model"] = "caster_combat"
    q.setdefault("battle_random_seed", 17)
    for a in q["actions"]:
        if a.get("kind") == "skill":
            a["when"] = dict(start=a["frame"], delay=0, all=[dict(type="sp_ready", actor=PASSENGER)])
    return q


class PassengerTeamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = PinnedTables()

    def test_repeat_recorded_buttons_in_standalone_battle(self):
        for n in (2, 3):
            for m in "XY":
                with self.subTest(skill=n, module=m):
                    q = condition(n, m)
                    dynamic = run_caster_stage(self.t, q)
                    self.assertFalse(pe(dynamic, "skill_button_rejected"))
                    if n == 2 and m == "Y":
                        self.assertEqual([e["frame"] for e in pe(dynamic, "cast_commit")], [2200, 4452])
                    if n == 3:
                        self.assertEqual(len(pe(dynamic, "storm_pulse", "empty_storm_pulse")), 8)
                        self.assertTrue(pe(dynamic, "storm_hit"))
                    q["actions"] = [
                        a
                        for _, a in resolved_actions(
                            q["actions"], dynamic["axis_decisions"], dynamic["through_frame"]
                        )
                    ]
                    fixed = run_caster_stage(self.t, q)
                    self.assertEqual(dynamic["rng"], fixed["rng"])
                    self.assertEqual(psig(dynamic), psig(fixed))
                    self.assertEqual(dynamic["remaining_hp_q32"], fixed["remaining_hp_q32"])
                    self.assertEqual(dynamic["through_frame"], fixed["through_frame"])

    def test_charges_wait_for_an_actual_target(self):
        q = condition(3, "Y")
        q["end_frame"] = 3150
        q["clock"]["fragment_start_frame"] = 2100
        q["actions"].append(dict(deepcopy(q["actions"][1]), frame=1533))
        fixed = deepcopy(q)
        for a in fixed["actions"]:
            a.pop("when", None)
        legacy = run_caster_stage(self.t, fixed)
        self.assertEqual([e["frame"] for e in pe(legacy, "skill_button_rejected")], [1532, 1533])
        r = run_caster_stage(self.t, q)
        self.assertEqual([e["frame"] for e in pe(r, "cast_commit")], [2492, 2823])
        self.assertEqual(
            [(e["frame"], e["zone"]) for e in pe(r, "projectile_release")], [(2501, 1), (2832, 2)]
        )
        self.assertFalse(pe(r, "skill_button_rejected"))

    def test_personal_bonus_and_mostima_are_separate(self):
        for module, times in (("002", [2161, 2005, 2075]), ("003", [2281, 2056, 2179])):
            presses = []
            for m, leave in ((None, None), (3, None), (3, 1860)):
                r = run_caster_stage(self.t, aura_case(m, leave, module))
                self.assertFalse(pe(r, "deploy_rejected"))
                self.assertEqual(pe(r, "isolation_changed")[0]["frame"], 1686)
                presses.extend(e["frame"] for e in pe(r, "cast_commit"))
            self.assertEqual(presses, times)
