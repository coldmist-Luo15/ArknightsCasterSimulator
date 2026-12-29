"""死芒 S1 的弧光同场回归。局部接触用例只调整已有猎狗的位置。"""
import unittest

from arkengine.arclight_battle import ArclightBattle
from arkengine.arclight_scene import STAGE
from tools.seed_simulation import tables_for


OWNER = "char_450_necras"
DOG = "w0-f2-a0-n0"


class ArclightNecrasTests(unittest.TestCase):
    @staticmethod
    def battle(*actions):
        card = dict(operator_id=OWNER, skill=1, skill_level=10, level=90, elite=2,
                    potential=6, module="uniequip_002_necras", module_level=3)
        request = dict(scene_model="caster_combat", stage_id=STAGE, battle_random_seed=17,
                       map_random_seed=51, crisis_rune_ids=[], squad=[card], actions=[
                           dict(frame=360, operator_id=OWNER, row=5, col=6, direction="UP"),
                           dict(frame=520, operator_id=OWNER, kind="skill"), *actions])
        return ArclightBattle(tables_for(request), request)

    def test_cast_end_and_empty_resummon(self):
        b = self.battle(dict(frame=620, operator_id=OWNER, kind="withdraw"))
        b.advance(568)
        h = b.operators[OWNER].handler
        self.assertIsNone(h.cast)
        self.assertEqual((h.next_attack, h.resume), (569, 570))
        b.advance(570)
        self.assertFalse(h.servants.live)
        b.advance(571)
        key, = h.servants.live
        self.assertEqual(h.servants.at[(6, 5)], key)
        self.assertIs(b.operators[key], b.ground_blockers[key])
        self.assertFalse(b.operators[key].handler.uses_deployment_slot)
        b.advance(621)
        self.assertFalse(b.unresolved or h.servants.live or b.ground_blockers)
        self.assertNotIn(key, b.operators)
        self.assertEqual([(e["frame"], e["reason"]) for e in b.events
                          if e["kind"] == "servant_leave"], [(620, "host_left")])

    def test_explosion_then_block_then_release(self):
        b = self.battle(dict(frame=600, operator_id=OWNER, kind="servant_withdraw", row=6, col=5))
        b.advance(570)
        dog = b.live[DOG]
        dog.cursor.position = (6., 5.)
        b.advance(571)
        key, = b.ground_blockers
        self.assertIsNone(b.blocker(dog))
        blast, = [e for e in b.events if e["kind"] == "servant_blast"]
        self.assertEqual((blast["frame"], blast["target"]), (571, DOG))
        self.assertGreater(blast["damage"], 0)
        b.advance(572)
        self.assertEqual(b.blocker(dog).key, key)
        b.advance(599)
        self.assertEqual(b.block_assignments[DOG], key)
        self.assertTrue(any(e["kind"] == "necras_hit" and e["target"] == DOG and e["damage"] > 0
                            for e in b.events))
        b.advance(600)
        self.assertNotIn(DOG, b.block_assignments)
        self.assertNotIn(key, b.operators)
        self.assertIn(OWNER, b.operators)
        self.assertTrue(any(e["kind"] == "servant_leave" and e["reason"] == "manual"
                            for e in b.events))

    def test_upgrade_heal_and_defeat_cleanup(self):
        b = self.battle()
        b.advance(572)
        group = b.operators[OWNER].handler.servants
        key, = group.live
        actor = b.operators[key]
        group.attempt(b.frame)
        self.assertEqual(group.live[key]["level"], 1)
        actor.handler.receive_packet(None, 1, "arts")
        group.attempt(b.frame)
        self.assertEqual(group.live[key]["hp"], group.live[key]["maximum"])
        self.assertEqual(sum(e["kind"] == "servant_explosion" for e in b.events), 2)
        actor.handler.receive_packet(None, group.live[key]["hp"], "arts")
        self.assertFalse(group.at or group.live or b.ground_blockers)
        self.assertNotIn(key, b.operators)


if __name__ == "__main__":
    unittest.main()
