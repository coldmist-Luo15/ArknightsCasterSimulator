"""点燃在弧光共享时钟下的替换攻击、在途弹和减抗回归。"""
import unittest

from arkengine.arclight_battle import ArclightBattle
from arkengine.arclight_scene import STAGE
from arkengine.fixed import ONE
from tools.seed_simulation import tables_for


class IgnitionTests(unittest.TestCase):
    @staticmethod
    def battle():
        uid = "char_180_amgoat"
        card = dict(operator_id=uid, skill=2, skill_level=10, level=90, elite=2,
                    potential=6, module="uniequip_002_amgoat", module_level=3)
        q = dict(scene_model="caster_combat", stage_id=STAGE, battle_random_seed=17,
                 map_random_seed=51, crisis_rune_ids=[], squad=[card],
                 actions=[dict(frame=360, operator_id=uid, row=4, col=10, direction="UP")])
        return ArclightBattle(tables_for(q), q)

    def test_automatic_cast_and_two_packets(self):
        b = self.battle()
        b.advance(650)
        self.assertFalse(b.unresolved)
        events = [e for e in b.events if e["kind"].startswith("ignition_")]
        self.assertEqual([e["kind"] for e in events], [
            "ignition_attack", "ignition_projectile", "ignition_mark",
            "ignition_explosion", "ignition_extra_hit"])
        self.assertEqual([e["frame"] for e in events], [602, 623, 628, 628, 628])
        self.assertEqual(events[0]["sp"], 10)
        for e in events[-2:]:
            self.assertEqual(e["marked_res_before_pen_q32"], 22.5 * ONE)
            self.assertGreater(e["damage"], 0)
        self.assertEqual(events[-1]["hp_before"], events[-2]["hp_after"])

    def test_lost_target_does_not_receive_an_extra_hit(self):
        b = self.battle()
        b.advance(950)
        self.assertFalse(b.unresolved)
        lost, = [e for e in b.events if e["kind"] == "ignition_trace_lost"]
        self.assertFalse(any(e["kind"] == "ignition_extra_hit" and e["target"] == lost["target"]
                             and e["frame"] >= lost["frame"] for e in b.events))
        self.assertTrue(any(e["kind"] == "ignition_extra_hit" and e["target"] != lost["target"]
                            and e["frame"] > lost["frame"] for e in b.events))


if __name__ == "__main__":
    unittest.main()
