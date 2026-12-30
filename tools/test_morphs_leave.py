"""No owner attacks after manual withdrawal or defeat. Shots in flight still land."""

import unittest

from arkengine.caster_stage import run_caster_stage
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request

HOST = "char_4152_morphs"
POST = ("morphs", 3, False, (3, 2, "UP"), "uniequip_002_morphs")


class MorpheusDepartureTests(unittest.TestCase):
    def test_defeat_does_not_allow_the_animation_to_target_again(self):
        q = stage_request([("morphs", 3, False, (6, 9, "RIGHT"), "uniequip_002_morphs")], 1260)
        events = run_caster_stage(load_tables("V080"), q)["events"]
        (defeat,) = [
            e["frame"] for e in events if e["kind"] == "operator_defeated" and e["operator_id"] == HOST
        ]
        self.assertEqual(defeat, 989)
        self.assertEqual(max(e["frame"] for e in events if e["kind"] == "morphs_attack_start"), 945)
        self.assertFalse(any(e["kind"] == "projectile_release" and e["frame"] >= defeat for e in events))

    def test_withdraw_on_either_side_of_release(self):
        for alone, frame, hits in ((False, 620, [541]), (True, 630, [541, 635])):
            with self.subTest(frame):
                members = [POST]
                if not alone:
                    members.append(("durin", None, False, (6, 9, "RIGHT"), None))
                q = stage_request(members, 900)
                q["actions"].append(dict(frame=frame, kind="withdraw", operator_id=HOST))
                events = run_caster_stage(load_tables("V080"), q)["events"]

                def times(k):
                    return [e["frame"] for e in events if e["kind"] == k]

                self.assertEqual(times("withdraw"), [frame])
                self.assertEqual(times("morphs_attack_start"), [516, 612])
                self.assertEqual(times("morphs_hit"), hits)
