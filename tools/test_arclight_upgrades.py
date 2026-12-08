import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from arkengine.arclight_battle import ArclightBattle
from arkengine.arclight_fields import cardinal
from arkengine.arclight_scene import STAGE, contract_selection, load_scene
from arkengine.battle_features import FEATURE_NAMES
from arkengine.caster_catalog import IRIS
from arkengine.opening_scene import PinnedTables
from tools.diagnose_replay import diagnose, markdown
from tools.eval_seeds import read_json, validate_arclight_pruner
from tools.placement_geometry import purpose
from tools.rolling_checkpoints import append_settled
from tools.seed_simulation import Settings, prune_signal, tables_for
from tools.train_pruner import train


class ArclightMapTests(unittest.TestCase):
    def test_terminal_settlement_uses_reported_frame(self):
        root = Path(__file__).resolve().parents[1]/"runs/2026-12-07-arclight"
        for name, status in (("base_request", "defeat"), ("winning_request", "victory_projected")):
            with self.subTest(axis=name):
                q = read_json(root/f"{name}.json")
                replay = ArclightBattle(tables_for(q), q).run()
                settled = replay["settlement"]
                self.assertEqual(settled["through_frame"], replay["through_frame"])
                self.assertEqual(settled["status"], status)
                self.assertEqual(settled["final_life_bounds"], [replay["remaining_life"]]*2)

    def test_stage_override_and_native_start_nodes(self):
        t=PinnedTables()
        base=load_scene(t,{})
        buff=load_scene(t,{"crisis_rune_ids":["enemy_atk_1"]})
        for key,u in base.enemies.items():
            self.assertAlmostEqual(buff.enemies[key]["attributes"]["atk"]["m_value"],1.4*u["attributes"]["atk"]["m_value"])
        self.assertEqual(buff.enemies["enemy_1331_cbsisy"]["attributes"]["massLevel"]["m_value"],2)
        self.assertEqual(buff.recal.score,20)
        self.assertEqual(buff.enemies["enemy_1332_cbterm_b"]["prefabKey"]["m_value"],"enemy_1332_cbterm")
        with self.assertRaises(ValueError):
            contract_selection(dict(crisis_rune_ids=["unknown"]))
        self.assertEqual(cardinal(.1,-.3),"LEFT")
        self.assertEqual(cardinal(-.4,.1),"DOWN")

    def test_direction_changes_actual_attack_clock_and_reverses(self):
        p=Path(__file__).resolve().parents[1]/"runs/2026-12-07-arclight/winning_request.json"
        q=read_json(p)
        q["squad"]=q["squad"][:1]
        first=q["actions"][0]
        for direction,row,frames in (("DOWN",5,[319,357]),("RIGHT",5,[319,367]),("LEFT",5,[319,367]),("UP",3,[319,384])):
            with self.subTest(direction=direction):
                q["actions"]=[dict(first,row=row,col=4,direction=direction)]
                b=ArclightBattle(tables_for(q),q)
                b.advance(400)
                actual=[e["frame"] for e in b.events if e["kind"]=="logos_attack_start" and e["targets"]==["w0-f2-a0-n0"]]
                self.assertEqual(actual[:2],frames)
                if direction=="UP":
                    actor=b.operators[first["operator_id"]]
                    self.assertEqual(b.attack_speed(actor),75)
                    b.fields.direction="UP"
                    b.advance(414)
                    self.assertEqual(b.attack_speed(actor),125)

    def test_unimplemented_deployment_is_reported(self):
        q=dict(stage_id=STAGE,squad=[dict(operator_id=IRIS,skill=2)],actions=[
            dict(operator_id=IRIS,frame=220,row=5,col=3)],end_frame=222)
        result=ArclightBattle(tables_for(q),q).run()
        self.assertEqual(result["combat_unresolved"][0]["frame"],220)
        self.assertTrue(any(e.get("reason")=="unsupported_shared_skill" for e in result["events"]))


class RollingTests(unittest.TestCase):
    def test_grace_and_optimistic_bound(self):
        model=dict(features=list(FEATURE_NAMES),backend="constant",bias=.6,objective="regression",target="remaining-hp",
                   calibration=dict(method="split_trajectory_max_residual",margin=.2))
        sample=dict(frame=100,features=[.299]+[0]*(len(FEATURE_NAMES)-1))
        self.assertIsNone(prune_signal(model,sample,Settings()))
        sample["features"][0]=.30
        self.assertIsNotNone(prune_signal(model,sample,Settings()))
        self.assertIsNone(prune_signal(model,sample,Settings(max_rem_hp=.4)))
        self.assertIsNone(prune_signal(model,sample,Settings(min_frame=101)))
        sample["features"][0]=.001
        self.assertIsNotNone(prune_signal(model,sample,Settings(min_frame=100)))
        model["calibration"]["margin"]=None
        self.assertIsNone(prune_signal(model,sample,Settings(min_frame=0)))

    def test_unique_trajectory_lock_and_repeated_append(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"arc.jsonl"
            row=dict(stage_id=STAGE,axis_sha256="a",scope_status="observed",frame=300,feature_names=list(FEATURE_NAMES),
                     features=[0.]*len(FEATURE_NAMES),outcome="win",pruned=False,final_remaining_hp_ratio=.1,
                     final_leaks=1,battle_random_seed=1,map_random_seed=0)
            rows=[row,dict(row,frame=600),dict(row,battle_random_seed=2,axis_sha256="b",outcome="loss",final_remaining_hp_ratio=.4)]
            self.assertEqual(append_settled(path,rows,STAGE)["trajectories"],2)
            self.assertEqual(append_settled(path,rows+[dict(row,outcome="unsettled")],STAGE)["appended"],0)
            with self.assertRaises(ValueError):
                append_settled(path,[dict(row,final_leaks=2)],STAGE)
            model=train(path,"lightgbm")
            self.assertEqual((model["target"],model["training_policy"],model["winning_trajectories"]),("remaining-hp","small_sample_python_hp_ridge",1))
            self.assertIsNone(model["calibration"]["margin"])
            with self.assertRaises(ValueError):
                validate_arclight_pruner(dict(stage_id=STAGE),Settings(pruner=model))


class DiagnosisTests(unittest.TestCase):
    def test_manual_trigger_gate_and_resource_shortage(self):
        gate=dict(kind="skill_rejected", frame=6060, reason="rejected_at_trigger_gate",
                  operator_id="char_4146_nymph", sp_before=14, sp_cost=12)
        shortage=dict(kind="skill_rejected", frame=2740, operator_id="char_4152_morphs",
                      sp_before=36, sp_cost=37)
        report=diagnose(dict(through_frame=6061, events=[shortage, gate]))
        short, target=report["rejected"]
        self.assertEqual((short["reason"], short["missing_sp"]), ("insufficient_sp", 1))
        self.assertEqual((target["reason"], target["missing_sp"]), ("rejected_at_trigger_gate", None))
        self.assertNotIn("差技力 0", markdown(report))

    def test_relay_rejection_does_not_report_the_hosts_skill_points(self):
        common = dict(kind="relay_deploy_rejected", operator_id="char_4229_aphris",
                      sp_before=0, sp_cost=40)
        events = [dict(common, frame=4204, reason="tile_occupied", cost_after=4),
                  dict(common, frame=4300, reason="insufficient_cost", cost_after=1, cost=3)]
        report = diagnose(dict(through_frame=4300, events=events))
        blocked, short = report["rejected"]
        self.assertEqual((blocked["missing_dp"], blocked["missing_sp"]), (None, None))
        self.assertEqual((short["missing_dp"], short["missing_sp"]), (2, None))
        rendered = markdown(report)
        self.assertNotIn("差技力", rendered)
        self.assertNotIn("差费 未知", rendered)
        self.assertIn("差费 2", rendered)

    def test_caps_overkill_clips_coverage_and_preserves_causal_sources(self):
        events=[dict(kind="spawn",frame=0,target="wolf",enemy="e",max_hp=100),dict(kind="deploy",frame=0,operator_id="a"),
                dict(kind="enemy_control_state",frame=0,target="wolf",stunned=False),
                dict(kind="enemy_control_state",frame=4,target="wolf",stunned=True),
                dict(kind="arts_hit",frame=6,target="wolf",operator_id="a",damage=35,hp_after=65),
                dict(kind="arts_hit",frame=9,target="wolf",operator_id="a",damage=85,hp_after=0),
                dict(kind="enemy_killed",frame=9,target="wolf"),dict(kind="deploy_rejected",frame=9,operator_id="b",reason="insufficient_dp",cost=13,dp=10),
                dict(kind="skill_button_rejected",frame=9,operator_id="a",sp_before=30,sp_cost=40,reason="insufficient_sp"),
                dict(kind="purgatory_sp",frame=9,source="donor",target="a",granted=4),
                dict(kind="enemy_melee_hit",frame=9,source="wolf",operator_id="a",damage=8,hp_after=0),
                dict(kind="operator_defeated",frame=9,operator_id="a",taunt_order=["a"])]
        r=diagnose(dict(stop="stage_defeat",through_frame=9,events=events))
        self.assertEqual(r["operators"][0]["damage"],100)
        self.assertEqual(r["deaths"][0]["killer"],"wolf")
        self.assertEqual((r["rejected"][0]["missing_dp"],r["rejected"][1]["missing_sp"]),(3,10))
        self.assertEqual(r["purgatory_sp"][0]["granted"],4)
        events[-1]=dict(kind="enemy_escaped",frame=9,target="wolf",hp=5)
        r=diagnose(dict(through_frame=9,events=events))
        self.assertEqual(r["leaks"][0]["control_fraction"],.6)
        self.assertIn(len(markdown(r).splitlines()),range(20,31))

    def test_partial_summary_and_skill_purpose(self):
        d=diagnose(dict(runs=[dict(outcome="loss",leaks=[dict(instance="e1",enemy="dog",frame=33,hp_ratio=.4)])]))
        self.assertIsNone(d["leaks"][0]["first_hit"])
        self.assertIsNone(d["leaks"][0]["res_reduction_fraction"])
        self.assertEqual(purpose(dict(operator_id="char_4133_logos",skill=2)),"highground_tank")
        self.assertEqual(purpose(dict(operator_id="char_4133_logos",skill=3)),"output_choke")
