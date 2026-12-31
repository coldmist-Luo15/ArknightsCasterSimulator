from pathlib import Path
import unittest

from arkengine.baked_mount import single
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event, run_caster
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.device_timeline import lin_joint_sp
from tools.run_lin_seeds import read_json, replay_buttons


class CasterModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def event(self, op, slot, mod, kind, **fields):
        c = resolve_caster_loadout(self.tables,op,slot,mod)
        self.assertEqual(c["potential"], 6)
        return execute_caster_event(self.tables,c,dict(frame=0,kind=kind,**fields))

    def test_black_and_lin_equipment_branches(self):
        for mod, total, speed in (("X",5,105), ("Y",4,100), ("Δ",4,100)):
            got = self.event("黑键",3,mod,"switch_storage",mode="S3",normal=4,extra=1)
            self.assertEqual((got["extra"],got["timing"]["empty"]["attack_speed"]),(total,speed))
        delta = self.event("黑键",3,"Δ","delta_output",arts_damage=1000,source_atk=1500,
                           in_necrosis_burst=True,projectile_talent_hit=True)
        self.assertAlmostEqual(delta["necrosis_buildup_q32"]/ONE,80,4)
        self.assertAlmostEqual(delta["bonus_element_damage_q32"]/ONE,450,4)
        for mod, prob, amount in (("X",.8,2), ("Y",.55,1)):
            sample = self.event("林",3,mod,"incoming_sp",phase="OBJECTS",index=0,source="e",seed=1,
                                sp_blocked=False,ignore_for_sp=False)
            self.assertEqual(sample["roll"],dict(probability=prob,sp=amount))
        self.assertFalse(self.event("林",1,"Y","toggle",was_attacking=True)["attacks"])
        self.assertEqual(self.event("林",2,"Y","share_barrier",eligible_allies=["a"])["holders"],["a"])

    def test_ceobe_same_two_targets(self):
        request = read_json(Path(__file__).resolve().parents[1]/"examples/ceobe-two-targets.json")
        for slot,mod,period,frame,hp_part in ((1,"X",44,214,1732.9787),(2,"X",15,472,825.228),(3,"Y",42,782,2580)):
            with self.subTest(slot=slot,module=mod):
                request["loadout"].update(skill=slot,module=mod)
                result = run_caster(self.tables,request)["events"][0]["result"]
                hits = [r for r in result["events"] if r["kind"]=="impact"]
                first = hits[0]
                self.assertEqual((result["period_frames"],first["frame"],first["target"]),
                                 (period,frame,"薄甲靶" if slot==3 else "厚甲靶"))
                self.assertAlmostEqual(first["main"]["damage_q32"]/ONE,hp_part,3)
                self.assertEqual(first["main"]["damage_type"],"physical" if slot==3 else "arts")
                self.assertEqual((first["root_seconds"],first["silence_seconds"]),
                                 (3 if slot==1 else 0,5 if slot==3 else 0))
                if slot==2:
                    self.assertGreater(hits[1]["peel_ratio"],first["peel_ratio"])
                    other = next(r for r in hits if r["target"]!=first["target"])
                    self.assertEqual(other["peel_ratio"],first["peel_ratio"])
                if slot==3:
                    request["events"][0].update(no_adjacent_ally_at_deploy=False)
                    changed = run_caster(self.tables,request)["events"][0]["result"]
                    self.assertFalse(changed["lone_talent_active"])
                    self.assertLess(changed["final_atk_q32"],result["final_atk_q32"])

    def test_mantra_moving_chain_resolves_each_receiver_at_impact(self):
        from arkengine.caster_stage import run_caster_stage
        request=read_json(Path(__file__).resolve().parents[1]/"examples/S3-6-mantra-s2-x.json")
        run=run_caster_stage(self.tables,request)
        impacts=[e for e in run["events"] if e.get("release_frame")==1292 and "hp_after_q32" in e]
        self.assertEqual([(h["frame"],h["target"],h["bounce"]) for h in impacts],
                         [(1296,"w0-f0-a0-n0",0),(1304,"w0-f0-a0-n1",1),(1319,"w0-f0-a1-n0",2),(1327,"w0-f0-a1-n1",3)])
        self.assertEqual([h["hp_after_q32"] for h in impacts],[0,2157791491290,2157791491290,2157791491290])
        self.assertEqual([e["frame"] for e in run["events"] if e["kind"]=="locked_target_dead_at_release"],[1316,1378])
        request["actions"].pop()
        held=run_caster_stage(self.tables,request)
        self.assertEqual([e["frame"] for e in held["events"] if e["kind"]=="ordinary_impact"],[1288,1336,1384,1433])

    def test_passenger_chains_on_the_same_moving_wave(self):
        from arkengine.caster_stage import run_caster_stage
        examples=Path(__file__).resolve().parents[1]/"examples"
        request=read_json(examples/"S3-6-passenger-s2-y.json")
        s2=run_caster_stage(self.tables,request)
        hits=[e for e in s2["events"] if e["kind"]=="chain_impact" and e["frame"]==1960]
        self.assertEqual([e["bounce"] for e in hits],[0,1,2,3,4])
        self.assertEqual(len({e["damage_q32"] for e in hits}),1)
        request["squad"][0]["module"]="uniequip_002_pasngr"
        shortened=run_caster_stage(self.tables,dict(request,end_frame=1900))
        self.assertEqual([(e["frame"],e["target"]) for e in shortened["events"] if e["kind"]=="sluggish_applied"],
                         [(1748,"w0-f0-a0-n1")])
        self.assertTrue(any(e["kind"]=="chain_impact" and e["frame"]==1832 and e["hp_q32"]==0 for e in shortened["events"]))

    def test_passenger_s2_flying_attack_reads_live_mode_and_skill_recharges(self):
        from arkengine.caster_stage import run_caster_stage
        path = Path(__file__).resolve().parents[1] / "examples/S3-6-passenger-s2-y.json"
        for press, damage in ((1756, 7245489671956), (1760, 5692884725726)):
            request = read_json(path)
            request["end_frame"] = 1760
            request["actions"][1]["frame"] = press
            result = run_caster_stage(self.tables, request)
            hits = [e for e in result["events"] if e["kind"] == "chain_impact"]
            self.assertEqual([(e["frame"],e["release_frame"],e["skill_attack"],e["damage_q32"]) for e in hits],
                             [(1759, 1755, False, damage)]*2)

        request = read_json(path)
        request["clock"]["fragment_start_frame"] = 3200
        request["end_frame"] = 4010
        request["actions"].extend(dict(request["actions"][1], frame=f) for f in (3561,3562))
        result = run_caster_stage(self.tables, request)
        self.assertEqual(result["through_frame"], 4010)
        self.assertIn(dict(kind="skill_button_rejected",frame=3561,sp=39),result["events"])
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="active_buff_spell"], [1311,3563])
        self.assertTrue(any(e["kind"]=="chain_impact" and e["frame"]==3748 and e["skill_attack"] for e in result["events"]))

    def test_passenger_s3_storm_and_ordinary_chain_share_the_live_wave(self):
        from arkengine.caster_stage import run_caster_stage
        path = Path(__file__).resolve().parents[1] / "examples/S3-6-passenger-s2-y.json"
        request = read_json(path)
        request["squad"][0]["skill"] = 3
        request.update(battle_random_seed=17, end_frame=1880)
        runs=[]
        for frame in (1748,1761):
            request["actions"][1]["frame"] = frame
            runs.append(run_caster_stage(self.tables,request))
        early,late=runs
        self.assertEqual([r["through_frame"] for r in runs],[1880,1880])
        self.assertEqual([r["storms"][0]["frame"] for r in runs],[1757,1770])
        self.assertFalse(any(e["kind"]=="ordinary_projectile_release" for e in early["events"]))
        self.assertEqual([e["frame"] for e in late["events"] if e["kind"]=="ordinary_chain_impact"],[1759,1759])

    def test_aphris_magazine_reselects_the_line_before_its_first_spell(self):
        from arkengine.caster_stage import run_caster_stage
        request=read_json(Path(__file__).resolve().parents[1]/"examples/S3-6-aphris-s3-y.json")
        run=run_caster_stage(self.tables,request)
        hits=[r for r in run["events"] if r["kind"]=="beam_spell"]
        self.assertEqual([e["frame"] for e in hits],[1696,1756,1855,1909,1969,2029])
        self.assertEqual(hits[3]["trigger_targets"],["w0-f0-a1-n0"])
        self.assertEqual(hits[3]["targets"],["w0-f0-a1-n0","w0-f1-a0-n1"])
        self.assertEqual(run["magazine"]["remaining"],14)

    def test_aphris_s3_resolves_ordinary_attacks_before_charging(self):
        from arkengine.caster_stage import run_caster_stage
        request=read_json(Path(__file__).resolve().parents[1]/"examples/S3-6-aphris-s3-y.json")
        request["clock"]["fragment_start_frame"]=300
        request["actions"][1]["frame"]=1200
        result=run_caster_stage(self.tables,dict(request,end_frame=1355))
        ordinary=[e for e in result["events"] if e["kind"]=="ordinary_beam_impact"]
        self.assertEqual([(e["frame"],e["target"],e["damage_q32"]) for e in ordinary],
                         [(1101,"w0-f0-a0-n0",4685809215200),(1188,"w0-f0-a0-n1",4685809215200)])
        self.assertEqual(next(e["frame"] for e in result["events"] if e["kind"]=="mode_switch"),1291)
        self.assertEqual(next(e["frame"] for e in result["events"] if e["kind"]=="beam_impact"),1299)

    def test_mostima_attack_mode_uses_equipped_global_and_local_aura(self):
        from arkengine.mostima_key_stage import run_mostima_key_stage
        request=read_json(Path(__file__).resolve().parents[1]/"examples/S3-6-mostima-s3-y.json")
        for module,global_delta,local,first,hit in (("uniequip_002_mostma",-.18,-.99,1567,1591),
                                                   ("uniequip_003_mostma",0,-.54,1509,1534)):
            request["squad"][0]["module"]=module
            run=run_mostima_key_stage(self.tables,request)
            self.assertEqual((run["global_move_speed_delta"],run["skill_local_move_speed_delta"],
                              run["first_contact"]["frame"],run["hits"][0]["frame"]),(global_delta,local,first,hit))
            self.assertEqual((run["status"],run["through_frame"]),("through_horizon",2010))
            self.assertTrue(all(e["hp_after_q32"]==0 for e in run["hits"]))

    def test_ceobe_moving_beta_wave(self):
        from arkengine.caster_stage import run_caster_stage
        scenario = read_json(Path(__file__).resolve().parents[1]/"examples/S3-6-ceobe-s2-x.json")
        result = run_caster_stage(self.tables,scenario)
        starts = [e for e in result["events"] if e["kind"]=="attack_start"]
        hits = [e for e in result["events"] if e["kind"]=="impact"]
        self.assertEqual((result["deployment"]["frame"],result["mode_start"]),(303,1111))
        self.assertEqual([(e["release_frame"],e["frame"],e["hp_after_q32"]==0) for e in hits],
                         [(1277,1281,False),(1292,1296,True),(1340,1344,False),(1355,1359,True)])
        self.assertEqual([h["target"] for h in hits],[a["target"] for a in starts])
        self.assertTrue(all(h["impact_position"][1]<a["selection_position"][1] for a,h in zip(starts,hits)))

    def test_ceobe_bound_enemy_resumes_original_route_and_escapes(self):
        from arkengine.caster_stage import run_caster_stage
        request=read_json(Path(__file__).resolve().parents[1]/"examples/SK-3-ceobe-s1-x.json")
        result=run_caster_stage(self.tables,request)
        target="w0-f2-a2-n0"
        events=[e for e in result["events"] if e.get("target")==target]
        hits=[e for e in events if e["kind"]=="impact"]
        self.assertEqual([(e["frame"],e["skill_attack"]) for e in hits],[(3929,True),(3966,False),(4010,False)])
        self.assertEqual([e["impact_position"] for e in hits],[hits[0]["impact_position"]]*3)
        resume,=(e for e in events if e["kind"]=="first_walk_after_root")
        self.assertEqual((resume["frame"],resume["route_frame"],resume["previous_position"]),
                         (4021,3930,hits[0]["impact_position"]))
        self.assertGreater(resume["position"][1],resume["previous_position"][1])
        self.assertEqual((result["escapes"][-1]["instance"],result["through_frame"],result["remaining_life"]),
                         (target,4792,0))

    def test_ceobe_dispelled_root_releases_the_existing_route_cursor(self):
        from arkengine.caster_stage import run_caster_stage
        path=Path(__file__).resolve().parents[1]/"examples/SK-3-ceobe-s1-x.json"
        request = read_json(path)
        request["end_frame"] = 4050
        target = "w0-f2-a2-n0"
        control = run_caster_stage(self.tables, request)
        request["root_clears_before_objects"] = [dict(frame=3980, target=target)]
        dispelled = run_caster_stage(self.tables, request)
        resumes = [next(e for e in r["events"] if e["kind"]=="first_walk_after_root" and e["target"]==target)
                   for r in (control,dispelled)]
        self.assertEqual([e["frame"] for e in resumes], [4021,3980])
        self.assertEqual(resumes[0]["route_frame"], resumes[1]["route_frame"])
        self.assertEqual(resumes[0]["position"], resumes[1]["position"])

    def test_ceobe_s2_resumes_normal_attack_and_can_cast_again_after_natural_exit(self):
        from arkengine.caster_stage import run_caster_stage
        path=Path(__file__).resolve().parents[1]/"examples/S3-6-ceobe-s2-x.json"
        request = read_json(path)
        request["clock"]["fragment_start_frame"] = 2000
        request["end_frame"] = 2840
        ordinary = run_caster_stage(self.tables, request)
        self.assertIn(dict(kind="skill_mode_ended",frame=2312), ordinary["events"])
        hit, = [e for e in ordinary["events"] if e["kind"]=="impact"]
        self.assertEqual((hit["frame"],hit["skill_attack"]), (2805,False))

        request["clock"]["fragment_start_frame"] = 3100
        request["end_frame"] = 4180
        request["actions"].append(dict(request["actions"][1],frame=3750))
        repeated = run_caster_stage(self.tables, request)
        self.assertEqual([e["frame"] for e in repeated["events"] if e["kind"]=="active_buff_spell"], [1111,3761])
        hits = [e for e in repeated["events"] if e["kind"]=="impact"]
        self.assertEqual((hits[0]["frame"],hits[1]["frame"],hits[1]["hp_after_q32"]), (3892,3907,0))

    def test_ceobe_button_interrupts_normal_attack_and_keeps_wave_health(self):
        from arkengine.caster_stage import run_caster_stage
        request=read_json(Path(__file__).resolve().parents[1]/"examples/SK-1-eyja-s2.json")
        del request["eyja_deployment_seed"]
        op="char_2013_cerber"
        request["actions"][0]["operator_id"]=op
        for slot,press,first,hit in ((2,800,812,822),(3,1200,1203,1235)):
            with self.subTest(slot=slot):
                request["squad"]=[dict(operator="刻俄柏",skill=slot,module="X")]
                request["actions"][1:]=[dict(kind="skill",operator_id=op,frame=press,phase="after_tick")]
                request["end_frame"]=hit
                events=run_caster_stage(self.tables,request)["events"]
                last,= (e for e in events if e["kind"]=="normal_attack_interrupted")
                self.assertEqual(last["frame"],press)
                self.assertEqual(next(e["frame"] for e in events if e["kind"]=="attack_start" and e["skill_attack"]),first)
                impact=next(e for e in events if e["kind"]=="impact" and e["skill_attack"])
                self.assertEqual((impact["frame"],impact["main"]["damage_type"]),(hit,"arts" if slot==2 else "physical"))
                self.assertTrue(any(e["kind"]=="impact" and not e["skill_attack"] for e in events))
        request["actions"].pop()
        held=run_caster_stage(self.tables,request)
        self.assertEqual((held["status"],held["mode_start"]),("ceobe_ordinary_battle",None))
        self.assertTrue(all(e["main"]["damage_type"]=="arts" for e in held["events"] if e["kind"]=="impact"))

    def test_hoolheyak_isolated_barrage_from_first_draw(self):
        from arkengine.hoolheyak_stage import run_hoolheyak_stage
        scenario = read_json(Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s2-x.json")
        result = run_hoolheyak_stage(self.tables.for_combat(42),scenario)
        hits = [e for e in result["events"] if e["kind"]=="impact"]
        self.assertEqual(result["stop"],"horizon")
        self.assertEqual([(e["frame"],e["levitate_applied"],e["talent_applies"]) for e in hits[:4]],
                         [(1291,False,False),(1293,False,False),(1295,True,True),(1297,False,True)])
        self.assertEqual([e["frame"] for e in hits[4:]], [1354,1356,1357,1359])
        self.assertEqual((hits[3]["hp_after_q32"],hits[-1]["hp_after_q32"],result["rng"]["draws"]),(0,0,8))
        self.assertAlmostEqual(hits[2]["damage_q32"]/ONE,506.11497,4)
        scenario["squad"][0].update(module="uniequip_003_heyak")
        alternate=run_hoolheyak_stage(self.tables.for_combat(42),scenario)
        hits_y=[e for e in alternate["events"] if e["kind"]=="impact"]
        self.assertEqual([e["frame"] for e in hits_y if e["hp_after_q32"]==0],[1297,1359])
        # The F1357 projectile precedes the next 0.2 s fragility poll.
        self.assertEqual((hits_y[-2]["frame"],hits_y[-2]["damage_q32"],hits_y[-2]["hp_after_q32"]),
                         (1357,1889925133674,987423907778))
    def test_walking_levitate_lands_before_route_resumes(self):
        from arkengine.levitate import WalkingLevitate
        track=WalkingLevitate(20)
        track.apply(20,ONE,int(self.tables.fixed_timestep()*ONE))
        # Thirty native Q32 updates leave 4096 units of lifetime. The 31st expires.
        for frame in range(21,54):
            track.advance(frame)
            route,height=track.samples[frame]
            if frame==50:
                self.assertTrue(track.airborne_after_objects(frame))
            elif frame==51:
                self.assertFalse(track.airborne_after_objects(frame))
                self.assertAlmostEqual(height,-.55,5)
            self.assertEqual(route,20 if frame<=52 else 21)

    def test_core_skills(self):
        for slot in (1,2,3):
            got = self.event("刻俄柏",slot,"X","target",ordered_eligible=[
                dict(id="a",blocked=True,defense=200),dict(id="b",blocked=False,defense=150)])
            self.assertEqual(got["target"], "a" if slot==2 else "b")
        scales = self.event("刻俄柏",2,"X","hit",defense=100,resistance=10,previous_consecutive_hits_on_target=8)
        self.assertAlmostEqual(scales["peel_arts_damage_q32"]/ONE,79,4)
        hits = self.event("艾雅法拉",2,"X","ignition_impact",source_atk=100,primary="a",splash_targets={"a":40,"b":40})
        self.assertEqual([h["target"] for h in hits["packets"]],["a","b","a"])
        self.assertGreater(hits["packets"][0]["damage_q32"],hits["packets"][1]["damage_q32"])
        sel = self.event("艾雅法拉",3,"X","volcano_select",seed=74,eligible=list("abcdefg"))
        self.assertEqual(len(set(sel["targets"])),6)
        self.assertEqual(len(self.event("霍尔海雅",2,"Y","barrage",eligible=["e"],seed=2)["targets"]),9)
        self.assertEqual(self.event("霍尔海雅",3,"Y","hit",projectile_age_seconds=2,airborne=True,first_target=False)["skill_scale"],single(4.2))
        self.assertFalse(self.event("逻各斯",1,"Δ","execute_check",source_atk=100,hp=150,attempted_this_entry=False)["attempt"])
        self.assertAlmostEqual(self.event("逻各斯",2,"Y","lock_tick",prior_stacks=30)["arts_scale"],2.25)
        self.assertTrue(self.event("逻各斯",3,"Y","projectile_field",hostile=True,inside_horizontal_range=True,
                                  eliminable=True,speed_modifiable=False,disarmed=False,at_skill_end=True)["clear"])

    def test_cast_and_projectile(self):
        r = run_caster(self.tables,dict(loadout=dict(operator="艾雅法拉",skill=2,module="X"),events=[
            dict(kind="cast",frame=100,horizon=100,effective_attack_interval=1.6),
            dict(kind="flight",frame=122,projectile="projectile_amgoat_s2",round_position=False,
                 origin=[0,0,0],target_mounts=[[1,0,0]]*10)]))
        self.assertEqual(r["events"][0]["result"]["relative_to_commit"]["replacement"]["release"],21)
        self.assertEqual(r["events"][1]["result"]["reach_frame"],124)

    def test_shared_native_dice_ignore_then_recovery_gate(self):
        request=dict(loadout=dict(operator="林",skill=3,module="Y"),battle_random_seed=74,
                     events=[dict(kind="incoming_sp",frame=i,phase="OBJECTS",index=0,source="e",
                                  ignore_for_sp=i==1,sp_blocked=i==5) for i in range(7)])
        r=run_caster(self.tables,request)
        self.assertEqual([row["stream_draws"] for row in r["events"]],[[0,1],[1,1],[1,2],[2,3],[3,4],[4,5],[5,6]])
        hit=r["events"][5]["result"]
        self.assertTrue(hit["proc"])
        self.assertEqual(hit["uncapped_sp_credit"],0)

    def test_eyja_y_elite_start_preserves_the_next_random_value(self):
        request=dict(loadout=dict(operator="艾雅法拉",skill=2,module="Y"),battle_random_seed=74,
                     events=[dict(kind="deployment_roll",frame=i*30,elite_or_boss_in_range=i==1) for i in range(3)])
        r=run_caster(self.tables,request)
        self.assertEqual([(row["result"]["sp"],row["result"]["attack_speed"],row["stream_draws"]) for row in r["events"]],
                         [(19,12,[0,2]),(19,15,[2,2]),(16,12,[2,4])])

    def test_moving_paracurve_rechecks_mount_xy(self):
        c = resolve_caster_loadout(self.tables,"艾雅法拉",3,"Y")
        targets = [[1+i*.05,0,20-i] for i in range(20)]
        def flight(track):
            e = dict(kind="flight",frame=100,projectile="projectile_amgoat_s3",origin=[0,0,0],
                     target_mounts=track,round_position=False)
            return execute_caster_event(self.tables,c,e)["reach_frame"]
        self.assertEqual(flight([[1,0,0]]*20),104)
        self.assertEqual(flight(targets),105)
        self.assertEqual(flight([[1,0,0]]*2+[[-2,0,0]]*18),113)
        self.assertIsNone(flight(targets[:3]))

    def test_attachment_uses_its_reach_callback(self):
        self.assertEqual(self.event("异客",3,"X","flight",projectile="projectile_chr_pasngr_s3")["predicate"],
                         "immediate_reach_callback")
        args=dict(projectile="projectile_chr_gdglow_funnel_s1_1",attached_position=[2,1,0])
        self.assertEqual(self.event("澄闪",1,"X","flight",**args)["status"],"unresolved")
        self.assertEqual(self.event("澄闪",1,"X","flight",cached_target_at_init=[2,1,0],**args)["reach_frame"],0)
        self.assertIsNone(self.event("澄闪",1,"X","flight",cached_target_at_init=[2,1,1],**args)["reach_frame"])

    def test_caster_team_aura_from_normal_stage_entry(self):
        from arkengine.opening_replay import run_opening
        base = dict(stage_id="main_02-02", clock=dict(first_cost_frame=30,fragment_start_frame=0),
                    track_skill_points=True,end_frame=2350)
        lin = dict(operator="林",skill=3,module="X")
        deploy = dict(operator_id="char_4080_lin",frame=1700,row=1,col=6,direction="RIGHT")
        for mod,first,ready in ((None,1730,2301),("X",1719,2076),("Y",1722,2129)):
            squad,actions=[lin],[deploy]
            if mod:
                squad.append(dict(operator="莫斯提马",skill=3,module=mod))
                actions.insert(0,dict(operator_id="char_213_mostma",frame=800,row=4,col=2,direction="RIGHT"))
            r = run_opening(dict(base,squad=squad,actions=actions),tables=self.tables)
            sp = r["skill_points_by_operator"]["char_4080_lin"]
            self.assertEqual((sp["credits"][0]["frame"],sp["first_ready_frame"]),(first,ready))

    def test_global_buff_removed_mid_recharge(self):
        from arkengine.mostima_aura import apply_to_live_team, aura_profile, effective_period
        from arkengine.skill_recovery import deploy_skill
        lin=resolve_caster_loadout(self.tables,"林",3,"Y")
        mostima=resolve_caster_loadout(self.tables,"莫斯提马",2,"X")
        receiver, _ = deploy_skill(self.tables,lin,0)
        live={lin["operator_id"]:receiver}
        step=receiver.step
        receiver.state.advance(10*step)
        apply_to_live_team(self.tables,mostima,live,10,active=True)
        active_period=receiver.state.timer.period
        self.assertEqual(receiver.state.timer.remaining,active_period-10*step)
        self.assertEqual(effective_period(aura_profile(self.tables,mostima),"other","MEDIC",True),ONE)
        receiver.state.advance(5*step)
        receiver.recovery_stopped=True
        receiver.state.advance(step,stopped=True)
        apply_to_live_team(self.tables,mostima,live,16,active=False)
        self.assertEqual((receiver.state.points,receiver.state.timer.remaining),(30,ONE-15*step))

    def test_sparse_gauge_matches_independent_frame_loop(self):
        path = Path(__file__).resolve().parents[1]/"runs/2026-11-20-mode-replay/p146-cancel-and-storage-replay.json.gz"
        reference = read_json(path)["skill_points_by_operator"]["char_4080_lin"]
        samples = reference["combined_incoming_sp"]
        vents, shells = {}, []
        for row in samples["samples"]:
            for hit in row["incoming"]:
                if hit["phase"] == "OBJECTS":
                    shells.append(dict(frame=row["frame"],source=hit["source"],ignore_for_sp=False))
                else:
                    pulses = vents.setdefault(hit["source"],dict(pulses=[]))["pulses"]
                    pulses.append(dict(frame=row["frame"],contacts=[dict(target_id="char_4080_lin")]))
        for seed in (0,1,41,74,75,76,1000):
            sp = dict(reference,lin_hit_talent_seed=seed)
            dense = lin_joint_sp(sp,dict(devices=vents),shells,samples["through_frame"],(),sp["deployment_frame"])
            checks, divergence = replay_buttons(sp,seed)
            self.assertEqual(divergence,dense["pending"]["frame"] if dense["pending"] else None)
            self.assertEqual([(r["frame"],r["sp"],r["outcome"]) for r in checks],
                             [(r["frame"],r["before"][0],r["possible_outcomes"][0]) for r in dense["buttons"]])
        for seed in (0,19):
            sp={k:v for k,v in reference.items() if k not in ("lin_hit_talent_success","lin_hit_talent_seed")}
            sp["lin_hit_native_seed"]=seed
            dense=lin_joint_sp(sp,dict(devices=vents),shells,samples["through_frame"],(),sp["deployment_frame"])
            checks,divergence=replay_buttons(sp,seed,native=True)
            self.assertEqual(divergence,dense["pending"]["frame"] if dense["pending"] else None)
            self.assertEqual([r["sp"] for r in checks],[r["before"][0] for r in dense["buttons"]])
