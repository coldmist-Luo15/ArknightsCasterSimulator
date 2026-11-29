import unittest
import json
from copy import deepcopy
from pathlib import Path

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event, run_caster
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_stage import run_caster_stage
from arkengine.damage import ordinary_arts_hit
from arkengine.fixed import ONE, mul
from arkengine.opening_scene import PinnedTables
from arkengine.volley_damage import _raw_f32


class MantraBattleTests(unittest.TestCase):
    def test_s2_cancels_an_enemy_arrow_from_live_paralysis(self):
        class CrossbowWave(PinnedTables):
            def read(self,relative):
                data=super().read(relative)
                if relative=="levels/enemydata/enemy_database.json":
                    data=deepcopy(data)
                    enemy=next(row for row in data["enemies"] if row["Key"]=="enemy_1003_ncbow")
                    attrs=enemy["Value"][0]["enemyData"]["attributes"]
                    attrs["atk"]["m_value"]=350
                    attrs["maxHp"]["m_value"]=18000
                if relative=="levels/obt/main/level_main_01-09.json":
                    data=deepcopy(data)
                    data["enemyDbRefs"].append(dict(useDb=True,id="enemy_1003_ncbow",level=0,overwrittenData=None))
                    actions=data["waves"][0]["fragments"][0]["actions"]
                    actions[0]["key"]="enemy_1003_ncbow"
                    for action in actions[1:]:
                        action["preDelay"]+=100
                return data
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/1-9-lin-s3-x.json").read_bytes())
        request["clock"]["fragment_start_frame"]=700
        request.update(end_frame=1620,battle_random_seed=17)
        deploy,press=request["actions"]
        deploy.update(operator_id="char_4204_mantra",row=4,col=8,direction="LEFT")
        press.update(operator_id=deploy["operator_id"],frame=1150)
        result=run_caster_stage(CrossbowWave(),dict(request,squad=[dict(operator="真言",skill=2,module="X")]))
        events=result["events"]
        self.assertTrue(any(e["kind"]=="incoming_hit" and e["frame"]==1210 for e in events))
        self.assertEqual([e["frame"] for e in events if e["kind"]=="enemy_attack_interrupted"],[1277])
        self.assertFalse(any(e["kind"]=="crossbow_release" and e["frame"]==1277 for e in events))

    def test_s2_wave_finishes_the_inflight_chain_and_restores_ordinary_attack(self):
        path=Path(__file__).resolve().parents[1]/"examples"/"S3-6-mantra-s2-x.json"
        request=json.loads(path.read_bytes())
        request["clock"]["fragment_start_frame"]=700
        request["actions"][1]["frame"]=1080
        result=run_caster_stage(PinnedTables(),dict(request,end_frame=1945))
        events=result["events"]
        stop,=(e for e in events if e["kind"]=="skill_mode_end")
        self.assertEqual(stop["frame"],1840)
        flight=[(e["kind"],e["frame"],e["target"]) for e in events if e.get("release_frame")==1837 and
                e["kind"] in ("primary_impact","bounce_impact")]
        self.assertEqual(flight,[("primary_impact",1841,"w0-f0-a1-n2"),("bounce_impact",1845,"w0-f0-a2-n0"),
                                 ("bounce_impact",1849,"w0-f0-a2-n1")])
        ordinary,=(e for e in events if e["kind"]=="ordinary_impact")
        self.assertEqual((ordinary["frame"],ordinary["target"],ordinary["hp_after_q32"]),(1906,"w0-f0-a2-n0",0))

    def test_s2_second_press_observes_recovery_and_existing_target_hp(self):
        path=Path(__file__).resolve().parents[1]/"examples"/"S3-6-mantra-s2-x.json"
        request=json.loads(path.read_bytes())
        request["clock"]["fragment_start_frame"]=1000
        deploy,press=request["actions"]
        request.update(end_frame=2195,actions=[deploy,*(dict(press,frame=f) for f in (640,2150,2151))])
        result=run_caster_stage(PinnedTables(),request)
        events=result["events"]
        self.assertEqual([e["frame"] for e in events if e["kind"]=="cast_commit"],[648,2159])
        rejected,=(e for e in events if e["kind"]=="skill_button_rejected")
        self.assertEqual((rejected["frame"],rejected["sp"]),(2150,24))
        name="w0-f0-a1-n1"
        ordinary,skill=[e for e in events if e.get("target")==name and e["kind"] in ("ordinary_impact","primary_impact")]
        self.assertEqual((ordinary["frame"],skill["frame"],skill["hp_after_q32"]),(2108,2188,0))
        self.assertEqual(ordinary["hp_after_q32"],skill["hp_before_q32"])

    def test_s3_self_grant_and_timed_main_projectile(self):
        t = PinnedTables()
        card = resolve_caster_loadout(t,"真言",3,"X")
        enemy = dict(row=3,col=4,tile_z=0,prefab="enemy_1002_nsabr",level="NORMAL",hp_q32=50000*ONE,
                     palsy_immune=False,arts_resistance_q32=20*ONE)
        e = dict(kind="mantra_s3_scene",frame=0,rows=7,cols=9,placement=dict(row=3,col=1,direction="RIGHT",tile_z=-.2),
                 round_position=True,enemy=enemy)
        result = execute_caster_event(t,card,e)
        self.assertEqual([(r["kind"],r["frame"]) for r in result["events"][-3:]],
                         [("self_skill_palsy_grant",283),("projectile_release",296),("primary",302)])
        self.assertEqual(result["palsy_stacks"],2)
        self.assertLess(result["receiver"]["hp_q32"],enemy["hp_q32"])
        immune = execute_caster_event(t,card,dict(e,enemy=dict(enemy,palsy_immune=True)))
        self.assertEqual((immune["grants_used"],immune["palsy_stacks"]),(1,0))

    def test_s3_live_field_caps_grants_and_bounces_overflow(self):
        from unittest.mock import patch
        from arkengine.continuous_ranged import prepare_continuous_ranged

        def durable_wave(*args, **kwargs):
            prepared = prepare_continuous_ranged(*args, **kwargs)
            for receiver in prepared[-1].stats.values():
                receiver["hp"] = 20000
            return prepared

        path = Path(__file__).resolve().parents[1]/"examples"/"S3-6-mantra-s2-x.json"
        request = json.loads(path.read_bytes())
        request["squad"][0]["skill"] = 3
        request["battle_random_seed"] = 17
        callbacks = [dict(frame=f, row=2, col=3, operator_id=f"ally{n}")
                     for n, f in enumerate((1320, 1330, 1340, 1350), 1)]
        tables = PinnedTables()
        with patch("arkengine.mantra_field.prepare_continuous_ranged", side_effect=durable_wave):
            field = run_caster_stage(tables, dict(request, ally_skill_starts=callbacks))
            no_ally = run_caster_stage(tables, request)

        self.assertEqual((field["stop"], field["palsy_grants"], no_ally["palsy_grants"]), ("horizon", 3, 0))
        self.assertEqual([e["frame"] for e in field["events"] if e["kind"] == "palsy_grant"], [1320, 1330, 1340])
        self.assertFalse(any(e["kind"] == "overflow_release" for e in no_ally["events"]))
        self.assertEqual([(e["kind"], e["frame"], e["target"]) for e in field["events"]
                          if e["kind"].startswith("overflow_") and e["frame"] <= 1340], [
            ("overflow_release", 1322, "w0-f1-a0-n0"), ("overflow_hit", 1323, "w0-f1-a0-n0"),
            ("overflow_release", 1332, "w0-f0-a0-n0"), ("overflow_hit", 1333, "w0-f0-a0-n0"),
            ("overflow_bounce", 1333, "w0-f0-a0-n1"), ("overflow_hit", 1340, "w0-f0-a0-n1"),
        ])
        leaving = [e for e in field["events"] if e["kind"] == "overflow_release" and e["frame"] == 1387]
        self.assertEqual([e["remaining"] for e in leaving], [1, 0])

    def test_first_deployed_bounce_on_second_enemy(self):
        t = PinnedTables()
        card = resolve_caster_loadout(t,"真言",2,"X")
        enemy = dict(row=3,col=4,tile_z=0,prefab="enemy_1002_nsabr",level="NORMAL",hp_q32=50000*ONE,
                     palsy_immune=True,radius=.1,arts_resistance_q32=20*ONE)
        event = dict(kind="mantra_s2_scene",frame=0,rows=7,cols=9,placement=dict(row=3,col=1,direction="RIGHT",tile_z=-.2),
                     round_position=True,enemy=enemy,secondary=dict(enemy,col=5))
        r = execute_caster_event(t,card,event)
        primary,switch,bounce = r["events"][-3:]
        self.assertEqual((primary["frame"],switch["frame"],bounce["frame"]),(249,249,258))
        self.assertEqual(primary["arts_damage_q32"],2*bounce["arts_damage_q32"])
        self.assertEqual(primary["buildup"]["element"],"SANITY")
        event.pop("secondary")
        self.assertEqual(execute_caster_event(t,card,event)["through_frame"],249)

    def test_s2_bounce_and_real_hp_delta(self):
        t = PinnedTables()
        card = resolve_caster_loadout(t,"真言",2,"X",module_level=1)
        enemy = dict(level="NORMAL",hp_q32=50000*ONE,arts_resistance_q32=0,palsy_immune=True)
        event = dict(kind="mantra_impacts",frame=0,enemy=enemy,impacts=[dict(frame=0),dict(frame=5,bounce=1)])
        r = execute_caster_event(t,card,event)
        self.assertEqual(r["hits"][0]["arts_damage_q32"],2*r["hits"][1]["arts_damage_q32"])
        reduced = execute_caster_event(t,card,dict(event,enemy=dict(enemy,max_ep_q32=20*ONE)))
        self.assertEqual([v["extra"]["source"] for v in reduced["hits"]],["mantra_projectile","mantra_projectile"])
        self.assertGreater(reduced["hits"][1]["arts_damage_q32"],r["hits"][1]["arts_damage_q32"])


if __name__=="__main__":
    unittest.main()
