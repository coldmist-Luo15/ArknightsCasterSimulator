"""Skill-less operators consume the same field, hit and movement clocks."""

import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.squad_runtime import DURIN, GALLUS
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request


def passive(short, place):
    return short, None, False, place, None


class PassiveTests(unittest.TestCase):
    def test_durin_uses_the_same_magical_evasion_in_both_positions(self):
        team = [passive("durin", (7, 11, "DOWN")), passive("gallus", (6, 7, "RIGHT"))]
        for members in (team, team[::-1]):
            with self.subTest(first=members[0][0]):
                q = stage_request(members, 501)
                q["incoming_hits"] = [
                    dict(source="controlled", frame=405 + i, holder=DURIN, attack=150, damage_type=t)
                    for i, t in enumerate(["MAGICAL", "PHYSICAL", "MAGICAL", "MAGICAL", "MAGICAL"])
                ]
                r = run_caster_stage(load_tables("V079"), q)
                self.assertIsNone(r["sp"])
                events = r["events"]
                self.assertEqual([e["frame"] for e in events if e["kind"] == "durin_evade"], [407, 409])
                self.assertEqual(
                    [round(e["damage_q32"] / ONE) for e in events if e["kind"] == "incoming_hit"],
                    [135, 88, 0, 135, 0],
                )
                self.assertFalse(any(e["kind"].endswith("_rejected") for e in events))

    def test_gallus_reduces_resistance_for_another_caster(self):
        q = stage_request([passive("gallus", (6, 9, "RIGHT")), passive("durin", (7, 11, "DOWN"))], 1165)
        q["actions"][0]["when"]["start"] = 900
        q["actions"][1]["when"]["start"] = 934
        for keep, expected in ((True, (7.5, 342.25)), (False, (10, 333))):
            with self.subTest(keep=keep):
                if not keep:
                    q["actions"].append(dict(frame=962, kind="withdraw", operator_id=GALLUS))
                r = run_caster_stage(load_tables("V079"), q)
                self.assertEqual(
                    [e["frame"] for e in r["events"] if e["kind"] == "gallus_mark" and e["target"] == "w0-f0-a3-n0"],
                    [1006] if keep else [],
                )
                hits = [e for e in r["events"] if e["kind"] == "durin_hit" and e["target"] == "w0-f0-a3-n0"]
                self.assertEqual([e["frame"] for e in hits], [1094, 1143])
                self.assertEqual(
                    {(round(e["effective_res_q32"] / ONE, 2), round(e["damage_q32"] / ONE, 2)) for e in hits},
                    {expected},
                )
