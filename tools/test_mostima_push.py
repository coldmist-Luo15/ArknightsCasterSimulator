import json
from pathlib import Path
import unittest

from arkengine.mostima_key_stage import run_mostima_key_stage
from arkengine.opening_scene import PinnedTables


class MostimaPushTest(unittest.TestCase):
    def test_s3_exit_drops_the_expanded_local_aura_then_reacquires(self):
        path = Path(__file__).resolve().parents[1] / "examples/S5-2-mostima-s3-y.json"
        request = json.loads(path.read_bytes())
        request["clock"]["fragment_start_frame"] = 1950
        request["end_frame"] = 2260
        result = run_mostima_key_stage(PinnedTables(), request)
        self.assertEqual((result["status"], result["through_frame"]), ("skill_finished",2260))
        target="w0-f0-a0-n0"
        contacts=[(e["frame"],e["active"]) for e in result["local_aura_contacts"]
                  if e["instance_id"]==target and e["frame"]>=2164]
        self.assertEqual(contacts,[(2164,False),(2228,None),(2230,True)])
        self.assertEqual(result["ordinary_attacks"],[dict(frame=2231,target=target,hit_frame=2253)])

    def test_s3_then_normal_attack_share_enemy_after_mode_exit(self):
        path = Path(__file__).resolve().parents[1] / "examples/S5-2-mostima-s3-y.json"
        request = json.loads(path.read_bytes())
        request["clock"]["fragment_start_frame"] = 2000
        request["end_frame"] = 2300
        result = run_mostima_key_stage(PinnedTables(), request)
        self.assertEqual((result["status"], result["skill_end_frame"], result["through_frame"]),
                         ("skill_finished", 2164, 2300))
        skill, = result["hits"]
        ordinary, = result["ordinary_hits"]
        self.assertEqual((skill["frame"], skill["hp_after_q32"]), (2146, 1509681061937))
        self.assertEqual((ordinary["frame"], ordinary["id"], ordinary["hp_after_q32"]),
                         (2274, skill["id"], 0))

    def test_post_s3_primary_uses_the_remaining_path_after_slow(self):
        path = Path(__file__).resolve().parents[1] / "examples/S5-2-mostima-s3-y.json"
        request = json.loads(path.read_bytes())
        request["clock"]["fragment_start_frame"] = 2100
        request["end_frame"] = 2480
        result = run_mostima_key_stage(PinnedTables(), request)
        self.assertEqual((result["status"], result["through_frame"]), ("skill_finished", 2480))
        self.assertEqual(result["ordinary_attacks"][-1],
                         dict(frame=2457,target="w0-f0-a0-n0",hit_frame=2479))
        self.assertEqual(result["ordinary_hits"][-1]["hp_after_q32"], 150324159200)

    def test_target_free_keeps_global_and_range_slow_while_delaying_first_attack(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S5-2-mostima-s3-y.json").read_bytes())
        key="w0-f0-a0-n0"
        request["enemy_target_free"]=[dict(id=key,start_frame=1512,end_frame=1567)]
        replay=run_mostima_key_stage(PinnedTables(),request)
        self.assertEqual([r["frame"] for r in replay["hits"] if r["id"]==key],[1591,1674])
        self.assertTrue(any(r["instance_id"]==key and r["frame"]==1512 for r in replay["global_attachments"]))
        self.assertTrue(any(r["instance_id"]==key and r["frame"]==1546 and r["active"]
                            for r in replay["local_aura_contacts"]))

    def test_s5_2_survivor_returns_to_its_route_then_is_hit_again(self):
        path=Path(__file__).resolve().parents[1]/"examples/S5-2-mostima-s3-y.json"
        request=json.loads(path.read_bytes())
        result=run_mostima_key_stage(PinnedTables(),request)
        self.assertEqual((result["status"],result["through_frame"]),("through_horizon",request["end_frame"]))
        self.assertEqual(result["attack_period"],83)
        self.assertEqual([hit["frame"] for hit in result["hits"]],[1567,1650,1733,1816])
        first,second=[hit for hit in result["hits"] if hit["id"]=="w0-f0-a0-n0"]
        self.assertEqual((first["frame"],first["id"],second["id"]),(1567,"w0-f0-a0-n0",first["id"]))
        self.assertGreater(first["hp_after_q32"],0)
        self.assertEqual(second["hp_after_q32"],0)
        push,end,walk=[event for event in result["forced_motion"] if event["id"]==first["id"]]
        self.assertEqual((push["kind"],push["weight"],push["force_level"],push["force"]),("push_request",1,0,200))
        self.assertEqual((end["kind"],walk["kind"],walk["frame"]),("push_end","first_walk_after_push",end["frame"]+1))
        self.assertGreater(min(p[1] for p in end["positions"]),max(p[1] for p in push["positions"]))
        self.assertTrue(all(after[1]<before[1] and after[0]==before[0]==1 for before,after in walk["steps"]))
        self.assertLess(walk["frame"],result["attacks"][1]["frame"])
        self.assertEqual(result["attacks"][1]["trigger_targets"],[first["id"]])
