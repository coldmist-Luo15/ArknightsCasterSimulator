import unittest

from arkengine.battle_random import BattleRandom
from arkengine.enemy_fear import FearMotion,trace_fear_motion,_cell
from arkengine.opening_scene import PinnedTables


class FearMotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def setUp(self):
        self.enemy=dict(row=3,col=3,velocity=(0,0),prefab="enemy_1002_nsabr",route_target=(3,1),move_speed=1)
        self.terrain=dict(walkable=[(3,c) for c in range(14)],exit=[3,0])
        self.battle,self.map_rng=BattleRandom(42),BattleRandom(16)

    def actor(self):
        return FearMotion(self.tables,enemy=self.enemy,terrain=self.terrain,start_frame=106,
                          stream=self.battle,map_stream=self.map_rng)

    def test_application_draws_now_reselection_only_on_next_move_tick(self):
        actor=self.actor()
        actor.apply(106,(3,1),5,"nymph")
        self.assertEqual(self.map_rng.draws,2)
        self.assertEqual(actor.events[0]["destination"],(3,5))
        for frame in range(107,162):
            actor.advance(frame)
        self.assertTrue(actor.need_checkpoint)
        self.assertEqual(self.map_rng.draws,2)
        before=self.battle.draws
        self.battle.value()  # Another actor between two enemy updates.
        actor.advance(162)
        self.assertEqual(self.map_rng.draws,4)
        self.assertGreater(self.battle.draws,before+1)
        self.assertEqual(actor.events[-1]["frame"],162)

    def test_overlapping_sources_last_valid_and_append_only_for_same_instance(self):
        actor=self.actor()
        actor.apply(106,(3,1),9,"first")
        first_count=len(actor.events[0]["remaining_candidates"])
        actor.apply(106,(3,1),3,"first")
        self.assertEqual(len(actor.events[0]["remaining_candidates"]),first_count)
        self.assertEqual(actor.buffs["first"]["pool"][first_count:],[(3,c) for c in range(4,14)])
        actor.apply(106,(3,7),5,"second")
        self.assertEqual(len(actor.events),2)
        self.assertLess(actor.goal[1],3)
        actor.remove(106,"second")
        self.assertEqual(actor.events[-1]["buff_id"],"first")
        self.assertGreater(actor.goal[1],3)
        actor.apply(106,(3,7),5,"third")
        previous=self.map_rng.draws,self.battle.draws
        actor.remove(106,"first")
        self.assertEqual(previous,(self.map_rng.draws,self.battle.draws))
        actor.remove(106,"third")
        self.assertEqual(actor.goal,actor.original)

    def test_expiry_and_resume_from_displaced_position(self):
        trace=trace_fear_motion(self.tables,enemy=self.enemy,terrain=self.terrain,start_frame=106,end_frame=500,
            source=(3,1),duration_seconds=5,stream=self.battle,map_stream=self.map_rng)
        self.assertEqual(trace["expiry_frame"],257)
        self.assertEqual(trace["events"][-1]["frame"],257)
        pos=trace["positions"]
        self.assertGreater(pos[257][1],pos[256][1])
        self.assertGreater(pos[258][1],pos[257][1])  # The previous velocity survives the turn.
        self.assertLess(pos[300][1],pos[257][1])
        self.assertEqual(trace["status"],"original_checkpoint_reached")

    def test_missing_map_state_and_turn_do_not_consume_battle_stream(self):
        common=dict(enemy=self.enemy,start_frame=106,end_frame=110,source=(3,1),duration_seconds=5,stream=self.battle)
        missing=trace_fear_motion(self.tables,terrain=self.terrain,**common)
        self.assertEqual(missing["reason"],"requires_independent_map_and_battle_random_states")
        turn=trace_fear_motion(self.tables,terrain=dict(self.terrain,walkable=self.terrain["walkable"]+[(4,2)]),
                               map_stream=self.map_rng,**common)
        self.assertEqual(turn["reason"],"requires_native_navigation_nodes_for_turns_or_obstacles")
        self.assertEqual((self.battle.draws,self.map_rng.draws),(0,0))
        self.assertEqual(_cell((2.5,3.5)),(2,4))

    def test_status_and_fear_resistance_recalculate_each_enemy_update(self):
        actor=self.actor()
        actor.apply(106,(3,1),5,"test")
        actor.advance(107,one_minus_status_resistance=.5,fear_resistance=.5)
        self.assertEqual(actor.buffs["test"]["expiry"],144)
        actor.advance(108,one_minus_status_resistance=1,fear_resistance=0)
        self.assertEqual(actor.buffs["test"]["expiry"],254)
        for frame in range(109,255):
            actor.advance(frame)
        self.assertFalse(actor.buffs)
