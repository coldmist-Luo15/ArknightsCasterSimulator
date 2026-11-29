"""Smoke and edge checks against the selected V079 boards, including mutually exclusive modules."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_drone_chain_mystic import execute_caster_branch
from arkengine.opening_scene import PinnedTables


class CasterBranchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def fire(self, op, slot, module, kind, **kwargs):
        loadout = resolve_caster_loadout(self.tables, op, slot, module)
        return execute_caster_branch(self.tables, loadout, dict(frame=30, kind=kind, **kwargs))["result"]

    def test_goldenglow(self):
        row = dict(id="g", res=40, hp=4000)
        event = dict(target=row, prior_same_target_hits=4, previous_target="other", explosion_stack=1, roll=.99)
        for s in (1, 2, 3):
            base = self.fire("澄闪", s, None, "drone_hit", **event)
            mod = self.fire("澄闪", s, "X", "drone_hit", **event)
            self.assertEqual((.2, .35), (base["damage_scale"], mod["damage_scale"]))
            self.assertEqual(2, base["explosion_stack"])
        event.update(explosion_stack=40, explosion_targets=[row])
        explosion = self.fire("澄闪", 3, "Y", "drone_hit", **event)
        self.assertEqual((1, 0.5), (explosion["explosion_stack"], explosion["sluggish_seconds"]))
        self.assertEqual("g", explosion["hits"][0]["id"])

    def test_lappland(self):
        rows = [dict(id="a", moving=True, row=0, col=1),dict(id="b", moving=False,row=1,col=0)]
        self.assertEqual("b", self.fire("荒芜拉普兰德", 1, "X", "drone_lock", talent_stage=1,
                                       targets=rows, choice_index=0)["target"])
        hit = self.fire("荒芜拉普兰德", 2, None, "drone_hit", talent_stage=2,
                        previous_target=None, prior_same_target_hits=0, roll=.03,
                        target=dict(id="enemy", hp=2000, res=10, character_type=False))
        self.assertEqual((1,2), (hit["fear_seconds"],hit["silence_seconds"]))
        lock = self.fire("荒芜拉普兰德", 3, None, "drone_lock", talent_stage=2,
                         drone=dict(row=0,col=0), caster=dict(row=0,col=1), targets=rows)
        self.assertEqual("a",lock["target"])

    def test_veen(self):
        for s in (1, 2, 3):
            state = self.fire("维伊", s, "Y", "store", energy_units=2)
            self.assertEqual((0,1), (state["normal"],state["merged"]))
        harvest = self.fire("维伊", 2, "Y", "projectile_release", projectile_kind="merged",
                            has_merged_attack_buff=True,s2_stacks=5)
        self.assertEqual((8,3), (harvest["s2_stacks"],harvest["dot_stacks_on_hit"]))
        shot = self.fire("维伊", 3, None, "volley", ammo=1, energy_units=4,
                         targets=[dict(id="skip",has_veen_dot=True),dict(id="g",has_veen_dot=False)])
        self.assertEqual(("g",0,True,4), (shot["target"],shot["ammo"],shot["stop_skill"],shot["bounce_count"]))

    def test_passenger(self):
        target = dict(id="g", hp=2500, res=0, marked=False)
        for s in (2,3):
            evt = dict(bounce_index=1, isolated=True,target=target)
            x = self.fire("异客", s, "X", "chain_hit", **evt)
            y = self.fire("异客", s, "Y", "chain_hit", **evt)
            self.assertLess(x["hit"]["damage_raw"],y["hit"]["damage_raw"])
        center = self.fire("异客",3,None,"storm_center",
                           targets=[dict(id="a",hp=100,center_tile=[1,1]), dict(id="b",hp=200,center_tile=[2,1])])
        self.assertEqual([2,1],center["center_tile"])

    def test_passenger_s2_scales_the_base_interval_before_attack_speed(self):
        from arkengine.caster_prefabs import caster_prefab_evidence
        from arkengine.passenger_chain_stage import _attack_intervals
        for level in (1,10):
            card = resolve_caster_loadout(self.tables, "异客", 2, "Y", skill_level=level)
            ev = caster_prefab_evidence(self.tables,card["operator_id"],2,skill_level=level,
                                       module_id=card["module"],module_level=card["module_level"])
            board = {r["key"]:r["value"] for r in card["skill_row"]["blackboard"]}
            normal,focused = _attack_intervals(card["panel_attributes"],board,ev)
            self.assertAlmostEqual(normal,2.3,places=6)
            self.assertAlmostEqual(focused,2.3*(1+board["base_attack_time"]),places=6)
            if level==10:
                self.assertAlmostEqual(focused,1.15,places=6)


if __name__ == "__main__":
    unittest.main()
