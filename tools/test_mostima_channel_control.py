from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.caster_model import run_caster
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_caster_special_start import INDEX, META, META_SHA
from tools.verify_mystic_rounding import DIGEST, LIB


class MostimaControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.sample = json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-mostima-s2-y.json").read_bytes())

    def replay(self,*controls):
        return run_caster_stage(self.tables,dict(self.sample,scene_model="caster_combat",owner_channel_events=list(controls)))

    def test_completed_channel_returns_to_primary_centered_splash(self):
        request = dict(self.sample, end_frame=1910, scene_model="caster_combat",
                       clock=dict(self.sample["clock"], fragment_start_frame=1000))
        result = run_caster_stage(self.tables, request)
        self.assertEqual((result["status"], result["through_frame"]), ("channel_finished", 1910))
        self.assertEqual(result["hits"], [])
        self.assertEqual(result["ordinary_attacks"], [dict(frame=1882,target="w0-f1-a0-n0",hit_frame=1904)])
        self.assertEqual([(e["frame"], e["id"], e["hp_after_q32"]) for e in result["ordinary_hits"]],
                         [(1904, "w0-f1-a0-n0", 2134598847200), (1904, "w0-f1-a0-n1", 2134598847200)])

    def test_target_free_birth_cannot_change_a_same_frame_pulse(self):
        from arkengine.opening_scene import load_opening_scene

        tables=PinnedTables()
        request=dict(self.sample,scene_model="caster_combat",clock=dict(self.sample["clock"],fragment_start_frame=1279))
        level=load_opening_scene(tables=tables,stage_id=request["stage_id"]).level
        actions=level["waves"][0]["fragments"][0]["actions"]
        actions[1:]=[]
        actions[0]["count"]=1
        level["waves"][0]["fragments"][1:]=[]
        level["waves"][1:]=[]
        route=level["routes"][0]
        route["startPosition"]=dict(row=4,col=3)
        route["checkpoints"][0]["position"]=dict(row=4,col=2)

        blocked=run_caster_stage(tables,request)
        self.assertEqual((blocked["reason"],blocked["through_frame"]),("spawn_order_at_pulse_needs_coroutine_index",1370))
        target="w0-f0-a0-n0"
        hidden=run_caster_stage(tables,dict(request,enemy_target_free=[dict(id=target,start_frame=1371,end_frame=1371)]))
        self.assertEqual(hidden["through_frame"],1401)
        self.assertEqual(hidden["pulse_targets"],[dict(frame=1371,targets=[]),dict(frame=1401,targets=[target])])

    def test_stage_channel_cancels_an_unreleased_attack_and_resumes_after_control(self):
        deploy, press = self.sample["actions"]
        base = dict(self.sample, scene_model="caster_combat", end_frame=1460)
        early = run_caster_stage(self.tables, dict(base, actions=[deploy, dict(press, frame=1390)]))
        late = run_caster_stage(self.tables, dict(base, actions=[deploy, dict(press, frame=1396)]))
        stunned = run_caster_stage(self.tables, dict(base, owner_channel_events=[
            dict(kind="stunned", frame=1371, phase="owner_tick", end_frame=1410),
        ]))
        self.assertEqual(early["ordinary_attacks"], late["ordinary_attacks"])
        self.assertEqual(early["ordinary_hits"], [])
        self.assertEqual([e["frame"] for e in late["ordinary_hits"]], [1393, 1393])
        self.assertEqual((stunned["status"], stunned["through_frame"], stunned["hits"]),
                         ("channel_interrupted", 1460, []))
        self.assertEqual([e["frame"] for e in stunned["ordinary_hits"]], [1433, 1433])

    def test_enemy_windup_stops_at_next_enemy_update(self):
        for state in ("ATTACK","COMBAT"):
            for spell,immune,allowed in ((103,False,False),(101,False,True),(100,False,True),(103,True,True)):
                row=dict(id="enemy",hp=50000,res=0,stun_immune=immune,
                         enemy_action=dict(state=state,start_frame=98,spell_frame=spell))
                req=dict(loadout=dict(operator="莫斯提马",skill=2,module="Y"),
                         events=[dict(kind="channel_hit",frame=101,actual_attack=1000,targets=[row])])
                hit=run_caster(self.tables,req)["events"][0]["result"]["result"]["hits"][0]
                self.assertEqual(hit["enemy_action"],dict(state=state,spell_allowed=allowed,
                                 windup_interrupted=not allowed,stun_state_frame=None if immune else 102))

    def test_native_control_and_interruption_branches(self):
        image=LIB.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(),DIGEST)
        check_sites(image,{
            "skill_or_attack_state":{
                0x2af7368:"bl #0x274a1c0",0x2af736c:"tbnz w0, #0, #0x2af73c0",
                0x2af73b0:"ldr x9, [x8, #0x250]",0x2af73bc:"tbz w0, #0, #0x2af7494",
                0x2af67e0:"bl #0x274a564",0x274a5dc:"bl #0x274a5fc",
                0x274a22c:"bl #0x274a27c",0x274a238:"bl #0x274a334",0x274a244:"bl #0x274a3c0",
                0x274a250:"bl #0x274a44c",0x274a270:"bl #0x274a4d8"},
            "interrupt_issued_ability":{
                0x2af75e4:"ldr x2, [x8, #0x4c0]",0x29e5800:"b #0x29d838c",
                0x29d8424:"ldr x9, [x8, #0x3a0]",0x29d8434:"cbz w8, #0x29d8474",
                0x2629254:"mov w1, #1",0x2629258:"ldr x4, [x8, #0x550]",
                0x2634a4c:"bl #0x2627d58",0x2634a50:"tbz w0, #0, #0x2634bc8"},
            "spell_permission_on_a_character":{
                0x2634a38:"ldr x9, [x8, #0x670]",0x263059c:"ldr x9, [x8, #0x9c0]",
                0x275eca0:"str wzr, [x19]",0x275ecac:"mov w0, #1",0x26305c8:"ldr x9, [x8, #0x680]"},
            "ordinary_enemy_stun_state":{
                0x2b16940:"bl #0x274a27c",0x2b1694c:"mov w1, #4",0x2b16b10:"ldr x9, [x8, #0x3a0]",
                0x2b18e78:"bl #0x274a27c",0x2b191ac:"ldr x2, [x8, #0x3a0]",0x2b10f64:"bl #0x274e3b0",
                0x2b10fa4:"b #0x275ec20",0x2b1942c:"bl #0x274a27c"},
            "slow_aura_validates_independently_of_attack":{
                0x3006c44:"ldp x3, x2, [x8, #0x190]",0x2accdcc:"b #0x2a6cc44",0x2a75104:"b #0x2a79340",
                0x2a793b4:"cbz w8, #0x2a7969c",0x2a793e8:"cbnz w9, #0x2a79460",0x2a79404:"bl #0x274e128",
                0x2a79408:"tbnz w0, #0, #0x2a79694",0x2a7969c:"mov w0, #1"}
        },{0x2748000:-0x40000,0x29d8000:0,0x2628000:-0x30000,0x2b18000:-0x30000,0x2a78000:0x30000})
        metadata=META.read_bytes()
        self.assertEqual(hashlib.sha256(metadata).hexdigest(),META_SHA)
        def read(fmt,offset):
            raw=bytes(metadata[i] ^ (0x66 if i<4096 or (i-4096)%65536<16384 else 0)
                      for i in range(offset,offset+struct.calcsize(fmt)))
            return struct.unpack(fmt,raw)
        header=read("<68I",0)
        with closing(sqlite3.connect(INDEX.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            for name,bindings in {
                    "Character":{0x9c0:"Entity.CanDoAbilitySpellOn"},
                    "CastSkill":{0x250:"CastSkill.get_stateUninterruptible",0x4c0:"CastSkill.InterruptIfNot"},
                    "ChannelingMeleeAttack":{0x3a0:"Ability.InterruptIfNot",0x550:"Ability.FinishIfNot",
                        0x670:"AbilityStandard.OnSpellStart",0x680:"AbilityStandard.ExecuteSpell"}}.items():
                offset,=db.execute("select source_offset from types where image_id=0 and name=? and namespace like 'Torappu.Battle%'",(name,)).fetchone()
                typ=read("<17I8H2I",offset)
                for address,expected in bindings.items():
                    idx=typ[14]+(address-0x140)//16
                    word,=read("<I",header[36]+4*idx)
                    value,=db.execute("select t.name||'.'||m.name from methods m join types t on t.id=m.type_id where m.id=?",
                                      ((word-0x60000001)//2,)).fetchone()
                    self.assertEqual(value,expected)

    def test_interrupt_around_same_coroutine_pulse(self):
        before = self.replay(dict(kind="interrupt",frame=1401,phase="before_pulse"))
        after = self.replay(dict(kind="interrupt",frame=1401,phase="after_pulse"))
        self.assertEqual((before["status"],after["status"]),("channel_interrupted",)*2)
        self.assertEqual([h["frame"] for h in before["hits"]],[1371])
        self.assertGreater(before["hits"][0]["hp_after_q32"],0)
        self.assertEqual([h["frame"] for h in after["hits"]],[1371,1401])
        self.assertEqual(after["hits"][-1]["hp_after_q32"],0)

    def test_owner_state_tick_and_disarm_are_distinct(self):
        stun=self.replay(dict(kind="stunned",frame=1371,phase="owner_tick"))
        self.assertEqual(stun["status"],"channel_interrupted")
        self.assertEqual(stun["hits"],[])
        start=dict(kind="disarm_on",frame=1370,phase="before_pulse")
        disarmed=self.replay(start)
        baseline=self.replay()
        self.assertEqual(disarmed["hits"],baseline["hits"])
        self.assertEqual([h["frame"] for h in disarmed["hits"]],[1371,1401])
        self.assertEqual(disarmed["hits"][-1]["hp_after_q32"],0)
        unresolved=self.replay(dict(start,additional_callbacks="unresolved",frame=1371,phase="after_pulse"))
        self.assertEqual((unresolved["reason"],unresolved["unresolved_frame"]),("additional_disarm_callback_unresolved",1371))
        self.assertEqual([h["frame"] for h in unresolved["hits"]],[1371])
        cleared=self.replay(start,dict(kind="disarm_off",frame=1371,phase="before_pulse"))
        self.assertEqual([h["frame"] for h in cleared["hits"]],[1371,1401])
