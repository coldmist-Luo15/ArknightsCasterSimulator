import unittest

from arkengine.battle_random import BattleRandom
from arkengine.fear_tiles import build_fear_tiles,select_fear_tile


class FearTileTests(unittest.TestCase):
    def tiles(self,**changes):
        kwargs=dict(rows=5,cols=5,target_position=(2,1),source_position=(2,0),
                    original_reachable=lambda c:True,excluded_tile=lambda c:False)
        return build_fear_tiles(**(kwargs|changes))

    def test_arc_boundary_range_and_real_positions(self):
        self.assertEqual(self.tiles(radius=2),[(1,2),(2,2),(3,2),(2,3)])
        self.assertEqual(self.tiles(radius=1.4142),[(2,2)])
        self.assertEqual(self.tiles(radius=1.41421),[(1,2),(2,2),(3,2)])
        self.assertEqual(self.tiles(radius=2,source_position=(2,2)),[(1,0),(2,0),(3,0)])
        self.assertEqual(self.tiles(radius=1.5,original_reachable=lambda c:c!=(1,2),
                                  excluded_tile=lambda c:c==(3,2)),[(2,2)])
        centers={(2,1):(2,1.25),(2,2):None,(2,3):(2,2)}
        self.assertEqual(self.tiles(radius=1,tile_position=centers.get),[(2,1),(2,3)])

    def test_null_and_zero_vectors(self):
        self.assertEqual(self.tiles(source_position=None),[])
        self.assertEqual(self.tiles(source_position=(2,1)),[])
        self.assertEqual(self.tiles(radius=0,max_degree=90),[(2,1)])
        self.assertEqual(self.tiles(radius=0,max_degree=89.9),[])

    def test_pick_removes_failed_nodes_and_accepts_five(self):
        battle,map_rng=BattleRandom(1),BattleRandom(456)
        original=[(0,6),(0,4),(0,5)]
        kwargs=dict(origin=(0,0),random_stream=battle,map_random=map_rng,
                    route_probe=lambda a,b:(b!=(0,4),b[1]))
        selection=select_fear_tile(original,**kwargs)
        self.assertEqual(original,[(0,6),(0,4),(0,5)])
        self.assertEqual([v["dist_to_final"] for v in selection["trials"]],[None,6,5])
        self.assertEqual(selection["destination"],(0,5))
        self.assertEqual(selection["remaining_candidates"],[(0,5)])
        self.assertEqual(selection["reach_offset"],(-0.012694433331489563,-0.22915798425674438))
        self.assertFalse(selection["used_fallback"])
        self.assertEqual((battle.draws,map_rng.draws),(2,2))
        again=select_fear_tile(selection["remaining_candidates"],**kwargs)
        self.assertEqual(again["destination"],(0,5))
        self.assertEqual((battle.draws,map_rng.draws),(2,4))

    def test_empty_and_failed_routes_use_origin_and_map_offset(self):
        for candidates in ([],[(1,0)]):
            battle,map_rng=BattleRandom(4),BattleRandom(17)
            result=select_fear_tile(candidates,origin=(2,0),random_stream=battle,map_random=map_rng,
                                    route_probe=lambda a,b:(True,1000))
            self.assertTrue(result["used_fallback"])
            self.assertEqual(result["destination"],(2,0))
            self.assertEqual(result["remaining_candidates"],[])
            self.assertEqual((battle.draws,map_rng.draws),(0,2))
        with self.assertRaises(ValueError):
            select_fear_tile([],origin=(0,0),random_stream=battle,map_random=battle,route_probe=None)


if __name__=="__main__":
    unittest.main()
