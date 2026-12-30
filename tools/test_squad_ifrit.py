"""Continuous Ifrit deployments, SP, burn, line release, and shared recipient state."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from arkengine.area_caster_skills import IFRIT
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
ARCHER = "w0-f0-a3-n0"


def example(name):
    return json.loads((EXAMPLES / (name + ".json")).read_bytes())


def conditional(q, deploy=True):
    q = deepcopy(q)
    a = q["actions"][0]
    a["kind"] = "deploy"
    if deploy:
        a["when"] = dict(
            start=a["frame"] - 1,
            delay=1,
            all=[dict(type="deployable", actor=IFRIT, row=a["row"], col=a["col"])],
        )
    for act in q["actions"]:
        if act.get("kind") == "skill":
            act["when"] = dict(start=act["frame"], delay=0, all=[dict(type="sp_ready", actor=IFRIT)])
    return q


def cv(module, end, *, durin=False):
    members = [("ifrit", 3, True, (7, 11, "DOWN"), f"uniequip_00{module}_ifrit")]
    if durin:
        members.append(("durin", None, False, (6, 9, "RIGHT"), None))
    q = stage_request(members, end)
    q["battle_random_seed"] = 17
    return q


def receipts(r):
    fields = ("kind", "frame", "target", "damage_q32", "hp_after_q32", "hp_q32", "sp", "attempt", "credited")
    return [
        tuple(e.get(k) for k in fields)
        for e in r["events"]
        if e["kind"]
        in ("attack_hit", "burn_tick", "ordinary_attack", "channel_hit", "self_hp_tick", "rhine_circuit")
    ]


def run(q):
    return run_caster_stage(load_tables("V079"), q)


class IfritSquadTests(unittest.TestCase):
    def test_specialists_and_squad_share_clocks(self):
        for name in ("SK-3-ifrit-s2-x", "SK-3-ifrit-s2-delta", "S3-6-ifrit-s3-delta"):
            q = example(name)
            q.update(scene_model="caster_combat")
            if q["squad"][0]["skill"] == 3:
                q["end_frame"] = 2100
            a = run(q)
            b = run(conditional(q, deploy=q["squad"][0]["skill"] == 2))
            with self.subTest(name):
                self.assertTrue(receipts(a))
                self.assertEqual(receipts(a), receipts(b))
                self.assertEqual(a["remaining_hp_q32"], b["remaining_hp_q32"])
                self.assertEqual(a["through_frame"], b["through_frame"])

    def test_withdraw_before_release_and_after_object_hit(self):
        target = "w0-f1-a1-n0"

        def rows(frame, phase):
            q = conditional(example("SK-3-ifrit-s2-x"))
            q["end_frame"] = 1942
            q["actions"].append(dict(kind="withdraw", operator_id=IFRIT, frame=frame, phase=phase))
            return [(e["kind"], e["frame"]) for e in run(q)["events"] if e.get("target") == target]

        self.assertNotIn(("attack_hit", 1846), rows(1846, "before_coroutines"))
        early = rows(1875, "after_tick")
        self.assertIn(("attack_hit", 1846), early)
        self.assertEqual([f for k, f in early if k == "scorch_burn_skipped"], [1876, 1906, 1936])
        self.assertIn(("burn_finished", 1937), early)
        self.assertIn(("burn_tick", 1876), rows(1876, "before_coroutines"))

    def test_overlapping_burn_uses_current_flame_bonus(self):
        q = conditional(example("SK-3-ifrit-s2-x"))
        q["actions"][0].update(frame=743, row=2, col=4, direction="UP")
        q["actions"][0]["when"].update(start=742, all=[dict(type="deployable", actor=IFRIT, row=2, col=4)])
        q["squad"].append(dict(operator="艾雅法拉", skill=2, module="Y"))
        q["actions"].extend(
            [
                dict(operator_id="char_180_amgoat", frame=3872, row=2, col=6, direction="RIGHT"),
                dict(operator_id="char_180_amgoat", kind="withdraw", phase="after_tick", frame=3880),
            ]
        )
        q["end_frame"] = 3970
        r = run(q)
        self.assertFalse(r.get("support_only_allies"))
        events = [e for e in r["events"] if e.get("target") == "w0-f2-a3-n0"]
        self.assertEqual(
            [(e["frame"], e["source_attack_q32"]) for e in events if e["kind"] == "burn_tick"],
            [(3873, 5415610146176), (3903, 4668629450752)],
        )
        self.assertEqual(
            [(e["frame"], e["active_expires"]) for e in events if e["kind"] == "burn_waiting"], [(3926, 3934)]
        )
        self.assertEqual([e["frame"] for e in events if e["kind"] == "attack_hit"], [3843, 3926])

    def test_live_resistance_for_another_ally(self):
        q = cv(2, 1160, durin=True)
        q["actions"].append(dict(kind="withdraw", frame=1100, operator_id=IFRIT))
        hits = [e for e in run(q)["events"] if e["kind"] == "durin_hit" and e["target"] == ARCHER]
        self.assertEqual(
            [(r["frame"], round(r["effective_res_q32"] / ONE, 2)) for r in hits], [(1073, 5.6), (1122, 10)]
        )
        self.assertGreater(hits[0]["damage_q32"], hits[1]["damage_q32"])

    def test_x_roll_actually_moves_button_and_returns_to_attacking(self):
        for module, press in ((2, 1173), (3, 1323)):
            events = run(cv(module, 1980))["events"]
            self.assertEqual([v["frame"] for v in events if v["kind"] == "skill_pressed"], [press])
            self.assertIn(press + 600, [v["frame"] for v in events if v["kind"] == "channel_end"])
            self.assertIn(press + 611, [v["frame"] for v in events if v["kind"] == "ordinary_attack"])
            self.assertTrue(
                all(
                    e["credited"] == 0
                    for e in events
                    if e["kind"] == "rhine_circuit" and press < e["frame"] < press + 600
                )
            )
            if module == 2:
                self.assertEqual(
                    next(v["attempt"] for v in events if v["kind"] == "rhine_circuit" and v["frame"] == 1158),
                    7,
                )
            else:
                first = next(e for e in events if e["kind"] == "self_hp_tick")
                shot = next(e for e in events if e["kind"] == "egun_hit" and e["frame"] == 1299)
                self.assertAlmostEqual((shot["hp_after_q32"] - first["hp_q32"]) / ONE, 37.6, places=4)
                self.assertTrue(any(e["kind"] == "buildup" for e in events))
                self.assertEqual(
                    next(
                        e["effective_res_q32"]
                        for e in events
                        if e["kind"] == "channel_hit" and e["target"] == ARCHER
                    ),
                    0,
                )

    def test_delta_extra_element_can_finish_before_arts(self):
        q = cv(3, 1240)
        q["buildup_before_attacks"] = [dict(frame=945, target=ARCHER, element="FIRE", amount_q32=3000 * ONE)]
        events = [e for e in run(q)["events"] if e.get("target") == ARCHER]
        self.assertEqual(
            [e["kind"] for e in events if e["frame"] == 968][:2], ["elemental_hp", "ordinary_attack"]
        )
        self.assertEqual([e["kind"] for e in events if e["frame"] == 1232], ["elemental_hp"])
        self.assertEqual(events[-1]["hp_after_q32"], 0)
