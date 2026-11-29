import json
from pathlib import Path
import unittest

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.fixed import ONE,mul
from arkengine.opening_scene import PinnedTables
from arkengine.skill_recovery import _divide
from arkengine.volley_damage import _raw_f32
from tools.verify_hoolheyak_tornado import verify_curve


class CasterReceiverRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def test_curve_matches_unity_cached_and_uncached(self):
        self.assertEqual(verify_curve(self.tables),124)

    def test_ceobe_live_defense_and_target_switch_after_water_burst(self):
        source=json.loads((Path(__file__).resolve().parents[1]/"examples/ceobe-two-targets.json").read_bytes())
        card=resolve_caster_loadout(self.tables,"刻俄柏",2,None)
        event=source["events"][0]
        light,heavy=event["targets"]
        light.update(hp=100000,defense=150)
        heavy.update(hp=100000,defense=200)
        def run():
            return [r for r in execute_caster_event(self.tables,card,event)["events"] if r["kind"]=="impact"]
        ordinary=run()
        event["buildup_before_attacks"]=[dict(frame=ordinary[0]["frame"],target=heavy["id"],element="WATER",amount_q32=1000*ONE)]
        debuffed=run()
        self.assertEqual(ordinary[0]["target"],heavy["id"])
        self.assertEqual(debuffed[0]["effective_defense_q32"],80*ONE)
        self.assertEqual(debuffed[0]["peel"]["attack_q32"],mul(80*ONE,_raw_f32(debuffed[0]["peel_ratio"])))
        self.assertEqual(debuffed[-1]["target"],light["id"])

    def test_ceobe_live_grid_and_deploy_box(self):
        layout=dict(kind="lone_check",frame=10,placement=dict(row=2,col=2,direction="RIGHT"),rows=5,cols=6)
        self_unit=dict(id="char_2013_cerber",alive=True)
        neighbour=dict(id="ally",alive=True,row=2,col=2,grid_row=2,grid_col=2,radius=.1)
        far=dict(neighbour,row=2,col=4,grid_col=4)
        live=resolve_caster_loadout(self.tables,"刻俄柏",1,None)
        y=resolve_caster_loadout(self.tables,"刻俄柏",1,"Y",module_level=2)
        def check(card,now,deployed):
            return execute_caster_event(self.tables,card,dict(layout,units=[self_unit,*now],
                                    units_at_deploy=[self_unit,*deployed]))
        self.assertFalse(check(live,[neighbour],[])["active"])
        self.assertTrue(check(live,[dict(neighbour,alive=False),far],[neighbour])["active"])
        self.assertTrue(check(y,[neighbour],[])["active"])
        self.assertFalse(check(y,[],[neighbour])["active"])
        overlapping=dict(far,col=3.58,grid_col=4)
        self.assertTrue(check(live,[overlapping],[])["active"])
        self.assertFalse(check(y,[],[overlapping])["active"])

    def test_ceobe_s2_same_frame_defense_change_on_either_side_of_search(self):
        from arkengine.caster_stage import run_caster_stage
        from arkengine.opening_scene import load_opening_scene

        path=Path(__file__).resolve().parents[1]/"examples/S3-6-ceobe-s2-x.json"
        request=json.loads(path.read_bytes())
        tables=PinnedTables()
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        actions=level["waves"][0]["fragments"][0]["actions"]
        first=dict(actions[0],count=1)
        actions[:]=[first,dict(first,key="enemy_1007_slime_2")]
        level["waves"][0]["fragments"][1:]=[]
        level["waves"][1:]=[]
        level["enemyDbRefs"].append(dict(useDb=True,id="enemy_1007_slime_2",level=0,overwrittenData=None))
        data=tables.read("levels/enemydata/enemy_database.json")["enemies"]
        for enemy,defense in (("enemy_1007_slime_3",200),("enemy_1007_slime_2",150)):
            row=next(e for e in data if e["Key"]==enemy)
            attrs=row["Value"][0]["enemyData"]["attributes"]
            attrs["maxHp"]=dict(m_defined=True,m_value=100000)
            attrs["def"]=dict(m_defined=True,m_value=defense)

        heavy,light="w0-f0-a0-n0","w0-f0-a1-n0"
        for phase,receiver,defense in (("before_attack_search",light,150),("after_attack_search",heavy,80)):
            with self.subTest(phase=phase):
                water=dict(frame=1289,target=heavy,element="WATER",amount_q32=1000*ONE,phase=phase)
                result=run_caster_stage(tables,dict(request,buildup_before_attacks=[water]))
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1450))
                start,=(e for e in result["events"] if e["kind"]=="attack_start" and e["frame"]==1289)
                hit,=(e for e in result["events"] if e["kind"]=="impact" and e["frame"]==1299)
                self.assertEqual((start["target"],hit["target"],hit["effective_defense_q32"]),(receiver,receiver,defense*ONE))

    def test_carnelian_actual_heal_and_maximum_at_mode_end(self):
        for branch in ("X","Y"):
            card=resolve_caster_loadout(self.tables,"卡涅利安",1,branch)
            base=_raw_f32(card["panel_attributes"]["maxHp"])
            cost=card["skill_row"]["spData"]["spCost"]
            for sp in (cost,2*cost):
                for before,blocked in ((base//4,False),(base,False),(base//4,True)):
                    res=execute_caster_event(self.tables,card,dict(frame=10,kind="phalanx_activate",
                            sp=sp,hp_before_q32=before,heal_free=blocked))
                    cap=res["skill_max_hp_q32"]
                    scaled=mul(_divide(before,base),cap) if cap!=base else before
                    actual=0 if blocked else min(cap-scaled,res["heal_request_q32"])
                    self.assertEqual(res["owner_hp"],dict(hp_after_cap_q32=scaled,heal_received_q32=actual,hp_after_q32=scaled+actual))
                    post=execute_caster_event(self.tables,card,dict(frame=900,kind="phalanx_deactivate",
                                        charged=res["charged"],hp_before_q32=scaled+actual))
                    self.assertEqual(post["hp_after_q32"],mul(_divide(scaled+actual,cap),base) if cap!=base else scaled+actual)

    def test_carnelian_marks_stack_by_source_and_clear_on_detach(self):
        card=resolve_caster_loadout(self.tables,"卡涅利安",3,"X")
        event=dict(frame=10,end_frame=1200,kind="phalanx_active_attacks",charged=True,source_instance="current",
            rows=5,cols=5,placement=dict(row=2,col=2,direction="RIGHT"),targets={"target":dict(
                row=2,col=3,radius=.1,eligible=True,hp_q32=200000*ONE,resistance_q32=0,marks_by_source={"prior":3})})
        result=execute_caster_event(self.tables,card,event)
        self.assertEqual(result["stop"],"skill_ended")
        hits=[r["hits"]["target"] for r in result["events"]]
        self.assertEqual([h["marks_after"] for h in hits[:6]],[1,2,3,4,5,5])
        self.assertTrue(all(h["marks_by_source"]["prior"]==3 for h in hits))
        self.assertEqual(result["mark_cleanup"]["removed"],{"target":{"prior":3,"current":5}})
        self.assertEqual(result["remaining_marks_by_target"],{})

    def test_passenger_same_source_marks_span_last_qualifying_hit_only(self):
        from arkengine.passenger_storm import passenger_boards,passenger_chain_hit
        card=resolve_caster_loadout(self.tables,"异客",2,"Y")
        _,talents,trait=passenger_boards(self.tables,card)
        unit=dict(id="a",spawn=0,max_hp=100000,res=0)
        hp,marks={"a":100000*ONE},{}
        step=_raw_f32(self.tables.fixed_timestep())
        def hit(frame):
            return passenger_chain_hit(card,{},trait,talents,hp,marks,frame,unit,bounce=0,isolated=True,step=step,projectile_born=1)
        hit(10)
        first=marks["a"][0]
        hit(41)
        last=marks["a"][0]
        hp["a"]=60000*ONE
        self.assertTrue(hit(first)["marked"])
        self.assertTrue(hit(last-1)["marked"])
        self.assertFalse(hit(last)["marked"])
        self.assertEqual(last-first,31)

    def test_passenger_storm_uses_isolation_at_emission(self):
        from arkengine.passenger_storm import run_storm
        source=json.loads((Path(__file__).resolve().parents[1]/"examples/passenger-s3-storm.json").read_bytes())
        card=resolve_caster_loadout(self.tables,"异客",3,"Y")
        event=source["events"][0]
        target=event["targets"][0]
        adjacent=dict(target,id="back",row=3,col=2,hp=1000,max_hp=1000,spawn=1890)
        event["targets"]=[target,adjacent]
        def run():
            r=run_storm(self.tables,card,event)
            return r["isolated_at_release"],next(e for e in r["events"] if e["kind"]=="storm_pulse")["hits"][0]["damage_q32"]
        near,lower=run()
        adjacent["spawn"]=1911
        late,higher=run()
        self.assertEqual((near,late),(False,True))
        self.assertGreater(higher,lower)

    def test_ceobe_old_arts_round_crosses_s3_mode(self):
        from arkengine.caster_stage import run_caster_stage
        req=json.loads((Path(__file__).resolve().parents[1]/"examples/SK-1-eyja-s2.json").read_bytes())
        del req["eyja_deployment_seed"]
        uid="char_2013_cerber"
        req["squad"]=[dict(operator=uid,skill=3,module="X")]
        req["actions"][0]["operator_id"]=uid
        req["actions"][1:]=[dict(kind="skill",operator_id=uid,frame=1208,phase="after_tick")]
        req["end_frame"]=1212
        def packet():
            return next(e["main"] for e in run_caster_stage(self.tables,req)["events"] if e["kind"]=="impact" and e["frame"]==1211)
        boosted=packet()
        req["actions"][1]["frame"]=1212
        unboosted=packet()
        self.assertEqual((boosted["damage_type"],unboosted["damage_type"]),("arts","arts"))
        self.assertGreater(boosted["attack_q32"],unboosted["attack_q32"])

    def test_ceobe_silence_arrives_on_impact_and_blocks_only_sensitive_skill(self):
        card=resolve_caster_loadout(self.tables,"刻俄柏",3,None)
        source=json.loads((Path(__file__).resolve().parents[1]/"examples/ceobe-two-targets.json").read_bytes())
        event=source["events"][0]
        event.update(end_frame=1450,press_frame=1200)
        for e in event["targets"]:
            e["hp"]=50000
        result=execute_caster_event(self.tables,card,event)
        hit=next(r for r in result["events"] if r["kind"]=="impact" and r["skill_attack"])
        target=hit["target"]
        event["silence_checks_after_objects"]=[dict(frame=hit["frame"]-1,target=target),dict(frame=hit["frame"],target=target),
                                                dict(frame=hit["frame"],target=target,ignore_silence=True,silenceable_buff=False)]
        checks=[r for r in execute_caster_event(self.tables,card,event)["events"] if r["kind"]=="silence_check"]
        self.assertEqual([(r["silenced"],r["skill_gate_passes"],r["buff_gate_passes"]) for r in checks],
                         [(False,True,True),(True,False,False),(True,True,True)])
        from arkengine.enemy_silence import ReceiverSilence
        silence=ReceiverSilence()
        silence.attach(self.tables,3,5,receiver_born=0,projectile_born=1)
        low,latest=silence.attach(self.tables,33,5,receiver_born=0,projectile_born=1)
        self.assertEqual(low,latest)
        self.assertTrue(silence.gates(low-1)["silenced"])
        self.assertFalse(silence.gates(low)["silenced"])

    def test_ceobe_ally_changes_retime_live_lone_talent_and_preserve_y_snapshot(self):
        source=json.loads((Path(__file__).resolve().parents[1]/"examples/ceobe-two-targets.json").read_bytes())
        event=source["events"][0]
        event.update(end_frame=1400,press_frame=1200,units=[])
        for target in event["targets"]:
            target["hp"]=50000
        row,col=event["placement"]["row"],event["placement"]["col"]+1
        event["ally_unit_events"]=[dict(kind="ally_deploy",frame=1250,
            unit=dict(id="ally",alive=True,row=row,col=col,grid_row=row,grid_col=col,radius=.2)),
            dict(kind="ally_withdraw",frame=1300,id="ally")]
        x,y=(execute_caster_event(self.tables,resolve_caster_loadout(self.tables,"刻俄柏",3,module),event)
             for module in ("X","Y"))
        switches=[(e["frame"],e["active"],e["next_attack_frame"]) for e in x["events"] if e["kind"]=="lone_talent_changed"]
        self.assertEqual(switches,[(1251,False,1294),(1301,True,1339)])
        self.assertFalse(any(e["kind"]=="lone_talent_changed" for e in y["events"]))

    def test_carnelian_ordered_outgoing_and_incoming_heal_modifiers(self):
        card=resolve_caster_loadout(self.tables,"卡涅利安",3,"X")
        cost=card["skill_row"]["spData"]["spCost"]
        event=dict(frame=10,kind="phalanx_activate",sp=cost,hp_before_q32=100*ONE,
                   outgoing_heal_scales_q32=[_raw_f32(.91)],incoming_heal_scales_q32=[_raw_f32(.43)])
        result=execute_caster_event(self.tables,card,event)
        request=result["heal_request_q32"]
        scaled=mul(mul(request,_raw_f32(.91)),_raw_f32(.43))
        self.assertEqual(result["owner_hp"]["heal_received_q32"],scaled)
        self.assertEqual(result["heal_after_modifiers_q32"],scaled)
        event["heal_free"]=True
        self.assertEqual(execute_caster_event(self.tables,card,event)["owner_hp"]["heal_received_q32"],0)

    def test_carnelian_charged_taunt_delayed_judge_and_skill_cleanup(self):
        from arkengine.phalanx_deployment import run_phalanx_deployment
        event=dict(frame=0,end_frame=2200,rows=5,cols=5,placement=dict(row=2,col=2,direction="RIGHT"),targets={},
                   activation="full_charge",talent_first_update=1)
        for level in (1,2,3):
            card=resolve_caster_loadout(self.tables,"卡涅利安",3,"Y",module_level=level)
            report=run_phalanx_deployment(self.tables,card,event)
            changes=[e for e in report["events"] if e["kind"]=="taunt_changed"]
            if level==1:
                self.assertEqual(changes,[])
            else:
                self.assertEqual([(e["frame"]-report["cast_frame"],e["taunt_level"]) for e in changes],[(2,-1),(631,0)])
            self.assertEqual(report["taunt_level"],0)


if __name__=="__main__":
    unittest.main()
