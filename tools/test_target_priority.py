from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.target_priority import _rank_by_remaining_distance, select_on_shared_leg


class SharedLegTargetTest(unittest.TestCase):
    def test_direct_corner_requires_the_same_winner_for_both_cursors(self):
        units = {k: dict(enemy="walker", route=0, spawn_frame=i) for i,k in enumerate(("corner","straight"))}
        def legs(enemy, route):
            return {"corner": ({"row":2,"col":5}, "col", 1, 1),
                    "end": ({"row":1,"col":5}, "row", -1, 0)}
        def sample(key, row, col, source, ticks, end=False):
            return "free_motion_sample", dict(instance_id=key, row=row, col=col,
                                              leg_source=source, active_ticks=ticks, leg_end=end)
        history = {8:[sample("corner",2.07,4.96,"corner",51,True), sample("straight",2.3,5,"end",15)],
                   9:[sample("corner",2.06,4.98,"end",1), sample("straight",2.28,5,"end",16)]}
        self.assertEqual(_rank_by_remaining_distance(units,history,units,9,legs)["target"], "corner")
        history[9][0][1]["active_ticks"] = 0
        self.assertIsNone(_rank_by_remaining_distance(units,history,units,9,legs))

    def test_living_enemy_crosses_into_zero_cost_terminal_cell(self):
        earlier, later = "w0-f5-a8-n0", "w0-f5-a8-n1"
        units = {k:dict(enemy="enemy_1354_eghost_2", route=19, spawn_frame=f)
                 for k,f in ((earlier,4006),(later,4341))}
        def legs(enemy, route):
            return {"end":({"row":1,"col":5},"row",-1,0),"checkpoint8":({"row":3,"col":4},"row",-1,3)}
        history = {}
        for f,near,far in ((4888,1.5154,4.1954),(4889,1.4954,4.1754)):
            history[f] = [("free_motion_sample", dict(instance_id=k,row=r,col=c,active_ticks=1,leg_source=s))
                          for k,r,c,s in ((earlier,near,5,"end"),(later,far,4,"checkpoint8"))]
        selected = _rank_by_remaining_distance(units,history,units,4889,legs)
        self.assertEqual(selected["target"],earlier)
        self.assertEqual(selected["candidate_distances_to_exit"][earlier][1],0.0)

    def test_cross_route_distance_tie_uses_birth_order_and_respects_sample_order(self):
        units = {key:dict(enemy="enemy_1353_esabr_2", route=i, spawn_frame=born)
                 for i, (key,born) in enumerate((("later",607),("earlier",395)))}
        def legs(enemy, route):
            return {"leg": ({"row":0,"col":route}, "row", -1, 0)}
        def pick(early, late):
            history = {tick:[("free_motion_sample", dict(instance_id=key, row=coords[tick], col=unit["route"],
                                                         active_ticks=10, leg_source="leg"))
                             for (key,unit),coords in zip(units.items(), (late,early))] for tick in (0,1)}
            return _rank_by_remaining_distance(units, history, units, 1, legs)
        self.assertEqual(pick((2.756, 2.741), (2.760, 2.745))["target"], "earlier")
        self.assertEqual(pick((2.82, 2.81), (2.76, 2.74))["target"], "later")
        self.assertIsNone(pick((2.81, 2.79), (2.76, 2.74)))

    def test_priority_works_across_identical_route_entries_and_leaves_close_weights_open(self):
        route = dict(startPosition={"row":6,"col":2}, endPosition={"row":1,"col":6},
                     checkpoints=[dict(type="MOVE", position={"row":1,"col":2})])
        scene = SimpleNamespace(level={"routes":[route,dict(route)]},
                                tile=lambda r,c:dict(tileKey="tile_road",blackboard=None,effects=None))
        spawned = {key:dict(enemy="enemy_1353_esabr_2",route=i) for i,key in enumerate(("later","earlier"))}
        def history(distance):
            return {f:[("free_motion_sample", dict(instance_id=key, row=row-.015*(f-10), col=2, active_ticks=3))
                       for key,row in (("earlier",2.8),("later",2.8+distance))] for f in (10,11)}
        self.assertEqual(select_on_shared_leg(scene, spawned, history(1), spawned,11)["target"], "earlier")
        self.assertIsNone(select_on_shared_leg(scene, spawned, history(.104), spawned,11))
        spawned["earlier"]["enemy"] = "other"
        self.assertIsNone(select_on_shared_leg(scene, spawned, history(1), spawned,11))
