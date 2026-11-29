"""Regression probes at trigger boundaries, independent of projectile hit callbacks."""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_special_start import resolve_special_start
from arkengine.opening_scene import PinnedTables


class SpecialStartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def run_start(self,name,slot,**inputs):
        c = resolve_caster_loadout(self.tables,name,slot,"X")
        asset = caster_prefab_evidence(self.tables,c["operator_id"],slot,
                                      module_id=c["module"],module_level=c["module_level"])
        inputs.setdefault("sp", c["skill_row"]["spData"]["spCost"])
        return resolve_special_start(self.tables,asset,frame=100,**inputs)

    def test_toggle(self):
        for toggled,frames in ((False,10),(True,60)):
            for phase,shift in (("input",-1),("after_tick",0)):
                for view in ("Front","Back"):
                    r = self.run_start("林",1,toggled=toggled,phase=phase,facing=view)
                    self.assertEqual(100+frames+shift,r["cast_frame"])
                    self.assertEqual(r["cast_frame"],r["spell_frame"])
                    self.assertEqual([r["cast_frame"]],[e["frame"] for e in r["events"] if e["kind"]=="reduce_sp"])
                    self.assertEqual([0 if toggled else 1],[e["mode"] for e in r["events"] if e["kind"]=="switch_mode"])
        self.assertEqual("insufficient_sp",self.run_start("林",1,toggled=False,sp=0)["status"])
        self.assertEqual(100,self.run_start("荒芜拉普兰德",1,toggled=False)["cast_frame"])

    def test_replace(self):
        for n,k in (("刻俄柏",1),):
            self.assertEqual("requires_trigger_search_result",self.run_start(n,k,source="auto_tick")["status"])
            for callback,force in (("auto_tick",False),("before_attack",True)):
                r = self.run_start(n,k,source=callback,trigger_search_passed=True)
                self.assertEqual("replacement_registered",r["status"])
                self.assertEqual(force,r["events"][1]["force"])
                self.assertIsNone(r["spell_frame"])
                self.assertEqual(0,r["sp_after"])
            r = self.run_start(n,k,source="before_attack",current_replacement=True,sp=0)
            self.assertEqual("replacement_already_registered",r["status"])
            self.assertFalse(any(e["kind"]=="reduce_sp" for e in r["events"]))
        for n,k in (("艾雅法拉",2),("伊芙利特",2)):
            self.assertEqual("no_tick_trigger",self.run_start(n,k,source="auto_tick")["status"])
            self.assertEqual("replacement_registered",self.run_start(n,k,source="before_attack")["status"])


if __name__ == "__main__":
    unittest.main()
