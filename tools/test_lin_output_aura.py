import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.health_bounds import HealthBounds
from arkengine.lin_output_aura import LinAuraGeometry, LinStageAura, count_bounds
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables


class LinOutputAuraTests(unittest.TestCase):
    def test_exact_sensor_contact_with_merged_range_boxes(self):
        tables=PinnedTables()
        ranges=tables.read("excel/range_table.json")
        target="a"
        positions={30:(3,9.6100005),31:(3,9.610002),32:(2,9.6100005),33:(2,9.6100005)}
        wave=SimpleNamespace(births={target:{"frame":15}},radii={target:.10000000149011612},
                             attrs={target:{"hp_q32":1<<32}},active={f:{target} for f in positions},
                             positions={f:{target:pos} for f,pos in positions.items()})
        aura=LinStageAura(tables,wave,dict(row=3,col=7),ranges["x-1"])
        self.assertTrue(aura.advance(30))
        self.assertEqual(aura.members(),([target],[]))
        self.assertTrue(aura.advance(31))
        self.assertEqual(aura.members(),([],[]))
        self.assertFalse(aura.advance(32))
        aura.set_range(ranges["x-2"])
        self.assertTrue(aura.advance(33))
        self.assertEqual(aura.members(),([target],[]))
        self.assertIn("unity_box_sensor",tables.source)

    def test_enter_edge_leave_and_receiver_finish(self):
        birth = {"a":dict(spawn_frame=0)}
        def sample(col):
            return [("free_motion_sample",dict(instance_id="a",row=2,col=col,active_ticks=1))]
        g = LinAuraGeometry([(2,2)],{"a":.25},birth,{1:sample(4),5:sample(2),10:sample(4)})
        def at(frame):
            return g.at(frame,phase="COROUTINES",entered_mode=0,devices=["v"],finished={})
        self.assertEqual(count_bounds(at(4),5),(1,1))
        self.assertEqual(count_bounds(at(5),5),(1,2))
        self.assertEqual(count_bounds(at(7),5),(2,2))
        self.assertEqual(count_bounds(at(10),5),(1,2))
        self.assertEqual(count_bounds(at(12),5),(1,1))
        hp = HealthBounds.__new__(HealthBounds)
        hp.maximum={"a":200000}
        hp.lower_history={"a":{7:0}}
        hp.history={"a":{7:0}}
        self.assertEqual(count_bounds(at(7),5,hp=hp,ordinary_finishes={"a"}),(1,1))
        self.assertEqual(count_bounds(at(7),5,hp=hp),(1,2))

    def test_cv_ex7_regular_y_in_opening(self):
        req = json.loads((ROOT/"runs/2026-11-19-mode-replay/later-buttons-request.json").read_bytes())
        req["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        req["squad"][1]["module"]="PLX-Y"
        result = run_opening(req,tables=PinnedTables())
        active, = result["lin_s3"]["activations"]
        first,second = active["conditional_attacks"]
        self.assertEqual((first["impact_frame"],first["output_aura_counts_if_members_alive"]),(1983,[4,4]))
        self.assertEqual((second["impact_frame"],second["output_aura_counts_if_members_alive"]),(2043,[5,5]))
        self.assertEqual(len(first["output_aura"]["stable_devices"]),3)
        for branch in result["mode_replay"]["scenarios"]:
            actual = next(x for x in branch["replay"]["joint_operator_events"] if x["frame"]==1983)
            received, = actual["receiver_updates"].values()
            self.assertEqual(received["output_aura_counts"],[4,4])
            self.assertEqual(received["damage_q32"],[14315641039380]*2)


if __name__=="__main__":
    unittest.main()
