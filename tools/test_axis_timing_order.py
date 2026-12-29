"""诊断只改变无歧义的相邻部署顺序，不能改写用户条件或技能。"""

from copy import deepcopy
from unittest import TestCase

from tools.axis_timing_order import (
    _effect,
    earlier_slot,
    next_slot,
    solo_hands,
    trial_order,
)


def deploy(actor, prev=None):
    gates = [dict(type="deployable", actor=actor, row=1, col=ord(actor) - 97)]
    if prev:
        gates.append(dict(type="deployed_once", actor=prev))
    return dict(
        kind="deploy",
        frame=100,
        operator_id=actor,
        row=1,
        col=ord(actor) - 97,
        when=dict(start=0, delay=1, all=gates),
    )


def sample():
    return dict(
        actions=[
            deploy("a"),
            deploy("b", "c"),
            dict(operator_id="b", kind="skill", frame=99),
            deploy("c", "a"),
            deploy("d", "b"),
        ]
    )


class OrderTests(TestCase):
    def test_use_dependency_order_not_file_order(self):
        q = sample()
        original = deepcopy(q)
        v, who = earlier_slot(q, "b")
        self.assertEqual(who, "c")
        self.assertEqual(
            v["actions"], [deploy("a"), deploy("b", "a"), q["actions"][2], deploy("c", "b"), deploy("d", "c")]
        )
        self.assertEqual(q, original)
        first, _ = earlier_slot(q, "c")
        self.assertEqual(first["actions"][0], deploy("a", "c"))
        self.assertEqual(first["actions"][3], deploy("c"))
        self.assertIsNone(earlier_slot(q, "a"))

    def test_refuse_custom_timing_fork_cycle_redeploy_and_withdraw(self):
        for action in (
            deploy("a", "d"),
            deploy("e", "a"),
            deploy("e", "e"),
            dict(kind="withdraw", operator_id="d"),
        ):
            q = sample()
            q["actions"].append(action)
            self.assertIsNone(earlier_slot(q, "b"))
        for changes in [dict(end=1), dict(delay=3), dict(start=10), dict(stable_frames=2)]:
            q = sample()
            q["actions"][0]["when"].update(changes)
            self.assertIsNone(earlier_slot(q, "b"))

    def test_loss_and_unknowns_not_called_rescues(self):
        good = dict(
            stage_id="main_00-04",
            scope_status="observed",
            battle_random_seed=3,
            map_random_seed=9,
            outcome="win",
        )
        bad = dict(good, leaks=[dict(frame=100)])
        unknown = dict(good, pruned=True)
        r = _effect(dict(runs=[bad, good, unknown]), dict(runs=[good, bad, good]))
        self.assertEqual((r["rescued"], r["harmed"], r["pending"]), (1, 1, 1))
        with self.assertRaisesRegex(ValueError, "种子"):
            _effect(dict(runs=[bad]), dict(runs=[dict(good, map_random_seed=19)]))

    def test_single_buttons_cover_both_neighbours_and_original_witness(self):
        from tools.axis_timing_order import _solo_result, solo_hands

        d = dict(hands=[dict(hand=2), dict(hand=3)])
        self.assertEqual(solo_hands(sample(), d, ("b", "c")), [2, 3, 4])
        row = dict(
            index=8,
            stage_id="main_00-04",
            scope_status="observed",
            battle_random_seed=3,
            map_random_seed=9,
            outcome="win",
        )
        b = dict(row, scope_status="unconfirmed", unconfirmed=["圣聆初雪"])
        now = dict(before_x=dict(runs=[row]), after_x=dict(runs=[b]))
        result = _solo_result(now, [(10, 5, "x")])
        self.assertEqual((result["clean"], result["harmed"], result["pending"]), (0, 0, 1))
        self.assertEqual(result["issues"][0]["index"], 8)
        self.assertTrue(result["issues"][0]["before"])


class SecondOrderTests(TestCase):
    def setUp(self):
        self.q = sample()
        self.first, who = earlier_slot(self.q, "b")
        self.r = dict(
            actor="b",
            previous=who,
            witness=3,
            rows=3,
            witness_pending=0,
            results={"baseline": dict(clean=3, total=3, pending=0), "mix_1": dict(clean=3, total=3, pending=0)},
            solo=dict(issues=[dict(before=True, hand=3, delay=5, index=1)]),
        )

    def test_follow_dependency_not_list_position_and_touch_no_skill(self):
        original = deepcopy(self.q)
        first = deepcopy(self.first)
        q, actor = next_slot(self.q, self.first, self.r)
        self.assertEqual(actor, "d")
        self.assertEqual(
            q["actions"],
            [deploy("a"), deploy("b", "a"), self.q["actions"][2], deploy("c", "d"), deploy("d", "b")],
        )
        self.assertEqual(self.q, original)
        self.assertEqual(self.first, first)
        hands = solo_hands(self.q, dict(hands=[dict(hand=3)]), ("b", "c", "d"))
        self.assertEqual(hands, [2, 3, 4, 5])

    def test_only_new_single_press_regression_after_other_groups_clean(self):
        for update in (
            dict(witness_pending=1),
            dict(witness=2),
            dict(solo=dict(issues=[])),
            dict(solo=dict(issues=[dict(before=False)])),
            dict(results={"mix_2": dict(clean=2, total=3, pending=0)}),
            dict(results={"baseline": dict(clean=3, total=3, pending=1)}),
            dict(actor="d"),
            dict(previous="d"),
        ):
            with self.subTest(change=update):
                self.assertIsNone(next_slot(self.q, self.first, dict(self.r, **update)))
        self.q["actions"][0]["when"]["end"] = 101
        self.assertIsNone(next_slot(self.q, self.first, self.r))

    def test_second_run_uses_initial_group_and_stops(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        initial = dict(batches={"baseline": dict(request=self.q)})
        diagnostic = dict(first_earlier_defeat=dict(actor="b"))
        with (
            TemporaryDirectory() as root,
            patch(
                "tools.axis_timing_order._compare_order", side_effect=[deepcopy(self.r), dict(all_clean=False)]
            ) as compute,
        ):
            result = trial_order(Path(root), initial, diagnostic, [5, 6], workers=2)
            self.assertEqual(result, json.loads((Path(root) / "order-result.json").read_bytes()))
            self.assertFalse(result["follow_up"]["all_clean"])
            self.assertEqual(compute.call_count, 2)
            last = compute.call_args
            self.assertEqual(last.args[0], Path(root) / "follow")
            self.assertIs(last.args[1], initial)
            self.assertEqual(last.kwargs, dict(neighbour="d", workers=2))
