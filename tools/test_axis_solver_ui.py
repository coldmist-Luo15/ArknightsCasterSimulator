"""窗口不写回原轴。用真实 Tk 控件、线程、实验目录和原生回放做验证。"""

import gc
import gzip
import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from unittest.mock import patch

from tools.axis_map import read_map, write_map
from tools.axis_solver_ui import (
    DRAFT,
    INPUT,
    REFERENCE,
    _verdict,
    offered,
    stage_options,
)
from tools.eval_seeds import fingerprint, write_json
from tools.test_axis_simulation import normal

ROOT = Path(__file__).resolve().parents[1]


class SetupTests(unittest.TestCase):
    def test_map_constraints_and_names(self):
        q = dict(stage_id="a", recal_rune_ids=["p"], excluded_operator_ids=["x"])
        config = dict(excluded=["y"])
        self.assertEqual(stage_options(q, "a", config), dict(excluded=["x", "y"], recal_rune_ids=["p"]))
        self.assertEqual(stage_options(q, "b", config), config)
        with self.assertRaises(ValueError):
            stage_options(q, "a", dict(recal_rune_ids=["q"]))
        self.assertEqual(config["excluded"], ["y"])
        self.assertEqual(_verdict({})[0], "待核")
        self.assertEqual(
            _verdict(
                dict(
                    status="clean",
                    retained={"verified": True},
                    confirmation=dict(verified=True, clean=1, evaluated=2),
                )
            )[0],
            "新局未全守",
        )

    def test_reject_tampered_request_and_changed_map(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            q = normal()
            s = dict(retained=dict(hash=fingerprint(q)))
            p = root / "V079/retained.json"
            p.parent.mkdir()
            write_json(p, q)
            self.assertEqual(offered(root, "V079", s, None)[0], q)
            lost = dict(s, acceptance=dict(status="regression"), confirmation=dict(verified=True))
            self.assertEqual(_verdict(lost)[0], "新局有退步")
            with self.assertRaisesRegex(ValueError, "退步"):
                offered(root, "V079", lost, None)
            with self.assertRaises(ValueError):
                offered(root, "V079", dict(s, map_sha256="wrong"), None)
            write_json(p, dict(q, actions=[]))
            with self.assertRaises(ValueError):
                offered(root, "V079", s, None)


@unittest.skipUnless(sys.platform == "win32", "Windows 面板")
class WindowTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk

        from tools.axis_panel import Panel

        self.errors = []
        self.tmp = self.enterContext(TemporaryDirectory())
        self.folder = Path(self.tmp)
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = lambda kind, exc, trace: self.errors.append(repr(exc))
        self.addCleanup(self.shutdown)
        self.enterContext(patch("tkinter.filedialog.askdirectory", return_value=self.tmp))
        self.enterContext(
            patch("tkinter.messagebox.showerror", side_effect=lambda title, m, **k: self.errors.append(str(m)))
        )
        self.path = self.folder / "原图.arkmap"
        q = normal()
        write_map(self.path, ROOT / "mechanics/stages-V079.zip", q)
        self.panel = Panel(self.root, self.path, library=self.folder / "library")

    def shutdown(self):
        self.panel.cancel()
        self.panel.pool.shutdown(wait=True, cancel_futures=True)
        self.root.destroy()
        del self.panel, self.root
        gc.collect()
        self.assertEqual(self.errors, [])

    def drive(self, d):
        until = monotonic() + 180
        while d.worker and not self.errors and monotonic() < until:
            self.root.update()
            sleep(0.02)
        self.root.update()
        self.assertFalse(d.worker, d.status.get())
        self.assertEqual(self.errors, [])

    def test_launch_cancel_repeat_use_copy(self):
        p = self.panel
        p.simulate()
        p.batch.solve_btn.invoke()
        d = p.solver
        self.assertEqual(d.route.get(), INPUT)
        d.values["trials"].set(1)
        d.values["workers"].set(1)
        d.values["rounds"].set(0)
        d.values["budget"].set(1)
        first = deepcopy(p.data)
        raw = self.path.read_bytes()
        self.assertEqual(d.params()["pack"], self.path)
        d.start_btn.invoke()
        d.stop_btn.invoke()
        self.drive(d)
        self.assertIsNone(d.result)
        self.assertEqual(first, p.data)
        d.start_btn.invoke()
        self.drive(d)
        self.assertIsNotNone(d.result, d.status.get())
        self.assertEqual(first, p.data)
        self.assertEqual(d.selected()[0], "V079")
        self.assertIn("实收时机", d.detail.get("1.0", "end"))
        self.assertTrue((d.folder / "decision.md").exists())
        self.assertTrue((d.folder / "brief.json").exists())
        d.use_btn.invoke()
        self.assertEqual(read_map(next(d.folder.glob("导入前-*.arkmap"))), first)
        self.assertEqual(raw, self.path.read_bytes())
        self.assertIsNone(p.path)
        self.assertEqual(p.pack, self.path)
        self.assertTrue(p.dirty)

    def test_using_history_does_not_drop_map_pack_or_edit_current_file(self):
        from tools.axis_batch import run_batch
        from tools.axis_draft import draft
        from tools.axis_experiment import excluded_pairs

        p = self.panel
        p.auto_solve()
        d = p.solver
        d.route.set(REFERENCE)
        d.sync()
        self.assertFalse(d.can_reference)
        with self.assertRaises(ValueError):
            d.params()
        old = deepcopy(p.data)
        uid = "char_338_iris"
        d.config = dict(
            pool=[dict(operator_id=uid, skill=2, module="uniequip_002_iris")], required=[uid], limit=1
        )
        q = draft("main_00-04", **d.config)["plans"][0]["request"]
        batch = run_batch(q, None, [(8, 19)], 1)
        request = self.folder / "基准轴.json.gz"
        report = self.folder / "批跑.json.gz"
        other = self.folder / "旧局.json"
        for path, data in [(request, q), (report, batch)]:
            path.write_bytes(gzip.compress(json.dumps(data).encode("utf8")))
        write_json(other, [[9, 14]])
        with patch("tkinter.filedialog.askopenfilename", return_value=str(request)):
            d.reference_btn.invoke()
        self.assertEqual(d.params()["reference"], q)
        modal = d.excludes()
        with patch("tkinter.filedialog.askopenfilenames", return_value=(str(report), str(other))):
            modal.add(True)
        with patch("tkinter.filedialog.askopenfilenames", return_value=(str(other),)):
            modal.add(False)
        self.assertEqual(len(modal.view.get_children()), 2)
        modal.limit.set("1")
        modal.save()
        self.assertEqual(d.counterexamples, [report])
        self.assertEqual(d.exclude, [other])
        self.assertEqual(d.case_limit, 1)
        modal = d.excludes()
        modal.view.selection_set("0")
        modal.remove()
        modal.win.destroy()
        self.assertEqual(d.counterexamples, [report])
        for key, n in dict(trials=1, budget=1, workers=1, rounds=0).items():
            d.values[key].set(n)
        d.start_btn.invoke()
        self.drive(d)
        self.assertIsNotNone(d.result, d.status.get())
        self.assertIsNone(d.used_pack)
        self.assertEqual(old, p.data)
        self.assertEqual(d.result["reference_sha256"], fingerprint(q))
        self.assertEqual(len(d.result["history"]["sources"]), 1)
        self.assertTrue(excluded_pairs(d.result).issuperset(excluded_pairs([[9, 14], [8, 19]])))
        self.assertIn("开发反例", d.detail.get("1.0", "end"))
        d.close()

    def test_builtin_reference_obeys_mode_and_no_implicit_cutoff(self):
        p = self.panel
        q = normal()
        p.install(q, None, True)
        p.auto_solve()
        d = p.solver
        d.route.set(REFERENCE)
        d.sync()
        self.assertTrue(d.can_reference)
        self.assertEqual(d.params()["reference"], q)
        d.reference = self.folder / "旧局.json"
        write_json(d.reference, dict(q, end_frame=1840))
        with self.assertRaises(ValueError):
            d.params()
        d.reset_reference()
        self.assertEqual(d.params()["reference"], q)
        d.close()

    def test_no_squad_and_constraints(self):
        p = self.panel
        p.install(dict(stage_id="main_00-04", squad=[], actions=[]), None, True)
        p.auto_solve()
        d = p.solver
        self.assertEqual(d.route.get(), DRAFT)
        d.config = {"max_operators": 1}
        opts = d.params()
        self.assertNotIn("pack", opts)
        self.assertEqual(opts["stage"], "main_00-04")
        self.assertEqual(opts["config"], d.config)
        d.values["trials"].set(0)
        with self.assertRaises(ValueError):
            d.params()
        d.close()
