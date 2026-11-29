"""PRTS revision binding and local five-star event checks on actual CN configurations."""
from pathlib import Path
import sys
import json
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_prts import _records, caster_prts_evidence
from arkengine.five_star_skills import execute_five_star
from arkengine.fixed import ONE, mul
from arkengine.opening_scene import PinnedTables
from arkengine.volley_damage import _raw_f32


class CasterEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def run_event(self, op, slot, module, kind, level=None, **kwargs):
        loadout = resolve_caster_loadout(self.tables, op, slot, module, module_level=level)
        return execute_five_star(self.tables, loadout, dict(frame=15, kind=kind, **kwargs))["result"]

    def test_wiki_coverage(self):
        catalog = _records()
        self.assertEqual((26, 71, 120), (len(catalog), sum(len(r["skills"]) for r in catalog.values()),
                         sum(len(m["levels"]) for r in catalog.values() for m in r["modules"].values())))
        units = self.tables.read("excel/character_table.json")
        for uid, row in catalog.items():
            for slot, skill in row["skills"].items():
                self.assertEqual(units[uid]["skills"][int(slot)-1]["skillId"], skill["id"])
            for mid, mod in row["modules"].items():
                for lv in mod["levels"]:
                    self.assertEqual(int(lv), caster_prts_evidence(uid, 1, mid, int(lv))["module"]["level"])
        self.assertIn("修正", caster_prts_evidence("char_164_nightm", 1)["skill"]["footnotes"][0])

    def test_nightmare(self):
        rows = [dict(id="g", airborne=False, distance=5), dict(id="a", airborne=True, distance=3)]
        targets = self.run_event("夜魔", 2, None, "rupture_apply", targets=rows)["targets"]
        self.assertEqual(["a", "g"], [r["id"] for r in targets])
        state = targets[0]["rupture"]
        hit = self.run_event("夜魔", 2, None, "rupture_tick", distance=3.25, rupture=state)
        self.assertEqual(300 * ONE, hit["pure_damage_raw"])
        cut = self.run_event("夜魔", 2, None, "rupture_finish", distance=7.26, rupture=hit["rupture"])
        self.assertEqual((0, None), (cut["pure_damage_raw"], cut["rupture"]))
        replacement = dict(source="other_unit", damage_per_tile=700, last_distance=1, move_speed_change=0)
        refreshed = self.run_event("夜魔", 2, None, "rupture_apply",
                                   targets=[dict(rows[0], rupture=replacement)])["targets"][0]["rupture"]
        self.assertEqual(700, refreshed["damage_per_tile"])
        self.assertEqual("other_unit", refreshed["source"])
        self.assertEqual(2, len(self.run_event("夜魔", 1, "Y", "heal_release", targets=rows)["projectiles"]))
        allies = [dict(id="full", hp_q32=1000*ONE, max_hp_q32=1000*ONE, target_mounts=[[0,0,0]]*10),
                  dict(id="lowest", hp_q32=500*ONE, max_hp_q32=2000*ONE, target_mounts=[[1,0,0]]*10,
                       impact_state=dict(hp_q32=350*ONE)),
                  dict(id="other", hp_q32=300*ONE, max_hp_q32=1000*ONE, target_mounts=[[0,0,0]]*10)]
        heals = self.run_event("夜魔", 1, "Y", "heal_volley", origin=[0,0,0], targets=allies)["projectiles"]
        self.assertEqual([h["id"] for h in heals], ["lowest","other"])
        self.assertEqual([h["healing"]["hp_after_q32"] for h in heals], [1118*ONE,1000*ONE])
        self.assertGreater(heals[0]["frame"],heals[1]["frame"])
        grounded = dict(rows[1], ground_bound_sequence=2)
        lifted = dict(rows[0], levitate_sequence=1)
        selected = self.run_event("夜魔", 2, None, "rupture_apply", targets=[grounded,lifted])["targets"]
        self.assertEqual([r["id"] for r in selected], ["g","a"])

    def test_qanik(self):
        targets = [dict(id="fly", airborne=True), dict(id="ground", airborne=False)]
        self.assertEqual(["ground"], self.run_event("雪绒", 2, None, "select", targets=targets)["targets"])
        self.assertTrue(self.run_event("雪绒", 2, None, "link_break", live_links_before=1)["stop_skill"])
        self.assertFalse(self.run_event("雪绒", 2, None, "link_hit", levitate_immune=True,
                                        target_id="g")["levitate_applied"])
        motion = dict(mass_level=4,raw_airborne=True,levitate_immune=False)
        def link(**flags):
            return self.run_event("雪绒",2,"Y","link_hit",target_id="g",target_motion=dict(motion,**flags))
        self.assertFalse(link()["levitate_applied"])
        self.assertEqual(link(ground_bound_sequence=1)["initial_levitate_lifetime_q32"],7*ONE//2)
        row = dict(id="a", row=0, col=.6, res=0, hp=3000, fragile_active=True)
        hits = self.run_event("雪绒", 2, "Y", "levitate_finish", center=dict(row=0, col=0),
                              targets=[row, dict(row, id="b", col=1)])["hits"]
        self.assertEqual(["a"], [r["id"] for r in hits])
        self.assertAlmostEqual(771 * 3 * 1.3, hits[0]["damage_raw"]/ONE, places=3)

    def test_nightmare_route_crossing_enemy_distance_sample(self):
        # Same ordinary 1-9 hound, same post-OBJECTS application. F1035 is its fifth-tick sample.
        from arkengine.caster_model import run_caster
        event = dict(kind="rupture_route", stage_id="main_01-09", instance_id="w0-f0-a4-n0",
                     attach_phase="after_enemy_tick", end_frame=1091)
        replay = run_caster(self.tables, dict(loadout=dict(operator="夜魔", skill=2, module="Y", module_level=3),
            events=[dict(event,frame=1034), dict(event,frame=1035)]))
        early,late = [entry["result"]["result"] for entry in replay["events"]]
        self.assertEqual((1000,1000), (early["born"],late["born"]))
        self.assertEqual(("target_defeated",1082), (early["status"],early["through_frame"]))
        self.assertEqual(("target_defeated",1091), (late["status"],late["through_frame"]))
        self.assertEqual((1036,1041), (early["events"][1]["frame"],late["events"][1]["frame"]))
        self.assertGreater(early["events"][1]["pure_damage_raw"],late["events"][1]["pure_damage_raw"])

    def test_nightmare_stage_shared_health_and_heal_across_expiry(self):
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.ranged_stage import ranged_enemy_stats

        scenario = json.loads((Path(__file__).resolve().parents[1] /
                               "examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        uid = "char_164_nightm"
        deploy = dict(scenario["actions"][0], operator_id=uid)

        def durable_elite(*args, **kwargs):
            return dict(ranged_enemy_stats(*args, **kwargs), hp=50000, level="ELITE")

        def report(slot, actions, end, anchor):
            request = dict(scenario, squad=[dict(operator=uid, skill=slot, module="Y")], actions=actions,
                           end_frame=end, clock=dict(scenario["clock"], fragment_start_frame=anchor))
            return run_caster_stage(self.tables, request)

        with patch("arkengine.continuous_ranged.ranged_enemy_stats", side_effect=durable_elite):
            s1 = report(1, [deploy, dict(scenario["actions"][1], operator_id=uid, frame=1220)], 3090, 2190)
            s2 = report(2, [deploy], 1640, 490)
        events = s1["events"]
        end, = (e for e in events if e["kind"] == "skill_end")
        self.assertEqual(end["frame"], 3022)
        hits = [e for e in events if e["kind"] == "attack_hit" and 2990 <= e["frame"] <= 3082]
        self.assertEqual([(e["frame"], e["module_sp"]) for e in hits], [(2990, 0), (3036, 1), (3082, 1)])
        self.assertEqual([e["frame"] for e in events if e["kind"] == "heal_projectile_hit"], [2991, 3037])
        heal = next(e for e in events if e["kind"] == "heal_projectile_hit")
        self.assertEqual((heal["requested_q32"], heal["restored_q32"]), (768 * ONE, 0))

        events = s2["events"]
        attach, = (e for e in events if e["kind"] == "rupture_apply")
        first = next(e for e in events if e["kind"] == "rupture_damage")
        hit = next(e for e in events if e["kind"] == "attack_hit")
        prior = max((e for e in events if e["kind"] == "rupture_damage" and e["frame"] < hit["frame"]),
                    key=lambda e: e["frame"])
        self.assertEqual((attach["frame"], first["frame"], hit["frame"]), (1290, 1294, 1337))
        self.assertEqual({attach["target"], first["target"], hit["target"]}, {"w0-f0-a0-n0"})
        self.assertEqual(prior["hp_after_q32"] - hit["damage_q32"], hit["hp_after_q32"])
        self.assertEqual(hit["module_sp"], 1)
        self.assertEqual(next(e["frame"] for e in events if e["kind"] == "rupture_finish"), 1591)

    def test_qanik_lasso_heavy_and_immune(self):
        from arkengine.caster_model import run_caster
        target=dict(id="ground",row=2,col=3,radius=.2,route_remaining=4,airborne=False,level="NORMAL",
                    hp=50000,res=10,hit_offset=[0,0,-.2],mass_level=4,levitate_immune=False)
        air=dict(target,id="air",col=3.3,route_remaining=2,airborne=True)
        def window(immune, *, aura_first_update_frame=101, **changes):
            event=dict(kind="stationary_battle",frame=100,press_frame=100,end_frame=340,sp=30,rows=5,cols=6,
                       placement=dict(row=2,col=1,direction="RIGHT",spine_view="Front"),muzzle=[1,2,0],
                       aura_first_update_frame=aura_first_update_frame,
                       targets=[dict(target,levitate_immune=immune,**changes),air])
            return run_caster(self.tables,dict(loadout=dict(operator="雪绒",skill=2,module="Y"),events=[event]))["events"][0]["result"]
        heavy,immune=window(False),window(True)
        dots=[e for e in heavy["events"] if e["kind"]=="link_arts"]
        self.assertEqual(list(range(117,313,15)),[e["frame"] for e in dots])
        self.assertEqual([True]*7+[False]*7,[e["air_fragile"] for e in dots])
        self.assertEqual([(208,"ground"),(208,"air")],[(e["frame"],e["target"]) for e in heavy["events"] if e["kind"]=="landing_arts"])
        self.assertEqual((313,320,322),(heavy["last_link_frame"],heavy["cast_end_frame"],heavy["first_recovery_tick"]))
        self.assertFalse(any(e["kind"]=="landing_arts" for e in immune["events"]))
        self.assertEqual(14,sum(e["kind"]=="link_arts" for e in immune["events"]))
        self.assertGreater(immune["hp_q32"]["ground"],heavy["hp_q32"]["ground"])
        # A living receiver gains flag OUT_OF_GROUND before the DoLink poll.
        # It still finished its same-frame buff update, and detaching the link drops the lift.
        cut=window(False,out_of_ground_frame=132)
        for invalid,expected_end_start in ((103,111),(109,111),(110,112)):
            early=window(False,out_of_ground_frame=invalid)
            tail={e["kind"]:e["frame"] for e in early["events"] if e["kind"] in ("attack_finish","end_animation","cast_end")}
            self.assertEqual(tail,dict(attack_finish=invalid+1,end_animation=expected_end_start,cast_end=expected_end_start+6))
        self.assertEqual([(132,"out_of_ground","COROUTINES")],[(e["frame"],e["reason"],e["phase"])
                         for e in cut["events"] if e["kind"]=="link_stopped"])
        self.assertEqual([117,132],[e["frame"] for e in cut["events"] if e["kind"]=="link_arts"])
        self.assertEqual([(132,"ground"),(132,"air")],[(e["frame"],e["target"])
                         for e in cut["events"] if e["kind"]=="landing_arts"])
        damages=[]
        for first_poll,weak in ((99,True),(100,False)):
            result=window(False,aura_first_update_frame=first_poll,out_of_ground_frame=109)
            hit,=(e for e in result["events"] if e["kind"]=="landing_arts" and e["target"]=="ground")
            self.assertEqual((hit["frame"],hit["air_fragile"]),(109,weak))
            damages.append(hit["damage_q32"])
        self.assertEqual(damages[0],mul(damages[1],_raw_f32(1.30)))

    def test_qanik_native_wave_weight_controls_landing(self):
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.ranged_stage import load_ranged_wave

        keys=("w0-f1-a0-n0","w0-f1-a0-n1")
        request=dict(scene_model="caster_combat",stage_id="sub_03-3-1",squad=[dict(operator="雪绒",skill=2,module="Y")],
            actions=[dict(operator_id="char_466_qanik",frame=670,row=6,col=3,direction="DOWN"),
                     dict(kind="skill",operator_id="char_466_qanik",frame=1370,phase="after_tick")],
            clock=dict(fragment_start_frame=490,cost_input_order="cost_before_input",spawn_schedule="native_wave"),
            movement=dict(first_born_tick_delay_frames=1),end_frame=1480)

        def run(mass,module):
            def change_weight(*args,**kwargs):
                result=load_ranged_wave(*args,**kwargs)
                for key in keys:
                    result[-1].stats[key].update(mass_level=mass,hp=50000)
                return result
            fixture=dict(request,squad=[dict(request["squad"][0],module=module)])
            with patch("arkengine.ranged_stage.load_ranged_wave",side_effect=change_weight):
                return run_caster_stage(self.tables,fixture)

        light,heavy,bare=run(3,"Y"),run(4,"Y"),run(4,None)
        for result,duration in ((light,7*ONE),(heavy,7*ONE//2),(bare,7*ONE//2)):
            hit,=(e for e in result["events"] if e["kind"]=="lasso_hit")
            self.assertEqual((hit["frame"],hit["initial_levitate_lifetime_q32"]),(1372,duration))
        self.assertFalse(any(e["kind"]=="landing_arts" for e in light["events"]))
        for result in (heavy,bare):
            self.assertEqual([(e["frame"],e["target"]) for e in result["events"] if e["kind"]=="landing_arts"],
                             [(1478,key) for key in (*keys,"w0-f1-a0-n2")])
            self.assertEqual([e["air_fragile"] for e in result["events"] if e["kind"]=="landing_arts"],
                             [True,False,False])
            self.assertLess(result["hp_q32"][keys[0]],50000*ONE)
            row,col=result["receiver_positions"][keys[0]]
            self.assertEqual(row,4.0)
            self.assertAlmostEqual(col,1.454166667)
            self.assertEqual([(e["frame"],e["kind"]) for e in result["events"]
                             if e["kind"].startswith("qanik_fragility") and e["target"]==keys[0]],
                             [(1381,"qanik_fragility_applied"),(1479,"qanik_fragility_removed")])
        self.assertLess(heavy["hp_q32"][keys[0]],light["hp_q32"][keys[0]])
        self.assertAlmostEqual(light["receiver_positions"][keys[0]][1],1.4375)

    def test_qanik_native_wave_detaches_the_link_and_resumes_the_same_route(self):
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.ranged_stage import load_ranged_wave

        target="w0-f1-a0-n0"
        uid="char_466_qanik"
        request=dict(scene_model="caster_combat",stage_id="sub_03-3-1",squad=[dict(operator="雪绒",skill=2,module="Y")],
            actions=[dict(operator_id=uid,frame=670,row=6,col=3,direction="DOWN"),
                     dict(kind="skill",operator_id=uid,frame=1370,phase="after_tick")],
            clock=dict(fragment_start_frame=490,cost_input_order="cost_before_input",spawn_schedule="native_wave"),
            movement=dict(first_born_tick_delay_frames=1),end_frame=1495)

        def durable_wave(*args,**kwargs):
            prepared=load_ranged_wave(*args,**kwargs)
            for stats in prepared[-1].stats.values():
                stats.update(hp=50000,mass_level=4)
            return prepared

        with patch("arkengine.ranged_stage.load_ranged_wave",side_effect=durable_wave):
            for detach,impact in ((1400,1439),(1401,1440)):
                with self.subTest(detach=detach):
                    inputs=dict(request,target_out_of_ground_at={target:detach})
                    result=run_caster_stage(PinnedTables(),inputs)
                    events=[e for e in result["events"] if e.get("target")==target]
                    stopped,=(e for e in events if e["kind"]=="link_stopped")
                    self.assertEqual((stopped["frame"],stopped["reason"],stopped["phase"]),(detach,"out_of_ground","COROUTINES"))
                    self.assertEqual([e["frame"] for e in events if e["kind"]=="landing_arts"],[detach])
                    self.assertEqual((result["stop"],result["first_recovery_tick"]),("horizon",detach+10))
                    self.assertEqual([e["frame"] for e in events if e["kind"]=="projectile_hit"],[impact,impact+48])

    def test_harmonie(self):
        self.assertEqual(3, self.run_event("和弦", 1, None, "attack_release", stored=3, targets=[])["stored"])

    def test_water_invisible_on_entry_then_visible_around_retry(self):
        from arkengine.caster_stage import run_caster_stage
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-harmonie-s2-x.json").read_bytes())
        key="w0-f0-a0-n0"
        for last,first in ((1640,1642),(1642,1652)):
            self.tables.begin_scene()
            report=run_caster_stage(self.tables,dict(request,enemy_invisible_until={key:last}))
            events=[e for e in report["events"] if e.get("target")==key]
            self.assertEqual([(e["kind"],e["frame"]) for e in events[:3]],
                             [("water_enter",1620),("water_damage_attached",first),("water_damage",first)])

    def test_harmonie_blocked_target_and_damage(self):
        row = dict(id="e", airborne=False, blocked=False, res=0, hp=3000)
        self.assertEqual(4, self.run_event("和弦", 2, "X", "attack_release", stored=3, targets=[row])["stored"])
        released = self.run_event("和弦", 2, "X", "attack_release", stored=4,
                                  targets=[row, dict(row, id="b", blocked=True)])
        self.assertEqual((0, "b", 4), (released["stored"], released["primary"], released["stored_projectiles"]))
        for kind in ("primary","stored"):
            hit = self.run_event("和弦", 1, "X", "projectile_hit", target=dict(row,blocked=True),
                                 projectile_kind=kind)
            self.assertAlmostEqual(1502*.5*1.25,hit["damage_raw"]/ONE,places=3)
        wet = dict(row, damage_aura_eligible=True)
        hits = self.run_event("和弦", 2, "X", "water_tick", targets=[wet, dict(wet, id="b", airborne=True)])["hits"]
        self.assertEqual(1, len(hits))
        self.assertAlmostEqual(250, hits[0]["damage_raw"]/ONE, places=4)
        position = dict(rows=5,cols=6,placement=dict(row=2,col=1,direction="RIGHT"))
        target = dict(row,row=2,col=2,radius=.2,active_target_flags=["INVISIBLE"])
        self.assertEqual(["e"],self.run_event("和弦",2,"X","water_slow",targets=[target],**position)["targets"])
        self.assertEqual([],self.run_event("和弦",2,"X","water_tick",targets=[target],**position)["hits"])

    def test_harmonie_active_volley(self):
        from arkengine.caster_model import run_caster
        path = Path(__file__).resolve().parents[1] / "examples/harmonie-s1-battle.json"
        result = run_caster(self.tables,json.loads(path.read_bytes()))["events"][0]["result"]
        self.assertEqual(("eligible_targets_defeated",443), (result["status"],result["through_frame"]))
        releases = [r for r in result["events"] if r["kind"]=="select_and_release"]
        self.assertEqual([400,418,436], [r["frame"] for r in releases])
        self.assertEqual([4,0,0], [r["stored"] for r in releases])
        hits = [r for r in result["events"] if r["kind"]=="projectile_hit"]
        self.assertEqual([404,405,406,407,408,425,443], [r["frame"] for r in hits])
        self.assertEqual({2,5,6,8,9},{r["mount"] for r in hits[:5]})
        self.assertAlmostEqual(938.75, hits[0]["damage_q32"]/ONE, places=4)
        self.assertAlmostEqual(751, hits[-1]["damage_q32"]/ONE, places=4)
        self.assertEqual(500*ONE,result["hp_q32"]["技能范围外"])

    def test_harmonie_deployment(self):
        from arkengine.caster_model import run_caster
        path = Path(__file__).resolve().parents[1] / "examples/harmonie-s1-deployment.json"
        result = run_caster(self.tables,json.loads(path.read_bytes()))["events"][0]["result"]
        self.assertEqual("deployment",result["source_frame"])
        self.assertEqual("eligible_targets_defeated",result["status"])
        self.assertEqual([300],[r["frame"] for r in result["events"] if r["kind"]=="manual_skill_on_ready"])
        self.assertEqual([313,331,349],[r["frame"] for r in result["events"] if r["kind"]=="select_and_release"])
        self.assertEqual([58,148,238,317,338,356],[r["frame"] for r in result["events"] if r["kind"]=="projectile_hit"])
        self.assertTrue(all(v==0 for v in result["hp_q32"].values()))


if __name__ == "__main__":
    unittest.main()
