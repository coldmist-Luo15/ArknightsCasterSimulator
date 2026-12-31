"""Cross-check Veen's release order, storage filters and moving targets on S3-6."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import struct
from unittest.mock import patch
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,arm64_const as R

from arkengine.caster_prts import _records
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from arkengine.veen_bounce_battle import _bounce_pool,_sort_bounce_hit_counts
from arkengine import veen_stage
from arkengine.fixed import ONE
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def _native_hit_sorts(image):
    cpu=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    cpu.mem_map(0x100000,0x20000)
    cpu.mem_map(0x7340000,0x2000)
    cpu.mem_write(0x7340000,image[0x7340000:0x7342000])
    cpu.mem_map(0x243b000,0x1000)
    cpu.mem_write(0x243b9b0,bytes.fromhex("c0035fd6"))  # IL2CPP write barrier; store already executed
    metadata=0x102000
    cpu.mem_write(metadata,struct.pack("<Q",metadata)*128)
    cpu.mem_write(metadata+0x136,b"\1")
    delegate=0x105000
    cpu.mem_write(delegate+0x18,struct.pack("<Q",0x106000))
    cpu.mem_write(0x106000,bytes.fromhex("c0035fd6"))
    current={}
    def compare(u,pc,size,context):
        a,b=u.reg_read(R.UC_ARM64_REG_X1),u.reg_read(R.UC_ARM64_REG_X2)
        u.reg_write(R.UC_ARM64_REG_W0,((current[a]>current[b])-(current[a]<current[b]))&0xffffffff)
    cpu.hook_add(UC_HOOK_CODE,compare,begin=0x106000,end=0x106000)
    checked=0
    for size in (2,3,4,15,16,17,25,48,64,127,128):
        for counts in ([0]*size,[(i*7+3)%4 for i in range(size)],[abs(size//2-i) for i in range(size)]):
            original=list(range(1,size+1))
            current=dict(zip(original,counts))
            cpu.mem_write(0x100018,struct.pack("<I",size))
            cpu.mem_write(0x100020,struct.pack("<"+"Q"*size,*original))
            for reg,value in ((R.UC_ARM64_REG_X0,0x100000),(R.UC_ARM64_REG_X1,0),
                    (R.UC_ARM64_REG_X2,size-1),(R.UC_ARM64_REG_X3,2*size.bit_length()),
                    (R.UC_ARM64_REG_X4,delegate),(R.UC_ARM64_REG_X5,metadata),
                    (R.UC_ARM64_REG_SP,0x11f000),(R.UC_ARM64_REG_LR,0x110000)):
                cpu.reg_write(reg,value)
            cpu.emu_start(0x7340dc4,0x110000,count=2000000)
            assert cpu.reg_read(R.UC_ARM64_REG_PC)==0x110000
            native=struct.unpack("<"+"Q"*size,cpu.mem_read(0x100020,8*size))
            _sort_bounce_hit_counts(original,current)
            assert list(native)==original,(size,counts)
            checked+=1
    return checked


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    checks=check_sites(image,{
        "merged_count_remainder_mount_creation":{
            0x2fb3aac:"sdiv w28, w0, w8",0x2fb3ac0:"msub w8, w9, w8, w0",0x2fb3aec:"cmp w22, w28",
            0x2fb3b70:"mov w1, w22",0x2fb3b78:"bl #0x7484138",0x2fb3bd8:"bl #0x2683f9c"},
        "charged_group_precedes_main_cast":{
            0x2fb53b0:"blr x9",0x2fb53d8:"b #0x262c314",0x2fb56cc:"b #0x2fb56d4"},
        "stored_count_listeners_and_module_filter_period":{
            0x307bc50:"bl #0x307bc8c",0x307bc88:"b #0x307be84",0x30284c4:"mov w1, #0xa",0x30284d4:"bl #0x3e38198"},
        "cast_duration_cached_at_start":{0x2ff3db8:"str x0, [x19, #0x120]"},
        "ammo_stop_marks_mode_buff_and_does_not_clear_projectile": {
            0x29e8f50:"bl #0x3080490",0x29e8f84:"ldr x9, [x8, #0x3f0]",0x29e8fc0:"ldr x9, [x8, #0x3c0]",
            0x2fc43e0:"bl #0x2750f3c",0x2fc4414:"blr x9",0x262a3fc:"bl #0x2627d58",
            0x262a400:"tbz w0, #0, #0x262a4bc",0x275116c:"bl #0x26e9b40",0x26e9be8:"bl #0x26dce74",
            0x26dcf0c:"strb w8, [x19, #0x1fa]",0x275cf54:"bl #0x26f3b70",0x26f3fe8:"bl #0x26e8ae4",
            0x2aeb208:"b #0x29d7cf4",0x2fb607c:"ldrb w8, [x19, #0x22c]",
            0x2fb6080:"cbz w8, #0x2fb60b8",0x2fb60c8:"b #0x2fbe3dc"},
        "manual_discard_uses_the_same_owner_stop": {
            0x29e9064:"ldrb w8, [x20, #0x17a]",0x29e90ac:"b #0x29e90cc",
            0x29e9318:"bl #0x3080424",0x29e9330:"bl #0x308057c",
            0x3080480:"strb w8, [x19, #0x5c]",0x308061c:"strb w8, [x19, #0x58]"},
        "nearest_selector_sort_remove_then_first":{
            0x2e051d8:"bl #0x2a63784",0x2e05250:"bl #0x7519e3c",0x2e05288:"bl #0x75196dc",
            0x2e05298:"mov w1, wzr",0x2e052b0:"bl #0x2e627cc"},
        "small_hit_count_sort":{
            0x7519eb0:"bl #0x7340834",0x73408b4:"bl #0x7340d00",0x7340e00:"cmp w9, #0x10",
            0x7340ec8:"b.eq #0x7340fb0",0x734100c:"bl #0x7340b30",0x7341038:"bl #0x7340b30",
            0x7341078:"b #0x7340b30",0x7340bf4:"cmp w0, #1",0x7340bf8:"b.lt #0x7340c54",
            0x73410e8:"b #0x7341774",0x7341850:"tbz w0, #0x1f, #0x7341898"}
    },{0x2628000:-0x30000,0x26e8000:0x50000,0x29e8000:0x50000,0x2ae8000:0x50000,
       0x3028000:-0x30000,0x3078000:0x30000,0x7518000:-0x30000})
    root=Path(__file__).resolve().parents[1]
    tables=PinnedTables()
    results={}
    no_module={}
    for slot in (2,3):
        request=json.loads((root/f"examples/S3-6-veen-s{slot}-y.json").read_bytes())
        tables.begin_scene()
        result=run_caster_stage(tables,request)
        assert result["stop"]=="horizon" and result["through_frame"]==request["end_frame"]
        events=result["events"]
        hits=[e for e in events if e["kind"] in ("projectile_hit","bounce_hit")]
        assert all(e["hp_q32"]==0 for e in hits)
        shots=[e for e in events if e["kind"]=="projectile_release"]
        if slot==2:
            assert [(e["projectile_kind"],e["stacks_after"]) for e in shots[:4]]==[
                ("merged",3),("merged",6),("merged",9),("primary",9)]
            assert {e["frame"] for e in shots[:4]}=={1753} and (hits[0]["frame"],hits[0]["projectile_kind"])==(1757,"primary")
            assert (result["skill_end_frame"],result["first_unblocked_recovery_tick"])==(2376,2378)
        else:
            # The shared owner clock checks in OBJECTS before decrementing.
            # F1756 and F1846 rescale the underway cooldown, not the locked clip.
            assert [e["frame"] for e in events if e["kind"]=="charge_start" and e["frame"]>1746]==[
                1772,1803,1831,1861,1890,1919,1948]
            assert [(e["frame"],e["ammo_after"]) for e in shots]==[(1746,18),(1982,11)]
            assert [(e["frame"],e["bounce_index"]) for e in hits]==[(1752,0),(1768,1),(1988,0)]
        results[str(slot)]=dict(request=request,replay=result)
        without=dict(request,squad=[dict(request["squad"][0],module=None,module_level=None)])
        vanilla=run_caster_stage(tables,without)
        no_module[slot]=next(e["frame"] for e in vanilla["events"] if e["kind"]=="projectile_hit")
    assert no_module=={2:1761,3:1753}
    s2=results["2"]["request"]
    deploy,press=s2["actions"]
    partial=run_caster_stage(tables,dict(s2,end_frame=1480,clock=dict(s2["clock"],fragment_start_frame=300),
                                        actions=[deploy,dict(press,frame=1310)]))
    assert (partial["stop"],partial["stored_at_mode_entry"])==("horizon",1)
    assert [e["frame"] for e in partial["events"] if e["kind"]=="ordinary_projectile_hit"]==[1150,1232]
    expiry=run_caster_stage(tables,dict(s2,end_frame=2046,actions=[deploy,dict(press,frame=1195)]))
    assert (expiry["stop"],expiry["skill_end_frame"],expiry["s2_stacks"])==("horizon",2041,0)
    impact,=(e for e in expiry["events"] if e["kind"]=="projectile_hit" and e["frame"]>2041)
    assert (impact["release"],impact["frame"],impact["damage_q32"])==(2040,2044,16451872026511)

    tables.begin_scene()
    tail=run_caster_stage(tables,dict(request,end_frame=2050))
    assert (tail["through_frame"],tail["stop"])==(2050,"horizon")
    assert [(h["frame"],h["target"]) for h in tail["events"] if h["kind"]=="bounce_hit" and h["frame"]>=2000]==[
            (2004,"w0-f0-a1-n1"),(2020,"w0-f0-a1-n2"),(2034,"w0-f0-a2-n0"),(2048,"w0-f0-a2-n1")]
    units={i:dict(id=i,row=0,col=0,radius=.2,hatred_q32=0,instance_uid=i) for i in (1,2,3)}
    hp={i:10*ONE for i in units}
    # All roots coincide: UIDs determine initial order. Compare-exchange moves the
    # least-hit current unit first; removing it exposes 2 instead of original 1.
    assert _bounce_pool(units,hp,units[3],Counter({1:2,2:2,3:1}),2)==(2,None)
    # Controlled ordering fixture using the same wave and combat handler.
    # Keep this receiver alive and swap only its allocation order around the projectile.
    prepare=veen_stage.prepare_ranged_stage
    dots=[]
    key="w0-f0-a0-n1"
    for later in (False,True):
        def fixture(*args,**kwargs):
            context=prepare(*args,**kwargs)
            world=context[-1]
            world.stats[key]["hp"]=30000
            if later:
                world.births[key]=dict(world.births[key],frame=1747)
            return context
        with patch.object(veen_stage,"prepare_ranged_stage",fixture):
            wave=veen_stage.run_veen_stage(tables,dict(request,end_frame=1800))
        marks=[e for e in wave["events"] if e.get("target")==key and e["kind"]=="warfare_mark"]
        dot=next(e for e in wave["events"] if e.get("target")==key and e["kind"]=="warfare_dot")
        assert marks[0]["frame"]==1768 and dot["damage_q32"]>0
        dots.append(dot["frame"])
    assert dots==[1798,1797]

    choose_bounce=veen_stage._bounce_pool
    trace=veen_stage.ordinary_trace_step
    recycled=[]
    for steps,arrival,kind in ((76,1857,"reached_retained_dead_target"),(77,1858,"reached_invalid_target_mount")):
        held=None
        def receiver_near_death(*args,**kwargs):
            context=prepare(*args,**kwargs)
            context[-1].stats[key]["hp"]=3200
            return context
        def lock_return(*args,**kwargs):
            nonlocal held
            choice=choose_bounce(*args,**kwargs)
            if kwargs["frame"]==1768:
                assert choice[0]==key
                held=steps
            return choice
        def hold_return(position,mount,**kwargs):
            nonlocal held
            from arkengine.trace_motion import MoveSample
            if held is None:
                return trace(position,mount,**kwargs)
            if held:
                held-=1
                return MoveSample(position,False)
            held=None
            return MoveSample(mount,True)
        with (patch.object(veen_stage,"prepare_ranged_stage",receiver_near_death),
              patch.object(veen_stage,"_bounce_pool",lock_return),
              patch.object(veen_stage,"ordinary_trace_step",hold_return)):
            wave=run_caster_stage(tables,dict(request,end_frame=1865))
        assert wave["stop"]=="horizon"
        death,=(e for e in wave["events"] if e["kind"]=="warfare_dot" and e["hp_q32"]==0 and e["target"]==key)
        assert death["frame"]==1828
        bounce,=(e for e in wave["events"] if e["kind"] in ("reached_retained_dead_target","reached_invalid_target_mount")
                 and e["target"]==key)
        assert (bounce["frame"],bounce["kind"])==(arrival,kind)
        recycled.append([death["frame"],arrival,kind])

    def with_ammo_limit(rows):
        return [dict(row,value=16) if row["key"]=="attack@trigger_time" else row for row in rows]

    def limited_card(*args,**kwargs):
        card,*rest=prepare(*args,**kwargs)
        rank=card["skill_row"]
        return (dict(card,skill_row=dict(rank,blackboard=with_ammo_limit(rank["blackboard"]))),*rest)

    get_prefab=veen_stage.caster_prefab_evidence
    def limited_evidence(*args,**kwargs):
        evidence=get_prefab(*args,**kwargs)
        return dict(evidence,skill_blackboard=with_ammo_limit(evidence["skill_blackboard"]))

    with patch.object(veen_stage,"prepare_ranged_stage",limited_card),patch.object(veen_stage,"caster_prefab_evidence",limited_evidence):
        exhausted=run_caster_stage(tables,dict(request,end_frame=2050))
    assert [(e["frame"],e["ammo_after"]) for e in exhausted["events"] if e["kind"]=="projectile_release"]==[(1746,7),(1982,0)]
    last_ability_end=next(e["frame"] for e in exhausted["events"] if e["kind"]=="ammo_ready_to_reset")
    assert (last_ability_end,exhausted["ammo_stop_request_frame"],exhausted["skill_end_frame"])==(2005,2006,2007)
    late_hits=[e for e in exhausted["events"] if e["kind"]=="bounce_hit" and e["frame"]>exhausted["skill_end_frame"]]
    assert [e["frame"] for e in late_hits]==[2020,2034,2048] and all(e["hp_q32"]==0 for e in late_hits)
    assert late_hits==[e for e in tail["events"] if e["kind"]=="bounce_hit" and e["frame"]>2007]
    discarded=[]
    for button_frame in (1980,1981,1982):
        close=dict(request["actions"][1],frame=button_frame)
        closed=run_caster_stage(tables,dict(request,end_frame=2050,actions=[*request["actions"],close]))
        latest=[(e["frame"],e["ammo_after"]) for e in closed["events"] if e["kind"]=="projectile_release" and
                e["skill_attack"] and e["frame"]>=1980]
        assert (closed["ammo_stop_request_frame"],closed["skill_end_frame"])==(button_frame+1,button_frame+2)
        discarded.append(latest)
    assert discarded==[[],[(1982,0)],[(1982,11)]]
    early_close=dict(request["actions"][1],frame=1700)
    resumed=run_caster_stage(tables,dict(request,end_frame=1820,actions=[*request["actions"],early_close]))
    normal_hit,=(e for e in resumed["events"] if e["kind"]=="ordinary_projectile_hit")
    assert (resumed["skill_end_frame"],normal_hit["release"],normal_hit["frame"])==(1702,1749,1752)
    rearmed=run_caster_stage(tables,dict(request,end_frame=4050,
        clock=dict(request["clock"],fragment_start_frame=3100),
        actions=[*request["actions"],early_close,dict(early_close,frame=3049),dict(early_close,frame=3060)]))
    assert [e["frame"] for e in rearmed["events"] if e["kind"]=="active_buff_spell"]==[1536,3066]
    assert [(e["frame"],e["reason"]) for e in rearmed["events"] if e["kind"]=="skill_button_rejected"]==[(3049,"sp_not_ready")]
    assert [(e["frame"],e["ammo_after"]) for e in rearmed["events"] if e["kind"]=="projectile_release"]==[(3945,18)]
    return dict(library_sha256=DIGEST,instructions=checks,native_hit_sorts=_native_hit_sorts(image),unmodded=no_module,
                first_dot_by_receiver_order=dots,
                pool_recycle_boundary=recycled,
                prts=_records()["char_4226_veen"]["source"]["permalink"],
                ammo_exhaustion=dict(last_ability_end=last_ability_end,stop=exhausted["ammo_stop_request_frame"],
                                     restore=exhausted["skill_end_frame"],late_hits=[e["frame"] for e in late_hits]),
                discard_releases=discarded,
                public_requests=results,longer_s3=dict(frame=tail["through_frame"],reason=tail["stop"]))


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,allow_nan=False,indent=2))
