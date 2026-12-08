import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_start import player_operation_delivery, resolve_cast_start
from arkengine.caster_stage import run_caster_stage
from arkengine.aphris_channel import run_aphris_channel
from arkengine.fixed import ONE
from arkengine.ifrit_channel import run_ifrit_channel
from arkengine.mostima_channel import run_mostima_channel
from arkengine.marcil_stage import run_marcil_stage
from arkengine.opening_scene import PinnedTables


class CastStart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def cast(self, uid, slot, **options):
        equip = self.tables.read("excel/uniequip_table.json")
        module = next(k for k in equip["charEquip"][uid] if equip["equipDict"][k]["type"]=="ADVANCED"
                      and not equip["equipDict"][k]["isSpecialEquip"])
        spec = caster_prefab_evidence(self.tables,uid,slot,module_id=module,module_level=3)
        return resolve_cast_start(self.tables,spec,**options)

    def test_queue_and_two_phases(self):
        self.assertEqual(player_operation_delivery(9,deterministic=True,submit_phase="after_tick")["frame"],10)
        self.assertEqual(player_operation_delivery(9,deterministic=False,submit_phase="after_tick")["frame"],9)
        for phase,expected in (("after_tick",(108,109)),("input",(107,108))):
            r = self.cast("char_4080_lin",3,frame=100,phase=phase)
            self.assertEqual((r["cast_frame"],r["spell_frame"]),expected)
        for phase,expected in (("after_tick",(10,11)),("input",(10,10))):
            r = self.cast("char_4027_heyak",3,frame=10,phase=phase,owner_state="attack")
            self.assertEqual((r["cast_frame"],r["spell_frame"]),expected)
            self.assertNotIn("begin_animation",[e["kind"] for e in r["events"]])
            self.assertNotIn("enter_skill_state",[e["kind"] for e in r["events"]])

    def test_gates_and_discard(self):
        self.assertEqual(self.cast("char_4080_lin",3,discardable=True)["status"],"discarded")
        self.assertEqual(self.cast("char_4080_lin",3,triggerable=False)["status"],"rejected_at_trigger_gate")
        self.assertEqual(self.cast("char_4080_lin",3,cast_succeeds=False)["cast_frame"],None)
        self.assertEqual(self.cast("char_4080_lin",3,sp=0)["status"],"sp_not_ready")
        lin = self.cast("char_4080_lin",3,sp=50)
        self.assertEqual((lin["sp_after"],next(e["frame"] for e in lin["events"] if e["kind"]=="reduce_sp")),(0,8))
        self.assertEqual(self.cast("char_4080_lin",3,state_switch_succeeds=False)["status"],"state_switch_rejected")
        uid=next(k for k in self.tables.read("excel/character_table.json") if k.endswith("_aphris"))
        self.assertEqual(self.cast(uid,3,discardable=True)["events"][-1]["kind"],"discard_remaining_uses")
        self.assertEqual(self.cast(uid,3,owner_state="born")["status"],"rejected_during_birth")
        self.assertEqual(self.cast(uid,1,trigger="MANUAL")["status"],"wrong_trigger_for_new_cast")
        self.assertEqual(next(e for e in self.cast(uid,1,direction="DOWN")["events"] if e["kind"]=="begin_animation")["action"],
                         "Skill_Down_1_Begin")

    def test_mostima_y3_real_opening(self):
        r = run_mostima_channel(self.tables,json.loads((ROOT/"examples/S3-6-mostima-s2-y.json").read_bytes()))
        self.assertEqual((r["deployment"]["frame"],r["first_contact"]["frame"]),(661,1370))
        self.assertEqual([h["frame"] for h in r["hits"]],[1371,1401])
        self.assertEqual(r["initial_hp"],1550)
        self.assertAlmostEqual(r["hits"][0]["hp_after_q32"]/ONE,75.8,places=3)
        self.assertEqual(r["hits"][1]["hp_after_q32"],0)

    def test_aphris_full_beam_on_moving_tiles(self):
        r=run_aphris_channel(self.tables,json.loads((ROOT/"examples/S3-6-aphris-s2.json").read_bytes()))
        self.assertEqual((r["deployment"]["frame"],r["cast"]["sp_before"]),(661,18))
        self.assertEqual(r["pulse_frames"],list(range(1235,1461,15)))
        self.assertEqual([(e["frame"],e["tile"]) for e in r["hits"]],[(1280,[1,3]),(1340,[1,3]),(1445,[4,3])])
        self.assertEqual({(e["hp_before_q32"],e["hp_after_q32"]) for e in r["hits"]},{(1550*ONE,0)})
        self.assertEqual((r["end_frame"],r["first_recovery_tick"]),(1470,1472))
        from arkengine.caster_stage import run_caster_stage
        crossing=run_caster_stage(self.tables,json.loads((ROOT/"examples/1-9-aphris-s2.json").read_bytes()))
        self.assertEqual([(h["frame"],h["id"],h["tile"],h["hp_after_q32"]) for h in crossing["hits"]],
                         [(970,"w0-f0-a2-n0",[2,4],0)])
        self.assertAlmostEqual(crossing["hits"][0]["damage_q32"]/ONE,1521.945,places=3)
        self.assertEqual((crossing["escapes"][0]["frame"],crossing["remaining_life"]),(749,7))
        turned=run_caster_stage(self.tables,json.loads((ROOT/"examples/S3-6-aphris-lin.json").read_bytes()))
        self.assertEqual(turned["allied_deployments"][0]["paid"],22)
        self.assertEqual(turned["beam"]["cells"][-1],(2,0))
        self.assertEqual([(h["frame"],h["tile"]) for h in turned["hits"]],[(1445,[4,3])])

    def test_aphris_channel_recharges_and_reuses_the_same_receivers(self):
        from arkengine.caster_stage import run_caster_stage
        request=json.loads((ROOT/"examples/S3-6-aphris-s2.json").read_bytes())
        request["clock"]["fragment_start_frame"]=1200
        request["end_frame"]=2290
        deploy,press=request["actions"]
        request["actions"]=[deploy,press,dict(press,frame=2011),dict(press,frame=2012)]
        result=run_caster_stage(self.tables,request)
        self.assertEqual([(e["frame"],e["sp"]) for e in result["button_results"]],[(2011,17),(2012,18)])
        self.assertEqual([(c["cast"]["cast_frame"],c["end_frame"]) for c in result["cycles"]],[(1230,1470),(2012,2252)])
        key="w0-f0-a0-n0"
        ordinary=next(e for e in result["ordinary_hits"] if e["id"]==key)
        channel=next(e for e in result["hits"] if e["id"]==key)
        self.assertEqual((ordinary["frame"],channel["frame"],channel["hp_after_q32"]),(2002,2017,0))
        self.assertEqual(ordinary["hp_after_q32"],channel["hp_before_q32"])

    def test_aphris_s2_redirects_when_lin_is_deployed_during_channel(self):
        from arkengine.caster_stage import run_caster_stage
        request=json.loads((ROOT/"examples/S3-6-aphris-lin.json").read_bytes())
        lin=next(a for a in request["actions"] if a["operator_id"]=="char_4080_lin")
        lin["frame"]=1300
        result=run_caster_stage(self.tables,request)
        self.assertEqual([(e["frame"],e["cells"][-1]) for e in result["beam_changes"]],[(1235,(0,3)),(1310,(2,0))])
        self.assertEqual([(e["frame"],e["tile"]) for e in result["hits"]],[(1280,[1,3]),(1445,[4,3])])

    def test_aphris_s2_withdrawal_is_visible_to_its_pulse_in_input_phase(self):
        from arkengine.caster_stage import run_caster_stage
        for phase,resume in (("before_coroutines",1340),("after_tick",1355)):
            with self.subTest(phase=phase):
                request=json.loads((ROOT/"examples/S3-6-aphris-lin.json").read_bytes())
                lin=next(a for a in request["actions"] if a["operator_id"]=="char_4080_lin")
                lin["frame"]=1300
                request["actions"].append(dict(kind="withdraw",operator_id=lin["operator_id"],frame=1340,phase=phase))
                result=run_caster_stage(self.tables,request)
                self.assertEqual([(e["frame"],e["cells"][-1]) for e in result["beam_changes"]],
                                 [(1235,(0,3)),(1310,(2,0)),(resume,(0,3))])
                self.assertEqual([(e["frame"],e["tile"]) for e in result["hits"]],
                                 [(1280,[1,3]),(resume,[1,3]),(1445,[4,3])])

    def test_channel_horizon_direction_and_selected_module(self):
        mostima=json.loads((ROOT/"examples/S3-6-mostima-s2-y.json").read_bytes())
        mostima["end_frame"]=1375
        short=run_mostima_channel(self.tables,mostima)
        self.assertEqual([hit["frame"] for hit in short["hits"]],[1371])
        mostima["squad"][0]["module"]="uniequip_002_mostma"
        global_aura=run_mostima_channel(self.tables,mostima)
        self.assertEqual(("through_horizon",[],None),
                         (global_aura["status"],global_aura["hits"],global_aura["first_contact"]))
        mostima["end_frame"]=1563
        completed=run_mostima_channel(self.tables,mostima)
        self.assertEqual(("channel_finished",1388), (completed["status"],completed["first_contact"]["frame"]))
        self.assertEqual([(1388,None),(1389,True)],
            [(e["frame"],e["active"]) for e in completed["local_aura_contacts"][:2]])
        self.assertEqual([1401,1431,1461,1491,1521,1551],[h["frame"] for h in completed["hits"]])
        for first,second in zip(completed["hits"][::2],completed["hits"][1::2]):
            self.assertEqual(first["possible_positions"],second["possible_positions"])
            self.assertEqual((first["id"],0),(second["id"],second["hp_after_q32"]))
        mostima["end_frame"]=1375
        mostima["squad"][0]["module_level"]=1
        ordinary=run_mostima_channel(self.tables,mostima)
        self.assertEqual(ordinary["squad"]["module_level"],1)
        ifrit=json.loads((ROOT/"examples/S3-6-ifrit-s3-delta.json").read_bytes())
        ifrit["actions"][0]["direction"]="LEFT"
        ifrit["end_frame"]=1420
        self.assertEqual(run_ifrit_channel(self.tables,ifrit)["pulse_frames"],[1417])
        ifrit["actions"][0]["direction"]="UP"
        ifrit["squad"][0]["module"]="uniequip_002_ifrit"
        ifrit["end_frame"]=1474
        variable=run_ifrit_channel(self.tables,ifrit)
        self.assertEqual(variable["through_frame"],1474)
        self.assertEqual([(hit["frame"],hit["damage_q32"],hit["hp_after_q32"]) for hit in variable["hits"]],
                         [(1444,6868209662144,0)])
        aphris=json.loads((ROOT/"examples/S3-6-aphris-s2.json").read_bytes())
        aphris["end_frame"]=1300
        partial=run_aphris_channel(self.tables,aphris)
        self.assertEqual((partial["through_frame"],[h["frame"] for h in partial["hits"]]),(1300,[1280]))

    def test_ifrit_x3_random_rhine_circuit_changes_button_eligibility(self):
        request=json.loads((ROOT/"examples/S3-6-ifrit-s3-delta.json").read_bytes())
        request["squad"][0]["module"]="uniequip_002_ifrit"
        request["actions"][1]["frame"]=1260
        unknown=run_ifrit_channel(self.tables,request)
        self.assertEqual((unknown["status"],unknown["sp_min"],unknown["sp_max"]),("unresolved",25,28))
        declined=run_ifrit_channel(self.tables,dict(request,battle_random_seed=6))
        accepted=run_ifrit_channel(self.tables,dict(request,battle_random_seed=0))
        self.assertEqual((declined["status"],declined["skill_recovery"]["sp_at_button"]),("sp_not_ready",25))
        self.assertEqual((accepted["cast"]["cast_frame"],accepted["skill_recovery"]["sp_at_button"]),(1260,28))
        self.assertEqual([e["extra"] for e in accepted["skill_recovery"]["credits"]],[0,5,0])
        self.assertEqual(accepted["skill_recovery"]["random_draws"],3)
        self.assertEqual([(e["frame"],e["hp_after_q32"]) for e in accepted["hits"]],[(1450,0)])

    def test_ifrit_three_pulses_and_periodic_self_damage(self):
        request=json.loads((ROOT/"examples/S3-6-ifrit-s3-delta.json").read_bytes())
        r=run_ifrit_channel(self.tables,request)
        self.assertEqual(r["pulse_frames"],[1414,1444,1474])
        self.assertEqual([x["frame"] for x in r["hits"]],[1444,1474])
        self.assertEqual([x["frame"] for x in r["self_hp_ticks"]],[1434,1464])
        self.assertAlmostEqual(r["owner_hp_q32"]/ONE,1804.8,places=4)
        self.assertEqual(r["hits"][-1]["hp_after_q32"],0)
        self.assertEqual(r["hits"][-1]["fire_ep_remaining_q32"],r["hits"][0]["fire_ep_remaining_q32"])

        loss=r["self_hp_ticks"][0]["pure_damage_q32"]
        low=run_ifrit_channel(self.tables,dict(request,owner_hp_q32_at_cast=loss+ONE))
        self.assertEqual((low["status"],low["through_frame"],low["owner_hp_q32"]),("channel_interrupted",1464,0))
        self.assertEqual([e["hp_after_q32"] for e in low["self_hp_ticks"]],[ONE,0])
        self.assertEqual(low["pulse_frames"],[1414,1444])
        self.assertEqual([e["frame"] for e in low["hits"]],[1444])

    def test_ifrit_s3_reads_flame_breath_in_pulse_phase(self):
        request=json.loads((ROOT/"examples/S3-6-ifrit-s3-delta.json").read_bytes())
        request["squad"].append(dict(operator="艾雅法拉",skill=2,module="Y"))
        ally="char_180_amgoat"
        request["actions"].insert(1,dict(operator_id=ally,frame=1370,row=2,col=6,direction="RIGHT"))
        request["actions"].append(dict(kind="withdraw",operator_id=ally,frame=1444,phase="after_tick"))
        for phase,expected in (
                ("after_tick",[(1444,5405645822080,7567903852875)]),
                ("before_coroutines",[(1444,4660039516160,6524055065696),(1474,4660039516160,6524055065696)])):
            with self.subTest(phase=phase):
                request["actions"][-1]["phase"]=phase
                result=run_caster_stage(self.tables,request)
                self.assertEqual(result["through_frame"],1474)
                self.assertEqual([(e["frame"],e["source_attack_q32"],e["damage_q32"]) for e in result["hits"]],expected)

    def test_ifrit_s3_returns_to_live_line_attacks_after_natural_exit(self):
        base = ROOT / "examples"
        request = json.loads((base / "S3-6-ifrit-s3-delta.json").read_bytes())
        armor = json.loads((base / "SK-3-ifrit-s2-x.json").read_bytes())
        request.update(stage_id=armor["stage_id"], end_frame=2300)
        request["actions"][0].update(row=2, col=4, direction="UP")
        request["clock"]["fragment_start_frame"] = 1200
        result = run_caster_stage(self.tables, request)
        self.assertEqual((result["status"], result["through_frame"]), ("through_horizon", 2300))
        self.assertEqual([h["frame"] for h in result["hits"]], [1804, 1834])
        self.assertEqual(result["ordinary_attack_starts"][0], dict(frame=2077, release_frame=2087))
        hit, = result["ordinary_hits"]
        self.assertEqual((hit["frame"], hit["id"], hit["hp_after_q32"]), (2087, "w0-f0-a3-n0", 4144643544800))
        self.assertLess(hit["fire_ep_remaining_q32"], 1000 * ONE)
        self.assertLess(result["self_hp_ticks"][-1]["frame"], hit["frame"])

    def test_ifrit_s3_keeps_the_live_ordinary_line(self):
        base=ROOT/"examples"
        s3=json.loads((base/"S3-6-ifrit-s3-delta.json").read_bytes())
        s3["end_frame"]=1610
        s3["actions"][1]["frame"]=1520
        result=run_caster_stage(self.tables,s3)
        self.assertEqual([1441],[e["frame"] for e in result["ordinary_hits"]])
        self.assertEqual([dict(frame=1520,scheduled_release=1529)],result["interrupted_attacks"])
        continuous = run_caster_stage(self.tables, dict(s3, scene_model="caster_combat"))
        starts = [(e["frame"], e["release_frame"]) for e in continuous["events"] if e["kind"] == "attack_start"]
        self.assertIn((1519,1529), starts)
        self.assertEqual([1530,1560,1560,1590],[e["frame"] for e in result["hits"]])

    def test_marcil_chant_to_explosion_and_shards_on_moving_wave(self):
        r=run_marcil_stage(self.tables,json.loads((ROOT/"examples/S3-6-marcil-s3.json").read_bytes()))
        self.assertEqual((r["mana_at_entry"],r["deployment"]["frame"],r["start"]["cast_frame"],r["clock"]["spell_frame"]),
                         (80,661,1360,1371))
        self.assertEqual((r["clock"]["mana_after"],r["center"]),(72,(4,3)))
        self.assertEqual([(h["frame"],h["id"],h["hp_after_q32"]) for h in r["hits"]],
                         [(1373,k,0) for k in ("w0-f0-a1-n2","w0-f0-a2-n0","w0-f0-a2-n1","w0-f1-a0-n0","w0-f1-a0-n1")])
        self.assertEqual([(h["frame"],h["id"],h["seconds"]) for h in r["stuns"]],
                         [(1376,"w0-f0-a0-n0",4),(1376,"w0-f0-a0-n1",4)])

    def test_custom_first_ability_callbacks(self):
        cases={"qanik":(2,1),"hamoni":(2,1),"ifrit":(3,13),"mostma":(2,18),"pasngr":(3,9),
               "nymph":(2,9),"sbell2":(1,24),"blaze2":(1,15),"nightm":(2,19),"aphris":(2,5)}
        for suffix,(slot,frame) in cases.items():
            uid=next(k for k in self.tables.read("excel/character_table.json") if k.endswith("_"+suffix))
            with self.subTest(uid=uid,slot=slot):
                self.assertEqual(self.cast(uid,slot)["spell_frame"],frame)
        aphris=next(k for k in self.tables.read("excel/character_table.json") if k.endswith("_aphris"))
        r=self.cast(aphris,3)
        self.assertEqual((r["spell_frame"],r["events"][-1]["kind"]),(1,"attach_wrapped_abilities"))
        self.assertEqual(self.cast("char_134_ifrit",3,facing="Back",direction="UP")["spell_frame"],10)
        self.assertEqual(self.cast("char_134_ifrit",3,facing="Front",direction="DOWN")["spell_frame"],10)


if __name__=="__main__":
    unittest.main()
