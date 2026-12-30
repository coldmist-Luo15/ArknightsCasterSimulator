"""普通条件入口要复现已有的林专项逐帧证据，并让队友受到独立的屏障保护。"""

import unittest
from copy import deepcopy
from pathlib import Path

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.lin_interactions import LIN
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.squad_runtime import DURIN
from tools.eval_seeds import read_json
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request


def example(name):
    q = read_json(Path(__file__).resolve().parents[1] / "examples" / f"1-9-lin-{name}.json")
    q["ordinary_team"] = True
    return q


class SquadLinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = load_tables("V079")

    def test_sp_is_advanced_by_actual_hits_even_if_shield_absorbs_them(self):
        q = stage_request([("lin", 3, True, (7, 11, "DOWN"), "uniequip_002_lin")], 984)
        q["incoming_hits"] = [
            dict(source="controlled", frame=f, holder=LIN, incoming_after_defense=180, damage_type="PHYSICAL")
            for f in range(400, 407)
        ]
        es = run_caster_stage(self.tables, q)["events"]
        self.assertEqual(
            [e["sp_after"] for e in es if e["kind"] == "lin_hit_sp" and e["frame"] < 410],
            [33, 35, 35, 37, 37, 39, 41],
        )
        self.assertTrue(
            all(e["damage_q32"] == 0 for e in es if e["kind"] == "incoming_hit" and e["frame"] < 410)
        )
        self.assertEqual([e["frame"] for e in es if e["kind"] == "skill_pressed"], [662])
        self.assertTrue(any(e["kind"] == "barrier_shatter_damage" and e["damage_q32"] > 0 for e in es))
        self.assertTrue(
            any(
                e["kind"] == "lin_hit_sp" and e["success"] and e["sp_before"] == e["sp_after"] == 0
                for e in es
            )
        )
        q.pop("incoming_hits")
        control = run_caster_stage(self.tables, q)["events"]
        self.assertEqual(next(e["frame"] for e in control if e["kind"] == "skill_pressed"), 903)

    def test_s1_remains_locked_during_toggle_then_reenters_on_sp(self):
        q = example("s1-x")
        q["end_frame"] = 1190
        q["clock"]["fragment_start_frame"] = 470
        q["actions"].extend(
            dict(kind="skill", frame=f, operator_id=LIN, phase="after_tick") for f in (545, 718, 928, 929)
        )
        q["actions"][-1].update(when=dict(start=928, delay=0, all=[dict(type="sp_ready", actor=LIN)]))
        es = run_caster_stage(self.tables, q)["events"]
        self.assertEqual(
            [(e["frame"], e["mode"]) for e in es if e["kind"] == "mode_switch"],
            [(550, 1), (778, 0), (939, 1)],
        )
        self.assertEqual(
            [(e["frame"], e["reason"]) for e in es if e["kind"] == "skill_rejected"],
            [(545, "toggle_animation_in_progress"), (928, "insufficient_sp")],
        )
        self.assertEqual(
            [(e["frame"], e["hp_after_q32"]) for e in es if e["kind"] == "lin_arts_hit"],
            [(986, 8589987329), (1076, 0)],
        )
        self.assertEqual(
            [(e["frame"], e["resistance_q32"] // ONE) for e in es if e["kind"] == "lin_defense_update"],
            [(365, 40), (550, 15), (551, 25), (778, 50), (780, 40), (939, 15), (942, 25)],
        )

    def test_s2_shared_barrier_break_and_new_ally_deployment(self):
        q = example("s2-y")
        q.update(end_frame=2885, battle_random_seed=123)
        q["clock"]["fragment_start_frame"] = 1900
        q["squad"][1] = dict(operator_id=DURIN, skill=None, module=None)
        a = q["actions"]
        a[1].update(operator_id=DURIN, frame=730)
        a[2]["frame"] = 750
        a.extend(
            [
                dict(kind="withdraw", operator_id=DURIN, frame=810),
                dict(a[2], frame=2500),
                dict(a[1], frame=2780),
            ]
        )
        q["incoming_hits"] = [
            dict(
                source="controlled",
                frame=f,
                holder=DURIN,
                incoming_after_defense=amount,
                damage_type="PHYSICAL",
            )
            for f, amount in [(790, 260), (799, 140), (2840, 180), (2841, 240)]
        ]
        es = run_caster_stage(self.tables, q)["events"]
        self.assertEqual(
            [(e["frame"], e["holders"]) for e in es if e["kind"] == "barrier_holders_snapshot"],
            [(763, [LIN, DURIN]), (2513, [LIN]), (2780, [LIN, DURIN])],
        )
        self.assertEqual(
            [e["damage_q32"] // ONE for e in es if e["kind"] == "incoming_hit"], [60, 140, 0, 40]
        )
        self.assertTrue(any(e["kind"] == "barrier_shatter_damage" and e["frame"] == 2842 for e in es))

    def test_kill_mark_selector_survives_exit_but_shatter_uses_live_attack(self):
        q = example("s3-x")
        q["end_frame"] = 1384
        q["actions"].append(dict(q["actions"][-1], frame=1371))
        t = PinnedTables()
        waves = load_opening_scene(tables=t, stage_id=q["stage_id"]).level["waves"]
        actions = waves[0]["fragments"][0]["actions"]
        actions[1:] = [dict(deepcopy(actions[0]), preDelay=5.7)]
        waves[0]["fragments"][1:] = []
        waves[1:] = []
        es = run_caster_stage(t, q)["events"]
        self.assertEqual(
            [(e["frame"], e["target"], e["damage_q32"]) for e in es if e["kind"] == "barrier_shatter_damage"],
            [(1378, "w0-f0-a1-n0", 4866197943071)],
        )
        self.assertTrue(any(e["kind"] == "enemy_stunned" and e["frame"] == 1378 for e in es))
