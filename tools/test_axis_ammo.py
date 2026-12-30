"""同一批消耗多发的诊断、普通回卡和完整少人回放。"""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from .axis_ammo import APHRIS, isolated_group
from .axis_compare import clean, read_report
from .axis_decisions import field_evidence
from .axis_review import ReplayRunner
from .axis_solve import solve
from .axis_tolerance import postpone


class MagazineTests(unittest.TestCase):
    def test_group_joins_routes_but_not_fragments_or_duplicate_hits(self):
        tasks = {
            k: SimpleNamespace(enemy="wolf", due=300, group=(0, fragment, k, "wolf"))
            for k, fragment in zip("abcd", (0, 0, 0, 1))
        }
        shots = [dict(targets=hit) for hit in (["a"], ["a"], ["b"], ["c", "a"], ["d"], [])]
        born = dict(a=40, b=80, c=100, d=120)
        self.assertEqual(isolated_group(shots, tasks, born, 60, 30), (2, -300, "b"))
        self.assertIsNone(isolated_group(shots, tasks, born, 80, 30))
        tasks["a"].due = 111
        self.assertIsNone(isolated_group(shots, tasks, born, 60, 30))

    def test_readiness_comes_from_stock_receipt(self):
        def at(t, kind, **fields):
            return dict(frame=t, kind=kind, operator_id=APHRIS, **fields)

        events = [
            at(1, "relay_capacity", delta=2),
            at(2, "beam_spell", targets=["a", "b"], remaining_ammo=0),
            at(5, "relay_ready", ready=1),
            at(8, "relay_capacity", delta=-2),
            at(9, "relay_ready", ready=0),
            at(12, "relay_ready", ready=1),
            at(18, "relay_ready", ready=1),
            at(20, "relay_capacity", delta=2),
        ]
        a, b = field_evidence(events, [], {}, {})["magazines"]
        self.assertEqual((a["start"], a["end"], a["ready"]), (1, 8, 12))
        self.assertEqual(a["shots"], [dict(frame=2, targets=["a", "b"], left=0)])
        self.assertNotIn("ready", b)
        self.assertNotIn("end", b)
        self.assertNotIn("magazines", field_evidence([], [], {}, {}))

    def test_stage_only_solo_and_late_press(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "study"
            report = solve(root, stage="hard_05-01", budget=10, rounds=3, trials=1, base=3215109)
            chosen = report["versions"]["V079"]
            q = read_report(root / "V079/retained.json")
            self.assertIsNone(report["reference_sha256"])
            self.assertEqual(report["config"], {})
            self.assertLessEqual(chosen["unique"], 10)
            self.assertEqual(chosen["status"], "clean")
            self.assertEqual([a["operator_id"] for a in q["squad"]], [APHRIS])
            self.assertEqual(sum(a["kind"] == "relay_deploy" for a in q["actions"]), 7)
            casts = [a for a in q["actions"] if a["kind"] == "skill"]
            self.assertEqual(len(casts), 2)
            self.assertIn("enemy_spawn", [g["type"] for g in casts[-1]["when"]["all"]])
            final = q["actions"][-1]
            self.assertNotIn("sp_ready", [g["type"] for g in final["when"]["all"]])
            later = deepcopy(q)
            postpone([a for a in later["actions"] if a["kind"] == "skill"][-1], 2)
            for v in (q, later):
                row = ReplayRunner(v, [], digest=True).run(0, tuple(report["pairs"][0]))
                self.assertTrue(clean(row))
                self.assertEqual(len(row["killed_at"]), 62)
                self.assertEqual(row["receipt_counts"], {"已执行": len(v["actions"])})
                rounds = row["field"]["magazines"]
                self.assertEqual([len(m["shots"]) for m in rounds], [20, 20])
                self.assertGreater(final["frame"], rounds[-1]["ready"])


if __name__ == "__main__":
    unittest.main()
