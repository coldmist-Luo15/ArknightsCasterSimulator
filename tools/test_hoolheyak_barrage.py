"""专三群星逶迤的三靶控制实验，使用真实 S3-6 普通波次入口和固定的战斗随机流。"""
import hashlib
import json
import sqlite3
import struct
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from arkengine.battle_random import BattleRandom
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_model import execute_caster_event
from arkengine.enemy_elements import EnemyElements
from arkengine.fixed import ONE, mul
from arkengine.hoolheyak_stage import _mass_aura, run_hoolheyak_stage
from arkengine.levitate import ordinary_levitate
from arkengine.volley_damage import _raw_f32
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from arkengine.ranged_stage import prepare_ranged_stage
from tools.verify_mystic_rounding import DIGEST,LIB
from tools.verify_caster_special_start import INDEX
from tools.v079_instructions import check_sites


class HoolheyakBarrage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables=PinnedTables()

    def test_trigger_each_release_then_previous_projectile_impacts_share_stream(self):
        scenario=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        scenario["end_frame"]=1306
        original="w0-f0-a0-n0"
        # 控制局从首轮起手前的随机流开始，直接调用局部取证入口。
        def three_receivers(*args,**kwargs):
            prepared=prepare_ranged_stage(*args,**kwargs)
            world=prepared[-1]
            world.stats[original]["hp"]=50000
            for suffix in (1,2):
                key=f"{original}#{suffix}"
                world.stats[key]=dict(world.stats[original],id=key)
                world.births[key]=dict(world.births[original],instance_id=key,order=world.births[original]["order"]+suffix)
                for f,positions in world.positions.items():
                    if original in positions:
                        positions[key]=positions[original]
                    if original in world.active[f]:
                        world.active[f].add(key)
            return prepared
        with patch("arkengine.hoolheyak_stage.prepare_ranged_stage",side_effect=three_receivers):
            result=run_hoolheyak_stage(self.tables.for_combat(scenario["battle_random_seed"]),scenario)
        letters={original:"A",original+"#1":"B",original+"#2":"C"}
        events=result["events"]
        first,=(e for e in events if e["kind"]=="barrage_start")
        self.assertEqual((first["frame"],letters[first["target"]],first["draws"]),(1271,"C",[0,1]))
        shots=[e for e in events if e["kind"]=="release"]
        self.assertEqual("".join(letters[e["target"]] for e in shots),"AABCCBCAA")
        self.assertEqual([e["draws"][1] for e in shots],[2,3,4,6,8,10,12,14,16])
        hits=[e for e in events if e["kind"]=="impact"]
        self.assertEqual("".join(letters[e["target"]] for e in hits),"AABCCBCAA")
        self.assertEqual([e["draws"][1] for e in hits],[5,7,9,11,13,15,17,18,19])
        self.assertEqual([e["round"] for e in hits if e["levitate_applied"]],[1,6])
        self.assertEqual(result["rng"]["draws"],19)

    def test_selection_only_window_starts_before_trigger_or_resumes_stream(self):
        card=resolve_caster_loadout(self.tables,"霍尔海雅",2,"X")
        event=dict(kind="barrage",frame=1,eligible=["A","B","C"],seed=42)
        full=execute_caster_event(self.tables,card,event)
        self.assertEqual((full["trigger_target"],full["draws"],len(full["targets"])),("C",[0,10],9))
        stream=BattleRandom(42)
        self.assertEqual(stream.select_targets(event["eligible"],1),["C"])
        resumed=execute_caster_event(self.tables,card,dict(event,selection_phase="before_first_release"),stream=stream)
        self.assertEqual((resumed["trigger_target"],resumed["draws"],resumed["targets"]),(None,[1,10],full["targets"]))
        self.assertEqual(full["scope"],"fixed_candidates_selection_only")

    def test_native_flying_receiver_triggers_talent_without_floating_again(self):
        class DroneTables(PinnedTables):
            def read(self, relative):
                table = super().read(relative)
                if relative != "levels/obt/main/level_sub_03-3-1.json":
                    return table
                table = deepcopy(table)
                drone = "enemy_1005_yokai"
                table["enemyDbRefs"].append(dict(useDb=True,id=drone,level=0,overwrittenData=None))
                first,*later = table["waves"][0]["fragments"][0]["actions"]
                first.update(key=drone,count=1)
                table["routes"][first["routeIndex"]]["motionMode"] = "FLY"
                for action in later:
                    action["preDelay"] += 100
                return table

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        result=run_caster_stage(DroneTables(),dict(request,end_frame=1435))
        self.assertEqual(result["stop"],"horizon")
        hits=[e for e in result["events"] if e["kind"]=="impact"]
        self.assertEqual([e["frame"] for e in hits],[1359,1361])
        self.assertTrue(all(e["talent_applies"] and e["silence_accepted"] and not e["levitate_applied"] for e in hits))

    def test_empty_spell_ends_volley_but_old_projectile_arrives(self):
        from arkengine.hoolheyak_stage import _WalkingWave
        original=_WalkingWave.admitted
        def temporary_gap(world,frame,*,after_objects=False):
            if after_objects and frame==1287:
                return []
            return original(world,frame,after_objects=after_objects)
        scenario=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        scenario["end_frame"]=1306
        with patch.object(_WalkingWave,"admitted",temporary_gap):
            result=run_hoolheyak_stage(self.tables.for_combat(scenario["battle_random_seed"]),scenario)
        relevant=[e for e in result["events"] if e["kind"] in ("release","no_target_at_spell","impact")]
        self.assertEqual([(e["frame"],e["kind"],e["round"]) for e in relevant],
                         [(1285,"release",1),(1287,"no_target_at_spell",2),(1291,"impact",1)])
        self.assertEqual(relevant[1]["cancelled_later_rounds"],7)

    def test_tornado_uses_cached_attack_after_withdrawal(self):
        scenario=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s3-x.json").read_bytes())
        # Two spawn-offset draws per enemy precede the three independent tornado draws.
        for frame,alive,damage in ((1239,False,11000037689659),(1240,True,15180051959278)):
            with self.subTest(frame=frame):
                request=dict(scenario,actions=[*scenario["actions"],dict(
                    kind="withdraw",operator_id="char_4027_heyak",frame=frame,phase="after_tick")])
                result=run_caster_stage(self.tables,request)
                self.assertEqual((result["stop"],result["through_frame"]),("horizon",1360))
                hit,=(e for e in result["events"] if e["kind"]=="tornado_hit")
                self.assertEqual((hit["frame"],hit["born_frame"],hit["source_alive"],hit["damage_q32"]),
                                 (1240,1227,alive,damage))
                self.assertTrue(hit["levitate_applied"])

    def test_weightless_keeps_weight_four_airborne_for_full_duration(self):
        scenario=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        scenario["end_frame"]=1306
        for mass,duration in ((3,ONE),(4,ONE),(5,ONE//2)):
            def receiver(*args,**kwargs):
                prepared=prepare_ranged_stage(*args,**kwargs)
                prepared[-1].stats["w0-f0-a0-n0"].update(mass_level=mass,hp=50000)
                return prepared
            with patch("arkengine.hoolheyak_stage.prepare_ranged_stage",side_effect=receiver):
                result=run_hoolheyak_stage(self.tables.for_combat(scenario["battle_random_seed"]),scenario)
            hit,=(e for e in result["events"] if e["kind"]=="impact" and e["levitate_applied"])
            self.assertEqual((hit["frame"],hit["round"],hit["initial_levitate_lifetime_q32"]),(1295,3,duration))

    def test_weightless_rechecks_hp_on_the_receiver_clock(self):
        from types import SimpleNamespace

        card=resolve_caster_loadout(self.tables,"霍尔海雅",2,"X")
        evidence=caster_prefab_evidence(self.tables,card["operator_id"],2,module_id=card["module"],module_level=3)
        enemy=dict(id="target",row=2,col=2,hp=5000,mass_level=4,levitate_immune=False)
        for shot_frame,duration in ((111,ONE//2),(112,ONE)):
            with self.subTest(shot_frame=shot_frame):
                state=EnemyElements(self.tables,enemy_level="NORMAL",hp_q32=5000*ONE)
                wave=SimpleNamespace(world=SimpleNamespace(stats={"target":enemy}),states={"target":state},
                    step=state.step,radii={"target":.2},cells=[(2,2)],
                    by_id=lambda key,frame,**order: enemy if frame>=100 else None)
                aura=_mass_aura(self.tables,card,evidence,wave,99)
                observed={}
                for frame in range(100,125):
                    aura.advance({})
                    if frame==shot_frame:
                        state.receive_ordinary(frame,source="ally",damage_type="arts",
                                               attack_q32=1500*ONE,mitigation_q32=0)
                    weight=aura.weight(enemy)
                    observed[frame]=ordinary_levitate(1,dict(raw_airborne=False,mass_level=weight,levitate_immune=False))
                    aura.contacts(frame)
                self.assertEqual(observed[112]["initial_levitate_lifetime_q32"],duration)
                self.assertEqual(observed[124]["initial_levitate_lifetime_q32"],ONE//2)

    def test_weightless_restores_mass_on_a_native_wave_after_damage(self):
        scenario=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        scenario["end_frame"]=1300
        for hp,duration in ((3500,ONE//2),(4000,ONE)):
            def receiver(*args,**kwargs):
                prepared=prepare_ranged_stage(*args,**kwargs)
                prepared[-1].stats["w0-f0-a0-n0"].update(mass_level=4,hp=hp)
                return prepared
            with self.subTest(hp=hp),patch("arkengine.hoolheyak_stage.prepare_ranged_stage",side_effect=receiver):
                result=run_hoolheyak_stage(self.tables.for_combat(scenario["battle_random_seed"]),scenario)
                hits=[e for e in result["events"] if e["kind"]=="impact"]
                self.assertEqual([e["frame"] for e in hits[:3]],[1291,1293,1295])
                self.assertEqual(hits[2]["initial_levitate_lifetime_q32"],duration)

    def test_y_fragility_attaches_on_poll_following_half_health(self):
        scenario=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-hoolheyak-s2-x.json").read_bytes())
        scenario["squad"][0]["module"]="uniequip_003_heyak"
        scenario["end_frame"]=1306
        for hp,first_boost in ((2200,1300),(4400,1306)):
            def receiver(*args,**kwargs):
                prepared=prepare_ranged_stage(*args,**kwargs)
                prepared[-1].stats["w0-f0-a0-n0"].update(mass_level=4,hp=hp)
                return prepared
            with self.subTest(hp=hp),patch("arkengine.hoolheyak_stage.prepare_ranged_stage",side_effect=receiver):
                result=run_hoolheyak_stage(self.tables.for_combat(scenario["battle_random_seed"]),scenario)
                hits={e["frame"]:e for e in result["events"] if e["kind"]=="impact"}
                base=hits[1295]["damage_q32"]
                self.assertLess(hits[first_boost-2]["hp_after_q32"],hp*ONE//2)
                self.assertEqual(hits[first_boost-2]["damage_q32"],base)
                self.assertEqual(hits[first_boost]["damage_q32"],mul(base,_raw_f32(1.2)))

    def test_native_trigger_and_reselect_calls(self):
        image=LIB.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(),DIGEST)
        check_sites(image,{"宿主取得同对象选择器以及两处重选调用":{
            0x2acad90:"bl #0x6665928",0x2acad94:"str x0, [x19, #0x30]!",0x2ac44fc:"ldr x19, [x20, #0x30]",
            0x2ac4524:"bl #0x2a79ae4",0x2fb9c64:"bl #0x2fb9cac",0x2fb9d20:"bl #0x2631ff0",
            0x2fb9c68:"tbz w0, #0, #0x2fb9c74",0x2fb9c88:"ldrb w8, [x19, #0x2a9]",
            0x2634854:"tbz w0, #0, #0x2634b9c",0x2634928:"tbz w0, #0, #0x2634b9c",0x2634bc8:"mov w21, wzr",
        },"光环接触调度及实际挂载":{
            0x2ff9f30:"b #0x2ffaa7c",0x2ffab5c:"b #0x267d928",0x2ff9688:"bl #0x2750930",
        },"目标实际血量比例与周期回调":{
            0x3253864:"bl #0x431f254",0x3253878:"bl #0x274becc",0x32538a8:"br x4",
            0x274bf68:"bl #0x27480cc",0x274bf74:"bl #0x2748144",0x274bf9c:"bl #0x98a6fa4",
            0x98a2574:"bl #0x98a6d98",0x98a2590:"b #0x98a7bb4",
            0x98a27e0:"bl #0x98a6e30",0x98a27fc:"b #0x98a7bc0",
            0x26da15c:"bl #0x3e38bc8",0x26dab64:"bl #0x3e385a4",0x26dfcdc:"bl #0x26dccd8",
        }},{0x2ac8000:-0x40000,0x2fb8000:0x10000,0x2ff8000:0x30000,0x2748000:-0x40000,0x26d8000:0})
        ptr=lambda address:struct.unpack_from("<Q",image,address-4096)[0]
        spec=(ptr(ptr(0xcad7988))>>1)&0xfffffff
        pos=0xa118124+12*spec-0x30000
        method,klass,inst=struct.unpack("<iii",bytes(b^24 for b in image[pos:pos+12]))
        type_args=ptr(ptr(0xc898c68)+8*inst)
        typ=ptr(ptr(ptr(type_args+8)))
        self.assertEqual((spec,method,klass,inst,ptr(type_args),typ),(287775,278658,-1,11137,1,11348))
        with closing(sqlite3.connect(INDEX.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            self.assertEqual(db.execute("SELECT t.name,m.name FROM methods m JOIN types t ON t.id=m.type_id WHERE m.id=?",(method,)).fetchone(),("Component","GetComponent"))
            self.assertEqual(db.execute("SELECT name FROM types WHERE id=?",(typ,)).fetchone(),("TargetSelector",))
            fields=db.execute("SELECT f.name FROM fields f WHERE f.type_id=13336 ORDER BY f.id").fetchall()
            index=fields.index(("_castToFirstRoundTargetLocationsAtProjectileBirth",))
            self.assertEqual(struct.unpack_from("<i",image,ptr(0xcbe6800+8*13336)+4*index),(0x2a9,))
        parts=caster_prefab_evidence(self.tables,"char_4027_heyak",2,skill_level=10)["character"]["components"]
        mode,=(p["fields"] for p in parts if p["path"]=="Modes/S2" and p["script"]=="UnitMode")
        host,=(p for p in parts if p["id"]==mode["_attackTrigger"]["m_PathID"])
        attack,=(p for p in parts if p["id"]==mode["_attack"]["m_PathID"])
        selector,=(p for p in parts if p["id"]==attack["fields"]["_selector"]["m_PathID"])
        self.assertEqual((host["id"],attack["id"],selector["id"]),(-8151725649137365587,-1999668066054632019,213616466132012461))
        self.assertEqual((host["path"],host["script"],selector["script"],attack["fields"]["_alwaysIncludeTarget"]),
                         (selector["path"],"SelectorTrigger","RandomSelector",0))
