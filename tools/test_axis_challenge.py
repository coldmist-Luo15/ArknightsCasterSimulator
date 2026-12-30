"""首局全守后的开发补测，必须在独立复验之前完成。"""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.axis_challenge import choose, finalists
from tools.axis_compare import read_report
from tools.axis_experiment import excluded_pairs
from tools.axis_solve import solve
from tools.eval_seeds import fingerprint, stream_key
from tools.test_axis_solve import batch


def sequence(prices, results, *, offset=0):
    items = []
    for price, outcome in zip(prices, results, strict=True):
        b = batch(*outcome)
        for row, pair in zip(b["runs"], b["pairs"], strict=True):
            pair[0] += offset
            row["battle_random_seed"] += offset
        b["request"]["actions"] = [{"frame": i} for i in range(price)]
        b["request_sha256"] = fingerprint(b["request"])
        items.append(b)
    return items


class ChallengeTests(unittest.TestCase):
    def test_only_three_policies_and_no_cherry_picking(self):
        items = sequence([4, 3, 2, 1], [[0]] * 4)
        pool = {x["request_sha256"]: x for x in items}
        choices = finalists(pool, items[-1])
        self.assertEqual([len(b["request"]["actions"]) for b in choices.values()], [4, 2, 1])
        extra = dict(zip(choices, sequence([4, 2, 1], [[0, 0], [0, 0], [3, 0]], offset=20), strict=True))
        self.assertEqual(choose(choices, extra), "previous")
        extra["previous"]["runs"][0]["receipt_counts"] = {"未确认": 1}
        self.assertEqual(choose(choices, extra), "baseline")
        extra["baseline"]["runs"][0]["unconfirmed"] = ["x"]
        self.assertEqual(choose(choices, extra), "provisional")
        extra["provisional"]["runs"][1]["unconfirmed"] = ["x"]
        self.assertIsNone(choose(choices, extra))

    def test_spare_slot_for_equal_cost_position(self):
        def samples(outcomes, offset):
            items = sequence([4, 1, 1, 1], outcomes, offset=offset)
            for i, item in enumerate(items):
                item["request"]["actions"][0].update(operator_id="a", kind="deploy", row=0, col=i)
                item["request_sha256"] = fingerprint(item["request"])
            return items

        items = samples([[0]] * 4, 0)
        choices = finalists({b["request_sha256"]: b for b in items}, items[1])
        self.assertEqual(list(choices), ["baseline", "provisional", "alternate_2"])
        extra = samples([[0, 0], [3, 3], [0, 0], [4, 0]], 50)
        self.assertEqual(choose(choices, dict(zip(choices, extra[:3], strict=True))), "alternate_2")

    def test_does_not_exchange_a_guarded_success_or_accept_a_duplicate(self):
        a, b = sequence([3, 1], [[0], [0]])
        opts = finalists(dict(a=a, b=b), b)
        x, y = sequence([3, 1], [[0, 5, 4], [3, 0, 0]], offset=20)
        self.assertEqual(choose(opts, dict(baseline=x, provisional=y)), "baseline")
        with self.assertRaisesRegex(ValueError, "重复"):
            choose(opts, opts)
        changed = deepcopy(x)
        changed["request"]["actions"].clear()
        with self.assertRaisesRegex(ValueError, "不一致"):
            choose(opts, dict(baseline=changed, provisional=y))

    def test_challenge_is_excluded_from_holdout_and_reused_reports(self):
        q = read_report(Path(__file__).resolve().parents[1] / "examples" / "axis-plan-1-9.json")
        q["actions"][0]["direction"] = "DOWN"
        with TemporaryDirectory() as d:
            p = Path(d) / "round"
            result = solve(
                p, request=q, budget=1, trials=1, base=351, challenge=2, confirm=1, confirm_base=650
            )
            extra = result["challenge_pairs"]
            self.assertEqual(len(extra), 2)
            group = next(iter(result["versions"].values()))
            self.assertEqual(group["challenge"]["status"], "clean")
            self.assertEqual(group["challenge"]["evaluations"], 2)
            self.assertEqual(group["acceptance"]["status"], "clean")
            saved = read_report(p / "search.json")
            self.assertEqual(len(excluded_pairs(saved)), 4)
            self.assertTrue(set(map(stream_key, extra)) <= excluded_pairs(saved))
            other = Path(d) / "new"
            with self.assertRaisesRegex(ValueError, "补测"):
                solve(other, request=q, base=351, trials=1, challenge=2, exclude=[saved])
            self.assertFalse(other.exists())


if __name__ == "__main__":
    unittest.main()
