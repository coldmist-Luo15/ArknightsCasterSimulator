"""V079 public stage entry, including mixed receivers and delayed projectiles."""
import json
from copy import deepcopy
from pathlib import Path
import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene


CEOBE="char_2013_cerber"
HEYAK="char_4027_heyak"
NIGHTM="char_164_nightm"
ROOT=Path(__file__).resolve().parents[1]


def request(uid,slot,module):
    scene=json.loads((ROOT/"examples/1-9-nightmare-s1-y.json").read_bytes())
    scene["squad"]=[dict(operator=uid,skill=slot,module=module,module_level=3)]
    place,_,button=scene["actions"]
    scene["actions"]=[dict(place,operator_id=uid)]
    scene.pop("incoming_hits")
    if (uid,slot) not in ((CEOBE,1),(NIGHTM,2)):
        scene["actions"].extend(dict(button,operator_id=uid,frame=f) for f in (1600,3500,5400))
    return scene


def events(result,kind):
    return [e for e in result["events"] if e["kind"]==kind]


class CasterLoadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def test_eight_loadouts_to_settlement(self):
        for uid,slot,modules,effect in ((CEOBE,1,"XY","root_applied"),(CEOBE,2,"XY","impact"),
                (HEYAK,3,"XY","tornado_hit"),(NIGHTM,1,"Y","heal_projectile_hit"),(NIGHTM,2,"Y","rupture_damage")):
            for module in modules:
                with self.subTest(operator=uid,skill=slot,module=module):
                    o=run_caster_stage(self.tables,request(uid,slot,module))
                    hits=events(o,effect)
                    if uid==CEOBE and slot==2:
                        hits=[h for h in hits if h["skill_attack"]]
                    self.assertTrue(hits)
                    self.assertLess(hits[0]["frame"],o["through_frame"])
                    self.assertEqual(o["stop"],"stage_victory_projected" if o["remaining_life"] else "stage_defeat")

    def test_new_deployment_can_trigger_again(self):
        for uid,slot,module,effect in ((CEOBE,1,"X","root_applied"),(HEYAK,3,"Y","tornado_hit"),(NIGHTM,2,"Y","rupture_apply")):
            with self.subTest(operator=uid):
                q=request(uid,slot,module)
                place,*buttons=q["actions"]
                q["clock"]["fragment_start_frame"]+=2700
                q["actions"]=[place,dict(kind="withdraw",operator_id=uid,frame=530),dict(place,frame=3200),
                              *[dict(b,frame=b["frame"]+2700) for b in buttons]]
                o=run_caster_stage(self.tables,q)
                self.assertEqual([e["frame"] for e in events(o,"deployed")],[500,3200])
                self.assertGreater(events(o,effect)[0]["frame"],3200)
                self.assertIn(o["stop"],("stage_victory_projected","stage_defeat"))

    def test_peel_and_main_hit_are_independent_receiver_packets(self):
        q=json.loads((ROOT/"examples/SK-3-ceobe-s1-x.json").read_bytes())
        q["end_frame"]=3930
        key="w0-f2-a2-n0"

        def impact(buffs):
            o=run_caster_stage(self.tables,dict(q,enemy_receiver_buffs=buffs))
            return next(e for e in events(o,"impact") if e["frame"]==3929 and e["target"]==key)

        base=impact([])
        shield=impact([dict(frame=3928,target=key,template="shield_magic",amount=500)])
        self.assertEqual(shield["peel"]["damage_q32"],0)
        self.assertEqual(shield["main"]["prevented_q32"],500*ONE-base["peel"]["damage_q32"])
        missed=impact([dict(frame=3928,target=key,template="evade_magic",prob=1)])
        self.assertEqual((missed["peel"]["damage_q32"],missed["main"]["damage_q32"],missed["root_seconds"]),(0,0,3))

    def test_two_heal_targets_and_dodge(self):
        scene=json.loads((ROOT/"examples/1-9-nightmare-s1-y.json").read_bytes())
        o=run_caster_stage(self.tables,scene)
        heals=events(o,"heal_projectile_hit")
        restored=[(e["frame"],e["restored_q32"]) for e in heals if e["target"]=="char_002_amiya" and e["restored_q32"]]
        self.assertTrue(all(e["displayed_heal_q32"]==768*ONE for e in heals))
        self.assertEqual(restored[:2],[(2398,768*ONE),(2444,232*ONE)])
        release=events(o,"heal_projectile_release")
        self.assertEqual({e["target"] for e in release if e["frame"]==release[0]["frame"]},{NIGHTM,"char_002_amiya"})
        dodge=events(o,"dodge")[0]
        self.assertTrue(any(e.get("damage_q32")==0 and e.get("holder")==NIGHTM and e["frame"]==dodge["frame"] for e in o["events"]))

    def test_blocker_and_deployment_snapshot(self):
        for module in "XY":
            q=request(CEOBE,1,module)
            q["squad"].append(dict(operator="芬",skill=1,module=None))
            q["actions"].append(dict(operator_id="char_123_fang",frame=1200,row=2,col=7,direction="RIGHT"))
            o=run_caster_stage(self.tables,q)
            self.assertTrue(events(o,"register_block"))
            self.assertTrue(events(o,"blocked_enemy_hit"))
            self.assertTrue(any(not e["blocked"] and e["skill_attack"] for e in events(o,"attack_start")))
            self.assertEqual(bool(events(o,"lone_talent_changed")),module=="X")

    def test_tornado_rotation_and_delayed_birth_after_withdrawal(self):
        for direction in ("UP","RIGHT","DOWN","LEFT"):
            q=request(HEYAK,3,"X")
            q["actions"][0]["direction"]=direction
            q["end_frame"]=3500
            o=run_caster_stage(self.tables,q)
            emitted=events(o,"tornado_emit")
            self.assertTrue(emitted)
            group=[e for e in emitted if e["volley"]==emitted[0]["volley"]]
            self.assertEqual(len(group),3)
            axes=list(zip(*(e["position"] for e in group)))
            self.assertEqual([len(set(a)) for a in axes],[1,3] if direction in ("UP","DOWN") else [3,1])
            frame=group[0]["frame"]
            q["actions"].append(dict(kind="withdraw",operator_id=HEYAK,frame=frame,phase="after_tick"))
            q["actions"].sort(key=lambda a:a["frame"])
            off=run_caster_stage(self.tables,q)
            completed=events(off,"tornado_hit")+events(off,"tornado_lifetime")
            self.assertEqual(sum(e["volley"]==group[0]["volley"] for e in completed),3)
            self.assertEqual(off["through_frame"],3500)

    def test_nightmare_chooses_flyer_first_in_a_mixed_wave(self):
        tables=PinnedTables()
        q=json.loads((ROOT/"examples/S3-6-hoolheyak-s3-x.json").read_bytes())
        q.update(squad=[dict(operator=NIGHTM,skill=2,module="Y")],actions=[dict(q["actions"][0],operator_id=NIGHTM)],end_frame=1700)
        q["clock"]["fragment_start_frame"]=1300
        stage=load_opening_scene(tables=tables,stage_id=q["stage_id"]).level
        actions=stage["waves"][0]["fragments"][0]["actions"]
        ground=dict(actions[0],count=1,interval=0,preDelay=0)
        route=stage["routes"][ground["routeIndex"]]
        route.update(startPosition=dict(row=1,col=3),checkpoints=[])
        flight=dict(deepcopy(route),motionMode="FLY")
        stage["routes"].append(flight)
        drone="enemy_1005_yokai"
        stage["enemyDbRefs"].append(dict(useDb=True,id=drone,level=0,overwrittenData=None))
        actions[:]=[ground.copy() for _ in range(5)]+[dict(ground,key=drone,routeIndex=len(stage["routes"])-1)]
        stage["waves"][0]["fragments"][1:]=[]
        stage["waves"][1:]=[]
        o=run_caster_stage(tables,q)
        marks=events(o,"rupture_apply")
        selected=[e["target"] for e in marks if e["frame"]==marks[0]["frame"]]
        self.assertEqual(selected[0],"w0-f0-a5-n0")
        self.assertIn("w0-f0-a0-n0",selected)
        self.assertLessEqual(len(selected),5)

    def test_rupture_refresh_keeps_original_source_and_rate(self):
        q=request(NIGHTM,2,"Y")
        q["end_frame"]=3000
        o=run_caster_stage(self.tables,q)
        first=events(o,"rupture_apply")[0]
        q["rupture_applications"]=[dict(frame=first["frame"]-1,target=first["target"],source="water_cannon",
                                         damage_per_tile=200,duration=3)]
        o=run_caster_stage(self.tables,q)
        refresh=events(o,"rupture_refresh")[0]
        self.assertEqual((refresh["source"],refresh["damage_per_tile"]),("water_cannon",200))
        hit=next(e for e in events(o,"rupture_damage") if e["target"]==first["target"])
        self.assertEqual(hit["damage_q32"],hit["distance_delta_q32"]*200)


if __name__=="__main__":
    unittest.main()
