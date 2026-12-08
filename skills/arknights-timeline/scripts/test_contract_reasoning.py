import unittest

from compare_enemy_replays import combo_requests, comparison, tier_requests
from contract_reasoning import backplan, verify_forecast


def replay(events, *, end=50, stop="requested_frame"):
    return dict(stage="sample", through_frame=end, stop=stop, traced_enemy_ids=["enemy"], events=events)


class ContractReasoningTests(unittest.TestCase):
    def test_clean_tier_comparison(self):
        lo = dict(stage_id="x", actions=[], squad=["a"], recal_rune_ids=["a"])
        hi = dict(lo, recal_rune_ids=["b"])
        self.assertEqual(list(tier_requests(lo, hi)), ["low", "high"])
        for changed in (dict(hi, actions=[1]), dict(hi, map_random_seed=4), lo):
            with self.assertRaises(ValueError):
                tier_requests(lo, changed)

    def test_linked_decisions_include_every_subset_and_preserve_order(self):
        def alternative(name):
            return dict(choice=name, original=[], alternative=[dict(frame=12, operator_id=name)])
        plan = dict(actions=[alternative("setup"), alternative("bridge"), alternative("followup")])
        cases = combo_requests(plan)
        self.assertEqual(len(cases), 8)
        self.assertEqual(cases["original"]["actions"], [])
        self.assertEqual([r["operator_id"] for r in cases["all_three"]["actions"]], ["setup", "bridge", "followup"])
        self.assertEqual(len({tuple(a["operator_id"] for a in r["actions"]) for r in cases.values()}), 8)

    def test_role_membership_and_visible_window(self):
        a = replay([dict(frame=9, kind="splash", target="enemy", receiver="other", damage=3),
                    dict(frame=10, kind="enemy_attack_start", source="enemy", targets=["first"])])
        b = replay([dict(frame=7, kind="enemy_attack_start", source="enemy", targets=["replacement"])])
        data = comparison({"a": a, "b": b}, "enemy", start=9, end=10)
        start, splash = data["rows"]
        self.assertEqual(start["runs"]["b"]["frame"], 7)
        self.assertEqual(splash["role"], "primary_target")
        self.assertIsNone(splash["runs"]["b"])

    def test_backplan_two_visits_hidden_gap_and_rival(self):
        def cell(f, c):
            return dict(frame=f, kind="enemy_cell", target="enemy", cell=c)
        r = replay([cell(8, [1, 2]), dict(frame=12, kind="lock", operator_id="caster", target="shield"),
                    cell(13, None), cell(24, [1, 2]), dict(frame=26, kind="lock", operator_id="caster", target="enemy"),
                    dict(frame=27, kind="enemy_killed", target="enemy")])
        goal = dict(cell=[1, 2], lead_frames=3, kind="lock", operator_id="caster")
        out = backplan(r, "enemy", goal)
        self.assertTrue(out["achieved"])
        self.assertEqual(out["matches"], [26])
        self.assertEqual([w["input_frames"] for w in out["windows"]], [[5, 9], [21, 24]])
        self.assertEqual(out["proposals"][0]["evidence"]["targets"], ["shield"])
        self.assertIsNone(backplan(dict(r, traced_enemy_ids=[]), "enemy", goal)["achieved"])
        short = replay(r["events"][:2], end=12)
        self.assertIsNone(backplan(short, "enemy", goal)["achieved"])

    def test_hostile_lock_respects_actual_ally_and_exclusive_death(self):
        r = replay([dict(frame=7, kind="enemy_cell", target="enemy", cell=[1, 2]),
                    dict(frame=8, kind="enemy_attack_start", source="enemy", targets=["bait"])])
        goal = dict(cell=[1, 2], lead_frames=0, kind="enemy_attack_start", locked_ally="bait", deadline=20)
        self.assertTrue(backplan(r, "enemy", goal)["achieved"])
        self.assertFalse(backplan(r, "enemy", dict(goal, locked_ally="other"))["achieved"])
        self.assertIsNone(backplan(r, "enemy", dict(goal, kind="later", deadline=70))["achieved"])

    def test_forecast_must_reach_the_disputed_input(self):
        p = dict(candidates=[dict(frame=30, reason="insufficient_dp", operator_id="a")])
        e = dict(frame=30, kind="deploy_rejected", operator_id="a", reason="insufficient_dp")
        self.assertEqual(verify_forecast(p, replay([e]))[0]["status"], "confirmed")
        self.assertEqual(verify_forecast(p, replay([], end=29))[0]["status"], "unreached")


if __name__ == "__main__":
    unittest.main()
