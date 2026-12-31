import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_drone_chain_mystic import execute_caster_branch
from arkengine.opening_scene import PinnedTables


class BranchWindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def run_window(self,name,slot,module,**scene):
        event=dict(kind="first_skill_window",frame=0,end_frame=2500,rows=8,cols=8,
                   placement=dict(row=3,col=3,direction="RIGHT",spine_view="Front"),targets=[],press_frames=[])
        event.update(scene)
        return execute_caster_branch(self.tables,resolve_caster_loadout(self.tables,name,slot,module),event)

    def test_automatic_empty(self):
        for name,slot,module,ready,commit in [("维伊",1,"Y",391,395),("澄闪",2,"X",2101,2110)]:
            r=self.run_window(name,slot,module)
            self.assertEqual((ready,commit),(r["first_ready_frame"],next(e["frame"] for e in r["events"] if e["kind"]=="cast_commit")))
    def test_manual(self):
        r=self.run_window("荒芜拉普兰德",3,"X")
        self.assertEqual(("held_manual_skill",300,6),(r["status"],r["first_ready_frame"],r["events"][0]["own_team_initial_sp"]))
        r=self.run_window("荒芜拉普兰德",3,"X",press_frames=[600])
        self.assertEqual((600,601),tuple(e["frame"] for e in r["events"] if e["kind"] in ("cast_commit","active_buff_spell")))

    def test_storm(self):
        request=json.loads((ROOT/"examples/passenger-s3-storm.json").read_text(encoding="utf8"))
        c=resolve_caster_loadout(self.tables,**request["loadout"])
        r=execute_caster_branch(self.tables,c,request["events"][0])
        self.assertEqual([(901,1),(1801,2)],[(e["frame"],e["charges"]) for e in r["events"] if e["kind"]=="charge_available"])
        self.assertEqual(950,next(e["frame"] for e in r["events"] if e["kind"]=="rejected_manual_request"))
        self.assertEqual((30,[5,3]),(r["sp_after_cast"],r["storm_center"]))
        pulses=[e for e in r["events"] if e["kind"]=="storm_pulse"]
        self.assertEqual(list(range(1924,2030,15)),[p["frame"] for p in pulses])
        hits={x["target"]:x for x in pulses[0]["hits"]}
        self.assertGreater(hits["主靶"]["damage_q32"],hits["侧靶"]["damage_q32"])
        self.assertTrue(hits["主靶"]["marked"])
        self.assertFalse(hits["侧靶"]["marked"])
        self.assertEqual({"主靶":0,"侧靶":0},r["hp_q32"])
        first,second=request["events"][0]["targets"]
        tie=dict(request["events"][0],targets=[first,dict(second,hp=first["hp"])])
        self.assertEqual([6,3],execute_caster_branch(self.tables,c,tie)["storm_center"])

    def test_passenger_real_wave_storm(self):
        from arkengine.caster_stage import run_caster_stage
        req=json.loads((ROOT/"examples/1-9-passenger-s3-y.json").read_text(encoding="utf8"))
        r=run_caster_stage(self.tables,req)
        self.assertEqual(("1-9","horizon",1661),(r["stage"],r["status"],r["through_frame"]))
        self.assertEqual((631,31,0),(r["deployment"]["frame"],r["deployment"]["paid"],r["sp_after_cast"]))
        self.assertEqual(("enemy_1028_mocock",[3,5],3,0),(r["target_enemy"],r["storm_center"],r["remaining_life"],r["native_draws"]))
        pulses=[e for e in r["events"] if e["kind"] in ("empty_storm_pulse","storm_pulse")]
        self.assertEqual(list(range(1556,1662,15)),[e["frame"] for e in pulses])
        self.assertEqual((r["target"],8539327088589,0),
                         tuple(pulses[0]["hits"][0][k] for k in ("target","damage_q32","hp_q32")))
        self.assertTrue(all(e["kind"]=="empty_storm_pulse" for e in pulses[1:]))

    def test_passenger_storm_uses_hatred_to_break_a_current_hp_tie(self):
        from copy import deepcopy
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage

        req=json.loads((ROOT/"examples/1-9-passenger-s3-y.json").read_bytes())
        read_table=self.tables.read

        def two_equal_hp_targets(path):
            data=read_table(path)
            if path=="levels/obt/main/level_main_01-09.json":
                data=deepcopy(data)
                data["waves"][0]["fragments"][0]["actions"][3].update(count=2,interval=.2)
            return data

        with patch.object(self.tables,"read",side_effect=two_equal_hp_targets):
            result=run_caster_stage(self.tables,req)
        self.assertEqual(("horizon","w0-f0-a3-n0",[3,5]),
                         (result["status"],result["target"],result["storm_center"]))
        self.assertEqual({"w0-f0-a3-n0","w0-f0-a3-n1"},
                         {r["target"] for e in result["events"] if e["kind"]=="storm_pulse" for r in e["hits"]})

    def test_passenger_single_storm_updates_the_surviving_receivers_route(self):
        from copy import deepcopy
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage

        request=json.loads((ROOT/"examples/1-9-passenger-s3-y.json").read_bytes())
        original=self.tables.read

        def tougher_receiver(path):
            data=original(path)
            if path!="levels/enemydata/enemy_database.json":
                return data
            data=deepcopy(data)
            receiver=next(row for row in data["enemies"] if row["Key"]=="enemy_1028_mocock")
            receiver["Value"][0]["enemyData"]["attributes"]["maxHp"]["m_value"]=6200
            return data

        with patch.object(self.tables,"read",side_effect=tougher_receiver):
            result=run_caster_stage(self.tables,request)
        self.assertEqual((result["status"],result["through_frame"]),("horizon",1661))
        zone,=result["storms"]
        self.assertEqual((zone["frame"],zone["center"]),(1541,[3,5]))
        pulses=[(e["frame"],e["hits"][0]["hp_q32"]) for e in result["events"] if e["kind"]=="storm_pulse"]
        self.assertEqual(pulses,[(1556,18089470146611),(1571,9550143058022),(1586,1010815969433),(1601,0)])

    def test_passenger_storm_reads_root_tile_at_release(self):
        from arkengine.caster_stage import run_caster_stage

        req=json.loads((ROOT/"examples/1-9-passenger-s3-y.json").read_bytes())
        for button,release,col in ((1535,1544,5),(1537,1546,6)):
            req["actions"][1]["frame"]=button
            result=run_caster_stage(self.tables,req)
            self.assertEqual(("w0-f0-a3-n0",[3,col]),(result["target"],result["storm_center"]))
            launch,=(e for e in result["events"] if e["kind"]=="projectile_release")
            self.assertEqual(launch["frame"],release)
            self.assertTrue(any(e["kind"]=="storm_pulse" for e in result["events"]))

    def test_passenger_two_overlapping_storms_share_receiver_and_withdrawal(self):
        from copy import deepcopy
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage

        req = json.loads((ROOT/"examples/1-9-passenger-s3-y.json").read_bytes())
        req["clock"]["fragment_start_frame"] = 950
        req["actions"][1]["frame"] = 2482
        req["actions"].append(dict(req["actions"][1], frame=2520))
        req["end_frame"] = 2560
        read_table = self.tables.read
        enemy_key = "enemy_1028_mocock"

        def durable_receiver(path):
            data = read_table(path)
            if path != "levels/enemydata/enemy_database.json":
                return data
            enemy = deepcopy(next(row for row in data["enemies"] if row["Key"]==enemy_key))
            lv0 = next(row for row in enemy["Value"] if row["level"]==0)
            lv0["enemyData"]["attributes"]["maxHp"]["m_value"] = 6200
            return dict(data, enemies=[enemy if row["Key"]==enemy_key else row for row in data["enemies"]])

        with patch.object(self.tables, "read", side_effect=durable_receiver):
            baseline = run_caster_stage(self.tables, req)
            req["actions"].append(dict(operator_id="char_472_pasngr", kind="withdraw", frame=2544, phase="after_tick"))
            withdrawn = run_caster_stage(self.tables, req)
            for action in req["actions"]:
                if action.get("kind") == "skill":
                    action["when"] = dict(start=action["frame"], delay=0,
                                          all=[dict(type="sp_ready",actor="char_472_pasngr")])
            conditional = run_caster_stage(self.tables, req)
        self.assertEqual(baseline["through_frame"],2560)
        self.assertEqual([(z["frame"],z["center"]) for z in baseline["storms"]], [(2491,[3,5]),(2529,[3,6])])
        hits = [(e["frame"],e["zone"],hit["target"],hit["hp_q32"],hit["marked"])
                for e in baseline["events"] if e["kind"]=="storm_pulse" for hit in e["hits"]]
        self.assertEqual(hits[-2:], [(2536,1,"w0-f0-a3-n0",1010815969433,True),
                                     (2544,2,"w0-f0-a3-n0",0,True)])
        withdraw, = [e for e in withdrawn["events"] if e["kind"]=="withdraw"]
        self.assertEqual((withdraw["frame"],withdraw["cancelled_zones"]), (2544,[1,2]))
        self.assertFalse(any(e["kind"].endswith("storm_pulse") and e["frame"]>2544 for e in withdrawn["events"]))
        self.assertEqual(withdrawn["through_frame"], 2560)
        for report in (withdrawn, conditional):
            self.assertEqual([e["cancelled_zones"] for e in report["events"] if e["kind"]=="withdraw"], [[1,2]])
        def signature(r):
            return [(e["kind"],e["frame"],e.get("zone"),e.get("hits"),e.get("last_slow_move_tick"))
                    for e in r["events"] if e["kind"].endswith("storm_pulse") or e["kind"]=="storm_sluggish_detached"]
        self.assertEqual(signature(withdrawn), signature(conditional))
        self.assertEqual(withdrawn["remaining_hp_q32"], conditional["remaining_hp_q32"])

    def test_attached_drone_clock(self):
        for name,slot,module,key,count,second in [("澄闪",3,"X","gdglow",3,139),("荒芜拉普兰德",2,"X","whitw2",4,135)]:
            scene=dict(kind="attached_drone_battle",frame=100,end_frame=220,seed=1129,talent_stage=0,
                       targets=[dict(id="目标",hp=1800,res=0,character_type=False)],
                       drones=[dict(id=f"d{i}",projectile=f"projectile_chr_{key}_funnel_s{slot}_{i+1}",
                                    target="目标",first_reached_tick=100+i) for i in range(count)])
            r=self.run_window(name,slot,module,**scene)
            self.assertEqual("all_targets_defeated",r["status"])
            self.assertEqual([.35]*count,[e["attack_scale"] for e in r["events"][:count]])
            self.assertEqual((second,.5),(r["events"][count]["frame"],r["events"][count]["attack_scale"]))

    def test_goldenglow_stage_dispatches_and_reuses_funnels(self):
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.continuous_ranged import ranged_enemy_stats

        scene = json.loads((ROOT / "examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        uid = "char_377_gdglow"

        def run(slot, press, end):
            return run_caster_stage(self.tables, dict(scene, end_frame=end, battle_random_seed=17,
                squad=[dict(operator=uid,skill=slot,module="X")],
                actions=[dict(scene["actions"][0],operator_id=uid),
                         dict(scene["actions"][1],operator_id=uid,frame=press)]))["events"]

        s1 = run(1,760,1580)
        self.assertEqual([e["funnel_count"] for e in s1 if e["kind"]=="skill_mode"], [2])
        self.assertEqual([e["frame"] for e in s1 if e["kind"]=="restore_default_mode"], [1512])
        self.assertEqual(next(e["frame"] for e in s1 if e["kind"]=="ordinary_funnel_hit"),1532)

        def durable(*args, **kwargs):
            return dict(ranged_enemy_stats(*args, **kwargs), hp=50000)

        with patch("arkengine.continuous_ranged.ranged_enemy_stats",side_effect=durable):
            s3 = run(3,1150,1550)
        released = [e for e in s3 if e["kind"]=="drone_release"]
        self.assertEqual([e["frame"] for e in released[:3]],[1152]*3)
        self.assertEqual([(e["frame"],e["scale"]) for e in s3 if e["kind"]=="drone_hit"][:6],
                         [(1153,.35)]*3+[(1192,.5)]*3)
        boom = next(e for e in s3 if e["kind"]=="drone_explosion_emitted")
        self.assertEqual((boom["frame"],boom["stop"],boom["rearm"]),(1387,1397,1424))
        rejoined = next(e for e in released[3:] if e["unit"]==boom["unit"])
        self.assertGreaterEqual(rejoined["frame"],boom["rearm"])

    def test_veen_bolt_and_dot(self):
        enemy=dict(id="新靶",row=3,col=5,radius=.1,route_remaining=2,hp=2700,res=0,
                   has_veen_dot=False,hit_mount=[5,3,0])
        ignored=dict(enemy,id="带标记",route_remaining=1,has_veen_dot=True)
        r=self.run_window("维伊",2,"Y",kind="veen_bolt_battle",frame=100,end_frame=350,origin=[3,3,0],
                          targets=[ignored,enemy],has_merged_attack_buff=False,s2_stacks=2)
        self.assertEqual(("target_defeated",0,256),(r["status"],r["hp_q32"],r["through_frame"]))
        self.assertEqual([136,166,196,226,256],[e["frame"] for e in r["events"] if e["kind"]=="warfare_dot"])
        self.assertTrue(all(e["target"]=="新靶" for e in r["events"]))
        self.assertEqual(3,r["events"][0]["s2_stacks"])

    def test_explosion_child_uses_stop_time_and_live_circle(self):
        enemies=[dict(id=k,row=3,col=col,radius=.1,hp=6000,res=0)
                 for k,col in (("主靶",5),("邻靶",6),("远靶",7))]
        scene=dict(kind="attached_drone_battle",frame=100,end_frame=140,seed=125,targets=enemies,
                   drones=[dict(id=f"d{i}",projectile=f"projectile_chr_gdglow_funnel_s3_{i+1}",
                                target="主靶",first_reached_tick=100) for i in range(3)])
        r=self.run_window("澄闪",3,"X",**scene)
        self.assertEqual("requires_drone_return_and_next_acquisition",r["status"])
        self.assertEqual([(100,"explosion_projectile_emitted"),(101,"explosion_projectile_reach"),
                          (110,"explosion_projectile_stop_hit")],
                         [(e["frame"],e["kind"]) for e in r["events"] if e["kind"].startswith("explosion")])
        explosion=r["events"][-1]
        self.assertEqual(["主靶","邻靶"],[p["target"] for p in explosion["hits"]])
        self.assertEqual(.5,explosion["sluggish_seconds"])
        self.assertEqual(6000<<32,r["hp_q32"]["远靶"])
        self.assertGreater(r["hp_q32"]["邻靶"],r["hp_q32"]["主靶"])

    def test_native_drone_prd_changes_after_cursor(self):
        from arkengine.battle_random import BattleRandom
        req=json.loads((ROOT/"examples/goldenglow-s3-drone-clock.json").read_text(encoding="utf8"))
        c=resolve_caster_loadout(self.tables,**req["loadout"])
        ev=req["events"][0]
        del ev["seed"]
        ev.update(native_seed=17,end_frame=100)
        for skip in (0,28,90):
            random=BattleRandom(17)
            for _ in range(skip):
                random.next_double()
            expected=["explosion_projectile_emitted" if random.dice(.015) else "drone_hit" for _ in range(3)]
            r=execute_caster_branch(self.tables,c,dict(ev,native_prior_draws=skip))
            self.assertEqual((expected,skip+3),([e["kind"] for e in r["events"]],r["native_draws"]))

    def test_wolves_from_deployment_and_seeded_reacquisition(self):
        req=json.loads((ROOT/"examples/lappland-s3-wolf-sortie.json").read_text(encoding="utf8"))
        card=resolve_caster_loadout(self.tables,**req["loadout"])
        ev=req["events"][0]
        for prior,final in [(0,415),(3,408)]:
            r=execute_caster_branch(self.tables,card,dict(ev,native_prior_draws=prior))
            self.assertEqual(("all_targets_defeated",final,prior+2),(r["status"],r["through_frame"],r["native_draws"]))
            self.assertEqual({"甲":0,"乙":0},r["hp_q32"])
            self.assertEqual([(367,"PHYSICS"),(405,"PHYSICS")],[(e["frame"],e["phase"]) for e in r["events"] if e["kind"]=="wolf_aura_contact"])
            self.assertEqual([368,397,406],[e["frame"] for e in r["events"] if e["kind"]=="wolf_aura_hit"])
            self.assertEqual([(377,"甲"),(final,"乙")],[(e["frame"],e["target"]) for e in r["events"] if e["kind"]=="wolf_attached_hit"])
            self.assertEqual([345]*3+[405]*3,[e["frame"] for e in r["events"] if e["kind"]=="wolf_acquired"])
            self.assertEqual([397],[e["frame"] for e in r["events"] if e["kind"]=="wolf_lost_attached_target"])
        held=execute_caster_branch(self.tables,card,dict(ev,press_frames=[]))
        self.assertEqual("held_manual_skill",held["status"])
        from math import hypot
        later_target = dict(ev["targets"][1],spawn=500)
        orbit = execute_caster_branch(self.tables,card,dict(ev,targets=[ev["targets"][0],later_target],
                                      trace_positions=True,end_frame=445))
        loss, = (e for e in orbit["events"] if e["kind"]=="wolf_lost_attached_target")
        hovering = [e for e in orbit["events"] if e["kind"]=="wolf_entered_hover" and e["frame"]==397]
        self.assertEqual((loss["frame"],loss["wolf"],loss["native_draws"]),(397,0,2))
        self.assertEqual([e["wolf"] for e in hovering],[0,1,2])
        paths = {e["frame"]:e["positions"] for e in orbit["positions"]}
        distance = lambda f: hypot(*(p-q for p,q in zip(paths[f][0],loss["position"])))
        self.assertLess(distance(400),.15)
        self.assertAlmostEqual(distance(440),.9,places=3)
        empty=execute_caster_branch(self.tables,card,dict(ev,targets=[]))
        self.assertEqual([345]*3,[e["frame"] for e in empty["events"] if e["kind"]=="wolf_entered_hover"])
        self.assertEqual(0,empty["native_draws"])
        later=execute_caster_branch(self.tables,card,dict(ev,targets=[],press_frames=[900],end_frame=1500))
        self.assertEqual([(1441,3)],[(e["frame"],e["wolf"]) for e in later["events"] if e["kind"]=="release_extra_cruise_wolf"])
        frightened=execute_caster_branch(self.tables,card,dict(ev,targets=[dict(ev["targets"][0],character_type=False)]))
        self.assertEqual(("requires_enemy_fear_route_and_random_stream",376),(frightened["status"],frightened["through_frame"]))

    def test_four_wolves_lose_attached_target_in_the_same_frame(self):
        from math import hypot

        request=json.loads((ROOT/"examples/lappland-s3-wolf-sortie.json").read_text(encoding="utf8"))
        card=resolve_caster_loadout(self.tables,**request["loadout"])
        scene=request["events"][0]
        primary,later=scene["targets"]
        for press,hp,death in [(1450,6500,1607),(1250,17000,1527)]:
            with self.subTest(press=press):
                result=execute_caster_branch(self.tables,card,dict(scene,press_frames=[press],end_frame=death+45,
                    targets=[dict(primary,spawn=press-1,hp=hp),dict(later,spawn=2000)],trace_positions=True))
                release,=(e for e in result["events"] if e["kind"]=="release_cruise_wolves")
                extra=[e for e in result["events"] if e["kind"]=="release_extra_cruise_wolf"]
                self.assertEqual(press+5,release["frame"])
                if press==1450:
                    self.assertEqual([(4.5,5.0),(4.0,5.5),(3.5,5.0),(4.0,4.5)],release["positions"])
                    self.assertEqual([],extra)
                else:
                    self.assertEqual(3,len(release["positions"]))
                    self.assertEqual([(1441,3,(4.5,5.0))],[(e["frame"],e["wolf"],e["position"]) for e in extra])
                losses=[e for e in result["events"] if e["kind"]=="wolf_lost_attached_target"]
                self.assertEqual([(death,i,2*(i+1)) for i in range(4)],
                                 [(e["frame"],e["wolf"],e["native_draws"]) for e in losses])
                self.assertEqual(4,len({e["position"] for e in losses}))
                self.assertEqual(list(range(4)),[e["wolf"] for e in result["events"]
                                 if e["kind"]=="wolf_entered_hover" and e["frame"]==death])
                positions={e["frame"]:e["positions"] for e in result["positions"]}
                for i,loss in enumerate(losses):
                    for frame,distance in [(death+3,.15),(death+43,.9)]:
                        separation=hypot(*(p-q for p,q in zip(positions[frame][i],loss["position"])))
                        if frame==death+3:
                            self.assertLess(separation,distance)
                        else:
                            self.assertAlmostEqual(separation,distance,places=3)

    def test_veen_three_target_bounce(self):
        req=json.loads((ROOT/"examples/veen-s3-bounce.json").read_text(encoding="utf8"))
        c=resolve_caster_loadout(self.tables,**req["loadout"])
        ev=req["events"][0]
        r=execute_caster_branch(self.tables,c,ev)
        self.assertEqual(("volley_and_dots_finished",25,291),(r["status"],r["ammo_after"],r["through_frame"]))
        self.assertEqual([(106,"甲",1),(123,"乙",1.65),(140,"丙",1.65)],
                         [(e["frame"],e["target"],e["attack_scale"]) for e in r["events"] if e["kind"].endswith("_hit")])
        self.assertEqual(15,sum(e["kind"]=="warfare_dot" for e in r["events"]))
        e=execute_caster_branch(self.tables,c,dict(ev,energy_units=0))
        self.assertEqual(27,e["ammo_after"])
        self.assertFalse(any(row["kind"]=="bounce_hit" for row in e["events"]))
        e=execute_caster_branch(self.tables,c,dict(ev,energy_units=5,targets=[dict(ev["targets"][0],hp=20000)]))
        self.assertEqual([(119,2),(132,3),(145,4),(158,4),(171,4)],
                         [(row["frame"],row["stacks"]) for row in e["events"] if row["kind"]=="warfare_stack_refreshed"])
        self.assertEqual([(136,3),(166,4),(196,4),(226,4),(256,4),(286,4),(316,4)],
                         [(row["frame"],row["stacks"]) for row in e["events"] if row["kind"]=="warfare_dot"])
        self.assertEqual(322,e["through_frame"])

    def test_wolf_fear_tracks_movement_and_draws_only_when_reached(self):
        req=json.loads((ROOT/"examples/lappland-s3-fear-corridor.json").read_text(encoding="utf8"))
        card=resolve_caster_loadout(self.tables,**req["loadout"])
        event=req["events"][0]
        enemy=event["targets"][0]["id"]
        for end,draws in ((375,(0,0)),(376,(1,2)),(410,(1,2)),(415,(3,6))):
            result=execute_caster_branch(self.tables,card,dict(event,end_frame=end))
            self.assertEqual(draws,(result["native_draws"],result["map_draws"]),end)
        result=execute_caster_branch(self.tables,card,event)
        picks=[e for e in result["events"] if e["kind"]=="fear_checkpoint"]
        self.assertEqual([(376,(5,12)),(414,(5,12)),(414,(5,11))],
                         [(e["frame"],tuple(e["destination"])) for e in picks])
        self.assertEqual(("all_targets_defeated",457,0),(result["status"],result["through_frame"],result["hp_q32"][enemy]))
        pos={e["frame"]:e["targets"][enemy] for e in result["positions"]}
        self.assertEqual((5.,9.),tuple(pos[376]))
        self.assertAlmostEqual(9.00330,pos[377][1],places=5)
        self.assertAlmostEqual(9.39040,pos[410][1],places=5)
        dispel=dict(target=enemy,frame=380,phase="after_enemy_objects",buff_id="wolf-0-376")
        result=execute_caster_branch(self.tables,card,dict(event,end_frame=410,fear_removals=[dispel]))
        self.assertEqual((1,2),(result["native_draws"],result["map_draws"]))
        self.assertEqual([380],[e["frame"] for e in result["events"] if e["kind"]=="fear_removed"])
        self.assertAlmostEqual(9.04990,result["target_positions"][enemy][1],places=5)
        resistant=dict(event["targets"][0],status_resistance=True,one_minus_status_resistance=.5,fear_resistance=.3)
        result=execute_caster_branch(self.tables,card,dict(event,targets=[resistant]))
        self.assertEqual([408,446,446],[e["frame"] for e in result["events"] if e["kind"]=="fear_removed"])

    def test_shared_battle_and_map_streams_continue_between_callbacks(self):
        from arkengine.battle_random import BattleRandom
        from arkengine.caster_model import run_caster
        req=json.loads((ROOT/"examples/lappland-s3-fear-corridor.json").read_text(encoding="utf8"))
        event=req["events"][0]
        req["battle_random_seed"]=event.pop("native_seed")
        req["map_random_seed"]=event["fear_terrain"].pop("map_seed")
        event["end_frame"]=415
        result=run_caster(self.tables,req)
        self.assertEqual(([0,3],[0,6]),(result["events"][0]["stream_draws"],result["events"][0]["map_stream_draws"]))
        stream,map_stream=BattleRandom(17),BattleRandom(29)
        stream.value()
        map_stream.value()
        card=resolve_caster_loadout(self.tables,**req["loadout"])
        r=execute_caster_branch(self.tables,card,dict(event,end_frame=376),stream=stream,map_stream=map_stream)
        self.assertEqual((2,3),(stream.draws,map_stream.draws))
        self.assertEqual((5,12),tuple(next(e["destination"] for e in r["events"] if e["kind"]=="fear_checkpoint")))
        g=json.loads((ROOT/"examples/goldenglow-s3-drone-clock.json").read_text(encoding="utf8"))
        probe=g["events"][0]
        probe.pop("seed")
        card=resolve_caster_loadout(self.tables,**g["loadout"])
        r=execute_caster_branch(self.tables,card,dict(probe,end_frame=100),stream=stream)
        self.assertEqual(("shared_battle_random",5),(r["rng_mode"],stream.draws))

    def test_native_random_selector_and_weighted_selector_have_distinct_draw_counts(self):
        from arkengine.battle_random import BattleRandom
        stream=BattleRandom(17)
        enemies=[dict(id="甲",moving=False),dict(id="乙",moving=False),dict(id="丙",moving=True)]
        for slot,expected in ((1,"乙"),(2,"丙")):
            card=resolve_caster_loadout(self.tables,"荒芜拉普兰德",slot,"X")
            r=execute_caster_branch(self.tables,card,dict(frame=0,kind="drone_lock",targets=enemies,talent_stage=0),stream=stream)
            self.assertEqual(expected,r["result"]["target"])
            self.assertEqual(slot*3,stream.draws)
        card=resolve_caster_loadout(self.tables,"异客",3,"Y")
        for pool,expected in ((enemies,"甲"),(enemies[:1],"甲"),([],None)):
            r=execute_caster_branch(self.tables,card,dict(frame=0,kind="storm_strike",targets=pool),stream=stream)
            self.assertEqual(expected,r["result"]["target"])
            self.assertEqual(7,stream.draws)
        battle=json.loads((ROOT/"examples/passenger-s3-storm.json").read_text(encoding="utf8"))
        e=battle["events"][0]
        del e["seed"]
        stream=BattleRandom(17)
        r=execute_caster_branch(self.tables,card,e,stream=stream)
        self.assertEqual(5,stream.draws)
        self.assertEqual(["侧靶","主靶","主靶","侧靶"]+["主靶"]*4,
                         [p["hits"][0]["target"] for p in r["events"] if p["kind"]=="storm_pulse"])


if __name__=="__main__":
    unittest.main()
