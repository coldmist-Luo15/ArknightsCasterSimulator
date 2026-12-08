import json
from pathlib import Path
import unittest

from arkengine.caster_catalog import AMIYA, HAZE, IRIS, PURGATORY, resolve_caster_loadout
from arkengine.caster_stage import run_caster_stage
from arkengine.caster_ranges import skill_range_cells
from arkengine.fixed import ONE
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.purgatory_sp import PurgatoryAura
from arkengine.replay_scope import combat_scope
from tools.caster_damage_benchmark import ENEMY, STAGE, TARGET, scenario, target_tables


def fixture(uid, slot, module):
    t = target_tables("V079", 1000, 50)
    card = resolve_caster_loadout(t, uid, slot, module)
    req, press, _ = scenario(card, 17)
    return t, req, press, card


def deploy(uid, f, r, c):
    return dict(frame=f, operator_id=uid, row=r, col=c, direction="RIGHT")


def button(uid, f):
    return dict(frame=f, operator_id=uid, kind="skill")


def events(report, kind):
    return [e for e in report["events"] if e["kind"] == kind]


class PurgatoryAmiyaTests(unittest.TestCase):
    def test_progression_profession_filter_and_distinct_deployment_pairs(self):
        t = PinnedTables()
        for elite, pot, mod, expected in (
                (0,1,None,(0,0)),(1,1,None,(15,2)),(1,6,None,(20,3)),(2,1,None,(30,4)),
                (2,6,None,(35,5)),(2,6,2,(38,5)),(2,6,3,(40,5))):
            c = resolve_caster_loadout(t, "SP炎熔", 1, "X" if mod else None, elite=elite, potential=pot, module_level=mod)
            a = PurgatoryAura(t,c)
            self.assertEqual((a.self_sp,a.ally_sp), expected)
        calls = []
        grant = lambda uid,n,why: calls.append((uid,n))
        places = {AMIYA:dict(frame=1), "char_500_noirc":dict(frame=1), PURGATORY:dict(frame=3)}
        a.update(places,grant)
        a.update(places,grant)
        places[HAZE] = dict(frame=5)
        a.update(places,grant)
        del places[PURGATORY]
        a.update(places,grant)
        places[IRIS] = dict(frame=7)
        a.update(places,grant)
        places[PURGATORY] = dict(frame=3000)
        a.update(places,grant)
        self.assertEqual(calls, [(PURGATORY,40),(AMIYA,5),(HAZE,5),(AMIYA,5),(HAZE,5),(IRIS,5)])

    def test_grant_orders_full_bar_saturation_and_skill_lock(self):
        for donor_frame, recipient_frame in ((1,31),(31,1),(1,1)):
            t, r, _, _ = fixture(HAZE,2,"X")
            r["squad"].append(dict(operator="SP炎熔",skill=1,module="X"))
            r["actions"] = [deploy(HAZE,recipient_frame,3,3),deploy(PURGATORY,donor_frame,2,3)]
            out = run_caster_stage(t, dict(r,end_frame=61))
            receipts = [e for e in events(out,"purgatory_sp") if e["target"]==HAZE]
            self.assertEqual([(e["frame"],e["granted"]) for e in receipts],[(max(donor_frame,recipient_frame),5)])
        for cast,expected in ((False,(25,25,False)),(True,(0,0,True))):
            t,r,_,_ = fixture(HAZE,2,"X")
            r["squad"].append(dict(operator=PURGATORY,skill=1,module="X"))
            r["actions"] = [deploy(HAZE,1,3,3),*([button(HAZE,810)] if cast else []),deploy(PURGATORY,840,2,3)]
            report = run_caster_stage(t, dict(r,end_frame=842))
            row, = [e for e in events(report,"purgatory_sp") if e["target"]==HAZE]
            self.assertEqual((row["sp_before"],row["sp_after"],row["blocked"]),expected)

    def test_redeployment_replenishes_allies_and_not_the_donor(self):
        t,r,_,_ = fixture(AMIYA,3,"Y")
        r["clock"]["fragment_start_frame"]=3400
        r["squad"].append(dict(operator=PURGATORY,skill=1,module="X"))
        r["actions"] = [deploy(AMIYA,1,3,3), deploy(PURGATORY,3,2,3),
                        dict(kind="withdraw",operator_id=PURGATORY,frame=31),
                        deploy(PURGATORY,32,2,3),deploy(PURGATORY,2200,2,3)]
        report = run_caster_stage(t,dict(r,end_frame=2210))
        credits = events(report,"purgatory_sp")
        self.assertEqual([(e["frame"],e["target"],e["granted"]) for e in credits],
                         [(3,PURGATORY,40),(3,AMIYA,5),(2200,AMIYA,5)])

    def test_default_and_s1_independent_area_contacts(self):
        t,r,f,_ = fixture(PURGATORY,1,"X")
        scene = load_opening_scene(tables=t,stage_id=STAGE)
        scene.level["waves"][0]["fragments"][0]["actions"][0].update(count=3,interval=0.)
        out = run_caster_stage(t,dict(r,end_frame=f+120))
        hits = events(out,"purgatory_splash")
        base = [e for e in hits if e["frame"]==hits[0]["frame"]]
        skill_frame = next(e["frame"] for e in hits if e["packet"]=="purgatory_s1")
        both = [e for e in hits if e["frame"]==skill_frame]
        self.assertEqual((len(base),len(both),len({e["center"] for e in both})),(3,6,2))
        self.assertEqual({e["target"] for e in both},{e["target"] for e in base})
        self.assertAlmostEqual(both[0]["attack_q32"]/base[0]["attack_q32"],1.2,places=5)

    def test_skill_ranges_and_front_extension_with_module(self):
        t = PinnedTables()
        where = dict(rows=15,cols=15,placement=deploy(PURGATORY,1,7,7))
        for direction, dr, dc in (("RIGHT",0,1),("UP",1,0),("LEFT",0,-1),("DOWN",-1,0)):
            where["placement"]["direction"] = direction
            for module, reach in ((None,3),("X",4)):
                card = resolve_caster_loadout(t,PURGATORY,1,module)
                cells = skill_range_cells(t,card,where)["cells"]
                self.assertIn((7+dr*reach,7+dc*reach),cells)
                self.assertNotIn((7+dr*(reach+1),7+dc*(reach+1)),cells)
        card = resolve_caster_loadout(t,"术士阿米娅",3,"Y")
        self.assertEqual((card["base_range"]["id"],card["skill_range"]["id"]),("3-1","3-4"))

    def test_opening_resource_track_credits_selected_skill(self):
        t,r,_,_ = fixture(AMIYA,3,"Y")
        r["squad"].append(dict(operator="SP炎熔",skill=1,module="X"))
        r.update(end_frame=80,actions=[deploy(AMIYA,1,3,3),deploy(PURGATORY,31,2,3)],
                 track_skill_points=True,sp_sample_frames=[31])
        for key in ("scene_model","battle_random_seed"):
            del r[key]
        gauges = run_opening(r,tables=t)["skill_points_by_operator"]
        self.assertEqual(gauges[PURGATORY]["ready_frames"],[31])
        self.assertEqual(gauges[AMIYA]["deployment_credits"][0]["granted"],5)
        self.assertEqual(gauges[AMIYA]["samples"][0]["sp"],6)

    def test_four_active_casters_share_recovery_sleep_and_target(self):
        t,r,_,_ = fixture(AMIYA,3,"Y")
        members = ((AMIYA,3,"Y",3,3,"RIGHT"),(PURGATORY,1,"X",2,3,"RIGHT"),
                   (IRIS,2,"X",5,3,"DOWN"),(HAZE,2,"X",5,4,"DOWN"))
        r["clock"]["fragment_start_frame"] = 120
        r["squad"] = [dict(operator=uid,skill=s,module=m) for uid,s,m,*_ in members]
        r["actions"] = [dict(deploy(uid,1,row,col),direction=face) for uid,_,_,row,col,face in members]
        r["actions"] += [button(PURGATORY,100),button(HAZE,900),button(IRIS,1100),button(AMIYA,2200)]
        out = run_caster_stage(t,dict(r,end_frame=3210))
        actors = combat_scope(t,r,out)["operators"]
        self.assertTrue(all(a["positive_hits"] and a["first_cast"] for a in actors))
        self.assertEqual(next(a["ally_sp_granted"] for a in actors if a["operator_id"]==PURGATORY),15)
        sleep, = events(out,"iris_sleep")
        self.assertFalse([e for e in out["events"] if sleep["frame"]<e["frame"]<sleep["until"]
                          and e.get("target")==sleep["target"] and e.get("damage_q32",0)>0])

    def test_chimera_true_damage_sustain_and_force_withdraw(self):
        t,r,f,c = fixture(AMIYA,3,"Y")
        out = run_caster_stage(t,dict(r,end_frame=f+970))
        start, = events(out,"amiya_chimera_start")
        self.assertEqual((start["max_hp_q32"],start["source_hp_q32"]),(4060*ONE,4060*ONE))
        hits = events(out,"projectile_hit")
        true = [e for e in hits if e["packet"]=="chimera"]
        self.assertTrue(true)
        self.assertTrue(all(e["damage_type"]=="true" and e["damage_q32"]==e["attack_q32"] for e in true))
        self.assertAlmostEqual(true[0]["damage_q32"]/ONE,2514.6,places=3)
        self.assertTrue(any(e["damage_type"]=="arts" and e["damage_q32"]<e["attack_q32"] for e in hits))
        credits = events(out,"amiya_sp")
        self.assertEqual({(e["reason"],e["requested"]) for e in credits if e["frame"]<f},
                         {("elite_module",1),("atk",4)})
        self.assertTrue(all(e["blocked"] and e["granted"]==0 for e in credits if start["frame"]<=e["frame"]<f+900))
        end, = events(out,"amiya_forced_withdraw")
        self.assertEqual(end["frame"],f+900)
        self.assertGreater(end["redeploy_frame"],end["frame"])
        self.assertGreater(out["through_frame"],end["frame"])
        t,r,f,_ = fixture(AMIYA,3,None)
        r["actions"].append(dict(kind="withdraw",operator_id=AMIYA,frame=f+80))
        out = run_caster_stage(t,dict(r,end_frame=f+970))
        self.assertFalse(events(out,"amiya_forced_withdraw"))
        self.assertEqual({(e["reason"],e["requested"]) for e in events(out,"amiya_sp") if e["frame"]<f},{("atk",3)})

    def test_kill_replaces_hit_credit_and_an_ally_kill_earns_none(self):
        for module,expected in ((None,10),("Y",12)):
            t,r,_,_ = fixture(AMIYA,3,module)
            scene = load_opening_scene(tables=t,stage_id=STAGE)
            scene.enemies[ENEMY]["attributes"]["maxHp"].update(m_defined=True,m_value=1.)
            r["clock"]["fragment_start_frame"] = 59
            r["actions"] = r["actions"][:1]
            out = run_caster_stage(t,dict(r,end_frame=300))
            credits = events(out,"amiya_sp")
            self.assertEqual([(e["reason"],e["granted"]) for e in credits],
                             ([("elite_module",1)] if module else [])+[("kill",expected)])
            out = run_caster_stage(t,dict(r,end_frame=300,
                ally_arts_hits=[dict(frame=63,target=TARGET,source="ally",attack=10_000)]))
            self.assertFalse(events(out,"amiya_sp"))

    def test_damaged_amiya_keeps_hp_ratio_and_redeploys_after_chimera(self):
        t,r,f,_ = fixture(AMIYA,3,"Y")
        r["incoming_hits"] = [dict(frame=f-1, holder=AMIYA, source="enemy", damage_type="PHYSICAL",
                                   incoming_after_defense=203)]
        r["actions"] += [deploy(AMIYA,f+901,3,3),deploy(AMIYA,f+3100,3,3)]
        out = run_caster_stage(t,dict(r,end_frame=f+3110))
        start, = events(out,"amiya_chimera_start")
        self.assertEqual((start["source_hp_q32"],start["max_hp_q32"]),(3654*ONE,4060*ONE))
        self.assertEqual(events(out,"deploy_rejected")[0]["reason"],"redeploy_cooldown")
        self.assertEqual([e["frame"] for e in events(out,"deployed")],[1,f+3100])
        self.assertEqual(out["source_hp_q32"],2030*ONE)

    def test_legacy_live_recipient_and_non_attacking_ally(self):
        for uid,slot,module in (("char_2013_cerber",2,"Y"),("char_180_amgoat",3,"X")):
            t,r,_,_ = fixture(uid,slot,module)
            r["squad"].append(dict(operator="SP炎熔",skill=1,module="X"))
            r["actions"] = [deploy(uid,1,3,3),deploy(PURGATORY,31,2,3),button(uid,90)]
            for key in ("clock","movement","scene_model"):
                del r[key]
            out = run_caster_stage(t,dict(r,end_frame=100))
            receipt, = [e for e in events(out,"purgatory_sp") if e["target"]==uid]
            self.assertEqual((receipt["frame"],receipt["granted"]),(31,5))
        t,r,_,_ = fixture(PURGATORY,1,"X")
        r["squad"] += [dict(operator="逻各斯",skill=3),dict(operator="黑角")]
        r["actions"] = [deploy(PURGATORY,1,3,3),deploy("char_4133_logos",30,2,3),deploy("char_500_noirc",30,3,4)]
        out = run_caster_stage(t,dict(r,end_frame=60))
        self.assertEqual([(e["target"],e["granted"]) for e in events(out,"purgatory_sp")],
                         [(PURGATORY,40),("char_4133_logos",5)])

    def test_real_stage_same_button_depends_on_five_sp_and_returns_dp(self):
        path = Path(__file__).resolve().parents[1]/"examples"/"0-4-purgatory-s1-amiya-s3.json"
        req = json.loads(path.read_bytes())
        t = PinnedTables()
        out = run_caster_stage(t,req)
        receipt, = [e for e in events(out,"purgatory_sp") if e["target"]==AMIYA]
        self.assertEqual((receipt["frame"],receipt["sp_before"],receipt["sp_after"]),(1450,103,108))
        self.assertEqual([e["frame"] for e in events(out,"cast_commit") if e["source"]==AMIYA],[1552])
        left, = events(out,"amiya_forced_withdraw")
        self.assertEqual((left["frame"],left["refunded_dp"]),(2452,9))
        self.assertEqual((out["stop"],out["remaining_life"]),("stage_victory_projected",15))
        actors = combat_scope(t,req,out)["operators"]
        self.assertTrue(all(a["positive_hits"] for a in actors))
        self.assertEqual(next(a["ally_sp_granted"] for a in actors if a["operator_id"]==PURGATORY),5)
        solo = dict(req,squad=req["squad"][:1],actions=[a for a in req["actions"] if a["operator_id"]==AMIYA])
        out = run_caster_stage(t,solo)
        reject, = events(out,"skill_rejected")
        self.assertEqual((reject["frame"],reject["sp"],reject["reason"]),(1552,118,"sp_not_ready"))
