import json
from pathlib import Path
import unittest

from arkengine.caster_model import run_caster
from arkengine.fixed import ONE
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables


class EyjaIgnitionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def case(self):
        return json.loads((Path(__file__).resolve().parents[1]/"examples/eyja-s2-ignition.json").read_bytes())

    def test_three_charges_and_neighbour(self):
        req=self.case()
        for module,attacks in (("X",[32,81,130]),("Y",[32,76,120])):
            req["loadout"]["module"]=module
            report=run_caster(self.tables,req)["events"][0]["result"]
            rows=report["events"]
            self.assertEqual([r["frame"] for r in rows if r["kind"]=="replacement"][:3],attacks)
            first=[r for r in rows if r["frame"]==59]
            self.assertEqual([r["receiver"] for r in first],["前靶","近靶","前靶"])
            self.assertEqual(first[0]["damage_q32"],first[2]["damage_q32"])
            self.assertGreater(first[0]["damage_q32"],first[1]["damage_q32"])
            self.assertEqual(set(report["debuff_end_frames"]),{"前靶"})
            self.assertEqual(report["hp_q32"]["远靶"],20000*ONE)

    def test_dead_trace_target_cannot_receive_stop_packet(self):
        req=self.case()
        req["events"][0]["enemies"][0]["hp"]=700
        rows=run_caster(self.tables,req)["events"][0]["result"]["events"]
        self.assertEqual([(r["receiver"],r["kind"]) for r in rows if r["frame"]==59],
                         [("前靶","explosion"),("近靶","explosion")])
        self.assertEqual([r["target"] for r in rows if r["kind"]=="replacement"][:2],["前靶","近靶"])

    def test_previous_ignition_flies_during_the_next_cast(self):
        req=self.case()
        for enemy in req["events"][0]["enemies"]:
            enemy["tile_z"]=16
        events=run_caster(self.tables,req)["events"][0]["result"]["events"]
        self.assertEqual([(e["kind"],e["frame"]) for e in events if e["kind"] in
                          ("replacement","projectile_release","stop_hit")][:5],
                         [("replacement",32),("projectile_release",53),("replacement",81),
                          ("projectile_release",102),("stop_hit",103)])

    def test_previous_projectile_kills_the_next_ignitions_target_in_flight(self):
        req=self.case()
        for enemy in req["events"][0]["enemies"]:
            enemy["tile_z"]=16
        req["events"][0]["enemies"][0]["hp"]=700
        result=run_caster(self.tables,req)["events"][0]["result"]
        self.assertEqual(result["through_frame"],300)
        lost,=[e for e in result["events"] if e["kind"]=="ignition_trace_lost"]
        self.assertEqual((lost["frame"],lost["target"]),(103,"前靶"))
        self.assertEqual([(e["frame"],e["kind"],e["receiver"]) for e in result["events"]
                         if e["frame"]<=152 and e["kind"] in ("explosion","stop_hit")],
                         [(103,"explosion","前靶"),(103,"explosion","近靶"),(152,"explosion","近靶")])

    def test_ignition_hits_an_airborne_secondary_receiver(self):
        request=self.case()
        request["events"][0]["enemies"][1].update(prefab="enemy_1005_yokai",airborne=True)
        result=run_caster(self.tables,request)["events"][0]["result"]
        self.assertIn((59,"近靶"),[(e["frame"],e["receiver"]) for e in result["events"] if e["kind"]=="explosion"])

    def test_target_dies_on_release_frame_and_ignition_refunds_then_reselects(self):
        request = self.case()
        request["events"][0]["enemies"][0]["hp"] = 700
        for enemy in request["events"][0]["enemies"]:
            enemy["tile_z"] = 15.667
        result = run_caster(self.tables, request)["events"][0]["result"]
        self.assertEqual(result["through_frame"], 300)
        failed, = [e for e in result["events"] if e["kind"] == "cast_target_dead"]
        self.assertEqual((failed["frame"], failed["target"], failed["refunded_sp"]), (102, "前靶", 5))
        killing_hit, = [e for e in result["events"] if e["kind"] == "explosion" and e["receiver"] == "前靶"]
        self.assertEqual((killing_hit["frame"], killing_hit["hp_q32"]), (failed["frame"], 0))
        retry, = [e for e in result["events"] if e["kind"] == "replacement" and e["frame"] == failed["frame"]]
        self.assertEqual(retry["target"], "近靶")
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"] == "projectile_release"][:2], [53, 123])

    def test_stage_elite_gate_recomputes_when_placement_changes(self):
        base=dict(stage_id="main_02-02",clock=dict(first_cost_frame=30,fragment_start_frame=0,
                  cost_input_order="cost_before_input"),end_frame=1000,track_skill_points=True,
                  movement=dict(first_born_tick_delay_frames=1),track_attack_range=True,
                  squad=[dict(operator="艾雅法拉",skill=3,module="Y")])
        for row,col,seed,speed,draws in [(4,2,None,15,0),(1,6,74,12,2)]:
            req=dict(base,actions=[dict(operator_id="char_180_amgoat",frame=800,row=row,col=col,direction="RIGHT")])
            if seed is not None:
                req["eyja_deployment_seed"]=seed
            profile=run_opening(req,tables=self.tables)["skill_points_by_operator"]["char_180_amgoat"]
            talent=profile["deployment_talent"]
            self.assertEqual((talent["sp_after"],talent["attack_speed"],talent["draws_used"]),(74,speed,draws))
            self.assertEqual(profile["first_ready_frame"],980)

    def test_shared_rng_after_single_and_multiple_target_selection(self):
        req=dict(loadout=dict(operator="艾雅法拉",skill=3,module="Y"),battle_random_seed=74,
                 events=[dict(kind="volcano_select",frame=i,eligible=candidates)
                         for i,candidates in enumerate((["a"],list("abcdefg")))])
        first,second=run_caster(self.tables,req)["events"]
        self.assertEqual(first["stream_draws"],[0,0])
        self.assertEqual(second["stream_draws"],[0,12])
        self.assertEqual(second["result"]["trigger_target"],"g")
        self.assertEqual(second["result"]["targets"],list("ecafgd"))

    def test_stage_wave_first_splash_and_next_selection_boundary(self):
        from arkengine.eyja_stage import run_eyja_stage
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-eyja-s2.json").read_bytes())
        request["end_frame"]=1040
        result=run_eyja_stage(self.tables,request)
        rows=result["events"]
        self.assertEqual([r["frame"] for r in rows if r["kind"]=="replacement"],[792,1003])
        self.assertEqual(len({r["receiver"] for r in rows if r["frame"]==822 and r["kind"]=="explosion"}),2)

    def test_stage_same_column_ignition_keeps_the_last_horizontal_side(self):
        from arkengine.caster_stage import run_caster_stage
        from arkengine.opening_scene import load_opening_scene

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-eyja-s3.json").read_bytes())
        request["squad"][0]["skill"]=2
        request["actions"]=request["actions"][:1]
        request["actions"][0].update(row=5,col=7)
        request["clock"]["fragment_start_frame"]=350
        request["end_frame"]=520
        tables=PinnedTables()
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        level["waves"][0]["fragments"][0]["actions"][1:]=[]
        level["waves"][0]["fragments"][1:]=[]
        level["waves"][1:]=[]
        route=level["routes"][0]
        route["startPosition"]=dict(row=4,col=7)
        route["checkpoints"]=route["checkpoints"][1:]

        for direction,horizontal in (("RIGHT",7.371268),("LEFT",6.568733),("DOWN",6.568733)):
            with self.subTest(direction=direction):
                request["actions"][0]["direction"]=direction
                result=run_caster_stage(tables,request)
                self.assertEqual(result["stop"],"stage_victory_projected")
                release,=(e for e in result["events"] if e["kind"]=="projectile_release")
                self.assertEqual((release["frame"],release["target"]),(468,"w0-f0-a0-n0"))
                self.assertAlmostEqual(release["muzzle"][0],horizontal,places=6)
