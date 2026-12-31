"""Verify CN V079's nearest-range tie comparator against an actual Mantra S2 chain."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
from unittest.mock import patch

from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from arkengine.ranged_stage import MovingTargets
from arkengine.continuous_ranged import RangedStageTargets
from arkengine.target_priority import _rank_by_remaining_distance
from arkengine import mantra_chain_stage
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    sites=check_sites(image,{"f32_squared_distance":{0x2a67df4:"fadd s8, s0, s1",0x2a67e18:"fadd s9, s0, s1",
        0x2a67e30:"bl #0x98a36e4",0x2a67e5c:"bl #0x98a366c",0x98a36f4:"cset w0, gt",0x98a367c:"cset w0, mi"},
        "raw_hatred_descending":{0x2a67ea0:"ldr x9, [x8, #0x440]",0x2a67ec8:"ldr x9, [x8, #0x440]",
            0x2a67ef8:"bl #0x98a24e8",0x2a67efc:"tbnz w0, #0, #0x2a67e38",0x2a67f70:"bl #0x98a2754",
            0x2afd4d4:"bl #0x2afc81c",0x2afd4ec:"fneg s0, s8",0x2afd55c:"bl #0x274d974"},
        "unsigned_allocation_id_ascending":{0x2a67f78:"ldr w8, [x20, #0x18]",0x2a67f80:"cmp w8, w9",
            0x2a67f88:"cneg w0, w8, hs",0x26d691c:"ldr w0, [x0, #0x18]",0x26d7244:"add w9, w9, #1",
            0x26d724c:"str w9, [x19, #0x18]"},
        "ordinary_death_pose_and_delayed_recycle":{
            0x2b107fc:"cmp w0, #1",0x2b10800:"b.ne #0x2b10838",
            0x2b12110:"mov w9, #0x3f800000",0x2b12118:"str w9, [x19, #0x4d8]",
            0x2b16dd4:"ldrb w8, [x0, #0x303]",0x2b16dd8:"cbz w8, #0x2b16df4",0x2b16df0:"str w8, [x0, #0x4d8]",
            0x2affb64:"ldr s0, [x19, #0x4d8]",0x27598d4:"cmp w19, #2",0x27598d8:"b.eq #0x27598e4",
            0x2cf693c:"bl #0x275986c",0x2cf696c:"b #0x2757a6c",0x2757b10:"b #0x26d7130",
            0x26d71e4:"b #0x2697cac",0x2697b00:"b #0x2688634",0x2697ed4:"bl #0x2695428",
            0x2697f60:"bl #0x49ce250",0x26d72c8:"str wzr, [x19, #0x18]"},
        "pool_wait_uses_coroutine_pass_after_objects":{
            0x2697ed4:"bl #0x2695428",0x2695bd0:"bl #0x26746b8",0x2695c00:"fdiv s9, s9, s8",
            0x2695c50:"add w8, w8, #1",0x2695c54:"cmp w8, w9",0x2695c5c:"b.lt #0x2695cc8",
            0x2697250:"bl #0x2696da0",0x2697258:"ldr x22, [x19, #0x20]",
            0x2696cf4:"ldr x1, [x19, #0x20]",0x2696cfc:"bl #0x7517990",0x2696d44:"bl #0x2696da0",
            0x2696fe0:"cbnz x0, #0x2696e70"},
        "valid_target_snaps_to_mount_and_anchors_next_search":{
            0x2e62770:"tbnz w0, #0, #0x2e6277c",0x2e627a8:"bl #0x29396c4",
            0x2e04bec:"bl #0x9b4115c",0x2e04c08:"bl #0x2b5b284",0x2e04c0c:"b #0x2e04c78",
            0x2e04fb8:"blr x9",0x2e05174:"bl #0x2e05908",0x2e051d8:"bl #0x2a63784",
            0x2e05370:"bl #0x2e627cc",0x2e0552c:"str w8, [x19, #0x10c]"},
        "invalid_mount_keeps_cached_destination_and_selects_from_projectile":{
            0x293bd60:"bl #0x292f790",0x293bd64:"tbz w0, #0, #0x293bd78",
            0x293bd78:"ldp s0, s1, [x19, #0x5c]",0x293bd7c:"ldr s2, [x19, #0x64]",
            0x2e5a6dc:"stp s0, s1, [x19, #0x5c]",0x2e62778:"cbz w8, #0x2e627ac",
            0x2e49db0:"bl #0x2b5b284",0x2e49df8:"br x2",
            0x2e04c10:"ldrb w8, [x19, #0xc7]",0x2e04c14:"cbz w8, #0x2e04c80",
            0x2e051d8:"bl #0x2a63784"}},
        {0x2758000:0,0x2938000:0x10000,0x2e48000:-0x40000,0x2e58000:0})
    assert image[0x9d87205]==121 and 0x2e5a4c0+4*image[0x9d87205]==0x2e5a6a4
    assert struct.unpack_from("<I",image,0x9d8c254)[0]==0xb727c5ac
    assert struct.unpack_from("<I",image,0x9d7e49c)[0]==0x3727c5ac
    base=LIB.parents[3]
    meta=(base/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    assert hashlib.sha256(meta).hexdigest()=="cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    def unpack(fmt,offset):
        size=struct.calcsize(fmt)
        return struct.unpack(fmt,bytes(meta[i]^(102 if i<4096 or (i-4096)%65536<16384 else 0) for i in range(offset,offset+size)))
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        names=[r[0] for r in db.execute("select name from fields where type_id=11539 order by id")]
        pointer,=struct.unpack_from("<Q",image,0xcbe5800+11539*8)
        assert pointer==0x9e7c394
        assert [struct.unpack_from("<I",image,pointer+names.index(k)*4)[0] for k in
                ("_useSpecificDeadAnim","m_delayToRecycle")]==[0x303,0x4d8]
        offset,=db.execute("select source_offset from types where id=11539 and name='Enemy'").fetchone()
        start=unpack("<17I8H2I",offset)[14]
        word,=unpack("<I",unpack("<68I",0)[36]+4*(start+(0x440-0x140)//16))
        assert db.execute("select m.name from methods m where m.id=?",((word&0x1fffffff)>>1,)).fetchone()==("get_hatred",)
    path=Path(__file__).resolve().parents[1]/"examples/mantra-s2-equal-distance.json"
    event,=json.loads(path.read_bytes())["events"]
    tables=PinnedTables()
    card=resolve_caster_loadout(tables,"真言",2,"X")
    branches={}
    for label,a,b in (("shorter_exit",3.08,3.04),("equal_exit",3.08,3.08),("opposite_exit",3.04,3.08)):
        q=deepcopy(event)
        q["secondaries"][0]["distance_to_exit"]=a
        q["secondaries"][1]["distance_to_exit"]=b
        result=execute_caster_event(tables,card,q)
        hits=[(e["frame"],e["target"]) for e in result["events"] if e["kind"]=="bounce_impact"]
        assert hits==([(256,2),(257,1)] if label=="shorter_exit" else [(256,1),(257,2)])
        branches[label]=hits
    q["secondaries"][0].update(instance_uid=99,distance_to_exit=b)
    assert next(e["target"] for e in execute_caster_event(tables,card,q)["events"] if e["kind"]=="bounce_impact")==2
    # Four overlapping receivers compete for the three bounces. Changing only one route
    # distance changes who takes actual damage by the end of this projectile's life.
    q=deepcopy(event)
    template=q["secondaries"][0]
    q["secondaries"]=[dict(template,distance_to_exit=3.08,instance_uid=i) for i in (10,11,12,13)]
    for label,route,expected in (("four_equal",3.08,[1,2,3]),("fourth_higher_hatred",3.04,[4,1,2])):
        q["secondaries"][3]["distance_to_exit"]=route
        result=execute_caster_event(tables,card,q)
        actual=[h["target"] for h in result["events"] if h["kind"]=="bounce_impact"]
        assert actual==expected
        for i,receiver in enumerate(result["receivers"][1:],start=1):
            assert (receiver["hp_q32"] < template["hp_q32"]) == (i in expected)
        branches[label]=actual
    # Both routes stay in the same 0.1-distance bucket. HATRED_DES and NearestRangeSelector differ.
    spawn={"old":dict(enemy="walker",route=0,spawn_frame=1),"new":dict(enemy="walker",route=0,spawn_frame=2)}
    hist={100:[("free_motion_sample",dict(instance_id=k,row=3,col=col,leg_source="leg",active_ticks=30))
               for k,col in (("old",1.92),("new",1.96))]}
    def legs(enemy,route):
        return {"leg":({"row":3,"col":5},"col",1,0)}
    args=(spawn,hist,spawn.keys(),100,legs)
    by_frame=dict.fromkeys(spawn,100)
    assert _rank_by_remaining_distance(*args,frame_by_target=by_frame)["target"]=="old"
    assert _rank_by_remaining_distance(*args,frame_by_target=by_frame,nearest_tie=True)["target"]=="new"
    # Isolate the in-flight race. Both runs use the normal moving-wave handler;
    # only primary HP and the arrival time of an already released ordinary hit
    # are controlled. The ordinary hit itself and later bounces calculate damage.
    request=json.loads((path.parent/"S3-6-mantra-s2-x.json").read_bytes())
    request["actions"][1]["frame"]=1300
    request["end_frame"]=1368
    primary="w0-f0-a0-n0"
    prepare=mantra_chain_stage.prepare_continuous_ranged
    source=mantra_chain_stage.MantraCrossbowWave
    moving=source.impacts
    def delayed_hit(arrival):
        queued=[]
        def impacts(owner,frame):
            for hit in moving(owner,frame):
                if hit[:2]==(primary,1285):
                    queued.append(hit)
                else:
                    yield hit
            if frame==arrival:
                assert len(queued)==1
                yield queued.pop()
        return impacts
    def weak_primary(*args,**kwargs):
        ctx=prepare(*args,**kwargs)
        ctx[-1].stats[primary]["hp"]=500
        return ctx
    dead_trace={}
    for arrival in (1332,1335):
        with (patch.object(mantra_chain_stage,"prepare_continuous_ranged",weak_primary),
              patch.object(source,"impacts",delayed_hit(arrival))):
            scenario=run_caster_stage(tables,request)
        reached=[e for e in scenario["events"] if e["frame"]==1334 and e.get("target")==primary and e["kind"] in
                 ("reached_retained_dead_target","primary_impact")]
        assert len(reached)==1
        assert reached[0]["kind"]==("reached_retained_dead_target" if arrival==1332 else "primary_impact")
        first=next(e for e in scenario["events"] if e["kind"]=="bounce_impact")
        assert (first["frame"],first["target"],first["hp_after_q32"])==(1342,"w0-f0-a0-n1",2157791491290)
        dead_trace[arrival]=[reached[0]["kind"],first["target"],first["hp_after_q32"]]
    profile=mantra_chain_stage.mantra_bounce_profile
    recycle_trace={}
    for speed,arrival,kind,next_frame in (
            (1.29,1360,"reached_retained_dead_target",1364),
            (1.26,1361,"reached_invalid_target_mount",1365)):
        def slower_chain(*args,**kwargs):
            return dict(profile(*args,**kwargs),speed=speed)
        with (patch.object(mantra_chain_stage,"prepare_continuous_ranged",weak_primary),
              patch.object(source,"impacts",delayed_hit(1331)),
              patch.object(mantra_chain_stage,"mantra_bounce_profile",slower_chain)):
            scenario=run_caster_stage(tables,dict(request,end_frame=1379))
        chain=[e for e in scenario["events"] if e.get("release_frame")==1330]
        assert (chain[0]["frame"],chain[0]["kind"],chain[0]["target"])==(arrival,kind,primary)
        successor=next(e for e in chain if e["kind"]=="bounce_impact")
        assert (successor["frame"],successor["target"],successor["hp_after_q32"])==(next_frame,"w0-f0-a0-n1",2157791491290)
        recycle_trace[speed]=[arrival,kind,next_frame]
    invalid_trace={}
    veen=json.loads((path.parent/"S3-6-veen-s3-y.json").read_bytes())
    veen["end_frame"]=2050
    for name,scene,key,arrive,next_target,next_early,next_normal,arrive_kind,hit_kind,hp_field in (
            ("mantra",request,primary,1334,"w0-f0-a0-n1",1341,1342,"primary_impact","bounce_impact","hp_after_q32"),
            ("veen",veen,"w0-f0-a1-n1",2004,"w0-f0-a1-n2",2020,2020,"bounce_hit","bounce_hit","hp_q32")):
        invalid_trace[name]={}
        for missing in (arrive-1,arrive+1):
            tracked=RangedStageTargets if name=="mantra" else MovingTargets
            by_id=tracked.by_id
            def invalid(wave,target,frame,**observation):
                if target==key and frame>=missing:
                    return None
                return by_id(wave,target,frame,**observation)
            with patch.object(tracked,"by_id",invalid):
                result=run_caster_stage(tables,scene)
            impact,=[e for e in result["events"] if e["frame"]==arrive and e.get("target")==key
                     and e["kind"] in ("reached_invalid_target_mount",arrive_kind)]
            gone=missing<arrive
            assert impact["kind"]==("reached_invalid_target_mount" if gone else arrive_kind)
            assert (hp_field in impact)==(not gone)
            follow=next(e for e in result["events"] if e["frame"]>arrive and e["kind"]==hit_kind and e["target"]==next_target)
            assert follow["frame"]==(next_early if gone else next_normal)
            assert follow[hp_field]<1550*(1<<32)
            invalid_trace[name][missing]=[impact["kind"],follow["frame"],follow[hp_field]]
    return dict(native_instructions={k:len(v) for k,v in sites.items()},differential=branches,
                controlled_dead_trace=dead_trace,controlled_recycle_trace=recycle_trace,
                controlled_invalid_trace=invalid_trace)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
