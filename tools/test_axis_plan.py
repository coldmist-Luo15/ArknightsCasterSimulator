"""跨图验证从首漏或被拒到实验文件，禁止从复验局选轴。"""

import json
import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from tools.axis_batch import prepare_request
from tools.axis_compare import clean, pending_reason, read_report
from tools.axis_document import load_document
from tools.axis_experiment import BASE, confirm_inputs, diversity, load_study, run_study
from tools.axis_map import write_map
from tools.axis_plan import (
    _following,
    _ranges,
    _reserved,
    _vacant,
    plan,
    save_plan,
    select_batch,
    verdict,
)
from tools.test_axis_simulation import battle, normal


def development(q):
    spec = dict(question="核对原轴", candidates=[], milestones=[])
    return run_study(spec, {BASE: prepare_request(q)}, [(17, 51)])


class CrossStagePlanTests(unittest.TestCase):
    def test_packed_maps_are_bound_to_data_and_not_to_the_editable_axis(self):
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            pack = folder / "original.arkmap"
            q = normal()
            q["actions"][0]["direction"] = "LEFT"
            write_map(pack, root / "mechanics/stages-V079.zip", q)
            setup = dict(question="原包", candidates=[], milestones=[])
            dev = run_study(setup, {BASE: prepare_request(q)}, [(17, 51)], pack=pack)
            with self.assertRaises(ValueError):
                select_batch(dev)
            path = folder / "study"
            save_plan(select_batch(dev, pack=pack), path, pack=pack, evaluate=True)
            result = read_report(path / "comparison.json")
            with self.assertRaises(ValueError):
                load_study(path / "study.json")
            with self.assertRaises(ValueError):
                confirm_inputs(result, "rotate", 2, 42)
            with self.assertRaises(ValueError):
                confirm_inputs(result, "rotate", 2, 42, pack=root / "mechanics/stages-V080.zip")
            spec, _, _ = load_study(path / "study.json", pack=path / "rotate.arkmap")
            self.assertEqual(spec["map_sha256"], dev["batches"][BASE]["map_sha256"])
            _, requests, seeds = confirm_inputs(result, "rotate", 2, 42, pack=path / "rotate.arkmap")
            self.assertEqual(len(seeds), 2)
            self.assertEqual(requests[BASE]["actions"], q["actions"])

    def test_missed_target_is_fixed_by_contact_based_rotation(self):
        q = normal()
        q["actions"][0]["direction"] = "LEFT"
        batch = select_batch(development(q))
        unchanged = deepcopy(batch)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "rotation"
            meta = save_plan(batch, folder, evaluate=True)
            self.assertEqual(meta["status"], "evaluated")
            self.assertEqual(meta["focus"]["until"], 780)
            self.assertEqual(meta["trace"]["coverage"][0]["RIGHT"], [[524, 758]])
            # The second card is affordable earlier but using it before the first steals its deployment cost.
            self.assertEqual([c["name"] for c in meta["candidates"]], ["rotate"])
            self.assertEqual(read_report(folder / "rotate.json")["actions"][0]["direction"], "RIGHT")
            report = read_report(folder / "comparison.json")
            stats = report["comparisons"]["rotate"]
            self.assertEqual(stats["clean"]["rescued"], 1)
            self.assertTrue(any(g.get("completed_later") for g in stats["gates"]))
            self.assertIn("延迟", verdict(stats))
            self.assertTrue(clean(report["batches"]["rotate"]["runs"][0]))
            self.assertEqual((folder / "study.json").is_file(), True)
            with self.assertRaises(ValueError):
                save_plan(batch, folder)
        self.assertEqual(batch, unchanged)

    def test_waiting_for_sp_is_not_used_for_target_gate_or_undeployed_operator(self):
        q = normal()
        q["actions"][3]["frame"] = 1040
        q["actions"].sort(key=lambda x: x["frame"])
        batch = select_batch(development(q))
        meta, variants = plan(batch)
        self.assertEqual(meta["focus"]["frame"], 1040)
        rule = variants["skill"]["actions"][2]["when"]
        self.assertEqual(rule["start"], 1040)
        self.assertLess(rule["end"] + rule["delay"], 3650)
        self.assertEqual(rule["all"], [dict(type="sp_ready", actor="char_141_nights")])
        self.assertEqual(rule["fallback"], "skip")
        q = normal()
        q["actions"][2]["frame"] = 511
        q["actions"].sort(key=lambda x: x["frame"])
        meta, variants = plan(select_batch(development(q)))
        self.assertEqual(variants, {})
        self.assertEqual(meta["status"], "manual")
        self.assertIn("沉睡", meta["focus"]["reason"])

    def test_first_leak_singleton_resolves_in_a_different_map(self):
        path = Path(__file__).resolve().parents[1] / "examples/1-9-passenger-s3-y.json"
        q = json.loads(path.read_bytes())
        batch = select_batch(development(q))
        (r,) = batch["runs"]
        self.assertEqual((len(r["killed_at"]), len(r["leaks"])), (1, 8))
        self.assertFalse(set(r["killed_at"]) & {x["instance"] for x in r["leaks"]})
        meta, variants = plan(batch)
        self.assertEqual(meta["focus"]["target"], "w0-f0-a0-n0")
        self.assertEqual(variants["rotate"]["actions"][0]["direction"], "DOWN")
        self.assertEqual(variants["rotate"]["actions"][1:], q["actions"][1:])
        (win,) = select_batch(development(variants["rotate"]))["runs"]
        self.assertTrue(clean(win))
        self.assertEqual(win["killed_at"][meta["focus"]["target"]], 750)
        self.assertEqual(len(win["killed_at"]), 35)

    def test_no_proposal_on_clean_pending_or_confirmation(self):
        study = development(normal())
        batch = select_batch(study)
        self.assertEqual(plan(batch)[0]["status"], "clean")
        self.assertEqual(select_batch(batch), batch)
        with self.assertRaises(ValueError):
            select_batch(dict(study, purpose="confirmation"))
        with self.assertRaises(ValueError):
            select_batch(dict(batch, map_sha256="different"))
        row = batch["runs"][0]
        row.update(
            scope_status="scenario_inputs",
            scope_clock=dict(fragment_start_frame=950, native_fragment_start_frame=0),
        )
        self.assertEqual(plan(batch)[0]["status"], "pending")
        self.assertIn("原图 F0", pending_reason(row))
        batch["request"]["actions"][0]["frame"] += 1
        with self.assertRaises(ValueError):
            plan(batch)

    def test_move_uses_following_targets_to_choose_between_tied_tiles(self):
        path = Path(__file__).resolve().parents[1] / "examples/axis-plan-1-9.json"
        q = json.loads(path.read_bytes())
        q["actions"][0].update(row=6, col=1)
        b = select_batch(development(q))
        meta, variants = plan(b)
        self.assertEqual(set(variants), {"move"})
        self.assertTrue(all(not x for x in meta["trace"]["coverage"][0].values()))
        trace = meta["trace"]["relocation"]
        self.assertEqual(trace["windows"], [[631, 749]])
        self.assertGreater(trace["follow"]["w0-f0-a1-n0"], 0)
        self.assertFalse(any(k.startswith("_") for k in meta["trace"]))
        self.assertEqual(meta["milestones"][-1]["targets"], ["w0-f0-a1-n0"])
        actions = variants["move"]["actions"]
        self.assertEqual(actions[0], dict(q["actions"][0], row=3, col=8, direction="DOWN"))
        self.assertEqual(actions[1:], q["actions"][1:])
        (result,) = select_batch(development(variants["move"]))["runs"]
        self.assertTrue(clean(result))
        self.assertEqual(len(result["killed_at"]), 35)

    def test_relocation_keeps_other_deployments_and_does_not_move_twice(self):
        q = normal()
        q["actions"][0].update(row=1, col=2)
        b = select_batch(development(q))
        meta, variants = plan(b)
        self.assertEqual(meta["trace"]["relocation"]["checked"], 19 * 4)
        self.assertEqual(variants["move"]["actions"], normal()["actions"])
        q["actions"].append(dict(q["actions"][0], frame=4210))
        self.assertNotIn(0, _ranges(load_document(q), q))

    def test_relocation_respects_special_grid_forbidden_occupied_and_reserved(self):
        path = Path(__file__).resolve().parents[1] / "tools/fixtures/recal/seed-replay.json"
        q = json.loads(path.read_bytes())
        a = q["actions"][0]
        q["actions"] = [a]
        board = load_document(q)
        state = battle(q, a["frame"])
        available = _vacant(board, state, a, _reserved([a]))
        self.assertGreaterEqual(len(available), 5)
        banned, occupied, kept, watched, spare = available[:5]
        board.grid[banned] = replace(board.grid[banned], banned=True)
        state.operators["occupied"] = SimpleNamespace(row=occupied[0], col=occupied[1], handler=None)
        queued = {"row": kept[0], "col": kept[1], "when": {"any": [{"row": watched[0], "col": watched[1]}]}}
        cells = _vacant(board, state, a, _reserved([a, queued]))
        self.assertTrue(set(cells).isdisjoint((banned, occupied, kept, watched)))
        self.assertIn(spare, cells)
        self.assertFalse(_vacant(board, state, a, _reserved([a, dict(when={"all": [a]})])))

    def test_follow_targets_include_tied_tasks_and_never_look_past_missing_evidence(self):
        row = dict(
            leaks=[dict(instance=k, frame=f) for k, f in zip("abcd", (5, 9, 9, 11))],
            killed_at={"x": 4, "y": 8, "z": 12},
        )
        self.assertEqual(_following(row, dict(target="a", until=5)), {"b": 9, "c": 9, "y": 8})
        self.assertEqual(_following(row, dict(until=5)), {})
        self.assertEqual(_following(dict(leaks=[{}]), dict(target="a", until=5)), {})

    def test_summary_variation_counts_results_not_seeds(self):
        r = dict(
            outcome="win",
            scope_status="observed",
            battle_random_seed=1,
            map_random_seed=2,
            killed_at={"x": 10},
            leaks=[],
            rejected=[],
        )
        b = dict(r, battle_random_seed=4, map_random_seed=3)
        self.assertEqual(diversity([r, b]), dict(battle_seeds=2, map_seeds=2, known=2, distinct=1))
        self.assertEqual(diversity([r, dict(b, killed_at={"x": 11})])["distinct"], 2)
        self.assertEqual(diversity([r, dict(b, scope_status="unconfirmed")])["known"], 1)


if __name__ == "__main__":
    unittest.main()
