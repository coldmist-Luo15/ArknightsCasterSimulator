"""在隐藏的本地 Tk 实例中检查编辑和报告窗口的回调。"""
import gc
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from unittest.mock import patch

from tools.axis_batch import MODES, SAMPLING, export_report
from tools.axis_document import MORPH
from tools.axis_map import read_document, write_map

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "win32", "Windows 面板")
class DialogTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk

        from tools.axis_panel import Panel
        self.errors = []
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        folder = Path(self.tmp.name)
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = lambda kind, exc, trace:self.errors.append(str(exc))
        self.addCleanup(self.close)
        self.enterContext(patch("tkinter.messagebox.showerror", side_effect=lambda title,message,**k:self.errors.append(str(message))))
        example = read_document(ROOT/"examples/axis-arclight.json")
        path=folder/"示例.arkmap"
        write_map(path, ROOT/"mechanics/stages-arclight-V079.zip", example)
        self.panel=Panel(self.root,path,library=folder/"关卡存放器")

    def close(self):
        self.panel.cancel()
        self.panel.pool.shutdown(wait=True,cancel_futures=True)
        self.root.destroy()
        del self.root, self.panel
        gc.collect()
        self.assertEqual(self.errors,[])

    def drive(self, predicate):
        limit=monotonic()+50
        while not predicate() and not self.errors and monotonic()<limit:
            self.root.update()
            sleep(.02)
        self.assertEqual(self.errors,[])
        self.assertTrue(predicate())

    def test_plan_from_an_unsaved_axis_keeps_map_and_original_group(self):
        p = self.panel
        folder = Path(self.tmp.name)
        path = folder/"普通图.arkmap"
        source = read_document(ROOT/"examples/0-4-iris-haze-s2.json")
        write_map(path, ROOT/"mechanics/stages-V079.zip", source)
        self.assertTrue(p.load_path(path))
        p.data["actions"][0]["direction"] = "LEFT"
        p.dirty = True
        p.simulate()
        dlg = p.batch
        dlg.workers.set("1")
        dlg.method.set(SAMPLING["original"])
        dlg.choose_sampling()
        dlg.start()
        self.drive(lambda: dlg.report is not None)
        button = next(w for w in dlg.results_buttons if w.cget("text") == "找下一手")
        with patch("tkinter.filedialog.askdirectory", return_value=str(folder)):
            button.invoke()
        self.drive(lambda: dlg.worker is None and dlg.win.grab_current() is not dlg.win)
        win = dlg.win.grab_current()
        dest, = folder.glob("调轴实验-*")
        original = read_document(dest / "original.json")
        candidate = read_document(dest / "rotate.arkmap")
        self.assertEqual(candidate["actions"], source["actions"])
        self.assertFalse((dest / "comparison.json").exists())
        self.assertEqual(original["request"]["actions"][0]["direction"],"LEFT")
        self.assertEqual(read_document(dest/"study.json")["pairs"],original["pairs"])
        self.assertEqual(read_document(path),source)
        self.assertTrue(p.dirty)
        self.assertEqual(p.data["actions"][0]["direction"],"LEFT")
        win.destroy()
        with patch("tkinter.filedialog.askopenfilename", return_value=str(dest/"original.json")):
            dlg.method.set(SAMPLING["pool"])
            dlg.choose_sampling(True)
        self.assertEqual(list(map(list,dlg.pool)), original["pairs"])
        dlg.close()

    def test_plan_can_stop_and_repeat_evaluation_without_replacing_current_batch(self):
        p = self.panel
        root = Path(self.tmp.name)
        source = read_document(ROOT/"examples/axis-plan-1-9.json")
        source["actions"][0].update(row=6, col=1)
        path = root/"换位.arkmap"
        write_map(path, ROOT/"mechanics/stages-V079.zip", source)
        self.assertTrue(p.load_path(path))
        p.simulate()
        dlg = p.batch
        dlg.workers.set("2")
        dlg.pool = [(17,51), (21,31), (82,67)]
        dlg.method.set(SAMPLING["pool"])
        dlg.choose_sampling()
        dlg.start()
        self.drive(lambda: dlg.report is not None)
        report = dlg.report
        self.assertFalse(dlg.evaluate_plan.get())
        dlg.verify_box.invoke()
        button = next(w for w in dlg.results_buttons if w.cget("text") == "找下一手")
        for stop in (True, False):
            dest = root/("中止" if stop else "整组")
            dest.mkdir()
            with patch("tkinter.filedialog.askdirectory", return_value=str(dest)):
                button.invoke()
            if stop:
                self.drive(lambda: "正在验证原轴" in dlg.note.get())
                dlg.stop_button.invoke()
            self.drive(lambda: dlg.worker is None and dlg.win.grab_current() is not dlg.win)
            saved, = dest.glob("调轴实验-*")
            plan = read_document(saved/"plan.json")
            self.assertEqual(plan["status"], "cancelled" if stop else "evaluated")
            self.assertTrue((saved/"move.arkmap").exists())
            self.assertIs(dlg.report, report)
            self.assertIs(p.last_report, report)
            self.assertEqual(read_document(path),source)
            self.assertEqual(read_document(saved/"original.json")["pairs"],list(map(list,report["pairs"])))
            self.assertEqual(str(dlg.stop_button.cget("state")), "disabled")
            if stop:
                self.assertFalse((saved/"comparison.json").exists())
                self.assertFalse((saved/"comparison.md").exists())
            else:
                result = read_document(saved/"comparison.json")
                self.assertEqual(result["comparisons"]["move"]["clean"]["rescued"], 3)
                self.assertEqual(result["batches"]["move"]["pairs"], list(map(list, report["pairs"])))
                for b in result["batches"].values():
                    self.assertEqual([r["index"] for r in b["runs"]],[1,2,3])
                self.assertTrue((saved/"comparison.md").exists())
            dlg.win.grab_current().destroy()
        dlg.close()

    def test_edit_and_filter_an_axis_without_changing_others(self):
        p=self.panel
        self.assertEqual(len(p.tree.get_children()),84)
        self.assertEqual(p.quick_indices,[10,24,34,46])
        p.only_rules.set(True)
        p.filter_tree()
        self.assertEqual(p.tree.get_children(),("10","24","34","46"))
        p.quick.selection_set(2)
        p.jump_rule(edit=True)
        self.assertEqual(p.row,34)
        old=p.data["actions"][34]
        self.assertEqual(p.rule.build(True),old)
        self.assertNotIn("when",p.rule.build(False))
        p.rule.add({"type":"deployed","actor":MORPH})
        group = dict(type="group_kills", targets=["w0-f2-a0-n0", "w0-f1-a3-n0"], value=1)
        p.rule.add(group)
        p.rule.logic.set("任一满足")
        p.rule.delay.set("3")
        p.rule.stable.set("2")
        p.rule.save()
        new=p.data["actions"][34]
        self.assertIn("any",new["when"])
        self.assertEqual(new["when"]["delay"],3)
        self.assertEqual(new["when"]["any"][-1], group)
        self.assertEqual(new["when"]["stable_frames"], 2)
        self.assertTrue(p.dirty)
        p.axis_mode.set(MODES["fixed"])
        p.change_mode()
        self.assertFalse(any("when" in a for a in p.source.data["actions"]))
        self.assertEqual(len(p.quick_indices),4)
        self.assertTrue(p.save())
        self.assertEqual(read_document(p.path)["actions"][34],new)
        p.frame.set("")
        p.conditions(None)
        self.assertEqual(p.rule.frame.get(),"0")
        p.rule.win.destroy()

    def test_report_leak_jump_reopens_and_draws_again(self):
        p=self.panel
        p.simulate()
        dlg=p.batch
        self.assertEqual(dlg.method.get(),SAMPLING["random"])
        dlg.group.set("按敌种")
        dlg.refresh_leaks()
        dlg.workers.set("1")
        dlg.count.set("1")
        with patch("tools.axis_batch.secrets.randbits",side_effect=[1509451304,1043392947]):
            dlg.start()
        self.drive(lambda:dlg.report is not None)
        path = Path(self.tmp.name) / "原轴.json"
        dest = path.with_name("逐局对照.json")
        export_report(path, dlg.report)
        with patch("tkinter.filedialog.askopenfilename", return_value=str(path)):
            dlg.compare_report()
        comparison = dlg.win.grab_current()
        self.assertNotEqual(comparison, dlg.win)
        def descendants(w):
            for child in w.winfo_children():
                yield child
                yield from descendants(child)
        button = next(w for w in descendants(comparison)
                      if w.winfo_class() == "TButton" and w.cget("text") == "保存逐局对照")
        with patch("tkinter.filedialog.asksaveasfilename", return_value=str(dest)):
            button.invoke()
        self.assertEqual(read_document(dest)["net"], 0)
        comparison.destroy()
        self.assertEqual(dlg.current["first_leak"]["frame"],4838)
        self.assertEqual(len(dlg.leaks.get_children()),1)
        self.assertIn("通过 0 / 1", p.axis_hint.get())
        dlg.view_run()
        self.assertEqual(p.frame.get(),"4837")
        self.assertEqual(p.preview["battle_random_seed"],1509451304)
        self.drive(lambda:p.view and p.view.frame==4837)
        self.assertIn("w0-f6-a1-n0",{e["instance"] for e in p.view.enemies})
        p.reset_preview()
        self.assertIsNone(p.preview)
        p.simulate()
        self.assertEqual(p.batch.current["index"],1)
        p.batch.method.set(SAMPLING["original"])
        p.batch.choose_sampling()
        p.batch.start()
        self.drive(lambda:p.batch.report is not None)
        self.assertEqual(p.batch.report["pass_count"],1)
        self.assertEqual(p.batch.method.get(),SAMPLING["random"])
        self.assertEqual(len(p.batch.rules.get_children()),4)
        p.batch.close()


if __name__=="__main__":
    unittest.main()
