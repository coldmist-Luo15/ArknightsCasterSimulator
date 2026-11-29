import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.attack_switch import _buff_check_window, _cast_at_input
from arkengine.skill_recovery import READY_EPSILON, RecoveryTimer
from arkengine.fixed import ONE
from arkengine.mode_replay import impact_mode_changes
from arkengine.opening_replay import run_opening
from arkengine.volley_damage import _hp_timeline


class AttackSwitchTest(unittest.TestCase):
    def test_delta_volley_and_necrosis_continue_across_skill_exit(self):
        from arkengine.caster_stage import run_caster_stage
        from arkengine.opening_scene import PinnedTables, load_opening_scene

        tables=PinnedTables()
        operator="char_4046_ebnhlz"
        request=dict(stage_id="main_01-09",end_frame=1100,track_skill_points=True,track_ordinary_attack=True,
                     track_attack_range=True,track_damage=True,
                     clock=dict(fragment_start_frame=550,cost_input_order="cost_before_input",spawn_schedule="native_wave"),
                     movement=dict(first_born_tick_delay_frames=1),
                     squad=[dict(operator_id=operator,skill=3,skill_level=10,module="MSC-D",module_level=3,
                                 elite=2,level=90,potential=6)],
                     actions=[dict(operator_id=operator,frame=430,row=5,col=6,direction="DOWN")])
        request["actions"].append(dict(kind="skill",operator_id=operator,frame=760,phase="after_tick"))
        scene=load_opening_scene(tables=tables,stage_id=request["stage_id"])
        scene.level["waves"][0]["fragments"][0]["actions"][1:]=[]
        scene.level["waves"][0]["fragments"][1:]=[]
        scene.level["waves"][1:]=[]
        enemies=tables.read("levels/enemydata/enemy_database.json")["enemies"]
        soldier=next(row for row in enemies if row["Key"]=="enemy_1002_nsabr")
        for level in soldier["Value"]:
            enemy=level["enemyData"]
            enemy["levelType"]=dict(m_defined=True,m_value="ELITE")
            enemy["attributes"].update(maxHp=dict(m_defined=True,m_value=60000),
                                       moveSpeed=dict(m_defined=True,m_value=.93))
        for hold,mode,burst_index,followup in ((True,"S3",1,994),(False,"Default",3,958)):
            with self.subTest(hold=hold):
                if not hold:
                    request["actions"].append(dict(kind="skill",operator_id=operator,frame=940,phase="after_tick"))
                report=run_opening(request,tables=tables)["mode_replay"]
                replay=report["scenarios"][0]["replay"]
                self.assertEqual((replay["last_frame"],replay["stop"]),(1100,"horizon"))
                first,second,*_=report["subsequent_volleys"]
                self.assertEqual((first["mode"],first["launch_frame"]),("S3",940))
                self.assertEqual([(hit["frame"],hit["packet"],hit["source_mode"]) for hit in first["impacts"]],
                                 [(944,"extra",mode)]+[(945,"extra",mode)]*3+[(945,"main",mode)])
                self.assertEqual(next(i for i,hit in enumerate(first["impacts"])
                                     if hit["element_state"]["burst"]=="DARK"),burst_index)
                self.assertEqual(second["impacts"][0]["frame"],followup)
                self.assertLess(second["impacts"][0]["hp_after_q32"],first["impacts"][-1]["hp_after_q32"])
                element_events=replay["element_events"]
                self.assertIn((946,"DARK"),[(e["frame"],e.get("source")) for e in element_events])
                self.assertIn((followup,"ebnhlz_e_004[t_2_ele]"),
                              [(e["frame"],e.get("source")) for e in element_events])
                if hold:
                    inherited,=[v for v in report["subsequent_volleys"] if v["launch_frame"]==1090]
                    self.assertEqual({shot["face"] for shot in inherited["projectiles"]["scenarios"]},{"front"})

        request["actions"].pop()
        request["squad"][0]["skin_id"]="char_4046_ebnhlz@boc#6"
        report=run_caster_stage(tables,dict(request,scene_model="caster_combat"))["mode_replay"]
        replay,=(row["replay"] for row in report["scenarios"])
        self.assertEqual((replay["last_frame"],replay["stop"]),(1100,"horizon"))
        for launch,sign,impact in ((1040,-1,1045),(1090,1,1094)):
            volley,=(v for v in report["subsequent_volleys"] if v["launch_frame"]==launch)
            shot,=volley["projectiles"]["scenarios"]
            hit,=volley["impacts"]
            self.assertEqual((shot["face"],shot["x_sign"],hit["frame"]),("front",sign,impact))

        del request["squad"][0]["skin_id"]
        request["actions"][0]["col"]=7
        request["end_frame"]=1220
        for level in soldier["Value"]:
            level["enemyData"]["attributes"]["moveSpeed"]["m_value"]=1.05
        report=run_opening(request,tables=tables)["mode_replay"]
        replay=report["scenarios"][0]["replay"]
        self.assertEqual((replay["last_frame"],replay["stop"]),(1220,"horizon"))
        volley,=[v for v in report["subsequent_volleys"] if v["launch_frame"]==1165]
        self.assertEqual({shot["face"] for shot in volley["projectiles"]["scenarios"]},{"front"})
        impact,=volley["impacts"]
        self.assertEqual((impact["frame"],impact["packet"]),(1175,"main"))

    def test_delta_uses_native_vent_health_and_overload_resistance(self):
        request=json.loads((ROOT/"runs/2026-11-23-cost-audit/p146-native-cost-request.json").read_bytes())
        request["squad"][0]["module"]="MSC-D"
        request["end_frame"]=1950
        request["actions"]=[action for action in request["actions"] if action["frame"]<=1950]
        request["sp_sample_frames"]=[frame for frame in request.get("sp_sample_frames",()) if frame<=1950]
        report=run_opening(request)
        mode=report["mode_replay"]
        replay=mode["scenarios"][0]["replay"]
        self.assertEqual((replay["last_frame"],replay["stop"]),(1950,"horizon"))
        first,second="w0-f1-a0-n0","w0-f1-a1-n0"
        effects=report["device_timeline"]["first_enemy_effect"]["effects"]
        self.assertEqual(effects[0]["frame"],1501)
        self.assertTrue(any(e["instance_id"]==second and e["frame"]==1801 and
                            e["damage_q32"]==601295408000 for e in effects))
        main={(e["target"],e["frame"]):e for e in replay["element_events"]
              if e.get("source")=="projectile_chr_ebnhlz"}
        for key,vent,impact,loss in ((first,1621,1632,7189775092800),(second,1801,1808,5032842564960)):
            hp={row["frame"]:row["hp_upper_q32"] for row in replay["hp_intervals"][key]}
            talent,=[e for e in replay["element_events"] if e.get("source")=="ebnhlz_t_2" and
                     e["target"]==key and e["frame"]==impact]
            shot=main[key,impact]
            self.assertEqual(shot["damage_q32"],loss)
            self.assertEqual(shot["hp_after_q32"],hp[vent]-talent["damage_q32"]-loss)

    def test_natural_expiry_runs_before_a_later_registered_s3_cast(self):
        from arkengine.caster_stage import run_caster_stage
        from arkengine.health_bounds import HealthBounds
        from arkengine.mode_replay import _simulate
        from arkengine.opening_scene import PinnedTables,load_opening_scene
        request=json.loads((ROOT/"runs/2026-11-19-attack-switch/request.json").read_bytes())
        request["clock"]["cost_model"]="uniform_frames"
        tables=PinnedTables()
        switch=run_opening(request,tables=tables)["attack_mode_switch"]
        scene=load_opening_scene(tables=tables,stage_id=request["stage_id"])
        changes={(691,"tick"):("S3","activated"),(1591,"tick"):("Default","natural_end")}
        for enter,key,end,applied in ((1547,1557,1591,True),(1581,1591,1625,False)):
            bounds=HealthBounds(scene,{"elite":{"enemy":"enemy_1357_erob_2"}})
            ranges={enter:[dict(kind="attack_range_enter",instance_id="elite")]}
            report=_simulate(switch,changes,ranges,{},{"elite":"ELITE"},bounds,lambda *_:None,
                             391,421,1593,int(tables.fixed_timestep()*ONE),None)
            switch_event,=(e for e in report["events"] if e.get("coroutine_order"))
            self.assertEqual(report["stop"],"horizon")
            self.assertEqual((switch_event["frame"],switch_event["interrupted_key"],switch_event["interrupted_nominal_end"],
                              switch_event["old_spell_applied"]),(1591,key,end,applied))
            self.assertFalse(any(e["kind"]=="volley_released" and e["frame"]==1591 for e in report["events"]))

        # Force an early expiry to make the attack restarted by activation
        # collide with the skill coroutine at its first release frame.
        restarted = {(691,"tick"):("S3","activated"),(701,"tick"):("Default","natural_end")}
        ranges = {690:[dict(kind="attack_range_enter",instance_id="elite")]}
        bounds = HealthBounds(scene,{"elite":{"enemy":"enemy_1357_erob_2"}})
        replay = _simulate(switch,restarted,ranges,{}, {"elite":"ELITE"},bounds,lambda *_:None,
                           391,421,714,int(tables.fixed_timestep()*ONE),None)
        first, = (e for e in replay["events"] if e["kind"]=="cast_started" and e["mode"]=="S3")
        cancelled, = (e for e in replay["events"] if e.get("coroutine_order"))
        self.assertEqual((first["frame"],first["apply_frame"],cancelled["frame"]),(691,701,701))
        self.assertTrue(cancelled["canceled_pending_spell"])
        self.assertEqual([(e["frame"],e["mode"]) for e in replay["events"] if e["kind"]=="volley_released"],
                         [(714,"Default")])

        for enter, state, expected_starts, release in (
                (1590, "ATTACK", [(1591, "S3"), (1591, "Default")], 1604),
                (1591, "IDLE", [(1592, "Default")], 1605)):
            with self.subTest(enter=enter):
                bounds = HealthBounds(scene, {"elite":{"enemy":"enemy_1357_erob_2"}})
                ranges = {enter:[dict(kind="attack_range_enter", instance_id="elite")]}
                report = _simulate(switch, changes, ranges, {}, {"elite":"ELITE"}, bounds, lambda *_:None,
                                   391, 421, 1610, int(tables.fixed_timestep()*ONE), None)
                self.assertEqual(report["stop"], "horizon")
                events = [e for e in report["events"] if e["frame"] >= 1591]
                ended, = (e for e in events if e["kind"] == "mode_changed")
                self.assertEqual((ended["frame"], ended["previous_state"], ended["canceled_pending_spell"]),
                                 (1591, state, state == "ATTACK"))
                self.assertEqual([(e["frame"], e["mode"]) for e in events if e["kind"] == "cast_started"],
                                 expected_starts)
                fired, = (e for e in events if e["kind"] == "volley_released")
                self.assertEqual((fired["frame"], fired["mode"], fired["target"]), (release, "Default", "elite"))

        request["end_frame"] = 1610
        for press, effect, cause in ((1590, 1590, "stopped"), (1591, 1591, "stopped"),
                                     (1592, 1591, "natural_end")):
            with self.subTest(press=press):
                request["actions"][2]["frame"] = press
                result = run_caster_stage(tables, dict(request, scene_model="caster_combat"))
                replay = result["mode_replay"]["scenarios"][0]["replay"]
                self.assertEqual(replay["stop"], "horizon")
                restored, = (e for e in replay["events"] if e["kind"] == "mode_changed" and e["mode"] == "Default")
                self.assertEqual((restored["frame"], restored["cause"]), (effect, cause))

    def test_stored_shots_wait_for_a_live_locked_target(self):
        from arkengine.health_bounds import HealthBounds
        from arkengine.mode_replay import _simulate
        from arkengine.opening_scene import PinnedTables,load_opening_scene
        request=json.loads((ROOT/"runs/2026-11-19-attack-switch/request.json").read_bytes())
        request["clock"]["cost_model"]="uniform_frames"
        tables=PinnedTables()
        switch=run_opening(request,tables=tables)["attack_mode_switch"]
        scene=load_opening_scene(tables=tables,stage_id=request["stage_id"])
        targets={key:dict(enemy="enemy_1357_erob_2") for key in ("first","backup")}
        changes={(691,"tick"):("S3","activated")}
        ranges={1000:[dict(kind="attack_range_enter",instance_id="first")]}
        def run(bounds,projectile_tick=None):
            return _simulate(switch,changes,ranges,{},dict(first="ELITE",backup="ELITE"),bounds,lambda *_:None,
                             391,421,1100,int(tables.fixed_timestep()*ONE),None,projectile_tick=projectile_tick)
        normal=run(HealthBounds(scene,targets))
        shot=next(e for e in normal["events"] if e["kind"]=="volley_released")
        self.assertGreater(shot["extra_fired"],0)
        frame=shot["frame"]
        ranges[frame-2]=[dict(kind="attack_range_enter",instance_id="backup")]
        bounds=HealthBounds(scene,targets)
        def kill(tick):
            if tick==frame-1:
                hp=bounds.maximum["first"]
                bounds.apply_arts_interval("first",tick,hp,hp)
        canceled=run(bounds,kill)
        self.assertEqual(canceled["stop"],"horizon")
        miss,=[e for e in canceled["events"] if e["kind"]=="locked_target_dead_at_release"]
        self.assertEqual((miss["frame"],miss["target"],miss["extra"]),(frame,"first",shot["extra_fired"]))
        retry=next(e for e in canceled["events"] if e["kind"]=="volley_released")
        self.assertEqual((retry["target"],retry["extra_fired"]),("backup",shot["extra_fired"]))

    def test_visible_air_wait_keeps_the_volley_issued_before_s3(self):
        directory = ROOT / "runs/2026-11-19-mode-replay"
        request = json.loads((directory / "post-cap-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 4490
        request["actions"] = [a for a in request["actions"] if a["frame"] <= 4490]
        report = run_opening(request)
        profile = report["movement"]["profiles"]["enemy_1355_mrfly_2/route/16"]
        begin,end = profile["checkpoints"]["events"]
        self.assertEqual((end["offset"],begin["position"]["row"],end["position"]["row"]), (151,6,6))
        self.assertAlmostEqual(begin["position"]["col"] - end["position"]["col"], .0551, places=4)
        drone = "w0-f5-a5-n0"
        shots = [v for v in report["mode_replay"]["subsequent_volleys"] if v["target"] == drone]
        self.assertEqual(len(shots),2)
        for shot, source in zip(shots,("S3","Default")):
            self.assertEqual((shot["mode"],shot["normal_fired"],shot["extra_fired"]), ("Default",3,0))
            frames = shot["damage"]["scenarios"][0]["resistance_cases"][0]["frames"]
            self.assertTrue(all(f["source_attack_mode"] == source for f in frames))
        self.assertEqual(shots[0]["launch_frame"],4341)
        self.assertIsNone(shots[0]["not_alive_by_frame"])
        self.assertIsNotNone(shots[1]["not_alive_by_frame"])

    def test_p146_after_tick_uses_completed_frames_and_preserves_launched_shots(self):
        directory = ROOT / "runs/2026-11-19-mode-replay"
        request = json.loads((directory / "pre-cap-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        report = run_opening(request)
        switch = report["attack_mode_switch"]
        events = report["mode_replay"]["scenarios"][0]["replay"]["events"]
        launch = {e["frame"]:e for e in events if e["kind"] == "volley_released"}
        casts = {e["frame"]:e for e in events if e["kind"] == "cast_started"}
        self.assertEqual((launch[1339]["mode"], launch[3334]["mode"]), ("Default","Default"))
        for press, first, destination in ((1339,1341,"S3"),(1341,1342,"Default"),
                                          (3334,3336,"S3"),(3373,3374,"Default")):
            button, = [b for b in switch["buttons"] if b["input_frame"] == press]
            self.assertEqual(button["first_animation_sample"], first)
            self.assertEqual(impact_mode_changes(switch)[first], destination)
            self.assertEqual(casts[button["effect_frame"]]["first_animation_sample"], first)
        self.assertEqual(launch[3334]["target"], launch[3387]["target"])
        sp = report["skill_points_by_operator"]["char_4080_lin"]
        self.assertEqual((sp["buttons"][0]["cast_frame"],sp["buttons"][0]["mode_buff_frame"]), (1972,1973))
        self.assertEqual([(e["frame"],e["phase"]) for e in report["events"]
                          if e["kind"]=="skill_cast" and e["operator_id"]=="char_4080_lin"],
                         [(1972,"UNITY_FIXED_RESUME")])
        hits = report["mode_replay"]["scenarios"][0]["replay"]["joint_operator_events"]
        pre_hit, = [e for e in hits if e["frame"] == 2524 and e["kind"] == "lin_s3_direct_hit"]
        self.assertIn("w0-f2-a0-n0", pre_hit["receiver_updates"])
        life = report["mode_replay"]["scenarios"][0]["replay"]["enemy_lifecycle"]
        death = {r["instance"]:r["finished_by_frame"] for r in life["finishes"]}
        self.assertEqual([death[k] for k in ("w0-f2-a0-n0","w0-f3-a0-n0","w0-f4-a0-n0")],[2764,2764,2772])

    def test_switches_and_hp_from_opening_inputs(self):
        directory = ROOT / "runs/2026-11-19-attack-switch"
        request = json.loads((directory / "request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        report = run_opening(request)
        switch = report["attack_mode_switch"]
        on, off = switch["buttons"]
        self.assertEqual([on["destination_mode"], off["destination_mode"]], ["S3", "Default"])
        for cast in on["ordinary_cast_at_input"]:
            self.assertEqual((cast["phase"], cast["start"], cast["nominal_key"], cast["nominal_end"],
                              cast["nominal_frames_remaining"]), ("after_attack_key", 650, 660, 719, 28))
        self.assertIsNone(switch["next_attack_start_frame"])
        self.assertEqual(on["charge_if_first_sample_next_frame"][0]["key_frame"], 709)
        self.assertEqual(off["charge_if_first_sample_next_frame"][0]["key_frame"], 732)
        self.assertEqual(off["charge_if_first_sample_next_frame"][1]["key_frame"], 727)
        self.assertAlmostEqual(switch["module_speed_trigger"]["trigger_interval_seconds"], 0.3)
        self.assertEqual(off["module_checks_if_continuous_from_deploy_next_tick"], dict(previous=706, next=715))
        self.assertEqual(on["new_mode_module_clock"]["first_three_checks"], [700, 709, 718])
        self.assertEqual(off["new_mode_module_clock"]["first_three_checks"], [720, 729, 738])
        replay, = report["mode_replay"]["scenarios"]
        events = replay["replay"]["events"]
        self.assertEqual([(r["frame"], r["normal"], r["extra"]) for r in events if
                          r["kind"] == "charge_gained" and r["frame"] >= 691], [(709, 0, 1), (732, 1, 1)])
        self.assertEqual([(r["frame"], r["baked_event_frame"], r["apply_frame"]) for r in events if
                          r["kind"] == "cast_started" and r["frame"] in (691,711)],
                         [(691, 708, 709), (711, 731, 732)])
        case, = switch["first_switch_storage"]["cases"]
        self.assertEqual(case["on_entry"], dict(normal=0, extra=0))
        self.assertEqual([(s["normal"], s["extra"]) for s in case["on_manual_return_if_uninterrupted_charge"]],
                         [(0, 1), (0, 1)])
        branches = report["volley_damage"]["scenarios"]
        self.assertGreater(len(branches), 0)
        for b in branches:
            self.assertEqual([case["resistance"] for case in b["resistance_cases"]], [0, 30])
            for case in b["resistance_cases"]:
                self.assertEqual([group["frame"] for group in case["frames"]], [668, 669])
                self.assertGreater(case["frames"][0]["hp_upper_after_q32"], 0)
                self.assertEqual(case["frames"][0]["hit_talent"]["status"], "isolated")
                self.assertLess(case["frames"][0]["hp_upper_after_q32"],
                                case["ordinary_only"]["frames"][0]["hp_upper_after_q32"])
                self.assertEqual(case["frames"][-1]["hp_upper_after_q32"], 0)
                self.assertEqual(case["not_alive_by_frame"], 669)

    def test_same_key_frame_and_unobserved_later_cast(self):
        schedule = dict(casts=[dict(start_frame=9, first_bake_tick_delay=1, ticks_to_key=3,
                                    fixed_wait_frames=12, action="Attack")])
        self.assertEqual(_cast_at_input(schedule, 10)["phase"], "before_attack_key")
        self.assertEqual(_cast_at_input(schedule, 12)["phase"], "same_frame_as_attack_key_order_unresolved")
        self.assertEqual(_cast_at_input(schedule, 22)["phase"], "outside_last_projected_action")

    def test_flight_cut_by_horizon(self):
        inputs = dict(attack=5, main_projectile="main", main_scale=1, stored_projectile="stored",
                      stored_scale=1, base_hp=10)
        shot = dict(key="main", arrivals=[dict(receiver_sample_lag=1, frame=None, stop="horizon")])
        case = _hp_timeline(inputs, [shot], 1, 0, 20)
        self.assertIsNone(case["not_alive_by_frame"])
        self.assertEqual(case["frames"], [])
        self.assertEqual(case["pending"], [dict(key="main", reason="horizon")])
        shot["arrivals"][0].update(frame=21, stop="ordinary_reach")
        case = _hp_timeline(inputs, [shot], 1, 0, 20)
        self.assertEqual(case["frames"], [])
        self.assertEqual(case["pending"][0]["reason"], "skill_changed_before_hit")

    def test_buff_window_agrees_with_individual_updates_including_epsilon_boundary(self):
        step = 143165440
        for period in (int(0.30000001192092896 * ONE), 9 * step + READY_EPSILON):
            timer = RecoveryTimer(period)
            checks = [frame for frame in range(391, 801) if timer.advance(step)]
            for frame in range(390, 775):
                expected = dict(previous=max((f for f in checks if f <= frame), default=None),
                                next=next(f for f in checks if f > frame))
                self.assertEqual(_buff_check_window(period, step, 391, frame), expected)
