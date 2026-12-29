import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_start import resolve_cast_start
from arkengine.caster_model import execute_caster_event
from arkengine.fixed import ONE, mul
from arkengine.volley_damage import _raw_f32
from arkengine.marcil_chant import resolve_chant_start
from arkengine.marcil_deploy import deployment_skill_gate, run_marcil_deploy
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.opening_scene import PinnedTables


class MarcilleChant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.skills = {i:caster_prefab_evidence(cls.tables,"char_4141_marcil",i,
                      module_id="uniequip_002_marcil",module_level=3) for i in (1,2,3)}

    def skill(self, slot, **params):
        return resolve_chant_start(self.tables,self.skills[slot],**params)

    def test_stage_complete_extra_chant_keeps_one_receiver_through_ten_blasts_and_normal_attack(self):
        import json
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.continuous_ranged import prepare_continuous_ranged

        def durable_wave(*args, **kwargs):
            prepared=prepare_continuous_ranged(*args, **kwargs)
            for receiver in prepared[-1].stats.values():
                receiver["hp"]=100000
            return prepared

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-marcil-s3.json").read_bytes())
        request.update(scene_model="caster_combat",actions=request["actions"][:2],end_frame=1900)
        with patch("arkengine.marcil_toggle.prepare_continuous_ranged",side_effect=durable_wave):
            result=run_caster_stage(PinnedTables(),request)
            earlier_checker=run_caster_stage(PinnedTables(),dict(request,
                actions=[dict(request["actions"][0],frame=663),request["actions"][1]]))
        self.assertEqual(result["stop"],"horizon")
        clock=result["clock"]
        self.assertEqual((clock["mana_after"],clock["ability_finish_frame"],clock["first_unblocked_recovery_tick"]),
                         (0,1769,1770))
        uid="w0-f1-a0-n0"
        strikes=[e for e in result["hits"] if e["id"]==uid]
        self.assertEqual(len(strikes),10)
        self.assertEqual((strikes[0]["frame"],strikes[-1]["frame"]),(1594,1715))
        self.assertEqual(strikes[-1]["damage_q32"],strikes[0]["damage_q32"])
        shifted=[e for e in earlier_checker["hits"] if e["id"]==uid]
        self.assertEqual(shifted[0]["damage_q32"],strikes[0]["damage_q32"])
        self.assertLess(shifted[-1]["damage_q32"],strikes[-1]["damage_q32"])
        stuns=[e for e in result["events"] if e["kind"]=="shard_stun" and e["id"]==uid]
        self.assertEqual((stuns[0]["frozen_through"],stuns[-1]["frozen_through"]),(1718,1839))
        self.assertEqual(stuns[0]["position"],stuns[-1]["position"])
        normal=next(e for e in result["events"] if e["kind"]=="ordinary_hit" and e["id"]==uid)
        self.assertEqual((normal["frame"],normal["radius"]),(1786,1.100000023841858))
        self.assertEqual(normal["hp_after_q32"],strikes[-1]["hp_after_q32"]-normal["damage_q32"])

    def test_s1_durable_wave_quick_reopen_beats_continuous_attack(self):
        import json
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.continuous_ranged import prepare_continuous_ranged

        def durable_wave(*args, **kwargs):
            prepared = prepare_continuous_ranged(*args, **kwargs)
            for receiver in prepared[-1].stats.values():
                receiver["hp"] = 100000
            return prepared

        request = json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-marcil-s3.json").read_bytes())
        request["squad"][0]["skill"] = 1
        deploy, press = request["actions"][:2]
        press["frame"] = 1370
        suspend = dict(press, frame=1433)
        request.update(scene_model="caster_combat", actions=[deploy, press], end_frame=1530)
        with patch("arkengine.marcil_toggle.prepare_continuous_ranged", side_effect=durable_wave):
            hold = run_caster_stage(self.tables, request)
            fast = run_caster_stage(self.tables, dict(request, actions=[deploy, press, suspend, suspend]))
            early = run_caster_stage(self.tables, dict(request, end_frame=1470,
                                                       actions=[deploy, press, dict(suspend, frame=1432)]))
            empty = run_caster_stage(self.tables, dict(request, marcil_entry_mana=2))
        target = "w0-f1-a0-n0"

        def skill_frames(result):
            return [e["frame"] for e in result["hits"] if e["kind"] == "skill_hit" and e["target"] == target]

        self.assertEqual(skill_frames(hold), [1433, 1516])
        self.assertEqual(skill_frames(fast), [1433, 1496])
        self.assertEqual([e["mana"] for e in fast["events"] if e["kind"] == "mana_spent"], [78, 76])
        self.assertEqual(len([e for e in fast["hits"] if e["frame"] == 1433]), 2)
        self.assertEqual(skill_frames(early), [])
        self.assertEqual(early["mana"], 80)
        self.assertEqual(skill_frames(empty), [1433])
        auto_off, = (e for e in empty["events"] if e.get("reason") == "mana_below_minimum")
        self.assertGreater(auto_off["frame"], 1433)
        self.assertEqual((empty["mode"], empty["mana"]), ("Default", 0))

    def test_s3_withdraw_saves_mana_at_the_actual_input_phase(self):
        import json
        from arkengine.caster_stage import run_caster_stage

        request = json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-marcil-s3.json").read_bytes())
        deploy, press = request["actions"][:2]
        request.update(scene_model="caster_combat", end_frame=1600)
        for phase, saved in (("input", 80), ("after_tick", 72)):
            withdraw = dict(kind="withdraw", operator_id=deploy["operator_id"], frame=1592, phase=phase)
            result = run_caster_stage(self.tables, dict(request, actions=[deploy, press, withdraw]))
            self.assertEqual(result["withdrawal"]["mana_saved"], saved)
            self.assertEqual(result["hits"], [])
        withdraw = dict(withdraw, frame=1594)
        result = run_caster_stage(self.tables, dict(request, actions=[deploy, press, withdraw]))
        self.assertEqual(result["withdrawal"]["mana_saved"], 72)
        self.assertEqual({e["frame"] for e in result["hits"]}, {1594})

    def test_s1_heals_the_lowest_injured_ratio_and_pays_once(self):
        import json
        from arkengine.caster_stage import run_caster_stage

        request = json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-marcil-s3.json").read_bytes())
        request["squad"][0]["skill"] = 1
        request.update(scene_model="caster_combat", actions=request["actions"][:2], end_frame=970, marcil_entry_mana=2)
        request["actions"][1]["frame"] = 800
        request["marcil_allies"] = [
            dict(id="low_hp", frame=700, row=5, col=3, hp_q32=300*ONE, max_hp_q32=500*ONE),
            dict(id="low_ratio", frame=700, row=4, col=3, hp_q32=500*ONE, max_hp_q32=2000*ONE),
            dict(id="unhealable", frame=700, row=5, col=2, hp_q32=ONE, max_hp_q32=2000*ONE, healable=False),
        ]
        result = run_caster_stage(self.tables, request)
        heal, = result["heals"]
        spent, = (e for e in result["events"] if e["kind"] == "mana_spent")
        self.assertEqual((heal["target"], heal["heal_q32"], heal["frame"]), ("low_ratio", 1500*ONE, 863))
        self.assertEqual((spent["ability"], spent["frame"], spent["mana"]), ("Heal", 863, 0))

    def test_s1_heals_a_teammate_injured_by_live_crossbows(self):
        import json
        from copy import deepcopy
        from arkengine.caster_stage import run_caster_stage

        class CrossbowTables(PinnedTables):
            def read(self, relative):
                table=super().read(relative)
                key="enemy_1003_ncbow"
                if relative=="levels/obt/main/level_main_01-09.json":
                    table=deepcopy(table)
                    table["options"]["initialCost"]=75
                    table["enemyDbRefs"].append(dict(useDb=True,id=key,level=0,overwrittenData=None))
                    first,*later=table["waves"][0]["fragments"][0]["actions"]
                    first.update(key=key,count=1)
                    for action in later:
                        action["preDelay"]+=100
                elif relative=="levels/enemydata/enemy_database.json":
                    table=deepcopy(table)
                    unit=next(e for e in table["enemies"] if e["Key"]==key)["Value"][0]["enemyData"]
                    unit["attributes"]["maxHp"]["m_value"]=20000
                    unit["attributes"]["atk"]["m_value"]=900
                    unit["rangeRadius"]["m_value"]=4.2
                return table

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-marcil-s3.json").read_bytes())
        request["squad"][0]["skill"]=1
        request["squad"].append(dict(operator="卡涅利安",skill=1,module="Y"))
        request.update(scene_model="caster_combat",stage_id="main_01-09",end_frame=490,marcil_entry_mana=4)
        request["clock"]["fragment_start_frame"]=0
        deploy,press,*_=request["actions"]
        carnelian="char_426_billro"
        deploys=[dict(deploy,frame=210,row=1,col=5,direction="RIGHT"),
                 dict(operator_id=carnelian,frame=215,row=2,col=6,direction="LEFT")]
        disabled=run_caster_stage(CrossbowTables(),dict(request,actions=deploys))
        enabled=run_caster_stage(CrossbowTables(),dict(request,actions=[*deploys,dict(press,frame=290)]))
        events=enabled["events"]
        # F241 索敌时，F210 部署的玛露西尔已出保护，F215 部署的卡涅利安仍在保护期。
        marcil = "char_4141_marcil"
        self.assertEqual([(e["frame"], e["holder"]) for e in events if e["kind"] == "crossbow_start"],
                         [(241, marcil), (313, carnelian), (385, carnelian), (457, carnelian)])
        self.assertEqual([(e["frame"], e["holder"]) for e in events if e["kind"] == "incoming_hit"],
                         [(270, marcil), (340, carnelian), (411, carnelian), (482, carnelian)])
        self.assertEqual([(e["frame"], e["target"]) for e in enabled["heals"]],
                         [(353, marcil), (436, carnelian)])
        self.assertEqual([(e["frame"], e["mana"]) for e in events if e["kind"] == "mana_spent"],
                         [(353, 2), (436, 0)])
        healer,=(e for e in enabled["heals"] if e["target"]==carnelian)
        self.assertEqual(healer["frame"],436)
        spent,=(e for e in events if e["kind"]=="mana_spent" and e["frame"]==healer["frame"])
        self.assertEqual((spent["ability"],spent["mana"]),("Heal",0))
        self.assertFalse(disabled["heals"])
        self.assertEqual(enabled["ally_hp_q32"][carnelian]-disabled["ally_hp_q32"][carnelian],healer["heal_q32"])

    def test_companions_count_and_receive_in_deck(self):
        ids = ["char_4141_marcil", "char_4144_chilc", "char_4142_laios", "char_4143_sensi", "char_4080_lin"]
        squad = [dict(operator_id=uid, base_defense_q32=160*ONE, base_attack_speed_q32=100*ONE) for uid in ids]
        for level in (1, 2, 3):
            card = resolve_caster_loadout(self.tables, ids[0], 3, "Y", module_level=level)
            def evaluate(members):
                return execute_caster_event(self.tables, card, dict(kind="marcil_deck_talent", frame=0, squad=members))
            self.assertEqual(evaluate(squad[:3]+squad[4:])["affected"], {})
            effects = evaluate(squad)["affected"]
            self.assertEqual(set(effects), set(ids[:4]))
            for row in effects.values():
                self.assertEqual(row["attack_speed_q32"], 125*ONE)
                self.assertEqual(row["defense_q32"], mul(160*ONE, ONE+_raw_f32(.35)))

    def test_default_skin_both_sides_and_each_wait(self):
        for slot,budgets,cast in [(1,[10,25,10],45),(2,[10,300,20],330),(3,[10,440],450)]:
            for facing in ("Front","Back"):
                r=self.skill(slot,frame=123,facing=facing,mana=40)
                self.assertEqual([s["fixed_resumes"] for s in r["segments"]],budgets)
                self.assertEqual(r["cast_frame"],123+cast)
                self.assertEqual(r["spell_frame"],124+cast if slot<3 else None)
        self.assertEqual(self.skill(1,phase="input")["cast_frame"],44)

    def test_eligible_repress_at_the_object_timer_boundary(self):
        early=self.skill(3,repress_frame=150,mana=80)
        self.assertEqual(early["cast_frame"],450)
        self.assertIn("repress_unavailable",[e["kind"] for e in early["events"]])
        self.assertEqual(next(e["frame"] for e in early["events"] if e["kind"]=="main_chant_succeeded"),151)
        self.assertEqual(next(e["from_path"] for e in early["events"] if e["kind"]=="extra_chant_succeeded"),"coroutine_completion")
        short=self.skill(3,repress_frame=151,mana=80)
        self.assertEqual(short["cast_frame"],151)
        self.assertNotIn("extra_chant_succeeded",[e["kind"] for e in short["events"]])

    def test_interrupt_and_mana_sample(self):
        self.assertEqual(self.skill(3,owner_unavailable_frame=151)["cast_frame"],None)
        self.assertEqual(self.skill(2,interrupt_frame=329)["events"][-1]["reason"],"state_exit")
        mana=self.skill(1,mana=3,mana_changes={14:1})
        self.assertEqual((mana["events"][-1]["reason"],mana["events"][-1]["frame"]),
                         ("mana_below_minimum_on_periodic_check",15))
        self.assertEqual(self.skill(1,mana=2,mana_changes={2:0,12:2})["cast_frame"],45)

    def test_common_trigger_route_and_mana_gate(self):
        self.assertEqual(self.skill(3,mana=7)["status"],"rejected_at_trigger_gate")
        self.assertEqual(self.skill(2,trigger="MANUAL")["status"],"wrong_trigger_for_new_cast")
        self.assertEqual(self.skill(1,owner_state="born")["status"],"rejected_during_birth")
        self.assertEqual(self.skill(2,cast_succeeds=False)["cast_frame"],None)
        r=resolve_cast_start(self.tables,self.skills[3],sp=8,chant_options={"repress_frame":151})
        self.assertEqual([e["frame"] for e in r["events"] if e["kind"]=="cast_commit"],[151])
        self.assertEqual((r["spell_frame"],r["events"][-1]["kind"]),(162,"high_tile_shards"))

    def test_deployment_boundary_and_control(self):
        for slot,mana,cast in ((1,65,75),(2,50,360),(3,80,480)):
            card=resolve_caster_loadout(self.tables,"玛露西尔",slot,"Y")
            for frame,allowed in ((29,False),(30,False),(31,True)):
                g=deployment_skill_gate(self.tables,card,deploy_frame=0,frame=frame)
                self.assertEqual(g["can_deliver_effective_skill"],allowed)
                if frame==30:
                    self.assertEqual(g["born_remaining_q32"],4096)
            r=run_marcil_deploy(self.tables,card,dict(frame=0))
            self.assertEqual((r["earliest_effective_trigger_frame"],r["mana_at_entry"],r["activation"]["cast_frame"]),(31,mana,cast))
            if slot!=2:
                self.assertEqual(run_marcil_deploy(self.tables,card,dict(frame=0,trigger_frame=30))["activation"]["status"],
                                 "rejected_during_birth")
        lin=resolve_caster_loadout(self.tables,"林",3,"X")
        self.assertTrue(deployment_skill_gate(self.tables,lin,deploy_frame=0,frame=0)["can_deliver_effective_skill"])
        self.assertTrue(deployment_skill_gate(self.tables,lin,deploy_frame=0,frame=0)["born_remaining_q32"]>0)
        card=resolve_caster_loadout(self.tables,"玛露西尔",2,"Y")
        self.assertIsNone(run_marcil_deploy(self.tables,card,dict(frame=500,entry_mana=34))["earliest_effective_trigger_frame"])

    def test_card_timer_resets_on_deployment_then_reloads_finished_mana(self):
        card = resolve_caster_loadout(self.tables, "玛露西尔", 3, "Y", module_level=1)
        def enter(frame, **state):
            return run_marcil_deploy(self.tables, card, dict(frame=frame, **state))["mana_at_entry"]
        self.assertEqual([enter(f) for f in (0, 28, 29, 58, 59, 900)], [65, 65, 66, 66, 67, 80])
        self.assertEqual(enter(29, first_card_tick_frame=1), 65)
        events = [dict(kind="deploy", frame=20), dict(kind="finish", frame=63, mana=7)]
        self.assertEqual([enter(f, card_events=events) for f in (64, 92, 93, 123)], [7, 7, 8, 9])
        events[-1]["clear_sp"] = True
        self.assertEqual(enter(93, card_events=events), 1)
        events.extend([dict(kind="deploy", frame=94), dict(kind="finish", frame=99, mana=2)])
        self.assertEqual(enter(129, card_events=events), 3)
        # Shortened extra chant: spend 8 on the first explosion, preserve 57 on
        # withdrawal, recover one on update 30 of the new off-field cycle.
        prior = [dict(kind="deploy",frame=0,trigger_frame=40,chant_options=dict(repress_frame=200)),
                 dict(kind="finish",frame=220)]
        self.assertEqual(enter(250,card_events=prior),58)
        # Natural extra chant, a still-active clearSp and a later redeployment.
        prior[0].pop("chant_options")
        prior[-1]=dict(kind="finish",frame=510,clear_sp=True)
        self.assertEqual(enter(540,card_events=prior),1)
        del prior[-1]["clear_sp"]
        self.assertEqual(enter(540,card_events=prior),58)
        with self.assertRaises(ValueError):
            enter(129, entry_mana=20, card_events=events)

    def test_default_splash_search_and_late_attack_checker_are_independent(self):
        card=resolve_caster_loadout(self.tables,"玛露西尔",3,"Y")
        target=dict(id="near",row=3,col=3,radius=.1,eligible=True,hp_q32=5000*ONE,res_q32=0)
        scene=dict(kind="marcil_normal_spell",frame=100,input_point=dict(row=3,col=3),
                   targets=[target,dict(target,id="outer",col=4.4)])
        def spell(mana,check):
            return execute_caster_event(self.tables,card,dict(scene,mana_at_search_q32=mana,mana_at_last_checker_q32=check))
        empty,full,residual,fraction=[spell(*v) for v in ((0,0),(ONE,ONE),(0,ONE),(ONE//2,ONE//2))]
        self.assertEqual([[h["target"] for h in r["hits"]] for r in (empty,full,residual,fraction)],
                         [["near"],["near","outer"],["near"],["near","outer"]])
        self.assertGreater(full["hits"][0]["damage_q32"],empty["hits"][0]["damage_q32"])
        self.assertEqual(residual["attack_q32"],full["attack_q32"])
        self.assertEqual(fraction["attack_q32"],empty["attack_q32"])

    def test_on_field_mostima_zero_base_gate_and_lost_partial_cycle(self):
        from arkengine.marcil_mana import field_mana
        card=resolve_caster_loadout(self.tables,"玛露西尔",3,"Y")
        ally=dict(operator="莫斯提马",skill=2,module="Y")
        aura=dict(loadout=ally,active_on_deploy=True)
        def cast(frame,config):
            return run_marcil_deploy(self.tables,card,dict(frame=0,entry_mana=7,trigger_frame=frame,mostima_aura=config))
        for f,ready in ((74,False),(75,True)):
            result=cast(f,aura)
            self.assertEqual(result["mana_at_entry"],7)
            self.assertEqual(result["on_field_mana"]["mana"],7+int(ready))
            self.assertEqual(result["activation"]["cast_frame"] is not None,ready)
            self.assertEqual(result["earliest_effective_trigger_frame"],75 if ready else None)
        self.assertEqual(cast(200,dict(aura,active_on_deploy=False))["on_field_mana"]["mana"],7)
        off_on=dict(aura,changes=[dict(frame=50,active=False),dict(frame=100,active=True)])
        self.assertEqual(cast(175,off_on)["on_field_mana"]["credits"],[dict(frame=175,mana=8)])
        self.assertEqual(field_mana(self.tables,card,aura,0,120,10,stops=[(45,64)])["credits"],
                         [dict(frame=95,mana=11)])
        self.assertEqual(field_mana(self.tables,card,aura,0,200,80)["credits"],[])
        self.assertEqual([row["frame"] for row in field_mana(self.tables,card,aura,0,376,0)["credits"]],
                         [75,150,225,300,376])
        for level,due,bonus in ((2,60,.5),(3,50,.6)):
            cfg=dict(aura,loadout=dict(ally,module="X",module_level=level))
            trace=cast(due,cfg)["on_field_mana"]
            self.assertEqual((trace["ally_bonus"],trace["credits"]),(bonus,[dict(frame=due,mana=8)]))
        prior=[dict(kind="deploy",frame=1,mostima_aura=aura),dict(kind="finish",frame=150)]
        y1=resolve_caster_loadout(self.tables,"玛露西尔",3,"Y",module_level=1)
        self.assertEqual(run_marcil_deploy(self.tables,y1,dict(frame=151,card_events=prior))["mana_at_entry"],66)
        auto=resolve_caster_loadout(self.tables,"玛露西尔",2,"Y")
        result=run_marcil_deploy(self.tables,auto,dict(frame=0,entry_mana=34,mostima_aura=aura))
        self.assertEqual(result["earliest_effective_trigger_frame"],75)
        self.assertEqual(result["activation"]["mana_at_trigger"],35)
        self.assertEqual(result["activation"]["mana_payment"],dict(frame=405,phase="BUFF_LATE_ENABLE",cost=35,remaining=4))
        auto_y1=resolve_caster_loadout(self.tables,"玛露西尔",2,"Y",module_level=1)
        for finish,expected in ((361,39),(362,4),(370,4)):
            prior=[dict(kind="deploy",frame=1,mostima_aura=aura),dict(kind="finish",frame=finish)]
            self.assertEqual(run_marcil_deploy(self.tables,auto_y1,dict(frame=finish+1,card_events=prior))["mana_at_entry"],expected)
        prior[0].pop("mostima_aura")
        self.assertEqual(run_marcil_deploy(self.tables,auto_y1,dict(frame=371,card_events=prior))["mana_at_entry"],0)
        late_aura=dict(loadout=ally,changes=[dict(frame=287,active=True)])
        prior=[dict(kind="deploy",frame=1,mostima_aura=late_aura),dict(kind="finish",frame=362)]
        self.assertEqual(run_marcil_deploy(self.tables,auto_y1,dict(frame=363,card_events=prior))["mana_at_entry"],1)
        natural=run_marcil_deploy(self.tables,card,dict(frame=0,entry_mana=13,trigger_frame=40,mostima_aura=aura))
        self.assertEqual(natural["activation"]["mana_at_commit"],19)
        self.assertEqual([e["remaining"] for e in natural["activation"]["blast_clock"]["events"] if e["kind"]=="spend_mana"],[11,3])
        late_aura=dict(loadout=ally,changes=[dict(frame=415,active=True)])
        natural=run_marcil_deploy(self.tables,card,dict(frame=0,entry_mana=15,trigger_frame=40,mostima_aura=late_aura))
        activation=natural["activation"]
        self.assertEqual(activation["mana_at_commit"],15)
        self.assertEqual(activation["first_object_update_after_commit"],dict(frame=490,mana=16,credited=True))
        self.assertEqual([e["remaining"] for e in activation["events"] if e["kind"]=="spend_mana"],[8,0])

    def test_s3_each_ending_resumes_existing_mana_clock_on_its_first_update(self):
        card=resolve_caster_loadout(self.tables,"玛露西尔",3,"Y")
        for repress,attach,finish,phase,expected_mana in (
                (191,118,275,"COROUTINES",11),(None,417,571,"OBJECTS",3)):
            with self.subTest(repress=repress):
                first=finish+(2 if repress is not None else 1)
                aura=dict(loadout=dict(operator="莫斯提马",skill=2,module=None),active_on_deploy=False,
                          changes=[dict(frame=attach,active=True)])
                setup=dict(frame=0,entry_mana=19,trigger_frame=40,phase="after_tick",mostima_aura=aura,
                           chant_options={} if repress is None else dict(repress_frame=repress))
                before=run_marcil_deploy(self.tables,card,dict(setup,end_frame=first-1))
                after=run_marcil_deploy(self.tables,card,dict(setup,end_frame=first))
                clock=after["activation"]["blast_clock"]
                self.assertEqual((clock["ability_finish_frame"],clock["ability_finish_phase"],clock["first_unblocked_recovery_tick"]),
                                 (finish,phase,first))
                self.assertEqual((before["post_cast_mana"]["mana"],before["post_cast_mana"]["credits"]),(expected_mana,[]))
                self.assertEqual(after["post_cast_mana"]["credits"],[dict(frame=first,mana=expected_mana+1)])

    def test_s3_retirement_writes_post_cast_mana_back_to_card(self):
        card=resolve_caster_loadout(self.tables,"玛露西尔",3,"Y",module_level=1)
        aura=dict(loadout=dict(operator="莫斯提马",skill=2,module=None),active_on_deploy=False,
                  changes=[dict(frame=417,active=True)])
        deploy=dict(kind="deploy",frame=0,trigger_frame=40,phase="after_tick",mostima_aura=aura)

        def reenter(finish, deploy_at, **snapshot):
            history=[deploy,dict(kind="finish",frame=finish,**snapshot)]
            return run_marcil_deploy(self.tables,card,dict(frame=deploy_at,card_events=history))["mana_at_entry"]

        # The first blast pays in COROUTINES, the second one in OBJECTS before retirement.
        self.assertEqual(reenter(502,503,clear_sp=False),65)
        self.assertEqual(reenter(516,517,clear_sp=False),49)
        self.assertEqual(reenter(652,653,clear_sp=False),1)
        self.assertEqual(reenter(653,654),2)
        self.assertEqual(reenter(653,682),2)
        self.assertEqual(reenter(653,683),3)

    def test_ce5_deploy_both_operators_and_recover_mana_from_aura(self):
        import json
        from arkengine.opening_replay import run_opening
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/CE-5-mostima-marcil-mana.json").read_bytes())
        for reverse in (False,True):
            if reverse:
                request["actions"][0]["operator_id"],request["actions"][1]["operator_id"]=(
                    request["actions"][1]["operator_id"],request["actions"][0]["operator_id"])
            result=run_opening(request,tables=self.tables)
            row=result["skill_points_by_operator"]["char_4141_marcil"]
            self.assertEqual(row["period_changes"][0]["frame"],151)
            self.assertEqual(row["initial_sp"],70 if reverse else 65)
            self.assertEqual(row["credits"],[dict(frame=226,sp=row["initial_sp"]+1),dict(frame=301,sp=row["initial_sp"]+2)])


if __name__=="__main__":
    unittest.main()
