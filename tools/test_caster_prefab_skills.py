from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.area_caster_skills import APHRIS, DUSK, IFRIT, MARCILLE, MOSTIMA, execute_area_skill
from arkengine.caster_cast import run_committed_cast
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.caster_stage import run_caster_stage
from arkengine.caster_ammo import CasterAmmoCounter
from arkengine.caster_prefabs import caster_prefab_evidence, sample_clip_events, _json_values
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables


class CasterPrefabSkills(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_cast_and_replacement_clocks(self):
        for uid,slot,end,first in (("char_4046_ebnhlz",3,900,902),("char_4080_lin",3,902,903)):
            spec = caster_prefab_evidence(self.tables,uid,slot)
            report = run_committed_cast(self.tables,spec,horizon=first)
            self.assertEqual((report["end_frame"],report["first_unblocked_recovery_tick"]),(end,first))
        spec = caster_prefab_evidence(self.tables,"char_180_amgoat",2)
        clock = run_committed_cast(self.tables,spec,horizon=80,effective_attack_interval=1.6)
        self.assertEqual(clock["replacement"]["projectile"],"projectile_amgoat_s2")
        self.assertEqual(clock["replacement"]["release"],21)
        self.assertEqual((clock["end_frame"],clock["first_unblocked_recovery_tick"]),(36,38))
        stopped = run_committed_cast(self.tables,spec,horizon=20,effective_attack_interval=1.6,finish_frame=5)
        self.assertNotIn("projectile_release",[e["kind"] for e in stopped["events"]])
        self.assertEqual(stopped["first_unblocked_recovery_tick"],7)

    def test_bake_evidence_and_unity_tangents(self):
        p = caster_prefab_evidence(self.tables,IFRIT,2,skill_level=1,module_id="uniequip_003_ifrit",module_level=1)
        self.assertTrue(p["equipment"])
        row = sample_clip_events(p["animations"],"Front","Skill_Down_2_Loop",playback_speed=1,timestep=self.tables.fixed_timestep())
        self.assertEqual([r["event"] for r in row],["OnAttack","OnAttack"])
        self.assertEqual(row[0]["clip_tick"],1)
        self.assertEqual(_json_values([float("inf"),float("-inf"),float("nan")]),
                         [{"unity_float":s} for s in ("+Infinity","-Infinity","NaN")])
        with self.assertRaises(ValueError):
            caster_prefab_evidence(self.tables,IFRIT,2,module_id="uniequip_003_dusk",module_level=1)

    def test_ifrit_burning_attachment_precedes_magic(self):
        card=resolve_caster_loadout(self.tables,IFRIT,2,"uniequip_003_ifrit")
        arts=dict(actual_attack_q32=1000*ONE,arts_resistance_before_fire_q32=0)
        events=execute_area_skill(self.tables,card,dict(kind="ifrit_delta_hits",frame=0,end_frame=2,
            enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE),hits=[
               dict(frame=0,source="prior_buildup",element="FIRE",amount_q32=990*ONE),
               dict(frame=0,source="attack_hit",**arts),dict(frame=1,source="attack_hit",**arts),
               dict(frame=2,source="burn_tick",**arts)]))["events"]
        self.assertEqual([e["kind"] for e in events if e["frame"]==0],
                         ["buildup","arts_hp","buildup","burst_start","elemental_hp"])
        self.assertEqual([e["kind"] for e in events if e["frame"]==1],["elemental_hp","arts_hp","buildup_blocked"])
        extra=next(e for e in events if e.get("source")=="ifrit_e_003_ele")
        self.assertEqual(extra["base_q32"],500*ONE)
        self.assertEqual([e["kind"] for e in events if e["frame"]==2],["arts_hp","buildup_blocked"])

    def test_ifrit_s2_manual_withdrawal_invalidates_burn_source_at_input(self):
        target="w0-f1-a1-n0"
        def replay(frame,phase="after_tick",module="x"):
            example=Path(__file__).resolve().parents[1]/f"examples/SK-3-ifrit-s2-{module}.json"
            request=json.loads(example.read_bytes())
            request["end_frame"]=1950
            request["actions"].append(dict(kind="withdraw",operator_id=IFRIT,frame=frame,phase=phase))
            return run_caster_stage(self.tables,request)

        for frame,phase in ((1845,"after_tick"),(1846,"before_coroutines")):
            cancelled=replay(frame,phase)
            self.assertFalse(any(e.get("target")==target and e["kind"]=="attack_hit" for e in cancelled["events"]))

        for module,hit in (("x",1846),("delta",1847)):
            with self.subTest(module=module):
                before_burn=hit+29
                before=replay(before_burn,module=module)
                events=[e for e in before["events"] if e.get("target")==target]
                self.assertEqual([(e["frame"],e["kind"]) for e in events],
                    [(hit,"defense_delta"),(hit,"attack_hit"),(hit+30,"scorch_burn_skipped"),
                     (hit+60,"scorch_burn_skipped"),(hit+90,"scorch_burn_skipped"),(hit+91,"burn_finished")])
                self.assertEqual(before["remaining_hp_q32"][target],events[1]["hp_after_q32"])
                effects=before["element_events"][target]
                self.assertEqual([(e["frame"],e["kind"]) for e in effects if e["frame"]>before_burn],
                                 [(hit+91,"scorch_defense_expired")])
                self.assertEqual((before["stop"],before["through_frame"],before["boundary"]),("horizon",1950,None))
                self.assertFalse(any(e["frame"]>before_burn and e["kind"] in ("attack_start","natural_sp","rhine_circuit")
                                     for e in before["events"]))

        for phase in ("before_coroutines","after_tick"):
            after=replay(1876,phase)
            lethal,=[e for e in after["events"] if e.get("target")==target and e["kind"]=="burn_tick"]
            self.assertEqual((lethal["frame"],lethal["hp_after_q32"]),(1876,0))
            withdraw,=[e for e in after["events"] if e["kind"]=="withdraw"]
            self.assertLess(after["events"].index(lethal),after["events"].index(withdraw))

    def test_ifrit_s2_registered_attack_and_three_dots_outside_range(self):
        card=resolve_caster_loadout(self.tables,IFRIT,2,"uniequip_003_ifrit")
        event=json.loads((Path(__file__).resolve().parents[1]/"examples/ifrit-s2-scorch.json").read_bytes())["events"][0]
        r=execute_area_skill(self.tables,card,event)
        phases={e["kind"]:e["frame"] for e in r["events"]}
        self.assertEqual([phases[k] for k in ("reduce_sp","attack_hit","left_attack_range","first_unblocked_recovery_update","debuff_finished")],
                         [902,939,940,942,1030])
        self.assertEqual([e["frame"] for e in r["events"] if e["kind"]=="burn_tick"],[969,999,1029])
        self.assertAlmostEqual(r["hp_q32"]/ONE,12213.35,places=3)
        self.assertEqual((r["active_defense_delta_q32"],r["sp"]),(0,19))
        self.assertEqual(len([e for e in r["element_events"] if e["kind"]=="buildup"]),4)
        base=dict(kind="skill_timeline",frame=902,end_frame=952,source="before_attack",sp=21)
        for phase,frames in (("before_coroutines",[939,940,942]),("after_tick",[940,941,943])):
            clock=execute_caster_event(self.tables,card,dict(base,phase=phase))
            self.assertFalse(clock["unresolved"])
            self.assertEqual([e["frame"] for e in clock["events"] if e["kind"] in
                              ("melee_spell","natural_end","first_unblocked_recovery_update")],frames)
        with self.assertRaisesRegex(ValueError,"替换普攻"):
            execute_area_skill(self.tables,card,dict(event,target=dict(event["target"],enter_frame=31,leave_frame=70)))

    def test_cooldown_sources_and_conditional_ends(self):
        e=self.tables.read("excel/uniequip_table.json")
        def run(suffix,slot,**kwargs):
            uid=next(k for k in e["charEquip"] if k.endswith("_"+suffix))
            mid=next(k for k in e["charEquip"][uid] if e["equipDict"][k]["type"]=="ADVANCED"
                     and not e["equipDict"][k]["isSpecialEquip"])
            return run_committed_cast(self.tables,caster_prefab_evidence(self.tables,uid,slot,module_id=mid,module_level=3),
                                      horizon=1900,**kwargs)
        for uid,slot,end,tick in (("aphris",2,240,242),("mostma",2,210,212),("logos",3,900,902),
            ("hamoni",2,900,902),("blaze2",1,38,40),("ifrit",2,39,41),("lin",1,0,2),("whitw2",1,0,2)):
            with self.subTest(uid=uid,slot=slot):
                out=run(uid,slot)
                self.assertEqual((out["end_frame"],out["first_unblocked_recovery_tick"]),(end,tick))
        self.assertEqual(run("lin",1)["recovery_basis"],"toggle_cast_finished")
        self.assertEqual(run("mostma",2,finish_frame=50)["channel_pulse_frames"],[18,48])
        self.assertEqual(run("veen",2)["recovery_basis"],"watched_buff_expiry_or_early_removal")
        self.assertEqual(run("veen",2,watched_buff_survives=True)["first_unblocked_recovery_tick"],842)
        self.assertEqual(run("qanik",2)["recovery_basis"],"wait_for_projectile_invalidation")
        self.assertEqual(run("logos",1)["recovery_basis"],"unlimited_duration")
        self.assertEqual(run("blaze2",3)["recovery_basis"],"consume_remaining_uses_or_discard")

    def test_marcil_full_chant_and_repeated_blasts(self):
        card=resolve_caster_loadout(self.tables,MARCILLE,3,"uniequip_002_marcil")
        target=dict(id="tank",eligible=True,stun_immune=False,hp_q32=100000*ONE,res_q32=0,radius=.1,row=2,col=4)
        data=dict(kind="marcil_blast",frame=0,mana=42,rows=6,cols=5,placement=dict(row=2,col=4,direction="RIGHT"),
                  high_tiles=[(2,4)],stationary_targets=[target,dict(target,id="immune",stun_immune=True)])
        r=execute_area_skill(self.tables,card,data)
        self.assertEqual(r["center"],(2,4))
        self.assertEqual((r["start"]["cast_frame"],r["clock"]["spell_frame"],r["clock"]["mana_after"]),(450,462,2))
        self.assertEqual([h["frame"] for h in r["hits"] if h["id"]=="tank"],[464,477,490,504,517])
        self.assertEqual([(h["id"],h["frame"],h["seconds"]) for h in r["stuns"]],
                         [("tank",f,4) for f in (467,480,493,507,520)])
        self.assertEqual(r["hp_after_q32"]["tank"],100000*ONE-sum(h["damage_q32"] for h in r["hits"] if h["id"]=="tank"))
        empty=execute_area_skill(self.tables,card,dict(data,mana=8))
        self.assertEqual(empty["power_check_late_frame_window"],[463,464])
        for checks,scenario,damage in (([462],"no_check_before_impact",5557.5),([463],"checked_after_spending",4446),
                ([464],"checked_after_spending",4446),([465],"no_check_before_impact",5557.5)):
            known=execute_area_skill(self.tables,card,dict(data,mana=8,power_checker_late_frames=checks))
            self.assertEqual(known["hits"],empty["scenarios"][scenario]["hits"])
            self.assertAlmostEqual(known["hits"][0]["damage_q32"]/ONE,damage,places=3)
        for origin,scenario in ((14,"checked_after_spending"),(1,"no_check_before_impact")):
            # Shift the same cast later so each first update precedes the button.
            shifted=dict(data,frame=30,mana=8,talent_first_update_frame=origin)
            known=execute_area_skill(self.tables,card,shifted)
            self.assertEqual(known["hits"][0]["damage_q32"],empty["scenarios"][scenario]["hits"][0]["damage_q32"])

    def test_ammo_counts_events_before_owner_stop(self):
        for uid,limit,kind in (("char_4229_aphris",20,"spell_on"),("char_1040_blaze2",25,"spell_end")):
            counter=CasterAmmoCounter(caster_prefab_evidence(self.tables,uid,3))
            for shot in range(limit):
                frame=10*shot
                if shot:
                    counter.ability_event(frame-1,"cast_end")
                counter.ability_event(frame,"spell_on")
                if kind=="spell_end":
                    self.assertEqual(counter.remaining,limit-shot)
                counter.ability_event(frame+1,"spell_end")
                counter.ability_event(frame+2,kind)
                self.assertEqual(counter.remaining,limit-shot-1)
            self.assertFalse(counter.owner_tick(frame+3))
            counter.ability_event(frame+4,"cast_end")
            self.assertTrue(counter.owner_tick(frame+5))
            self.assertFalse(counter.owner_tick(frame+6))
        a=CasterAmmoCounter(caster_prefab_evidence(self.tables,"char_4226_veen",3),stored_on_attach=2)
        a.ability_event(0,"charge_spell")
        self.assertEqual((a.remaining,a.reserved),(27,3))
        a.ability_event(1,"spell_on")
        self.assertEqual((a.remaining,a.reserved),(24,0))
        a.recover(2,1)
        self.assertEqual(a.remaining,25)
        a.discard(3)
        self.assertTrue(a.owner_tick(4))

    def test_ammo_recovery_window_and_budget(self):
        counter=CasterAmmoCounter(caster_prefab_evidence(self.tables,"char_1040_blaze2",3))
        self.assertEqual(counter.recover(0,2,skip_limit_check=True),0)
        for tick in range(25):
            counter.ability_event(tick,"spell_end")
            self.assertEqual(counter.recover(tick,2),1)
            counter.ability_event(tick,"cast_end")
        counter.ability_event(25,"spell_end")
        self.assertEqual(counter.recover(25,2),0)
        self.assertEqual(counter.recover(25,2,skip_limit_check=True),1)
        counter.discard(26)
        self.assertEqual(counter.recover(26,2,skip_limit_check=True),0)
        self.assertTrue(counter.owner_tick(27))

    def test_aphris_s3_twenty_shots_to_primary_stop(self):
        card=resolve_caster_loadout(self.tables,APHRIS,3,"uniequip_002_aphris")
        event=json.loads((Path(__file__).resolve().parents[1]/"examples/aphris-s3-magazine.json").read_bytes())["events"][0]
        r=execute_area_skill(self.tables,card,event)
        self.assertEqual([r["deployment"][k] for k in ("first_full_sp_frame","charge_end_frame","mode_switch_frame","accepted_attack_frame")],
                         [210,330,331,332])
        self.assertEqual([h["impact_frame"] for h in r["hits"]],list(range(339,1366,54)))
        self.assertEqual([h["remaining_ammo"] for h in r["hits"]],list(range(19,-1,-1)))
        self.assertEqual(r["hits"][-1]["cast_end_frame"],1411)
        self.assertEqual(r["counter"]["stop_primary_frame"],1412)
        self.assertAlmostEqual(r["hp_after_q32"]/ONE,53082,places=3)

    def test_fifteen_selected_skills(self):
        def run(uid,slot,kind,module=None,**event):
            card = resolve_caster_loadout(self.tables,uid,slot,module)
            return execute_area_skill(self.tables,card,dict(frame=2,kind=kind,actual_attack=100,**event))["result"]

        ground = dict(id="g",res=0,hp=500,max_hp=1000,airborne=False,stun_immune=False)
        air = dict(ground,id="a",airborne=True)
        burn = run(IFRIT,2,"attack_hit",targets=[ground])
        self.assertEqual(burn["defense_delta"],-300)
        self.assertAlmostEqual(run(IFRIT,2,"burn_tick",targets=[ground])["hits"][0]["damage_q32"]/ONE,33,places=4)
        self.assertEqual([h["id"] for h in run(IFRIT,3,"channel_hit",targets=[ground,air])["hits"]],["g"])
        self.assertGreater(run(IFRIT,2,"burn_tick","uniequip_002_ifrit",owner_on_field=True,
                               targets=[dict(ground,distance=4)])["hits"][0]["damage_q32"]/ONE,36)
        self.assertAlmostEqual(run(IFRIT,3,"arts_output","uniequip_003_ifrit",resolved_magic_damage=1000)["burn_buildup_q32"]/ONE,80,places=4)
        self.assertEqual(run(MOSTIMA,1,"activate")["attack_ratio"],1)
        self.assertTrue(run(MOSTIMA,2,"channel_hit",targets=[ground])["hits"][0]["stun_applied"])
        self.assertEqual(run(MOSTIMA,3,"attack_hit",targets=[ground])["push_force"],0)
        self.assertAlmostEqual(run(MOSTIMA,3,"slow_aura","uniequip_002_mostma",
                                   skill_affecting=True,in_range=False)["move_speed_ratio_delta"],-.18)
        self.assertAlmostEqual(run(DUSK,1,"attack_hit",targets=[ground])["hits"][0]["damage_q32"]/ONE,250,places=4)
        hits = run(DUSK,2,"attack_hit",targets=[ground,dict(air,hp=499)])["hits"]
        self.assertAlmostEqual(hits[0]["damage_q32"]/ONE,100,places=4)
        self.assertAlmostEqual(hits[1]["damage_q32"]/ONE,130,places=4)
        self.assertEqual(run(DUSK,3,"summon_at_impact",has_freeling=False,can_deploy_ground=True)["summon"],
                         "token_10015_dusk_drgn")
        self.assertTrue(run(MARCILLE,1,"heal_output",mana=2)["stop_skill"])
        self.assertTrue(run(MARCILLE,2,"familiar_cast",mana=35,uses_since_deployment=1)["upgraded"])
        self.assertFalse(run(MARCILLE,3,"explosion",mana=10,extra_chant_completed=True,targets=[air])["more_explosions"])
        self.assertFalse(run(APHRIS,1,"activate")["withdraw_relay_on_timeout"])
        self.assertEqual(run(APHRIS,2,"channel_hit",targets=[ground,air])["interval_seconds"],.5)
        self.assertEqual(run(APHRIS,3,"attack_hit",targets=[ground,air],ammo=20)["ammo_after"],19)
        extra = run(APHRIS,3,"relay_effect",target=air,extension_count=3)
        self.assertAlmostEqual(extra["sluggish_seconds"],.8)
        self.assertAlmostEqual(extra["extra_hit"]["damage_q32"]/ONE,30,places=4)


if __name__ == "__main__":
    unittest.main()
