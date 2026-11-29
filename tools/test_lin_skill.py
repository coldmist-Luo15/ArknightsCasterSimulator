import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.frames import FrameLoop, Phase
from arkengine.damage import HP_EPSILON
from arkengine.device_timeline import lin_joint_sp
from arkengine.fixed import ONE
from arkengine.lin_interactions import barrier_hit
from arkengine.opening_scene import PinnedTables
from arkengine.skill_assets import lin_begin, lin_hit_talent
from arkengine.skill_recovery import deploy_skill


class LinSkillTest(unittest.TestCase):
    def test_observed_begin_filters_only_reachable_joint_sp_states(self):
        button = dict(frame=3,cast_frame=4,outcome="begin_animation",observed_outcome="begin_animation")
        sp = dict(hit_recovery={"rolls":[{"probability":.75, "sp":2}]}, cost=10, initial_sp=7,
                  step_q32=ONE//4, deployment_frame=0, modifier_changes=[dict(frame=4,stopped=True)],
                  buttons=[button])
        hits = [dict(frame=f,source="shell",ignore_for_sp=False) for f in (1,2)]
        result = lin_joint_sp(sp,dict(devices={}),hits,5,{4},0)
        row, = result["buttons"]
        self.assertEqual((row["before"],row["outcomes_before_observation"],row["possible_outcomes"]),
                         ([7,10],["rejected","begin_animation"],["begin_animation"]))
        self.assertEqual(row["retained_state_count"],1)
        self.assertEqual(result["samples"][-1]["sp"],[0,0])
        self.assertIsNone(result["pending"])
        mismatch = lin_joint_sp(sp,dict(devices={}),hits[:1],5,(),0)
        self.assertEqual((mismatch["through_frame"], mismatch["pending"]["reason"]), (2,"observed_lin_activation_unreachable"))
        button.pop("observed_outcome")
        unobserved = lin_joint_sp(sp,dict(devices={}),hits,5,(),0)
        self.assertEqual(unobserved["pending"]["reason"],"lin_button_depends_on_hit_recovery")

    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.card = dict(operator_id="char_4080_lin", skill_id="skchr_lin_3", skill_level=10, elite=2,
                        level=90, potential=2, module="PLX-X", module_level=3, module_ids=["uniequip_002_lin"])

    def simulate(self, frames, buttons, hits=None):
        skill, report = deploy_skill(self.tables, self.card, 0)
        clock = FrameLoop()
        def objects(loop):
            skill.tick(loop)
            if hits and loop.frame in hits:
                ignore, success = hits[loop.frame]
                skill.receive_hit(loop, ignore_for_sp=ignore, dice_succeeded=success)
        clock.register(Phase.OBJECTS, objects)
        clock.register(Phase.INPUT, lambda loop: skill.press(self.tables, loop) if loop.frame in buttons else None)
        clock.register(Phase.COROUTINES, skill.after_input)
        clock.advance(frames)
        return report, clock.events

    def test_opening_and_manual_stop(self):
        report, events = self.simulate(800, {600, 601, 607, 610, 611})
        self.assertEqual(report["ready_frames"], [601])
        self.assertEqual([b["outcome"] for b in report["buttons"]],
                         ["rejected", "begin_animation", "no_change", "stopped", "rejected"])
        self.assertEqual([b["after"] for b in report["buttons"]], [49, 50, 50, 0, 0])
        self.assertEqual([(e["kind"], e["frame"], e["phase"]) for e in events
                          if e["kind"] in ("skill_cast", "skill_mode_buff")],
                         [("skill_cast", 608, "COROUTINES"), ("skill_mode_buff", 609, "COROUTINES")])
        self.assertEqual(report["modifier_changes"], [dict(frame=608, stopped=True), dict(frame=611, stopped=False)])
        self.assertEqual(report["credits"][20]["frame"], 641)
        self.assertTrue(report["attack_modes"]["Default"]["disarmed"])
        self.assertFalse(report["attack_modes"]["S3"]["disarmed"])

    def test_natural_end_precedes_input_on_expiry_frame(self):
        report, events = self.simulate(3010, {601, 1510})
        self.assertEqual(report["natural_ends"], [1510])
        self.assertEqual(report["ready_frames"], [601, 3010])
        self.assertEqual(report["buttons"][-1]["reason"], "insufficient_sp")
        self.assertEqual([(e["kind"], e["phase"]) for e in events if e["frame"] == 1510],
                         [("skill_natural_end", "OBJECTS"), ("skill_button", "INPUT")])
        report, _ = self.simulate(1511, {601, 1509})
        self.assertEqual(report.get("natural_ends", []), [])
        self.assertEqual(report["buttons"][-1]["outcome"], "stopped")

    def test_hit_events_roll_and_natural_timer_are_independent(self):
        hits = {1: (True, None), 2: (False, False), 3: (False, True), 4: (False, True),
                481: (False, True), 491: (False, True)}
        report, _ = self.simulate(500, {481}, hits)
        self.assertEqual([h["after"] - h["before"] for h in report["hit_credits"]], [0, 0, 2, 2, 0, 0])
        self.assertFalse(report["hit_credits"][0]["rolled"])
        self.assertTrue(report["hit_credits"][-1]["rolled"])
        self.assertEqual(report["buttons"][0]["outcome"], "begin_animation")
        self.assertEqual(report["ready_frames"], [481])
        self.assertEqual(report["hit_recovery"]["rolls"], [dict(probability=.75, sp=2)])
        self.assertEqual(lin_hit_talent(self.tables, {**self.card, "potential": 3})["rolls"],
                         [dict(probability=.8, sp=2)])
        self.assertEqual(lin_hit_talent(self.tables, {**self.card, "module": None})["rolls"],
                         [dict(probability=.5, sp=1)])

    def test_skin_and_cost_one_update_after_begin(self):
        appearance = {**self.card, "battle_skin": "char_4080_lin_nian#10"}
        self.assertEqual(lin_begin(self.tables, appearance)["actions"], lin_begin(self.tables, self.card)["actions"])
        report, events = self.simulate(611, {601, 609})
        self.assertEqual(report["buttons"][-1]["outcome"], "stopped")
        self.assertFalse(any(e["kind"] == "skill_mode_buff" for e in events))

    def test_barrier_equality_and_piercing_are_per_packet(self):
        threshold = 200 * ONE
        for amount in (120 * ONE, threshold, threshold):
            blocked = barrier_hit(amount, threshold)
            self.assertEqual((blocked["hp_loss_q32"], blocked["breaks"]), (0, False))
        self.assertEqual(barrier_hit(threshold + ONE, threshold)["hp_loss_q32"], ONE)
        self.assertTrue(barrier_hit(threshold + ONE, threshold)["breaks"])
        same_epsilon = barrier_hit(threshold + HP_EPSILON, threshold)
        self.assertEqual((same_epsilon["cancelled"], same_epsilon["breaks"]), (False, False))
        for flags in (dict(active=False), dict(ignore_block=True)):
            self.assertEqual(barrier_hit(threshold, threshold, **flags)["hp_loss_q32"], threshold)


if __name__ == "__main__":
    unittest.main()
