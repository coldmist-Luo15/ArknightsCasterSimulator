"""同一首漏、输入拒绝与尚未核实的战况不能混在一起计数。"""

from copy import deepcopy
from unittest import TestCase

from tools.axis_isolate import earlier_defeat, incident, narrow, subsets
from tools.axis_solve import solve
from tools.test_axis_tolerance import minimal


def row(enemy=None):
    r = dict(
        stage_id="main_00-04",
        outcome="win",
        scope_status="observed",
        rejected=[],
        battle_random_seed=1,
        map_random_seed=2,
        field=dict(departures=[]),
    )
    if enemy:
        r["first_leak"] = dict(instance=enemy, frame=13)
        r["leaks"] = [r["first_leak"]]
    return r


class IsolationTests(TestCase):
    def test_enumeration_omits_empty_full_and_zero_delay(self):
        self.assertEqual(list(subsets([0, 3], 10)), [])
        a = list(subsets([0, 6, 1, 2], 4))
        self.assertEqual(a, [(1,), (2,), (3,), (1, 2)])
        self.assertEqual(len(list(subsets([3, 4, 1, 6], 40))), 14)

    def test_compare_same_incident_with_partial_proof(self):
        q = [0, 6, 1, 2]
        good = row()
        failure = row("a")
        rejected = row()
        rejected["rejected"] = [dict(index=1, reason="当时技力不足")]
        trials = {(1,): row("b"), (2,): rejected, (1, 3): failure}
        r = narrow(q, good, failure, trials)
        self.assertEqual([a["hand"] for a in r["hands"]], [2, 4])
        self.assertEqual(r["other"], 2)
        self.assertFalse(r["minimum"])
        trials[3,] = dict(good, unconfirmed=["时序"])
        self.assertEqual(narrow(q, good, failure, trials)["unknown"], 1)
        trials[3,] = good
        r = narrow(q, good, failure, trials)
        self.assertTrue(r["minimum"])
        self.assertEqual(r["lower_bound"], 2)
        self.assertEqual(incident(rejected), ("reject", 1, "当时技力不足"))
        self.assertTrue(narrow(q, good, rejected, trials)["minimum"])

    def test_mismatched_seed_and_duplicate_indices_rejected(self):
        with self.assertRaises(ValueError):
            narrow([1], row(), dict(row("a"), map_random_seed=3), {})
        for k in ((0, 0), (0, 1), (2,), ()):
            with self.assertRaises(ValueError):
                narrow([1, 2, 0], row(), row("a"), {k: row()})

    def test_two_deployments_counted_separately(self):
        before = row()
        before["field"]["departures"] = [dict(actor="a", frame=10, kind="operator_defeated")]
        after = deepcopy(before)
        after["field"]["departures"] += [
            dict(actor="b", frame=16, kind="retreat"),
            dict(actor="a", frame=18, kind="operator_defeated"),
        ]
        d = earlier_defeat(before, after)
        self.assertEqual((d["actor"], d["frame"], d["occurrence"]), ("a", 18, 2))

    def test_opt_in_requires_mixed_design(self):
        with self.assertRaisesRegex(ValueError, "交错"):
            solve("unused", request=minimal(), isolate_mixed=3)
