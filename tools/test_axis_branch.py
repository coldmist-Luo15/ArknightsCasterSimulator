"""只用返场前能观察的差异分支，后续转火只提供候选回退帧。"""

import unittest
from copy import deepcopy

from tools.axis_branch import branch_options
from tools.test_axis_solve import batch


def example():
    b = batch(0, 12)
    from tools.test_axis_tolerance import minimal

    b["request"]["squad"] = minimal()["squad"]
    who = b["request"]["squad"][0]["operator_id"]
    deploy = dict(kind="deploy", operator_id=who, frame=10)
    follow = dict(kind="deploy", operator_id="other", frame=20)
    gate = dict(type="deployable", actor=who, row=1, col=0)
    again = dict(
        kind="deploy",
        operator_id=who,
        row=1,
        col=0,
        frame=201,
        when=dict(start=200, delay=1, all=[gate, dict(type="deployed_once", actor=who)]),
    )
    reserve = dict(
        kind="skill",
        operator_id=who,
        frame=250,
        when=dict(
            start=250,
            delay=0,
            all=[dict(type="deployments", actor=who, value=2), dict(type="sp_ready", actor=who)],
        ),
    )
    b["request"]["actions"] = [deploy, follow, again, reserve]
    good, bad = b["runs"]
    for r in (good, bad):
        r["axis_decisions"] = [
            dict(index=0, receipt="已执行", frame=10),
            dict(index=1, receipt="已执行", frame=20),
            dict(index=2, observed=200, receipt="已执行", frame=201, status="triggered"),
        ]
        r["born_at"] = {"first": 30, "unseen": 225}
    good["killed_at"] = {"first": 205}
    bad.update(outcome="loss", killed_at={"first": 200, "unseen": 230})
    bad["first_leak"]["frame"] = 500
    bad["field"] = dict(attacks=[], departures=[])
    for actor, at in [(who, 265), ("other", 300)]:
        bad["field"]["attacks"].append(
            dict(
                frame=at,
                source="cannon",
                targets=[actor],
                releases=[dict(target=actor, frame=at + 5, hit=dict(frame=at + 8, hp_after=0))],
            )
        )
        bad["field"]["departures"].append(dict(kind="operator_defeated", actor=actor, frame=at + 8))
    return b


class BranchTests(unittest.TestCase):
    def test_trigger_is_visible_and_fallback_is_after_retarget(self):
        b = example()
        saved = deepcopy(b)
        ((name, v, _),) = branch_options(b)
        self.assertTrue(name.startswith("handoff_"))
        cmd = v["actions"][2]
        self.assertEqual(cmd["frame"], 201)
        self.assertEqual(cmd["when"]["end"], 200)
        self.assertNotIn("fallback", cmd["when"])
        late = v["actions"][-1]
        self.assertEqual(late["frame"], 301)
        self.assertEqual(late["when"]["start"], 300)
        self.assertLess(late["when"]["end"], 2301)
        self.assertEqual(late["when"]["all"], cmd["when"]["all"][:-1])
        self.assertEqual(cmd["when"]["all"][-1], dict(type="group_kills_below", targets=["first"], value=1))
        self.assertEqual(b, saved)
        b["runs"][0]["killed_at"]["first"] = 199
        b["runs"][1]["killed_at"]["first"] = 250
        cmd = branch_options(b)[0][1]["actions"][2]
        self.assertEqual(cmd["when"]["all"][-1], dict(type="dead", target="first"))

    def test_late_attempt_must_end_before_another_redeploy(self):
        from unittest.mock import patch

        with patch("tools.axis_branch._cooldown", return_value=100):
            self.assertFalse(branch_options(example()))

    def test_release_only_auto_first_tour(self):
        from tools.axis_branch import _close_first_tours

        b = example()
        actions = b["request"]["actions"]
        actor = actions[0]["operator_id"]
        early = dict(
            kind="skill",
            operator_id=actor,
            frame=46,
            when=dict(
                start=0,
                delay=0,
                all=[dict(type="sp_ready", actor=actor), dict(type="enemy_at", target="first", row=1, col=0)],
            ),
        )
        manual = deepcopy(early)
        manual["when"]["end"] = 240
        actions.extend((early, manual))
        _close_first_tours(actions)
        self.assertEqual(early["when"]["end"], 200)
        self.assertEqual(manual["when"]["end"], 240)
        self.assertNotIn("end", actions[3]["when"])

    def test_no_branch_from_future_information_or_ambiguous_attack(self):
        b = example()
        b["runs"][1]["killed_at"]["first"] = 201
        self.assertEqual(branch_options(b), [])
        b = example()
        b["runs"][1]["field"]["attacks"][1]["source"] = "another"
        self.assertEqual(branch_options(b), [])
        b = example()
        b["runs"][0]["axis_decisions"][2]["frame"] = 210
        self.assertEqual(branch_options(b), [])
        b = example()
        b["runs"][1]["field"]["attacks"][0]["releases"][0]["hit"]["hp_after"] = 1
        self.assertEqual(branch_options(b), [])
        b = example()
        b["request"]["actions"][2]["when"]["delay"] = 2
        self.assertEqual(branch_options(b), [])
        b = example()
        b["runs"][1]["receipt_counts"] = {"未确认": 1}
        self.assertEqual(branch_options(b), [])


if __name__ == "__main__":
    unittest.main()
