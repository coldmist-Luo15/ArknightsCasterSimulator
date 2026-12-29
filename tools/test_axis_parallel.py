"""少量种子下并行比较多条互不复用的轴。"""

from copy import deepcopy
from threading import Event
from unittest import TestCase

from tools.axis_experiment import DevelopmentPool, _partitions, run_study
from tools.axis_solve import snapshot
from tools.test_axis_tolerance import minimal


class SmallPoolTests(TestCase):
    def test_groups_partition_every_branch_once(self):
        labels = ["baseline", "first", "second", "third"]
        self.assertEqual(_partitions(labels, 4, 1), [[v] for v in labels])
        self.assertEqual(_partitions(labels, 3, 2), [labels[::2], labels[1::2]])
        self.assertEqual(_partitions(labels, 2, 2), [labels])
        self.assertEqual(_partitions(labels, 32, 1), [[v] for v in labels])

    def test_complete_before_progress_and_preserve_seed_order(self):
        q = minimal()
        qs = {"baseline": q}
        candidates = []
        for i in [2, 4]:
            name = f"wait_{i}"
            v = deepcopy(q)
            v["actions"][0]["when"]["delay"] += i
            qs[name] = v
            candidates.append(dict(name=name, family=name, hypothesis="晚下"))
        pairs = [[21, 31], [11, 12]]
        spec = dict(question="并行分组", milestones=[], candidates=candidates)
        single = run_study(spec, qs, pairs, workers=1, digest=True)
        state = Event()
        with DevelopmentPool(3, state) as pool:
            for count in [1, 2]:
                seen = []
                multi = run_study(
                    spec,
                    qs,
                    pairs[:count],
                    workers=3,
                    cancel=state,
                    digest=True,
                    development_pool=pool,
                    progress=lambda i, n: seen.append((i, n)),
                )
                self.assertEqual(seen, [(i + 1, count) for i in range(count)])
                self.assertEqual(multi["evaluations"], len(qs) * count)
                self.assertEqual(multi["completed"], list(qs))
                for key, b in multi["batches"].items():
                    self.assertEqual([r["index"] for r in b["runs"]], list(range(1, count + 1)))
                    self.assertEqual(snapshot(b["runs"]), snapshot(single["batches"][key]["runs"][:count]))
