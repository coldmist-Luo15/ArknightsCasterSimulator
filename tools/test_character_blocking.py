import json
from pathlib import Path
import unittest
from unittest.mock import patch

from arkengine.blocking import CharacterBlocking, StationaryBlockSearch, block_distance_squared, character_block_destination
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event, run_caster
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.ranged_stage import ranged_enemy_stats


class BlockingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def test_uses_centres_and_volume(self):
        blocks=CharacterBlocking((0,0),2)
        enemy=dict(id="a",blocked_elsewhere=False,position=(.5,.5),alive=True,has_combat=True,block_free=False,
                   motion_mode="WALK",side=2,special_condition_passed=True,base_volume=1,volume_addition=1)
        self.assertEqual(block_distance_squared((0,0),enemy["position"]),.5)
        self.assertEqual(blocks.check(enemy),"outside_block_radius")
        enemy["position"]=(.5,0)
        self.assertEqual(blocks.check(dict(enemy,motion_mode="FLY")),"motion_mode")
        self.assertEqual(blocks.check(dict(enemy,side=1)),"block_side_mask")
        self.assertEqual(blocks.register(enemy)["remaining"],0)
        self.assertEqual(blocks.check(dict(enemy,id="b")),"insufficient_capacity")
        self.assertEqual(blocks.release("a")["used"],0)

    def test_search_skips_disappeared_enemies_until_reentry(self):
        spec=dict(position=(0,0),capacity=1,mode="WALK",first_search_frame=0)
        row=dict(id="a",prefab="enemy_1006_shield",row=0,col=0,motion_mode="WALK",instance_uid=5)
        cursor=StationaryBlockSearch(self.tables,spec,[row])
        enemies={"a":dict(blocked=False)}
        log=[]
        for frame in range(6):
            positions={"a":None} if frame<3 else {}
            cursor.update(frame,enemies,{"a":ONE},log,positions=positions)
            self.assertFalse(enemies["a"]["blocked"])
        cursor.update(6,enemies,{"a":ONE},log,positions={"a":(.3,0)})
        self.assertTrue(enemies["a"]["blocked"])
        self.assertEqual([(e["kind"],e["frame"],e["origin"]) for e in log],[("register_block",6,(.3,0))])

    def test_same_weight_uses_native_instance_uid(self):
        # Distinct distances within the same 0.001 square-distance bucket.
        spec=dict(position=(0,0),capacity=1,mode="WALK",first_search_frame=0)
        rows=[dict(id=key,prefab="enemy_1006_shield",row=0,col=col,motion_mode="WALK",instance_uid=uid)
              for key,col,uid in [("a",.2501,8),("b",.2503,3),("c",.6,1)]]
        cursor=StationaryBlockSearch(self.tables,spec,rows)
        enemy={r["id"]:dict(blocked=False) for r in rows}
        hp=dict.fromkeys(enemy,100)
        log=[]
        cursor.update(0,enemy,hp,log)
        self.assertEqual(list(cursor.manager.blocked),["b"])
        hp["b"]=0
        cursor.update(3,enemy,hp,log)
        self.assertEqual([(r["kind"],r["frame"],r["target"]) for r in log],
                         [("register_block",0,"b"),("release_block",1,"b"),("register_block",3,"a")])

    def test_rereads_blocking_at_projectile_impact(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/harmonie-blocking.json").read_bytes())
        result=run_caster(self.tables,request)["events"][0]["result"]
        self.assertEqual(result["through_frame"],374)
        log=result["events"]
        self.assertEqual([(x["frame"],x["target"]) for x in log if x["kind"]=="release_block"],[(310,"前靶")])
        damage={x["frame"]:x["damage_q32"]/(1<<32) for x in log if x["kind"]=="projectile_hit"}
        self.assertAlmostEqual(damage[58],1877.5,places=4)
        self.assertAlmostEqual(damage[317],751,places=4)

    def test_crowd_uses_registered_destination_before_tween_finishes(self):
        rows=[dict(id=key,prefab="enemy_1006_shield",row=2,col=col,motion_mode="WALK",instance_uid=i)
              for i,(key,col) in enumerate([("a",3.2),("b",3.3)])]
        cursor=StationaryBlockSearch(self.tables,dict(position=(2,3),capacity=2,mode="WALK",first_search_frame=2),rows)
        enemies={r["id"]:dict(blocked=False) for r in rows}
        health=dict.fromkeys(enemies,100)
        log=[]
        for frame in range(3):
            cursor.update(frame,enemies,health,log)
        first,second=log
        self.assertEqual(first["destination"],(2.,3.5))
        self.assertEqual(second["destination"],character_block_destination((2,3),(2,3.3),[(2.,3.5)]))
        self.assertLess(second["destination"][0],2.)
        self.assertEqual(enemies["a"]["position"],(2,3.2))
        cursor.update(3,enemies,health,log)
        self.assertAlmostEqual(enemies["a"]["position"][1],3.25,places=5)
        cursor.update(9,enemies,health,log)
        self.assertEqual(enemies["a"]["position"],first["destination"])
        self.assertEqual(enemies["b"]["position"],second["destination"])

    def test_s2_water_and_each_projectile_use_the_same_receiver(self):
        card=resolve_caster_loadout(self.tables,"和弦",2,"X")
        base=dict(prefab="enemy_1006_shield",motion_mode="WALK",row=2,radius=.18,res=0,hp=30000)
        event=dict(kind="stationary_battle",entry="water_attach",frame=100,end_frame=195,rows=5,cols=7,stored=4,
                   placement=dict(row=2,col=1,direction="RIGHT",spine_view="Front",z=-.2),
                   targets=[dict(base,id="blocked",col=3.25,route_remaining=1),
                            dict(base,id="unblocked",col=4,route_remaining=0)])
        for withdraw,held_count in ((None,5),(127,0),(130,2)):
            with self.subTest(withdraw=withdraw):
                blocker=dict(position=[2,3],capacity=1,mode="WALK",first_search_frame=100,withdraw_frame=withdraw)
                result=execute_caster_event(self.tables,card,dict(event,blocker=blocker))
                events=result["events"]
                self.assertEqual((result["status"],result["cycle_ticks"]),("horizon",55))
                volley=[e for e in events if e["kind"]=="projectile_release" and e["frame"]==122]
                self.assertEqual([e["mount"] for e in volley],[2,5,6,8,9])
                self.assertTrue(all(e["blocked"] and e["target"]=="blocked" for e in volley))
                first_hits=[e for e in events if e["kind"]=="projectile_hit" and e["frame"]<=131]
                self.assertEqual([e["frame"] for e in first_hits],[127,129,130,131,131])
                for i,hit in enumerate(first_hits):
                    self.assertEqual(hit["blocked"],i<held_count)
                    self.assertAlmostEqual(hit["damage_q32"]/ONE,1877.5 if i<held_count else 1502,places=4)
                overlap=[e for e in events if e["frame"]==130 and e["target"]=="blocked" and "damage_q32" in e]
                self.assertEqual([e["kind"] for e in overlap],["water_damage","projectile_hit"])
                self.assertAlmostEqual(overlap[0]["damage_q32"]/ONE,250,places=4)
                self.assertEqual(overlap[0]["hp_after_q32"]-overlap[1]["hp_after_q32"],overlap[1]["damage_q32"])
                self.assertFalse(any(e["kind"]=="projectile_hit" and e["target"]=="unblocked" for e in events))
                self.assertTrue(any(e["kind"]=="water_damage" and e["target"]=="unblocked" for e in events))
                self.assertEqual(result["stored"],int(withdraw is not None))

    def test_s2_walking_wave_retains_inflight_target_on_release(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-harmonie-s2-x.json").read_bytes())
        target="w0-f0-a0-n0"

        def durable_wave(*args,**kwargs):
            stats=ranged_enemy_stats(*args,**kwargs)
            return dict(stats,hp=16000) if stats["id"]==target else stats

        for withdraw in (None,1660,1672):
            with self.subTest(withdraw=withdraw), patch("arkengine.continuous_ranged.ranged_enemy_stats",side_effect=durable_wave):
                self.tables.begin_scene()
                blocker=dict(position=[1,4],capacity=1,mode="WALK",first_search_frame=1646,withdraw_frame=withdraw)
                through=1810 if withdraw is not None else request["end_frame"]
                result=run_caster_stage(self.tables,dict(request,blocker=blocker,end_frame=through))
                log=[e for e in result["events"] if e.get("target")==target]
                registered,=[e for e in log if e["kind"]=="register_block"]
                self.assertEqual(registered["frame"],1646)
                self.assertEqual([e["frame"] for e in log if e["kind"]=="projectile_release"][:5],[1667]*5)
                same_frame=[e for e in log if e["frame"]==1672 and e["kind"]=="projectile_hit"]
                self.assertEqual([e["mount"] for e in same_frame],[2,8,9])
                self.assertTrue(all(e["blocked"]==(withdraw is None) for e in same_frame))
                self.assertAlmostEqual(same_frame[-1]["hp_q32"]/ONE,9867.5 if withdraw is None else 10994,places=3)
                if withdraw is not None:
                    self.assertEqual((result["stop"],result["through_frame"]),("horizon",1810))
                    resume,=[e for e in log if e["kind"]=="released_enemy_resume_move"]
                    self.assertEqual((resume["frame"],resume["first_move_frame"]),(withdraw,max(1671,withdraw)+1))
                    self.assertEqual(same_frame[0]["position"]==resume["position"],withdraw==1672)
                    next_water=next(e for e in log if e["kind"]=="water_damage" and e["frame"]>1672)
                    self.assertLess(next_water["position"][1],resume["position"][1])

    def test_water_reselects_when_blocked_route_priority_changes(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-harmonie-s2-x.json").read_bytes())

        def durable_wave(*args,**kwargs):
            return dict(ranged_enemy_stats(*args,**kwargs),hp=50000)

        for search,winner in ((1700,"w0-f0-a0-n0"),(1750,"w0-f0-a0-n1")):
            with self.subTest(search=search),patch("arkengine.continuous_ranged.ranged_enemy_stats",side_effect=durable_wave):
                self.tables.begin_scene()
                blocker=dict(position=[1,3],capacity=3,mode="WALK",first_search_frame=search)
                result=run_caster_stage(self.tables,dict(request,end_frame=1890,blocker=blocker))
                priority=next(e for e in result["events"] if e["kind"]=="route_priority")
                self.assertEqual((priority["frame"],priority["target"]),(1864,winner))
                contenders=priority["rank_by_target"]
                self.assertEqual(len(contenders),2)
                release=next(e for e in result["events"] if e["kind"]=="projectile_release" and e["frame"]>priority["frame"])
                self.assertEqual(release["target"],winner)

    def test_water_mode_shares_partial_storage_recovers_and_restores_normal_shots(self):
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-harmonie-s2-x.json").read_bytes())
        deploy,button=request["actions"]
        self.tables.begin_scene()
        partial=run_caster_stage(self.tables,dict(request,end_frame=820,actions=[deploy,dict(button,frame=756)]))
        self.assertEqual([(e["frame"],e["stored"]) for e in partial["events"] if e["kind"]=="water_mode_start"],[(757,3)])
        self.assertEqual([(e["frame"],e["energy"]) for e in partial["events"] if e["kind"]=="stored"][-1],(776,4))

        self.tables.begin_scene()
        normal=run_caster_stage(self.tables,dict(request,end_frame=2590,clock=dict(request["clock"],fragment_start_frame=1700)))
        volley=[e for e in normal["events"] if e["kind"]=="projectile_release" and e["frame"]==2443]
        self.assertEqual([e["projectile"] for e in volley],["projectile_chr_hamoni"]+["projectile_chr_hamoni_ball"]*4)

        self.tables.begin_scene()
        repeated=run_caster_stage(self.tables,dict(request,end_frame=3350,clock=dict(request["clock"],fragment_start_frame=4000),
            actions=[deploy,button,dict(button,frame=3151),dict(button,frame=3152)]))
        self.assertEqual([(a["cast_frame"],a["sp_before"]) for a in repeated["casts"]],[(1350,30),(None,29),(3152,30)])
