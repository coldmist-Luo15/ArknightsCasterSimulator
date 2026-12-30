"""合约同种子续算必须与独立整局在整份轨迹、回执与训练点上一致。"""

import unittest
from copy import deepcopy
from pathlib import Path

from tools.contract_branch import Opening, shared_frame
from tools.contract_replay import _family, _one
from tools.contract_search import rules_for
from tools.eval_seeds import read_json

INPUTS = Path(__file__).resolve().parents[1] / "runs/2026-12-30-contract-search/inputs"


class SameOpeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arc = read_json(INPUTS / "arc-881.json")
        cls.ink = read_json(INPUTS / "dimo-D22.json")

    def test_divergence_is_before_the_whole_frame(self):
        a = {"actions": [{"frame": 120}, {"frame": 320}, {"frame": 320, "op": 1}]}
        b = deepcopy(a)
        b["actions"][-1].update(op=2)
        self.assertEqual(shared_frame([a, b]), 320)
        self.assertIsNone(shared_frame([a, a]))
        self.assertIsNone(shared_frame([a, dict(b, map_random_seed=2)]))
        self.assertIsNone(shared_frame([a, dict(b, crisis_rune_ids=["one"])]))
        self.assertIsNone(shared_frame([a, dict(b, squad=["one"])]))
        self.assertEqual(shared_frame([a, dict(b, actions=b["actions"][:-1])]), 320)
        b["actions"][-1].update(frame=121)
        self.assertEqual(shared_frame([a, b]), 121)
        b["actions"][-1].update(when={})
        self.assertIsNone(shared_frame([a, b]))

    def _equal(self, q, i):
        a = deepcopy(q)
        at = a["actions"][i]["frame"]
        a["actions"][i]["frame"] += 1
        score = rules_for(q).selection(q)[1]["score"]
        pair = (q["battle_random_seed"], q["map_random_seed"])
        jobs = [("baseline", q, pair, score, True), ("changed", a, pair, score, True)]
        full = _one(jobs[1])
        base, branch = _family(jobs)
        self.assertEqual(base[1]["snapshot_frames"], [])
        self.assertEqual(branch[1]["snapshot_frames"], [at - 1])
        self.assertLess(branch[1]["first_rng_frame"], at)
        self.assertTrue(branch[3])
        self.assertEqual(full[1]["replay_sha256"], branch[1]["replay_sha256"])
        branch[1]["snapshot_frames"] = []
        self.assertEqual(full, branch)

    def test_beams_rebirth_and_traffic(self):
        self._equal(self.arc, 23)

    def test_ink_targets_and_rng(self):
        self._equal(self.ink, -3)

    def test_other_seed_or_earlier_order_cannot_restore(self):
        from tools.axis_batch import Runner

        q = self.ink
        pair = (q["battle_random_seed"], q["map_random_seed"])
        cache = Opening(1100)
        for b, change, expected in [
            (pair, False, []),
            ((pair[0] + 1, pair[1]), False, []),
            (pair, True, []),
            (pair, False, [1099]),
        ]:
            t = deepcopy(q)
            if change:
                t["actions"][1]["frame"] += 1
            runner = Runner(t)
            r = runner.run(0, b, monitor_factory=cache.factory)
            self.assertEqual(r["snapshot_frames"], expected)
        self.assertEqual(cache.hits, 1)
