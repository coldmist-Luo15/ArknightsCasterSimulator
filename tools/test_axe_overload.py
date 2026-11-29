"""第146P的斧手连续等待、夺能过载、最早到期时重新夺取的回归。"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.blacksteel_threats import _energy_rules, apply_energy_triggers
from arkengine.enemy_resistance import overload_resistance_bounds
from arkengine.fixed import ONE
from arkengine.lin_interactions import AXE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.route_timing import checkpoint_sequence
from arkengine.vent_motion import _overload
from arkengine.vent_walk import _walk_tick


class AxeOverloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.scene = load_opening_scene(tables=cls.tables, stage_id="act28side_ex07")

    def test_last_and_extra_donors_and_stable_expiry_order(self):
        stats = {r["key"]:r["value"] for r in self.scene.enemies[AXE]["talentBlackboard"]}
        self.assertTrue(_energy_rules(self.tables, AXE))
        step = int(self.tables.fixed_timestep()*ONE)
        over = _overload(self.tables, AXE, stats, 4550, step, object_trigger=True)
        self.assertEqual((over["earliest_buff_frame"], over["buff_frame"], over["expiry_object_frames"]),
                         (4550, 4551, [5151, 5152]))
        gauge = {"axe":19, "d1":2, "d2":3}
        rules = dict(axe_capacity=20, steal_radius=2.2)
        points = dict(axe=(4,7), d1=(4,8), d2=(4,6))
        def steal(frame, overloads):
            return apply_energy_triggers(frame, [("steal","axe")], rules, gauge, {frame:points, frame-1:points},
                                         {frame:set(points)}, {"axe":4250}, overloads, {}, set())
        rows, stop = steal(4550, {})
        self.assertIsNone(stop)
        self.assertEqual(gauge, dict(axe=20, d1=1, d2=2))
        self.assertEqual([e.get("reached_overload", False) for e in rows], [True, False])
        self.assertEqual(steal(5151, {"axe":over}), ([], None))
        history = dict(through_frame=6500, overloads={"axe":over}, overload_history={"axe":[over]})
        for f, expected in [(4550,(0,0)), (4551,(0,30)), (4552,(30,30)), (5150,(30,30)),
                            (5151,(0,30)), (5153,(0,0))]:
            self.assertEqual(overload_resistance_bounds(history,"axe",f),expected)

    def test_stun_during_route_18_two_consecutive_waits(self):
        cmd = self.scene.level["routes"][18]["checkpoints"]
        self.assertEqual([q["type"] for q in cmd[2:4]], ["WAIT_FOR_SECONDS","WAIT_FOR_SECONDS"])
        commands = [dict(kind=q["type"], seconds=q["time"], source=f"/routes/18/checkpoints/{i}")
                    for i, q in enumerate(cmd[2:4], 2)] + [dict(kind="END", source="/routes/18/end")]
        seq = checkpoint_sequence(commands, 0, dict(row=4, col=8), timestep=self.tables.fixed_timestep())
        self.assertEqual([e["offset"] for e in seq["events"]], [0, 241, 241, 602])
        middle = [(e["event"], e) for e in seq["events"] if e["offset"] == 241]
        leg = {"route":{}, "command":{}, "last":dict(instance_id="axe", row=4, col=8),
               "wait":dict(until=5191, events={4830:middle})}
        events, reason = _walk_tick(self.scene,leg,4602,self.tables.fixed_timestep(),hold_until=4633)
        self.assertIsNone(reason)
        self.assertTrue(events[0][1]["during_checkpoint_wait"])
        self.assertEqual(_walk_tick(self.scene,leg,4830,self.tables.fixed_timestep()),(middle,None))


if __name__ == "__main__":
    unittest.main()
