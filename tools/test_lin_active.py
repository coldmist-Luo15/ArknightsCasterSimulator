import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.fixed import ONE
from arkengine.device_timeline import lin_joint_sp
from arkengine.lin_active import (LIN, certify_joint_activation, lin_s3_impact, lin_s3_profile, lin_s3_received_hit,
                                  lin_s3_refresh, lin_s3_replay)
from arkengine.lin_interactions import lin_physical_defense, lin_physical_hit, lin_shell_window
from arkengine.trace_motion import paracurve_reach_ticks
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.volley_damage import _raw_f32


class LinActiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.card = dict(operator_id=LIN, skill_id="skchr_lin_3", elite=2, level=90, potential=2,
                        skill_level=10, module="PLX-X", module_ids=["uniequip_002_lin"], module_level=3)
        cls.profile = lin_s3_profile(cls.tables, cls.card)

    def test_rank_and_skin_damage_and_range(self):
        p = self.profile
        self.assertEqual((p["range_id"], p["target_limit"], p["ticks_to_event"]), ("x-2", None, 10))
        self.assertEqual((p["direct_attack_q32"], p["barrier_threshold_q32"]), (2988*ONE, 600*ONE))
        lower = lin_s3_profile(self.tables, dict(self.card, skill_level=1, module=None, module_ids=[]))
        self.assertEqual(lower["direct_attack_q32"], (849+70)*(ONE+_raw_f32(0.9)))
        self.assertEqual(lower["barrier_threshold_q32"], 300*ONE)
        alternate = lin_s3_profile(self.tables, dict(self.card, module="PLX-Y", module_ids=["uniequip_003_lin"]))
        self.assertEqual(alternate["broken_barrier_recovery_seconds"], 6)
        self.assertEqual(alternate["output_stacks"], dict(per_enemy=.03, maximum=5))
        target = {"enemy":dict(hp_q32=9999*ONE, resistance_q32=0)}
        def damage(count):
            return lin_s3_impact(alternate,target,aura_count=count)["hits"]["enemy"]["damage_q32"]
        self.assertGreater(damage(5), damage(1))
        self.assertEqual(damage(5), damage(7))
        with self.assertRaises(ValueError):
            lin_s3_impact(alternate,target)

    def test_two_direct_kills_make_one_refresh_with_new_targets(self):
        wounded = dict(hp_q32=200*ONE, resistance_q32=0)
        full = dict(hp_q32=6000*ONE, resistance_q32=30*ONE)
        direct = lin_s3_impact(self.profile, {"old-a":wounded, "old-b":wounded, "survivor":full})
        self.assertEqual([k for k,v in direct["hits"].items() if v["killed"]], ["old-a","old-b"])
        self.assertEqual(len(direct["kill_refresh"]["outcomes"]), 2)
        self.assertAlmostEqual(direct["kill_refresh"]["delay_seconds"], 0.2)
        self.assertIsNone(lin_s3_impact(self.profile, {"survivor":full})["kill_refresh"])
        refreshed = lin_s3_refresh(self.profile, True, {"new":wounded})
        self.assertEqual(set(refreshed["blast"]["hits"]), {"new"})
        self.assertTrue(refreshed["blast"]["hits"]["new"]["killed"])
        self.assertTrue(refreshed["blast"]["applies_stun_first"])
        self.assertIsNone(refreshed["blast"]["kill_refresh"])
        vent = {"vent": dict(receiver_kind="heat_vent", recovery_per_hit=2)}
        self.assertEqual(lin_s3_refresh(self.profile, True, vent)["blast"]["hits"]["vent"]["on_take_damage_sp_request"], 2)
        self.assertIsNone(lin_s3_impact(self.profile, vent)["kill_refresh"])
        self.assertEqual(self.profile["kill_refresh"]["minimum_object_ticks_to_expiry"], 7)
        self.assertEqual(lin_s3_refresh(self.profile, False, {"new":wounded}), dict(shield_active_after=True,blast=None))

    def test_threshold_and_incoming_break_restore(self):
        self.assertIsNone(lin_s3_received_hit(self.profile, 600*ONE, shield_active=True, current_receivers={})["blast"])
        broken = lin_s3_received_hit(self.profile, 750*ONE, shield_active=True, current_receivers={})
        self.assertEqual(broken["incoming"]["hp_loss_q32"], 150*ONE)
        self.assertFalse(broken["shield_active_after"])
        self.assertIsNotNone(broken["blast"])
        self.assertEqual(broken["recovery_delay_seconds"],8)

    def test_bombardier_shell_against_reference_lin(self):
        defense = lin_physical_defense(self.tables,self.card)
        self.assertEqual(defense["inputs"],dict(level=242, maximum_trust=40, potential=0, module=53))
        self.assertAlmostEqual(defense["Default"]["defense_q32"]/ONE,1055.25,places=4)
        self.assertEqual(defense["S3"]["defense_q32"],670*ONE)
        attack = int(687.5*ONE)
        self.assertAlmostEqual(lin_physical_hit(defense,attack,mode="Default")["after_defense_q32"]/ONE,34.375,places=5)
        for mode in ("Default","S3"):
            self.assertFalse(lin_physical_hit(defense,1100*ONE,mode=mode)["breaks"])
        bomber = dict(through_frame=200,pending=None,shots=[dict(source="enemy",target=LIN,affected_operators=[LIN],
            release_frame=60,impact_frame=75,scaled_attack_q32=attack,ignore_for_sp=False)])
        inputs = dict(buttons=[dict(frame=30,outcome="begin_animation",mode_buff_frame=38,scheduled_end=940),
                               dict(frame=65,outcome="stopped")])
        window = lin_shell_window(self.tables,self.card,inputs,bomber)
        event, = window["impacts"]
        self.assertEqual((event["frame"],event["mode"],event["hp_loss_q32"],window["through_frame"]),(75,"Default",0,200))
        sp = dict(cost=50, initial_sp=50, deployment_frame=0, step_q32=int(self.tables.fixed_timestep()*ONE),
            hit_recovery=dict(rolls=[dict(probability=.75,sp=2)]),buttons=inputs["buttons"],
            modifier_changes=[dict(frame=37,stopped=True),dict(frame=66,stopped=False)])
        sp["buttons"][0].update(cast_frame=37)
        gauge = lin_joint_sp(sp,dict(devices={}),[event],76,{74,75},0)
        self.assertEqual([s["sp"] for s in gauge["samples"] if s["frame"] in (74,75)],[[0,0],[0,2]])
        bomber["shots"][0]["scaled_attack_q32"] = 2000*ONE
        self.assertEqual(lin_shell_window(self.tables,self.card,inputs,bomber)["through_frame"],74)
        def ticks(z,limit):
            return paracurve_reach_ticks((0,0,-2),(3,0,z),speed=5,effective_dt=self.tables.fixed_timestep(),
                                         round_position=True,limit=limit)
        self.assertEqual(ticks(0,20),18)
        self.assertEqual(ticks(-100,20),18)
        self.assertIsNone(ticks(0,17))

    def test_first_reference_button_runs_through_normal_entry(self):
        request = json.loads((ROOT/"runs/2026-11-19-mode-replay/later-buttons-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        result = run_opening(request, tables=self.tables)
        report = result["lin_s3"]
        self.assertEqual(len(report["cells"]), 21)
        first, = report["activations"]
        self.assertEqual((first["button_frame"], first["cast_frame"], first["mode_buff_frame"]), (1964,1971,1972))
        attack = first["conditional_attacks"][0]
        self.assertEqual((attack["start_frame"], attack["baked_event_frame"], attack["impact_frame"]), (1973,1982,1983))
        self.assertTrue(set(attack["selected_if_eligible"]).isdisjoint(attack["unlocated_possible_targets"]))
        self.assertEqual(set(attack["persistent_device_targets"]), {f"trap_124_eradio#{i}" for i in (1,2,3)})
        self.assertEqual(len(report["device_sp"]["direct_hits"]), 6)
        self.assertTrue(all(h["guaranteed"] for h in report["device_sp"]["direct_hits"]))
        for device in report["device_sp"]["devices"].values():
            self.assertEqual([(h["frame"], h["after"]-h["before"]) for h in device["hits"]], [(1983,2),(2043,2)])
        self.assertEqual(result["device_timeline"]["devices"]["trap_124_eradio#1"]["hits"],
                         report["device_sp"]["devices"]["trap_124_eradio#1"]["hits"])

    def test_second_cast_requires_readiness_after_the_prior_stop(self):
        ordinary = dict(pending=dict(reason="lin_skill_button_input",frame=12),reviewed_highland_environment_through=24,
                        covering_vents=[])
        device = dict(devices={})
        for second, covered in ((15,[12]),(18,[12,18])):
            buttons = [dict(frame=12,cast_frame=13,outcome="begin_animation"),dict(frame=14,outcome="stopped"),
                       dict(frame=second,cast_frame=second+1,outcome="begin_animation")]
            sp = dict(buttons=buttons,modifier_changes=[dict(frame=14,stopped=False)],deployment_frame=10,
                      step_q32=ONE,initial_sp=2,cost=2,hit_recovery=dict(rolls=[dict(sp=2,probability=.75)]))
            starts = [dict(button_frame=12,first_search_frame=14,through_frame=14,
                           default_mode_through_frame=second-1,conditional_attacks=[]),
                      dict(button_frame=second,first_search_frame=second+2,through_frame=24,conditional_attacks=[])]
            active = dict(status="conditional_lin_s3_attacks",activations=starts,
                          device_sp=dict(direct_hits=[]),profile=dict(barrier_threshold_q32=200*ONE))
            end = certify_joint_activation(active,ordinary,device,sp=sp,protection_end=10)
            self.assertEqual(active["joint_coverage"]["button_frames"],covered)
            self.assertEqual(end,24 if len(covered)==2 else second-1)

    def test_unchanged_vent_alone_admits_attack_and_cannot_trigger_shatter(self):
        scene = load_opening_scene(stage_id="act28side_ex07", tables=self.tables)
        placement = dict(frame=10, row=3, col=7, direction="LEFT")
        sp = dict(buttons=[dict(frame=30, cast_frame=37, mode_buff_frame=38, outcome="begin_animation", scheduled_end=939)])
        replay = lin_s3_replay(self.tables, scene, self.card, placement, sp, {}, {}, {}, 68, {})
        attack, = replay["activations"][0]["conditional_attacks"]
        self.assertEqual((attack["start_frame"], attack["impact_frame"]), (39,49))
        self.assertEqual((len(attack["persistent_device_targets"]), attack["selected_if_eligible"]), (3,[]))
        self.assertNotIn("on_any_direct_kill",attack)

    def test_same_frame_shatter_after_natural_expiry_or_before_manual_input(self):
        scene = load_opening_scene(stage_id="main_01-09", tables=self.tables)
        placement = dict(frame=10, row=3, col=7, direction="LEFT")
        starts = dict(frame=30, cast_frame=37, mode_buff_frame=38, outcome="begin_animation", scheduled_end=939)
        spawned = dict(first=dict(enemy="enemy_1002_nsabr", spawn_frame=20),
                       receiver=dict(enemy="enemy_1030_wteeth", spawn_frame=935))
        history = {920: [("free_motion_sample", dict(instance_id="first", row=3, col=6))],
                   938: [("free_motion_sample", dict(instance_id="receiver", row=3, col=6))]}
        for buttons, mode in (([starts], "Default"),
                              ([dict(starts, scheduled_end=950), dict(frame=939, outcome="stopped")], "S3")):
            with self.subTest(mode=mode):
                replay = lin_s3_replay(self.tables, scene, self.card, placement, dict(buttons=buttons),
                                       spawned, history, dict.fromkeys(spawned, .2), 941, {"first": 931})
                attack, = replay["activations"][0]["conditional_attacks"]
                self.assertEqual(attack["impact_frame"], 931)
                refresh = attack["refresh_if_direct_kill"]
                hit, = refresh["impacts"]
                self.assertEqual((refresh["selection_frame"], hit["impact_frame"], hit["source_mode"],
                                  hit["selected_if_eligible"]), (939, 939, mode, ["receiver"]))

    def test_reference_kill_refresh_moves_only_the_surviving_axe(self):
        request = json.loads((ROOT/"runs/2026-11-19-lin-skill/joint-late-case.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        for button, expected_death in ((2120,2499), (2121,2500)):
            stop, = [a for a in request["actions"] if a["operator_id"]=="char_4046_ebnhlz" and a["frame"] in (2120,2121)]
            stop["frame"] = button
            report = run_opening(request,tables=self.tables)
            for case in report["mode_replay"]["scenarios"]:
                run = case["replay"]
                self.assertEqual((run["last_frame"],run["stop"]), (2794,"horizon"))
                deaths = {r["instance"]: r["finished_by_frame"] for r in run["enemy_lifecycle"]["finishes"]}
                self.assertEqual([deaths[k] for k in ("w0-f1-a2-n0","w0-f1-a0-n2","w0-f1-a2-n1")],
                                 [2163,2171,expected_death])
                events = {e["frame"]:e for e in run["joint_operator_events"]}
                self.assertEqual((events[2163]["mark_attachment_frame"],events[2163]["refresh_frame"]),(2164,2171))
                self.assertEqual(events[2171]["stunned_survivors"],["w0-f3-a0-n0"])
                self.assertFalse(events[2171]["kill_refresh_possible"])
                # HATRED_DES at admission places the airborne aura before the ground recipient.
                direct = events[2763]["receiver_updates"]
                self.assertEqual(list(direct), ["w0-f2-a0-n0","w0-f4-a0-n0","w0-f3-a0-n0"])
                self.assertEqual(direct["w0-f4-a0-n0"]["aura_sources_finished_before_hit"],["w0-f2-a0-n0"])
                self.assertEqual([deaths[k] for k in ("w0-f2-a0-n0","w0-f3-a0-n0","w0-f4-a0-n0")], [2763,2763,2771])
                blank, = [e for e in run["events"] if e["kind"]=="locked_target_dead_at_release"]
                self.assertEqual((blank["frame"],blank["main_fired"],blank["extra"]),(2772+button-2120,0,1))
                retry, = [e for e in run["events"] if e["kind"]=="cast_started" and e["frame"]==blank["frame"]]
                self.assertIsNone(retry["target"])
                ball, = [e for e in run["events"] if e["kind"]=="charge_gained" and e["frame"]>blank["frame"]]
                self.assertEqual((ball["frame"],ball["normal"],ball["extra"]), (blank["frame"]+16,1,1))
            hold, = [e for e in report["events"] if e["kind"] == "enemy_stun_hold"]
            self.assertEqual((hold["frame"],hold["resume_move_frame"],hold["instance_id"]), (2171,2202,"w0-f3-a0-n0"))
            hits = report["lin_s3"]["device_sp"]["shatter_hits"]
            self.assertEqual([h["frame"] for h in hits],[2172]*3+[2772]*3)
            self.assertTrue(all(h["phase"]=="before_objects" and h["guaranteed"] for h in hits))
            joint_sp = report["skill_points_by_operator"][LIN]["combined_incoming_sp"]
            self.assertEqual(joint_sp["buttons"][0]["before"],[50,50])
            self.assertEqual(joint_sp["samples"][-1]["sp"],[0,2])

    def test_manual_stop_restores_disarmed_mode_until_next_input(self):
        request = json.loads((ROOT/"runs/2026-11-19-lin-skill/joint-late-case.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 2306
        request["actions"][-1]["frame"] = 2297
        report = run_opening(request,tables=self.tables)
        activation, = report["lin_s3"]["activations"]
        self.assertEqual((activation["default_mode_from_frame"],activation["default_mode_through_frame"]), (2297,2306))
        for case in report["mode_replay"]["scenarios"]:
            run = case["replay"]
            self.assertEqual((run["last_frame"],run["stop"]), (2306,"horizon"))
            self.assertLess(max(e["frame"] for e in run["joint_operator_events"]),2297)

    def test_frozen_stop_after_lins_direct_hit(self):
        request = json.loads((ROOT/"runs/2026-11-19-lin-skill/joint-late-case.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 1990
        request["actions"] = [a for a in request["actions"] if a["frame"] < 1983]
        request["actions"].append(dict(kind="skill", operator_id=LIN, frame=1983, phase="after_tick"))
        for key in ("sp_sample_frames", "cost_sample_frames"):
            request[key] = [f for f in request.get(key, ()) if f <= request["end_frame"]]
        report = run_opening(request, tables=self.tables)
        active = report["lin_s3"]
        cast, = active["activations"]
        self.assertEqual(cast["through_frame"], 1983)
        self.assertEqual([a["impact_frame"] for a in cast["conditional_attacks"]], [1983])
        self.assertEqual(cast["default_mode_from_frame"],1984)
        for scenario in report["mode_replay"]["scenarios"]:
            replay = scenario["replay"]
            direct, = replay["joint_operator_events"]
            self.assertFalse(direct["kill_refresh_possible"])
            self.assertEqual((replay["stop"], replay["last_frame"]), ("horizon", 1990))
        self.assertEqual({h["frame"] for h in active["device_sp"]["direct_hits"]}, {1983})
        sp = report["skill_points_by_operator"][LIN]
        self.assertEqual(sp["modifier_changes"][-1], dict(frame=1984, stopped=False))
        self.assertEqual(sp["combined_incoming_sp"]["buttons"][-1],
                         dict(frame=1983, before=[0, 0], possible_outcomes=["stopped"], input_phase="after_tick"))
        shell = dict(source="probe", target=LIN, affected_operators=[LIN], release_frame=1970,
                     impact_frame=1983, scaled_attack_q32=600*ONE, ignore_for_sp=False)
        impact, = lin_shell_window(self.tables, self.card, sp, dict(through_frame=1983, pending=None,
                                                                  shots=[shell]))["impacts"]
        self.assertEqual((impact["frame"], impact["mode"]), (1983, "S3"))

    def test_pending_kill_refresh_survives_manual_mode_exit(self):
        request = json.loads((ROOT/"runs/2026-11-19-lin-skill/joint-late-case.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 2174
        request["actions"] = [a for a in request["actions"] if a["frame"] < 2164]
        request["actions"].append(dict(kind="skill", operator_id=LIN, frame=2164, phase="after_tick"))
        for key in ("sp_sample_frames", "cost_sample_frames"):
            request[key] = [f for f in request.get(key, ()) if f <= request["end_frame"]]
        report = run_opening(request, tables=self.tables)
        for scenario in report["mode_replay"]["scenarios"]:
            replay = scenario["replay"]
            self.assertEqual((replay["stop"], replay["last_frame"]), ("horizon",2174))
            direct,shatter,devices=replay["joint_operator_events"][-3:]
            self.assertEqual((direct["frame"],direct["mark_attachment_frame"],direct["refresh_frame"]),(2163,2164,2171))
            self.assertEqual((shatter["frame"],shatter["source_mode"]),(2171,"Default"))
            self.assertEqual(shatter["receiver_updates"]["w0-f1-a0-n2"]["damage_q32"],[4277787331200]*2)
            self.assertEqual(shatter["stunned_survivors"],["w0-f3-a0-n0"])
            self.assertEqual((devices["frame"],len(devices["device_hits"])),(2172,3))
        request["actions"].pop()
        active=run_opening(request,tables=self.tables)["mode_replay"]["scenarios"][0]["replay"]
        shatter,=[e for e in active["joint_operator_events"] if e["frame"]==2171]
        self.assertEqual(shatter["source_mode"],"S3")
        self.assertEqual(shatter["receiver_updates"]["w0-f1-a0-n2"]["damage_q32"],[12833361993600]*2)

    def test_live_mystic_and_lin_share_enemy_life_on_real_stage(self):
        request = json.loads((ROOT/"runs/2026-11-19-mode-replay/later-buttons-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 1760
        request["actions"] = [dict(a,frame=1660) if a.get("frame")==1964 else dict(a,row=6,col=7)
                              if a.get("operator_id")==LIN and "row" in a else a
                              for a in request["actions"] if a.get("frame")!=2046]
        for key in ("sp_sample_frames","cost_sample_frames"):
            request[key] = [f for f in request[key] if f<=request["end_frame"]]
        result = run_opening(request, tables=self.tables)
        for s in result["mode_replay"]["scenarios"]:
            run = s["replay"]
            self.assertEqual((run["last_frame"],run["stop"]), (1760,"horizon"))
            hit, = [e for e in run["joint_operator_events"] if e["frame"]==1739]
            change = hit["receiver_updates"]["w0-f1-a0-n1"]
            self.assertEqual(change["before_q32"], [6000*ONE,6000*ONE])
            self.assertEqual(change["after_q32"][0], change["after_q32"][1])
            hp, = [e for e in run["hp_intervals"]["w0-f1-a0-n1"] if e["frame"]==1739]
            self.assertEqual(hp["hp_upper_q32"], change["after_q32"][1])

        request["squad"][0]["module"] = "MSC-D"
        request["end_frame"] = 1860
        mode = run_opening(request, tables=self.tables)["mode_replay"]
        run, = [s["replay"] for s in mode["scenarios"]]
        self.assertEqual((run["last_frame"], run["stop"]), (1860, "horizon"))
        earlier, later = [v for v in mode["subsequent_volleys"] if v["launch_frame"] in (724, 1804)]
        self.assertEqual(earlier["impacts"][0]["frame"], 731)
        kill, = [e for e in run["joint_operator_events"] if e["frame"] == 1799]
        self.assertEqual(kill["receiver_updates"]["w0-f1-a0-n1"]["after_q32"], [0, 0])
        self.assertEqual((later["target"], later["impacts"][0]["frame"]), ("w0-f1-a1-n0", 1808))


if __name__ == "__main__":
    unittest.main()
