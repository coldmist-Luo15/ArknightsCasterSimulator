import json
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.continuous_ranged import prepare_continuous_ranged


def _durable_wave(*args, **kwargs):
    prepared = prepare_continuous_ranged(*args, **kwargs)
    for stats in prepared[-1].stats.values():
        stats["hp"] = 100000
    return prepared


class LogosLockTests(unittest.TestCase):
    def test_s1_execution_and_s3_elimination_on_the_live_wave(self):
        class LogosWaveTables(PinnedTables):
            def read(self,relative):
                table=super().read(relative)
                if relative=="levels/enemydata/enemy_database.json":
                    table=deepcopy(table)
                    data={row["Key"]:row["Value"][0]["enemyData"] for row in table["enemies"]}
                    data["enemy_1002_nsabr"]["attributes"]["maxHp"]["m_value"]=15000
                    archer=data["enemy_1003_ncbow"]["attributes"]
                    archer["atk"]["m_value"],archer["maxHp"]["m_value"]=100,60000
                if relative.endswith(("level_sub_03-3-1.json","level_main_01-09.json")):
                    table=deepcopy(table)
                    first=table["waves"][0]["fragments"][0]["actions"]
                    key="enemy_1002_nsabr" if "03-3-1" in relative else "enemy_1003_ncbow"
                    table["enemyDbRefs"].append(dict(useDb=True,id=key,level=0,overwrittenData=None))
                    if key=="enemy_1002_nsabr":
                        first[1].update(key=key,count=1,preDelay=3.,routeIndex=0)
                    else:
                        first[0].update(key=key,count=1)
                        for action in first[1:]:
                            action["preDelay"]+=100
                return table

        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-logos-s2-delta.json"
        s1=json.loads(sample.read_bytes())
        s1["squad"][0]["skill"]=1
        s1["actions"].pop()
        s1["clock"]["fragment_start_frame"]=1500
        s1.update(end_frame=2400,caster_control=[dict(frame=2200,state="disarm")])
        result=run_caster_stage(LogosWaveTables(),s1)
        self.assertEqual(("horizon",2400),(result["stop"],result["through_frame"]))
        self.assertEqual([2282,2343],[e["frame"] for e in result["events"] if e["kind"]=="execution"])
        self.assertEqual([(2295,"w0-f0-a1-n0"),(2370,"w0-f0-a1-n0")],[(e["frame"],e["target"])
                         for e in result["events"] if e["kind"]=="execution_projectile_hit"])

        s3=json.loads(sample.read_bytes())
        s3["squad"][0]["skill"]=3
        s3["actions"][0].update(frame=365,row=2,col=6)
        s3["clock"]["fragment_start_frame"]=1300
        s3.update(stage_id="main_01-09",end_frame=1885)
        result=run_caster_stage(LogosWaveTables(),s3)
        clear,=[e for e in result["events"] if e["kind"]=="projectile_elimination"]
        self.assertEqual((1848,[1805]),(clear["frame"],[e["born"] for e in clear["cleared"]]))
        slow=[(e["frame"],e["factor"]) for e in result["events"] if e["kind"]=="hostile_projectile_speed"]
        self.assertEqual([(1806,.05)],slow)
        live=deepcopy(s3)
        live["actions"][1]["when"]=dict(start=930,delay=0,all=[dict(type="sp_ready",actor="char_4133_logos")])
        actual=run_caster_stage(LogosWaveTables(),live)["events"]
        self.assertEqual([(1848,[1805])],[(e["frame"],[p["born"] for p in e["cleared"]])
                                           for e in actual if e["kind"]=="projectile_elimination"])
        self.assertEqual([1884],[e["frame"] for e in actual if e["kind"]=="crossbow_hit"])
        disarmed=run_caster_stage(LogosWaveTables(),dict(s3,caster_control=[dict(frame=1835,state="disarm")]))
        self.assertEqual([1841,1884],[e["frame"] for e in disarmed["events"] if e["kind"]=="crossbow_hit"])

    def test_v079_talent_target_selection_and_retained_pointers(self):
        import hashlib
        from tools.verify_mystic_rounding import DIGEST, LIB
        from tools.v079_instructions import check_sites

        raw = LIB.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),DIGEST)
        check_sites(raw,{
            "select_then_create_each_emission":{0x320132c:"bl #0x2a79ae4",0x3201398:"bl #0x320175c",
                0x3201474:"add w25, w25, #1",0x320147c:"b.ne #0x32012ec"},
            "trace_hit_requires_living_bound_recipient":{0x294605c:"ldp x0, x1, [x19, #0x120]",
                0x2946064:"bl #0x661d7b8",0x2946068:"tbz w0, #0, #0x2946094"},
            "spell_skips_invalid_locked_target":{0x2631db8:"bl #0x661d7b8",
                0x2631dbc:"tbz w0, #0, #0x2631ebc",0x2631e14:"ldr x9, [x8, #0x620]",0x2631e24:"blr x9"},
            "focus_disable_and_interrupted_cast_clear_targets":{
                0x26d97b4:"bl #0x274a27c",0x26d97b8:"tbnz w0, #0, #0x26d983c",
                0x26d97f4:"bl #0x274a334",0x26d97f8:"tbnz w0, #0, #0x26d983c",
                0x26d98ec:"b #0x26df838",0x3131e74:"bl #0x26dcf3c",
                0x30797a8:"cbz w20, #0x30797c8",0x30797ac:"ldrb w8, [x19, #0x31]",
                0x30797c4:"b #0x307927c",0x2af6788:"bl #0x2af2950",0x2af6c74:"blr x9",
                0x2af7d48:"b #0x82b2558",0x2af8e08:"bl #0x274a334",
                0x2af8e40:"b #0x82b2558",0x2af335c:"bl #0x2ae9cbc"},
            "focus_check_after_fsm_and_retarget_on_hit":{
                0x275cf2c:"ldr x0, [x20, #0x38]",0x275cf3c:"bl #0x45f975c",
                0x275cf54:"bl #0x26f3b70",0x3274b38:"ldr x9, [x8, #0xae0]",
                0x3274b44:"eor w8, w19, w0",0x2adfe14:"cmp w8, #2",
                0x2a6d3bc:"bl #0x2a6d818",0x2a6d3d4:"b #0x2a6d35c",
                0x2af6b14:"bl #0x98a7bcc",0x2ff3380:"ldr s8, [x19, #0x18c]",
                0x30794e0:"bl #0x3079618",0x30796a8:"bl #0x307927c"},
            "ordinary_animation_round_robin":{0x30b9bf8:"bl #0x30b9d50",0x30b9ddc:"cbnz w8, #0x30b9f10",
                0x30b9dec:"add w20, w21, #1",0x30b9df8:"csinc w8, wzr, w21, ge",0x30ba7e0:"str w8, [x19, #0x78]"},
        },{0x26d8000:0,0x3078000:0x30000,0x2af8000:0x30000,0x30b8000:0x10000})

    def test_same_moving_wave_with_each_module(self):
        tables=PinnedTables()
        examples=Path(__file__).resolve().parents[1]/"examples"
        for module in ("delta","y"):
            tables.begin_scene()
            request=json.loads((examples/f"S3-6-logos-s2-{module}.json").read_bytes())
            result=run_caster_stage(tables,dict(request,battle_random_seed=8533))
            hits=[e for e in result["events"] if e["kind"] in ("lock_hit","talent_impact")]
            self.assertEqual([e["frame"] for e in hits[:2]],[1284,1292])
            self.assertGreater(hits[0]["position"][1],hits[1]["position"][1])
            if module=="delta":
                self.assertEqual(result["stop"],"horizon")
                self.assertAlmostEqual(hits[1]["hp_after_q32"]/ONE,23,3)
                self.assertEqual((hits[2]["frame"],hits[2]["hp_after_q32"]),(1299,0))
            else:
                losses=[e for e in result["events"] if e["kind"]=="talent_target_lost"]
                skipped=[e for e in result["events"] if e["kind"]=="lock_hit_skipped"]
                self.assertEqual((hits[1]["hp_after_q32"],losses[0]["frame"],skipped[0]["frame"]),(0,1292,1299))
                self.assertEqual(result["stop"],"horizon")
                self.assertEqual(hits[2]["frame"],1347)
                self.assertNotEqual(hits[2]["target"],hits[1]["target"])

    def test_talent_crosses_mode_end_and_y_recovery_follows_the_damage_frame(self):
        tables=PinnedTables()
        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-logos-s2-y.json").read_bytes())
        request["battle_random_seed"]=8533
        request["clock"]["fragment_start_frame"]=730
        request["end_frame"]=1664
        target="w0-f0-a0-n0"
        def elite_wave(*args,**kwargs):
            wave=prepare_continuous_ranged(*args,**kwargs)
            wave[-1].stats[target]["level"]="ELITE"
            return wave
        with patch("arkengine.logos_stage.prepare_continuous_ranged",side_effect=elite_wave):
            result=run_caster_stage(tables,request)
        self.assertEqual((result["stop"],result["mode_end"],result["first_unblocked_recovery_tick"]),("horizon",1531,1532))
        events=result["events"]
        gains=[(e["frame"],e["granted"],e["blocked"]) for e in events if e["kind"]=="module_sp"]
        self.assertEqual(gains,[(1524,0,True),(1532,1,False)])
        clear,=(e for e in events if e["kind"]=="lock_cleared" and e["reason"]=="skill_mode_end")
        self.assertEqual((clear["frame"],clear["target"]),(1531,target))
        first=next(e for e in events if e["kind"]=="ordinary_projectile_release")
        self.assertEqual((first["frame"],first["action"]),(1596,"Attack_2"))
        self.assertTrue(any(e["kind"]=="ordinary_impact" and e["frame"]==1600 for e in events))

    def test_control_clears_lock_but_launched_talent_still_hits(self):
        tables = PinnedTables()
        request = json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-logos-s2-y.json").read_bytes())
        request["battle_random_seed"]=8533
        baseline = None
        for control in (None,"freeze","stun"):
            with self.subTest(control=control), patch("arkengine.logos_stage.prepare_continuous_ranged", side_effect=_durable_wave):
                tables.begin_scene()
                inputs = dict(request)
                if control:
                    inputs["caster_control"] = [dict(frame=1288,state=control),dict(frame=1304,state="clear")]
                result = run_caster_stage(tables,inputs)
                events = result["events"]
                locks = [e for e in events if e["kind"]=="lock_hit"]
                impacts = [e for e in events if e["kind"]=="talent_impact"]
                self.assertEqual([e["frame"] for e in impacts[:2]],[1292,1294])
                if control:
                    self.assertLess(impacts[0]["position"][1],baseline)
                    self.assertEqual([e["frame"] for e in locks[:2]],[1284,1318])
                    self.assertEqual([e["scale_q32"] for e in locks[:2]],[3*ONE//4]*2)
                    cleared, = [e for e in events if e["kind"]=="lock_cleared"]
                    interrupted, = [e for e in events if e["kind"]=="lock_attack_interrupted"]
                    self.assertEqual((cleared["frame"],cleared["stacks"],interrupted["hit_frame"]),(1288,1,1299))
                else:
                    baseline = impacts[0]["position"][1]
                    self.assertEqual([e["frame"] for e in locks[:2]],[1284,1299])
                    self.assertGreater(locks[1]["scale_q32"],locks[0]["scale_q32"])

    def test_lock_speed_continues_through_an_ordinary_move_checkpoint(self):
        class CheckpointTables(PinnedTables):
            def read(self, relative):
                table=super().read(relative)
                if relative!="levels/obt/main/level_sub_03-3-1.json":
                    return table
                table=deepcopy(table)
                first,*later=table["waves"][0]["fragments"][0]["actions"]
                first["count"]=1
                for action in later:
                    action["preDelay"]+=100
                route=table["routes"][first["routeIndex"]]
                checkpoint=deepcopy(route["checkpoints"][-1])
                checkpoint["position"]["col"]=3
                route["checkpoints"].append(checkpoint)
                return table

        sample=Path(__file__).resolve().parents[1]/"examples/S3-6-logos-s2-y.json"
        request=json.loads(sample.read_bytes())
        request["end_frame"]=1870
        interrupted=[dict(frame=1288,state="freeze"),dict(frame=1304,state="clear")]
        for controls,escape in (([],1681),(interrupted,1679)):
            with self.subTest(controls=controls), patch("arkengine.logos_stage.prepare_continuous_ranged",side_effect=_durable_wave):
                result=run_caster_stage(CheckpointTables(),dict(request,caster_control=controls))
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1870))
                self.assertEqual([(e["frame"],e["instance"]) for e in result["escapes"]],[(escape,"w0-f0-a0-n0")])
                hits=[e for e in result["events"] if e["kind"]=="lock_hit"]
                self.assertGreater(hits[0]["position"][1],3)
                self.assertLess(hits[-1]["position"][1],3)
                self.assertGreater(hits[-1]["scale_q32"],hits[0]["scale_q32"])

    def test_living_lock_expires_on_idle_poll_or_when_replacement_is_hit(self):
        tables = PinnedTables()
        request = json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-logos-s2-y.json").read_bytes())
        old_target = "w0-f0-a0-n0"
        for immediate_replacement in (False,True):
            def prepared(*args, **kwargs):
                wave = _durable_wave(*args, **kwargs)
                world = wave[-1]
                snapshot = world.snapshot

                def observe(frame):
                    rows = snapshot(frame)
                    if frame>=1346 and immediate_replacement:
                        return [row for row in rows if row["id"]!=old_target]
                    return [] if frame==1346 else rows

                world.snapshot = observe
                return wave

            with self.subTest(replacement=immediate_replacement), patch("arkengine.logos_stage.prepare_continuous_ranged", side_effect=prepared):
                tables.begin_scene()
                events = run_caster_stage(tables,request)["events"]
                cleared, = [e for e in events if e["kind"]=="lock_cleared"]
                hit, = [e for e in events if e["kind"]=="lock_hit" and e["frame"]>1344]
                self.assertEqual((cleared["target"],cleared["stacks"],hit["scale_q32"]),(old_target,5,3*ONE//4))
                if immediate_replacement:
                    self.assertEqual((cleared["frame"],cleared["reason"],hit["frame"]),(1359,"target_changed",1359))
                    self.assertNotEqual(hit["target"],old_target)
                else:
                    self.assertEqual((cleared["frame"],cleared["reason"],hit["frame"]),(1346,"attack_state_exit",1362))
                    self.assertEqual(hit["target"],old_target)

    def test_skill_to_lock_and_talent_projectiles(self):
        t = PinnedTables()
        scene = dict(kind="logos_s2_scene",frame=0,end_frame=490,rows=7,cols=9,view="Front",round_position=True,
                     placement=dict(row=3,col=1,tile_z=-.2,direction="RIGHT"),
                     enemy=dict(row=3,col=3,tile_z=0,radius=.2,prefab="enemy_1002_nsabr",level="NORMAL",
                                hp_q32=100000*ONE,arts_resistance_q32=20*ONE))
        outcomes = [dict(mount=i%6,birth_delay_seconds=.1 if i%2 else 0) for i in range(15)]
        for level in (1,2,3):
            card = resolve_caster_loadout(t,"逻各斯",2,"D",module_level=level)
            r = execute_caster_event(t,card,dict(scene,talent_procs=outcomes))
            self.assertEqual(r["first_attack_start"],301)
            self.assertEqual(r["fixed_predelay_resumes"],14)
            self.assertEqual([e["frame"] for e in r["events"] if e["kind"]=="lock_hit"][:3],[314,329,344])
            self.assertEqual([e["frame"] for e in r["events"] if e["kind"]=="talent_impact"][:3],[320,340,353])
            self.assertEqual([e["frame"] for e in r["element_events"] if e["kind"]=="burst_start"],[419])
            follow = [e for e in r["element_events"] if e.get("source")=="logos_delta_talent"]
            self.assertEqual(bool(follow),level>=2)
        for module,expected_mounts in ((None,[3]),("Y",[3,1])):
            other=resolve_caster_loadout(t,"逻各斯",2,module)
            out=execute_caster_event(t,other,dict(scene,seed=74))
            first=[e for e in out["events"] if e["kind"]=="talent_projectile" and e["frame"]==374]
            self.assertEqual([e["mount"] for e in first],expected_mounts)
            self.assertFalse(any(e["kind"]=="burst_start" for e in out["element_events"]))
        unrolled = execute_caster_event(t,card,dict(scene,talent_procs=[]))
        self.assertEqual((unrolled["stop"],unrolled["through_frame"]),("talent_draw_needed",314))
        normal = execute_caster_event(t,card,dict(scene,talent_procs=[False]*15))
        self.assertEqual([e["frame"] for e in normal["element_events"] if e["kind"]=="burst_start"],[464])
        from arkengine.battle_random import BattleRandom
        stream = BattleRandom(74)
        seeded = execute_caster_event(t,card,scene,stream=stream)
        self.assertEqual(seeded,execute_caster_event(t,card,dict(scene,seed=74)))
        bullets = [e for e in seeded["events"] if e["kind"]=="talent_projectile"]
        self.assertEqual([(e["frame"],e["mount"],e["impact_frame"]) for e in bullets[:2]],[(374,3,388),(389,3,404)])
        self.assertEqual([e["frame"] for e in seeded["element_events"] if e["kind"]=="burst_start"],[434])
        self.assertEqual(stream.draws,sum(3 if e["triggered"] else 1 for e in seeded["events"] if e["kind"]=="first_talent_dice"))


if __name__=="__main__":
    unittest.main()
