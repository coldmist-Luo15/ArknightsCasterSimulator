import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.phalanx_deployment import run_phalanx_deployment
from arkengine.phalanx_skills import execute_phalanx_event
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables


class FlyingWaveTables(PinnedTables):
    def read(self, relative):
        table=super().read(relative)
        drone="enemy_1005_yokai"
        if relative=="levels/obt/main/level_sub_03-3-1.json":
            table=deepcopy(table)
            table["enemyDbRefs"].append(dict(useDb=True,id=drone,level=0,overwrittenData=None))
            first,*later=table["waves"][0]["fragments"][0]["actions"]
            first.update(key=drone,count=1)
            table["routes"][first["routeIndex"]]["motionMode"]="FLY"
            for action in later:
                action["preDelay"]+=100
        elif relative=="levels/enemydata/enemy_database.json":
            table=deepcopy(table)
            unit=next(e for e in table["enemies"] if e["Key"]==drone)["Value"][0]["enemyData"]
            unit["attributes"]["maxHp"]["m_value"]=20000
        return table


class PhalanxDeployment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def scene(self, slot, module, name="卡涅利安", **extra):
        card = resolve_caster_loadout(self.tables,name,slot,module)
        target = dict(row=2,col=3,radius=.1,eligible=True,hp_q32=100000*ONE,resistance_q32=10*ONE,
                      prior_marks=0,airborne=True,immune_to_induction=True)
        inputs = dict(frame=0,end_frame=1800,rows=5,cols=5,placement=dict(row=2,col=2,direction="RIGHT"),targets={"a":target})
        return run_phalanx_deployment(self.tables,card,{**inputs,**extra})

    def test_first_ready_deploy_to_damage(self):
        for slot,button,first in ((1,391,402),(2,451,461),(3,691,702)):
            for branch in ("X","Y"):
                r = self.scene(slot,branch)
                self.assertEqual(r["cast_frame"],button)
                hits = [e for e in r["events"] if e["kind"]=="area_arts_damage"]
                self.assertEqual(hits[0]["frame"],first)
                self.assertGreater(len(hits),3)
                self.assertEqual(r["hp_after_q32"]["a"],hits[-1]["hits"]["a"]["hp_after_q32"])

    def test_full_charge_marks_and_recovery_talent(self):
        for branch,button in (("X",1216),("Y",1111)):
            r = self.scene(3,branch,activation="full_charge",talent_first_update=1)
            self.assertEqual(r["cast_frame"],button)
            marks = [e["hits"]["a"]["marks_after"] for e in r["events"] if e["kind"]=="area_arts_damage"]
            self.assertEqual(marks[:6],[1,2,3,4,5,5])
        self.assertEqual(self.scene(3,"X",activation="full_charge")["cast_frame"],1216)
        late=self.scene(3,"Y",first_input_frame=1111)
        self.assertTrue(next(e["charged"] for e in late["events"] if e["kind"]=="skill_cast"))
        self.assertEqual(self.scene(1,"X",end_frame=390)["stop"],"horizon_before_skill_button")

    def test_full_charge_talent_polls_during_and_after_skill(self):
        for horizon, sp in ((1742,0),(2586,28),(3500,56)):
            result=self.scene(3,"Y",activation="full_charge",end_frame=horizon)
            changes=[(e["kind"],e["frame"],e["sp"]) for e in result["events"]
                     if e["kind"] in ("accelerated_recovery","base_recovery")]
            self.assertEqual(changes,[r for r in [("accelerated_recovery",697,28),
                             ("base_recovery",1117,0),("accelerated_recovery",2587,28)] if r[1]<=horizon])
            self.assertEqual(result["sp_at_horizon"],sp)

    def test_snow_auto_and_manual_begin_timing(self):
        for slot,trigger,cast,mode,impact in ((2,"automatic_trigger",1351,1351,1374),(3,"skill_button",249,250,267)):
            r = self.scene(slot,"Y",name="圣聆初雪")
            self.assertEqual(r["events"][1]["kind"],trigger)
            self.assertEqual((r["cast_frame"],r["mode_frame"]),(cast,mode))
            self.assertEqual(next(e["frame"] for e in r["events"] if e["kind"]=="area_arts_damage"),impact)
        r = self.scene(3,"Y",name="圣聆初雪",end_frame=245)
        self.assertEqual(r["stop"],"horizon_before_cast")
        self.assertEqual(r["events"][-1]["frame"],240)

    def test_snow_s1_born_button_precedes_baked_event_and_area_damage(self):
        target = dict(row=2,col=3,radius=.1,eligible=True,hp_q32=100000*ONE,resistance_q32=20*ONE,airborne=True)
        scene = dict(targets={"a":target,"b":dict(target,row=1),"far":dict(target,row=4,col=4)})
        early = self.scene(1,"Y","圣聆初雪",end_frame=23,**scene)
        self.assertEqual(early["stop"],"horizon_before_impact")
        result = self.scene(1,"Y","圣聆初雪",end_frame=24,**scene)
        self.assertEqual([(e["kind"],e["frame"]) for e in result["events"]],
                         [("deploy",0),("skill_button",0),("skill_cast",0),("baked_OnAttack",23),("area_arts_damage",24)])
        hits = result["events"][-1]["hits"]
        self.assertEqual(set(hits),{"a","b"})
        self.assertEqual(hits["a"]["status_requests"],{"cold_seconds":3.5})
        self.assertEqual(result["hp_after_q32"]["far"],target["hp_q32"])

    def test_snow_contact_from_entry_through_dot_and_departure(self):
        card = resolve_caster_loadout(self.tables,"圣聆初雪",2,"Y")
        target = dict(motion="WALK",hp_q32=100000*ONE,resistance_q32=20*ONE)
        contact = dict(kind="phalanx_snow_contact",frame=100,end_frame=160,permanent=False,layers=4,
                       layer_pulses_after_receiver=[103],skill_window=[125,190],aura_count=1,enemy=target)
        result = execute_phalanx_event(self.tables,card,dict(contact,departure="walk"))
        self.assertEqual([(r["kind"],r["frame"]) for r in result["events"]],
                         [("snow_entry_arts",100),("snow_slow_stacks",115),("snow_periodic_arts",130),
                          ("snow_periodic_arts",160),("cold_request",160)])
        self.assertEqual(result["events"][0]["damage_q32"],3808905586522)
        self.assertEqual(result["events"][2]["damage_q32"],725505869761)
        self.assertFalse(result["tile_exists"])
        tele = execute_phalanx_event(self.tables,card,dict(contact,departure="teleport",skill_window=[140,159]))
        self.assertEqual([r["kind"] for r in tele["events"]],["snow_entry_arts","snow_slow_stacks"])
        self.assertEqual(tele["layers"],5)
        skipped = execute_phalanx_event(self.tables,card,dict(contact,enemy=dict(target,flags=["INVISIBLE"]),departure="walk"))
        self.assertEqual(skipped["events"],[])
        self.assertEqual(skipped["layers"],5)
        first = resolve_caster_loadout(self.tables,"圣聆初雪",1,"Y",module_level=1)
        third = resolve_caster_loadout(self.tables,"圣聆初雪",3,"Y")
        s1 = execute_phalanx_event(self.tables,first,dict(contact,departure="walk"))
        s3 = execute_phalanx_event(self.tables,third,dict(contact,skill_window=[100,200]))
        self.assertLess(s1["events"][0]["damage_q32"],result["events"][0]["damage_q32"])
        self.assertGreater(s3["events"][0]["damage_q32"],2*result["events"][0]["damage_q32"])

    def test_snow_deployment_combines_ground_entry_primary_and_dot(self):
        enemy = dict(row=2,col=3,radius=.1,eligible=True,hp_q32=100000*ONE,resistance_q32=20*ONE,
                     airborne=False,immune_to_induction=True,spawn_on_snow_frame=920)
        layout = dict(targets={"a":enemy},snow_eligible_tiles=[[2,3]])
        for slot,press,impact in ((1,1000,1024),(2,None,1374),(3,1000,1027)):
            inputs = dict(first_input_frame=press) if press is not None else {}
            r = self.scene(slot,"Y","圣聆初雪",end_frame=1420,**layout,**inputs)
            self.assertEqual(r["initial_contact_layers"],5)
            self.assertEqual(next(x["frame"] for x in r["events"] if x["kind"]=="snow_entry_arts"),920)
            primaries = [x for x in r["events"] if x["kind"]=="area_arts_damage"]
            self.assertEqual(primaries[0]["frame"],impact)
            dots = [x for x in r["events"] if x["kind"]=="snow_periodic_arts"]
            self.assertEqual([x["frame"] for x in dots],[1371,1401] if slot==2 else [])
            hit = primaries[0]["hits"]["a"]
            if slot==1:
                self.assertEqual(hit["status_requests"]["push_force"],1)
                self.assertEqual(r["through_frame"],impact)
            losses = sum(x["hits"]["a"]["damage_q32"] if x["kind"]=="area_arts_damage" else x.get("damage_q32",0)
                         for x in r["events"])
            self.assertEqual(r["hp_after_q32"]["a"],enemy["hp_q32"]-losses)
        killed = self.scene(2,"Y","圣聆初雪",end_frame=1420,snow_eligible_tiles=[[2,3]],
                            targets={"a":dict(enemy,hp_q32=100*ONE)})
        self.assertEqual((killed["stop"],killed["through_frame"]),("enemy_defeated",920))
        self.assertNotIn("cast_frame",killed)

    def test_s1_copies_layers_forward_one_tile_per_pulse_and_stops_at_holes(self):
        card = resolve_caster_loadout(self.tables,"圣聆初雪",1,"Y")
        line = [[2,x] for x in range(9)]
        scene = dict(kind="phalanx_snow_forward",frame=100,end_frame=180,rows=5,cols=9,
                     placement=dict(row=2,col=2,direction="RIGHT"),snow_eligible_tiles=line,
                     initial_snow=[dict(row=2,col=2,layers=2),dict(row=2,col=3,layers=4)])
        result = execute_phalanx_event(self.tables,card,scene)
        self.assertEqual([r["frame"] for r in result["events"]],[108,115,123,130,138])
        self.assertEqual([r["changes"] for r in result["events"]],
                         [[dict(row=2,col=x,layers=4,permanent=(x==4))] for x in range(4,9)])
        blocked = execute_phalanx_event(self.tables,card,dict(scene,snow_eligible_tiles=[p for p in line if p[1]!=5]))
        self.assertEqual({r["col"] for r in blocked["tiles"]},{2,3,4})
        grouped = self.scene(1,"Y","圣聆初雪",end_frame=40,cols=9,snow_eligible_tiles=line)
        self.assertEqual([(r["frame"],r["kind"]) for r in grouped["events"] if r["frame"]==23],
                         [(23,"snow_forward"),(23,"baked_OnAttack")])
        self.assertEqual(grouped["snow_tiles"][-1],dict(row=2,col=8,layers=1,permanent=False))

    def test_s2_outward_accumulates_neighbours_caps_outside_range_and_freezes_goal(self):
        card = resolve_caster_loadout(self.tables,"圣聆初雪",2,"Y")
        scene = dict(kind="phalanx_snow_outward",frame=1400,rows=13,cols=13,placement=dict(row=6,col=6,direction="RIGHT"),
                     snow_eligible_tiles=[[r,c] for r in range(13) for c in range(13)])
        sources = [dict(row=6,col=7,layers=5),dict(row=7,col=8,layers=5),dict(row=6,col=8,layers=3)]
        frozen = execute_phalanx_event(self.tables,card,dict(scene,initial_snow=sources,end_tiles=[[6,8]]))
        self.assertEqual(frozen["tokens"],[dict(row=6,col=8,token="token_10058_sbell2_icetgt")])
        self.assertNotIn((6,8),{(r["row"],r["col"]) for r in frozen["tiles"]})
        prior = [dict(row=i//13,col=i%13,layers=1) for i in range(19)]
        capped = execute_phalanx_event(self.tables,card,dict(scene,initial_snow=[*prior,dict(row=6,col=8,layers=5)],end_tiles=[]))
        outside = {(r["row"],r["col"]) for r in capped["tiles"] if not r["permanent"]}
        self.assertEqual(outside-{(r["row"],r["col"]) for r in prior},{(5,8)})
        opening = self.scene(2,"Y","圣聆初雪",end_frame=1510,end_tiles=[[2,4]],snow_eligible_tiles=[[2,x] for x in range(5)])
        self.assertEqual(opening["frozen_end_tiles"],[(2,4)])
        self.assertEqual([x["frame"] for x in opening["events"] if x["kind"]=="snow_outward"],[1501])

    def test_s3_attract_select_and_straight_first_tile_transition(self):
        card = resolve_caster_loadout(self.tables,"圣聆初雪",3,"Y")
        terrain = dict(ordinary_ground=[[2,x] for x in range(8)])
        target = dict(row=2,col=3,eligible=True,immune_to_induction=False,radius=.1,velocity=[0,0],move_speed=1.1,
                      prefab="enemy_1007_slime",airborne=False,hp_q32=100000*ONE,resistance_q32=20*ONE)
        local = dict(kind="phalanx_attraction",frame=250,end_frame=280,rows=5,cols=8,
                     placement=dict(row=2,col=2,direction="RIGHT"),attraction_terrain=terrain)
        r = execute_phalanx_event(self.tables,card,dict(local,targets={"anchor":target,"mobile":dict(target,col=4)}))["receivers"]
        self.assertEqual((r["anchor"]["destination"],r["anchor"]["expiry_frame"]),((2,3),551))
        self.assertEqual(set(r["anchor"]["positions"].values()),{(2,3)})
        moving = r["mobile"]
        self.assertEqual((moving["destination"],moving["through_frame"],moving["stop"]),((2,3),267,"tile_enter_and_leave_callbacks"))
        self.assertGreater(moving["positions"][266][1],3.5)
        self.assertLess(moving["positions"][267][1],3.5)
        full = self.scene(3,"Y","圣聆初雪",cols=8,first_input_frame=1000,end_frame=1080,snow_eligible_tiles=[[2,3]],
                          targets={"a":dict(target,spawn_on_snow_frame=920)},attraction_terrain=terrain)
        mode = next(e for e in full["events"] if e["kind"]=="mode_switch")
        self.assertEqual(mode["attraction"]["a"]["destination"],(2,3))
        self.assertLess(full["hp_after_q32"]["a"],target["hp_q32"])
        earliest = self.scene(3,"Y","圣聆初雪",cols=8,end_frame=270,snow_eligible_tiles=[[2,3]],
                              targets={"a":dict(target,spawn_on_snow_frame=180)},attraction_terrain=terrain)
        self.assertEqual(earliest["initial_contact_layers"],2)
        self.assertEqual([e["frame"] for e in earliest["events"] if e["kind"]=="area_arts_damage"],[267])
        passage = self.scene(3,"Y","圣聆初雪",cols=8,end_frame=1350,first_input_frame=1000,
                             snow_eligible_tiles=[[2,x] for x in range(8)],attraction_terrain=terrain,
                             targets={"a":dict(target,col=4,spawn_on_snow_frame=920,hp_q32=10000*ONE)})
        self.assertEqual([(e["kind"],e["frame"]) for e in passage["events"] if e["frame"]==1047],
                         [("snow_walk_off",1047),("snow_entry_arts",1047)])
        self.assertEqual((passage["stop"],passage["through_frame"],passage["hp_after_q32"]["a"]),("enemy_defeated",1073,0))
        movement = next(e["attraction"]["a"] for e in passage["events"] if "attraction" in e)
        self.assertEqual(max(movement["positions"]),1073)

    def test_s3_native_wave_has_no_anchor_and_first_aoe_kills_the_moving_enemy(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-sbell-s3-y.json"
        request=json.loads(sample.read_text(encoding="utf8"))
        result=run_caster_stage(self.tables,request)
        first="w0-f0-a0-n0"
        self.assertEqual(result["spawns"][first],dict(frame=92,enemy="enemy_1007_slime_3",route=0))
        self.assertEqual((result["deployment"]["paid"],result["through_frame"],result["defeated"]),(22,640,[first]))
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"]!="snow_growth"],[365,605,615,616,617,633])
        mode=next(e for e in result["events"] if e["kind"]=="mode_switch")
        self.assertEqual(mode["attraction"][first]["status"],"no_reachable_anchor")
        self.assertEqual(result["events"][-1]["hits"][first]["damage_q32"],23578939551059)
        self.assertEqual(result["events"][-1]["aura_members"],[first])
        prior=run_caster_stage(self.tables,dict(request,end_frame=632))
        self.assertEqual((prior["stop"],prior["events"][-1]["kind"]),("horizon","attack_start"))

    def test_snow_native_wave_s1_blow_and_s2_auto_freeze(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        examples=Path(__file__).resolve().parents[1]/"examples"
        s1=json.loads((examples/"1-9-sbell-s1-y.json").read_text(encoding="utf8"))
        blown=run_caster_stage(self.tables,s1)
        snow=[(r["frame"],[(t["row"],t["col"],t["layers"]) for t in r["changes"]])
              for r in blown["events"] if r["kind"]=="snow_forward"]
        self.assertEqual(snow,[(595,[(1,8,2),(3,6,2)]),(602,[(1,9,2),(3,7,2)]),(610,[])])
        packet=blown["events"][-1]["hits"]["w0-f0-a0-n0"]
        self.assertEqual((blown["through_frame"],packet["hp_after_q32"],packet["status_requests"]),
                         (615,0,dict(cold_seconds=3.5,push_force=1,push_direction="RIGHT")))
        s2=json.loads((examples/"1-9-sbell-s2-y.json").read_text(encoding="utf8"))
        frozen=run_caster_stage(self.tables,s2)
        self.assertEqual([(r["kind"],r["frame"]) for r in frozen["events"]],
                         [("deploy",365),("automatic_trigger",1716),("skill_cast",1716),("mode_switch",1716),("snow_outward",1866)])
        self.assertEqual((frozen["stop"],frozen["frozen_end_tiles"],frozen["tokens"]),
                         ("horizon",[(1,9)],[dict(row=1,col=9,token="token_10058_sbell2_icetgt")]))
        s2["clock"]["fragment_start_frame"]=0
        s2["actions"][0].update(row=2,col=6)
        entered=run_caster_stage(self.tables,dict(s2,end_frame=450))
        first,=(e for e in entered["events"] if e["kind"]=="snow_entry_arts")
        self.assertEqual((entered["stop"],first["frame"],first["tile"],first["hp_after_q32"]),
                         ("horizon",397,(4,6),2325564055248))

    def test_snow_wave_double_charge_and_auto_mode_after_discard(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        examples=Path(__file__).resolve().parents[1]/"examples"
        s1=json.loads((examples/"1-9-sbell-s1-y.json").read_bytes())
        s1["clock"]["fragment_start_frame"]=1500
        deploy,press=s1["actions"]
        s1.update(end_frame=860,actions=[deploy,*(dict(press,frame=f) for f in (727,786,787))])
        first=run_caster_stage(self.tables,s1)
        self.assertEqual([(e["frame"],e["sp"]) for e in first["events"] if e["kind"]=="skill_cast"],[(727,12),(787,0)])
        self.assertEqual([e["frame"] for e in first["events"] if e["kind"]=="area_arts_damage"],[751,811])
        self.assertEqual([e["frame"] for e in first["events"] if e["kind"]=="snow_forward"],
                         [735,742,750,757,765,795,802,810,817,825])
        s2=json.loads((examples/"1-9-sbell-s2-y.json").read_bytes())
        s2["clock"]["fragment_start_frame"]=3700
        s2.update(end_frame=3306,actions=[s2["actions"][0],dict(press,frame=1830)])
        second=run_caster_stage(self.tables,s2)
        self.assertEqual([(e["kind"],e["frame"]) for e in second["events"] if e["kind"] in ("mode_switch","mode_end")],
                         [("mode_switch",1716),("mode_end",1830),("mode_switch",3180)])
        self.assertEqual([e["frame"] for e in second["events"] if e["kind"]=="snow_outward"],[3216])

    def test_snow_frozen_goal_takes_damage_and_attraction_releases_the_original_route(self):
        from copy import deepcopy
        import json
        from arkengine.caster_stage import run_caster_stage

        class DurableSoldier(PinnedTables):
            def read(self,relative):
                data=super().read(relative)
                if relative=="levels/enemydata/enemy_database.json":
                    data=deepcopy(data)
                    enemy=next(row for row in data["enemies"] if row["Key"]=="enemy_1002_nsabr")
                    attrs=enemy["Value"][0]["enemyData"]["attributes"]
                    for name,value in (("maxHp",50000),("magicResistance",95),("atk",1200)):
                        attrs[name]["m_value"]=value
                if relative=="levels/obt/main/level_main_01-09.json":
                    data=deepcopy(data)
                    actions=data["waves"][0]["fragments"][0]["actions"]
                    for action in actions[1:]:
                        action["preDelay"]+=100
                return data

        sample=Path(__file__).resolve().parents[1]/"examples/1-9-sbell-s2-y.json"
        request=json.loads(sample.read_bytes())
        request["squad"][0]["module"]=None
        tables=DurableSoldier()
        s2=run_caster_stage(tables,dict(request,end_frame=2960))
        block,=(e for e in s2["events"] if e["kind"]=="register_block")
        hit,=(e for e in s2["events"] if e["kind"]=="frozen_goal_hit")
        self.assertEqual((block["frame"],hit["frame"],hit["damage_q32"],hit["hp_after_q32"]),
                         (2938,2952,400*ONE,3100*ONE))

        request["squad"][0]["skill"]=3
        request["actions"][0].update(row=2,col=6,direction="UP")
        request["actions"].append(dict(kind="skill",operator_id=request["actions"][0]["operator_id"],
                                       phase="after_tick",frame=1200))
        request["clock"]["fragment_start_frame"]=600
        s3=run_caster_stage(tables,dict(request,end_frame=1660))
        entry,=(e for e in s3["events"] if e["kind"]=="mode_switch")
        exit_event,=(e for e in s3["events"] if e["kind"]=="snow_attraction_ended")
        key=exit_event["enemy"]
        self.assertEqual((entry["frame"],entry["attraction"][key]["destination"],
                          exit_event["frame"],exit_event["original_goal"]),(1211,(2,7),1513,(1,7)))

    def test_snow_s1_moves_a_surviving_receiver_before_a_wall(self):
        import json
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.phalanx_wave import PhalanxWave
        sample=Path(__file__).resolve().parents[1]/"examples/1-9-sbell-s1-y.json"
        request=json.loads(sample.read_bytes())
        target="w0-f0-a0-n0"
        original=PhalanxWave.__init__
        def tougher_receiver(wave,*args,**kwargs):
            original(wave,*args,**kwargs)
            wave.attrs[target]["hp_q32"]=50000*ONE
        with patch.object(PhalanxWave,"__init__",tougher_receiver):
            result=run_caster_stage(self.tables,request)
        cold,=(e for e in result["events"] if e["kind"]=="snow_cold")
        impulse,=(e for e in result["events"] if e["kind"]=="snow_push_impulse")
        self.assertEqual((cold["frame"],cold["expiry_frame"],impulse["force"]),(611,716,400.0))
        moved=[(e["frame"],round(e["position"][1],4)) for e in result["events"] if e["kind"]=="snow_push_motion"]
        self.assertEqual(moved,[(612,7.1295),(613,7.2519),(614,7.3689),(615,7.39)])
        self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="snow_push_wall_contact"],[615])
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",615))

    def test_snow_s3_accelerated_growth_ends_only_the_extra_clock(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-sbell-s3-y.json"
        request=json.loads(sample.read_bytes())
        request["clock"]["fragment_start_frame"]=1800
        result=run_caster_stage(self.tables,dict(request,end_frame=1730))
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",1730))
        self.assertEqual([(e["kind"],e["frame"]) for e in result["events"][-3:]],
                         [("snow_growth",1651),("mode_end",1667),("snow_growth",1716)])

    def test_carnelian_native_wave_charge_boundary_changes_actual_movement(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-carnelian-s2-y.json"
        request=json.loads(sample.read_text(encoding="utf8"))
        key="w0-f0-a0-n0"
        for frame,points,status,hit in [(1191,50,"root_motion",1202),(1190,49,"sluggish_motion",1201)]:
            request["actions"][1]["frame"]=frame
            r=run_caster_stage(self.tables,request)
            self.assertEqual(next(e["sp"] for e in r["events"] if e["kind"]=="skill_button"),points)
            self.assertEqual((r["charged"],r["stop"],r["through_frame"]),(points==50,"horizon",1230))
            self.assertEqual(next(e["frame"] for e in r["events"] if e["kind"]=="area_arts_damage" and
                                  e["hits"][key]["hp_after_q32"]==0),hit+27)
            movement=[e for e in r["events"] if e["kind"]==status and e["enemy"]==key]
            if points==50:
                self.assertEqual([e["frame"] for e in movement],[1203,1221,1222])
                self.assertEqual(movement[0]["position"],movement[1]["position"])
            else:
                self.assertEqual([e["frame"] for e in movement],[1202,1211,1212])
                self.assertNotEqual(movement[0]["position"],movement[1]["position"])
            self.assertNotEqual(movement[1]["position"],movement[2]["position"])
        request["actions"][1]["frame"]=1191
        request["squad"][0]["module"]="X"
        x=run_caster_stage(self.tables,request)
        self.assertFalse(x["charged"])
        self.assertEqual(next(e["sp"] for e in x["events"] if e["kind"]=="skill_button"),45)

    def test_carnelian_s2_charged_and_ordinary_windows_change_flying_motion(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-carnelian-s2-y.json"
        request=json.loads(sample.read_bytes())
        request["squad"][0]["module"]="X"
        request["actions"][0].update(row=2,col=3)
        request["end_frame"]=1315
        target="w0-f0-a0-n0"
        for press,kind,key,expiry in ((1283,"sluggish_motion","ordinary_speed_resumes_frame",1305),
                                       (1284,"root_motion","movement_resumes_frame",1315)):
            with self.subTest(press=press):
                request["actions"][1]["frame"]=press
                result=run_caster_stage(FlyingWaveTables(),request)
                self.assertEqual(result["stop"],"horizon")
                first,=(e for e in result["events"] if e["kind"]=="area_arts_damage")
                hit=first["hits"][target]
                self.assertEqual((first["frame"],hit[key]),(press+11,expiry))
                entered,held,released=[e for e in result["events"] if e["kind"]==kind]
                self.assertEqual(released["frame"],expiry)
                self.assertEqual(held["position"]==entered["position"],press==1284)
                self.assertLess(released["position"][1],held["position"][1])

    def test_snow_ground_effects_skip_flying_enemies_but_active_attacks_hit(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-sbell-s3-y.json"
        target="w0-f0-a0-n0"
        for slot,fragment,end,impact in ((1,490,1440,1307),(2,860,1770,1739)):
            with self.subTest(slot=slot):
                request=json.loads(sample.read_bytes())
                request["squad"][0]["skill"]=slot
                request["clock"]["fragment_start_frame"]=fragment
                request["end_frame"]=end
                request["actions"][0].update(row=2,col=3)
                if slot==1:
                    request["actions"][1]["frame"]=1283
                else:
                    request["actions"].pop()
                result=run_caster_stage(FlyingWaveTables(),request)
                self.assertEqual(result["stop"],"horizon")
                hit,=(e for e in result["events"] if e["kind"]=="area_arts_damage")
                self.assertEqual((hit["frame"],list(hit["hits"])),(impact,[target]))
                self.assertFalse(any(e["kind"] in ("snow_tile_enter","snow_tile_leave","snow_push_impulse","register_block")
                                     for e in result["events"]))
                cold=[(e["frame"],e["expiry_frame"]) for e in result["events"] if e["kind"]=="snow_cold"]
                self.assertEqual(cold,[(1307,1412)] if slot==1 else [])

    def test_carnelian_mixed_lethal_hit_controls_the_living_receiver(self):
        import json
        from copy import deepcopy
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.ranged_stage import ranged_enemy_stats
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-carnelian-s2-y.json").read_bytes())
        target="w0-f0-a0-n0"
        other="w0-f0-a0-n1"
        read=self.tables.read
        def spawn_together(path):
            table=read(path)
            if path.startswith("levels/obt/") and "waves" in table:
                table=deepcopy(table)
                table["waves"][0]["fragments"][0]["actions"][0]["interval"]=0
            return table
        def wounded(*args):
            row=ranged_enemy_stats(*args)
            return dict(row,hp=1) if row["id"]==other else row
        for button,first_hit,status,flag in ((1191,1202,"root_motion","movement_suppressed"),
                                             (1190,1201,"sluggish_motion","sluggish_active")):
            with self.subTest(button=button), patch.object(self.tables,"read",side_effect=spawn_together), patch(
                    "arkengine.continuous_ranged.ranged_enemy_stats",side_effect=wounded):
                request["actions"][1]["frame"]=button
                result=run_caster_stage(self.tables,request)
                impact=next(e for e in result["events"] if e["kind"]=="area_arts_damage")
                self.assertEqual(impact["hits"][other]["hp_after_q32"],0)
                self.assertGreater(impact["hits"][target]["hp_after_q32"],0)
                self.assertTrue(any(e["kind"]==status and e["enemy"]==target and e[flag]
                                    for e in result["events"]))

    def test_carnelian_s1_highland_stage_and_x_defense_poll(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/1-9-carnelian-s1-x.json"
        result=run_caster_stage(self.tables,json.loads(sample.read_text(encoding="utf8")))
        self.assertEqual((result["stage"],result["through_frame"],result["defeated"],result["remaining_life"]),
                         ("1-9",785,["w0-f0-a1-n0"],7))
        trace=[e for e in result["events"] if e["kind"] in ("mode_switch","owner_defenses","attack_start","base_recovery","area_arts_damage")]
        self.assertEqual([(e["kind"],e["frame"]) for e in trace[-5:]],
                         [("mode_switch",766),("owner_defenses",766),("attack_start",767),
                          ("base_recovery",768),("area_arts_damage",777)])
        before=trace[-4]["profiles"][0]
        after=trace[-1]["owner_defenses"][0]
        self.assertEqual((before["defense_q32"],before["resistance_q32"]),(516*ONE,15*ONE))
        self.assertEqual((after["defense_q32"],after["resistance_q32"]),(774*ONE,25*ONE))

    def test_carnelian_s1_received_physical_and_arts_hit_both_branches(self):
        packet=dict(kind="phalanx_received_hit",frame=103,mode_frame=100,charged=False,
                    damage_type="PHYSICAL",attack_q32=1000*ONE,hp_before_q32=300*ONE)
        x=resolve_caster_loadout(self.tables,"卡涅利安",1,"X")
        y=resolve_caster_loadout(self.tables,"卡涅利安",1,"Y")
        def receive(card,**changes):
            return execute_phalanx_event(self.tables,card,dict(packet,**changes))
        self.assertEqual(receive(x)["outcomes"][0]["hp_after_q32"],74*ONE)
        self.assertFalse(receive(y)["outcomes"][0]["alive"])
        early=receive(x,frame=101)
        self.assertEqual((early["status"],[v["alive"] for v in early["outcomes"]]),
                         ("requires_module_poll_phase",[False,True]))
        for card,mr,defense in ((x,40,4598621589504),(y,35,1184*ONE)):
            charged=receive(card,charged=True)["outcomes"][0]
            self.assertEqual((charged["resistance_q32"],charged["defense_q32"],charged["damage_q32"]),
                             (mr*ONE,defense,214748368000))
        self.assertLess(receive(x,damage_type="MAGICAL",charged=True)["outcomes"][0]["damage_q32"],
                        receive(y,damage_type="MAGICAL",charged=True)["outcomes"][0]["damage_q32"])
        with self.assertRaisesRegex(ValueError,"持续期"):
            receive(x,frame=3000)

    def test_carnelian_live_crossbows_read_the_skill_mode_and_module_defense(self):
        import json
        from copy import deepcopy
        from arkengine.caster_stage import run_caster_stage

        class CrossbowTables(PinnedTables):
            def read(self, relative):
                table = super().read(relative)
                if relative == "levels/enemydata/enemy_database.json":
                    table = deepcopy(table)
                    enemy = next(r for r in table["enemies"] if r["Key"] == "enemy_1003_ncbow")
                    data = enemy["Value"][0]["enemyData"]["attributes"]
                    data["atk"]["m_value"], data["maxHp"]["m_value"] = 960, 18000
                if relative == "levels/obt/main/level_main_01-09.json":
                    table = deepcopy(table)
                    table["enemyDbRefs"].append(dict(useDb=True,id="enemy_1003_ncbow",level=0,overwrittenData=None))
                    actions = table["waves"][0]["fragments"][0]["actions"]
                    actions[0]["key"] = "enemy_1003_ncbow"
                    for action in actions[1:]:
                        action["preDelay"] += 100
                return table

        example = Path(__file__).resolve().parents[1]/"examples/1-9-carnelian-s1-x.json"
        request = json.loads(example.read_bytes())
        request["end_frame"] = 835
        tables = CrossbowTables()
        for module, damage, defense in (("X", 186, 774), ("Y", 368, 592)):
            request["squad"][0]["module"] = module
            result = run_caster_stage(tables, request)
            hits = [e for e in result["events"] if e["kind"] == "crossbow_hit"]
            # The enemy's three-frame target-search clock already runs before deployment.
            self.assertEqual([e["frame"] for e in hits], [470, 542, 613, 691, 762, 832])
            self.assertEqual((hits[-1]["damage_q32"],hits[-1]["defense_q32"]), (damage*ONE,defense*ONE))
            self.assertEqual(result["owner_hp_q32"], hits[-1]["hp_after_q32"])

    def test_carnelian_native_wave_keeps_each_receivers_marks_and_real_ramp(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-carnelian-s3-y.json"
        request=json.loads(sample.read_text(encoding="utf8"))
        r=run_caster_stage(self.tables,request)
        first,second=[e for e in r["events"] if e["kind"]=="area_arts_damage"]
        a,b="w0-f1-a0-n0","w0-f1-a0-n1"
        self.assertEqual((r["through_frame"],r["remaining_life"],first["frame"],second["frame"]),(1553,1,1488,1548))
        self.assertEqual([first["hits"][a]["marks_after"],second["hits"][a]["marks_after"],second["hits"][b]["marks_after"]],[1,2,1])
        self.assertEqual((first["ramp"],second["ramp"]),({"last_update_ticks":1,"bonus_q32":0},{"last_update_ticks":60,"bonus_q32":1182546514}))
        self.assertEqual(second["hits"][a]["damage_q32"],8575705005190)
        request["actions"][1]["frame"]-=1
        pre=run_caster_stage(self.tables,request)
        self.assertFalse(pre["charged"])
        self.assertTrue(all("marks_after" not in v for e in pre["events"] if e["kind"]=="area_arts_damage" for v in e["hits"].values()))

    def test_carnelian_wave_holds_armor_and_hp_through_two_casts(self):
        import json
        from arkengine.caster_stage import run_caster_stage
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-carnelian-s3-y.json"
        request=json.loads(sample.read_bytes())
        request.update(squad=[dict(operator="卡涅利安",skill=1,module="X")],end_frame=2295,hp_before_q32=500*ONE)
        request["clock"]["fragment_start_frame"]=1100
        deploy,press=request["actions"]
        request["actions"]=[deploy,dict(press,frame=785),dict(press,frame=2285)]
        result=run_caster_stage(self.tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",2295))
        casts=[e for e in result["events"] if e["kind"]=="skill_cast"]
        self.assertEqual([(e["frame"],e["charged"]) for e in casts],[(785,False),(2285,True)])
        end,=(e for e in result["events"] if e["kind"]=="mode_end")
        self.assertEqual((end["frame"],end["owner_hp"]["hp_after_q32"]),(1387,7228429959114))
        defenses={e["frame"]:e["profiles"] for e in result["events"] if e["kind"]=="owner_defenses"}
        self.assertEqual(defenses[1387],defenses[365])
        self.assertEqual(casts[1]["owner_hp"]["hp_after_q32"],19307595740160)

    def test_carnelian_growing_attack_reaches_full_ramp_before_mark_cleanup(self):
        import json
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.ranged_stage import ranged_enemy_stats
        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-carnelian-s3-y.json"
        request=json.loads(sample.read_bytes())
        request["clock"]["fragment_start_frame"]=1456
        request["end_frame"]=2116
        target="w0-f0-a1-n2"
        def tougher_receiver(*args):
            row=ranged_enemy_stats(*args)
            return dict(row,hp=30000) if row["id"]==target else row
        with patch("arkengine.continuous_ranged.ranged_enemy_stats",side_effect=tougher_receiver):
            result=run_caster_stage(self.tables,request)
        self.assertEqual((result["stop"],result["through_frame"]),("horizon",2116))
        last=[e for e in result["events"] if e["kind"]=="area_arts_damage"][-1]
        self.assertEqual((last["frame"],last["ramp"],last["hits"][target]["marks_after"]),
                         (2100,{"last_update_ticks":601,"bonus_q32":12025896755},1))
        cleanup,=(e for e in result["events"] if e["kind"]=="mode_end")
        self.assertEqual((cleanup["frame"],cleanup["cleared_marks"]),(2108,{target:1}))


if __name__=="__main__":
    unittest.main()
