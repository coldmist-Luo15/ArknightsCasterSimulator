"""V079 instruction sites for Eyjafjalla's deployment selector, area strike, and stop packet."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys
from zipfile import ZipFile

sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parent)]
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import _assets
from arkengine.eyja_ignition import _ability, ignition_circle_overlap
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST,LIB
from tools.verify_wang_queues import NativeCheck


def native_circle_query():
    from unicorn.arm64_const import UC_ARM64_REG_LR,UC_ARM64_REG_PC,UC_ARM64_REG_SP,UC_ARM64_REG_X0
    with ZipFile(Path(__file__).resolve().parents[1]/"runs/2026-11-18-core-cn2791/client.apk") as archive:
        unity=archive.read("lib/arm64-v8a/libunity.so")
    digest=hashlib.sha256(unity).hexdigest()
    assert digest=="67a42a4222dd35284d77e3b0986e6153a8e893dbc0413d96432b1bca0d80aa30"
    binding=b"UnityEngine.PhysicsScene2D::OverlapCircleArray_Internal_Injected"
    assert unity[0xf7a69e:0xf7a69e+len(binding)]==binding
    calls=check_sites(unity,{"circle_query_and_distance":{0x1733d4:"add x0, x0, #0x69e",
        0x1733d8:"add x1, x1, #0xc28",0x16ec9c:"bl #0x567da4",0x567e68:"bl #0x567d10",
        0x567d80:"bl #0x567b3c",0x567d88:"bl #0x567a3c",0x567d00:"str s0, [x0, #0x64]",
        0x56b980:"ldr s0, [x0, #0x64]",0x56ba90:"bl #0x588c88",0x588d00:"bl #0x588dc0",
        0x588d08:"mov w8, #0x35a00000"}},{0x568000:0x30000,0x588000:-0x30000,0x168000:0})
    # CircleQuery's ReportFixture callback uses b2TestOverlap for the two real shapes.
    assert struct.unpack_from("<Q",unity,0x12d3b90-0x1000+4*8)[0]==0x56b9e0
    vm=NativeCheck(None)
    for start,size,delta,mask in ((0x588000,0x4000,-0x30000,24),(0x58c000,0x2000,0,0),
        (0xf6c000,0x1000,0,0),(0xfd7000,0x1000,0x30000,24),(0xf24000,0x1000,0,0)):
        vm.write(start,bytes(b^mask for b in unity[start+delta:start+delta+size]))
    vm.map(0x139e000,4096)
    query,body,transform_a,transform_b=0x210000,0x211000,0x212000,0x213000
    vm.write(query+8,struct.pack("<If2f",0,1.5,0,0))
    vm.write(body+8,struct.pack("<If2f",0,.1,0,0))
    results=[]
    for cx,cy,tx,ty in [(0,0,1.55,0),(0,0,1.5999999,0),(0,0,1.6,0),(0,0,1.6000005,0),
                        (0,0,1.600002,0),(3,2,4.28,2.96),(3,2,4.28,2.961)]:
        for address,x,y in ((transform_a,cx,cy),(transform_b,tx,ty)):
            vm.write(address,struct.pack("<4f",x,y,0,1))
        vm.cpu.reg_write(UC_ARM64_REG_SP,0x2ff000)
        vm.cpu.reg_write(UC_ARM64_REG_LR,0x100000)
        for i,arg in enumerate((query,0,body,0,transform_a,transform_b)):
            vm.cpu.reg_write(UC_ARM64_REG_X0+i,arg)
        vm.cpu.emu_start(0x588c88,0x100000,count=30000)
        assert vm.cpu.reg_read(UC_ARM64_REG_PC)==0x100000
        native=bool(vm.get(0))
        assert native==ignition_circle_overlap(dict(col=cx,row=cy),dict(col=tx,row=ty),1.5,.1)
        results.append(dict(centres=[[cx,cy],[tx,ty]],hit=native))
    return dict(player_sha256=digest,instructions=calls,raw_circle_overlap=results)


def verify():
    raw=LIB.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==DIGEST
    groups=check_sites(raw,{
        "lost_trace_reuses_the_last_movement_destination":{
            0x293bd60:"bl #0x292f790",0x293bd64:"tbz w0, #0, #0x293bd78",
            0x293bd78:"ldp s0, s1, [x19, #0x5c]",0x293bd7c:"ldr s2, [x19, #0x64]",
            0x2e5a6dc:"stp s0, s1, [x19, #0x5c]",0x2e5a6e0:"str s2, [x19, #0x64]",
            0x293b9b0:"tbz w0, #0, #0x293b9d8",0x293b9e4:"cbz w8, #0x293b95c"},
        "locked_target_dead_before_first_spell_refunds_replacement_cost":{
            0x29f1360:"cmp w21, #3",0x29f1368:"ldrb w8, [x19, #0x129]",
            0x29f1394:"ldr x9, [x8, #0x540]",0x29f139c:"blr x9",
            0x262cf98:"bl #0x262befc",0x262cfa4:"cset w0, eq",
            0x29f13b8:"bl #0x44fac5c",0x29f13d4:"b #0x29f13f0"},
        "owner_locate_selects_living_elite_in_oriented_range":{
            0x2aec5e8:"bl #0x26f6d1c",0x3268e3c:"bl #0x2b54c34",0x3268ebc:"bl #0x2b56b7c",
            0x3268edc:"bl #0x27494d0",0x3268f64:"bl #0x2a2f298",0x3269068:"blr x9",
            0x326906c:"tbz w0, #0, #0x3268fbc",0x326907c:"bl #0x2afbc98"},
        "deterministic_box_query_entity_uid_order":{
            0x2a63f0c:"bl #0x2a34c74",0x2a34d44:"ldr x22, [x21, #0x1f0]",0x2a26b3c:"bl #0x2a1b548",
            0x2a1b94c:"bl #0x2a1bce4",0x2a1baec:"bl #0x2a750c0",0x2a1bc64:"bl #0x266a444",
            0x2a1bc68:"tbz w0, #0, #0x2a1bc84",0x2a1bc80:"bl #0x7519ca0",
            0x275e6fc:"ldr w8, [x20, #0x18]",0x275e708:"ldr w1, [x19, #0x18]",0x275e714:"bl #0x9101520",
            0x2b811cc:"bl #0x266a444",0x2b811dc:"bl #0x2b8112c"},
        "volcano_minimum_post_delay":{
            0x2ff6b80:"bl #0x98a6e30",0x2ff6b90:"bl #0x98a6e30",0x2ff7860:"bl #0x2695760",
            0x26965f0:"cmp w0, #1",0x26965f4:"csinc w8, w0, wzr, gt",0x2696618:"b.ge #0x2696658"},
        "volcano_trigger_then_owner_selection_and_input_fallback":{
            0x2a6bc7c:"bl #0x431f3b0",0x2a6bc80:"str w0, [x19, #0xd4]",
            0x2a6bdbc:"ldr w8, [x20, #0xd4]",0x2a6bdd4:"csel w21, w2, w8, lt",
            0x2ac4524:"bl #0x2a79ae4",0x2ac45e4:"mov w1, wzr",0x2ac45e8:"bl #0x75173a0",
            0x2af6608:"bl #0x2af6d50",0x2af6e30:"ldp x9, x1, [x8, #0x1c0]",
            0x2af66a0:"mov x1, x21",0x2af66a4:"ldr x9, [x8, #0x370]",
            0x262c5ec:"ldr x9, [x8, #0x5b0]",0x262c5f8:"cbz w0, #0x262c628",
            0x262c644:"ldr x9, [x8, #0x700]",0x262c64c:"blr x9",
            0x2632358:"bl #0x2a79ae4",0x26328f0:"b.eq #0x2632b34",
            0x2632b4c:"ldr x9, [x8, #0x5c0]",0x2632bac:"blr x9",
            0x2632be8:"bl #0x727b274",0x2632bec:"tbnz w0, #0, #0x2632cd0",
            0x2632c10:"sub w1, w8, #1",0x2632c1c:"bl #0x727d168",0x2632c80:"str x20, [x0, #0x20]!",
            0x2631db8:"bl #0x661d7b8",0x2631dbc:"tbz w0, #0, #0x2631ebc",
            0x2af6aac:"bl #0x2ae9cbc",0x2af6abc:"bl #0x2af6494"},
        "ordered_actor_positions_on_normal_terrain":{
            0x27355ac:"bl #0x268292c",0x2682a44:"bl #0x2955b3c",0x26d7244:"add w9, w9, #1",
            0x26d724c:"str w9, [x19, #0x18]",0x26d7274:"b #0x267eb68",0x26d691c:"ldr w0, [x0, #0x18]",
            0x26d6a30:"ldr w8, [x20, #0x18]",0x26d6a40:"ldr w1, [x19, #0x18]",0x26d6a44:"bl #0x9101520",
            0x29325dc:"bl #0x7eef7f0",0x7eef924:"b.le #0x7eef9a8",0x7eef9f8:"b #0x7518c3c",
            0x29329c8:"bl #0x7eef404",0x2932aa4:"add w23, w23, #1",0x2932ae0:"bl #0x75173a0",
            0x2932b10:"blr x9",0x2932b14:"add w21, w21, #1",
            0x2b0c4f8:"bl #0x2b5b464",0x26d7394:"bl #0x2b5b690",0x2b5b6cc:"bl #0x9b4d864",
            0x26d73b8:"bl #0x2b98e68"},
        "reached_behaviour_finds_all_bodies_before_forced_trace_hit":{
            0x293ba3c:"bl #0x294834c",0x293ba48:"bl #0x2b5b284",0x293ba64:"bl #0x2b5b284",
            0x29463ac:"bl #0x294aa48",0x2946410:"blr x9",0x2946478:"bl #0x2945fe8",
            0x2e145c0:"bl #0x2a1b548",0x2e14740:"bl #0x275b5a4",0x2e15218:"bl #0x29365ac",
            0x294b938:"cmp w8, #2",0x294b93c:"cset w0, ne"},
        "snap_before_synchronous_circle_query":{
            0x293b958:"bl #0x29396c4",0x293b970:"b #0x2948e64",0x2a1b94c:"bl #0x2a1bce4",
            0x2a1bdf8:"bl #0x2a1b310",0x2a1bedc:"bl #0x9b9b42c",0x2a1bef8:"bl #0x9b16384",
            0x2a1bfd0:"bl #0x9b4e6ac",0x2a1c024:"bl #0x9b9a2f0"},
        "apply_primary_debuff_before_hit_actions_then_extra_buff_at_stop":{
            0x2939038:"bl #0x29499d8",0x2949a80:"bl #0x2938e64",0x2949aac:"tbz w0, #0, #0x2949a3c",
            0x2949adc:"bl #0x2949b38",0x2949e84:"bl #0x2750314",0x2949b30:"b #0x2949a3c",
            0x2949a60:"b #0x294a1fc",0x29354a0:"bl #0x294a548",0x294a770:"bl #0x294a88c",
            0x294a8d8:"bl #0x2938e64",0x294a948:"blr x9",0x294a9f4:"bl #0x2750434"}
    },{0x3268000:0x50000,0x2948000:-0x40000,0x2938000:0x10000,0x2e58000:0,0x2b58000:0,
       0x2a18000:-0x30000,0x2a68000:0x50000})
    ptr=lambda address:struct.unpack_from("<Q",raw,address-4096)[0]
    spec=(ptr(ptr(0xcb58c70))>>1)&0xfffffff
    definition,class_instantiation,method_instantiation=struct.unpack_from("<iii",raw,0xa118124+12*spec)
    assert (spec,class_instantiation,method_instantiation)==(268665,455,-1)
    with sqlite3.connect((LIB.parents[3]/"native-index/symbols.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        assert db.execute("SELECT t.name,m.name FROM methods m JOIN types t ON m.type_id=t.id WHERE m.id=?",
                          (definition,)).fetchone()==("List`1","Sort")
        # FROM_OWNER indexed by 1 in the method's unsigned-halfword jump table.
        assert 0x2632128+4*struct.unpack_from("<H",raw,0x9d7f5fe+2)[0]==0x2632298
        for address,wanted in ((0xcba13c0,"Contains"),(0xcae9cb8,"RemoveAt")):
            spec=(ptr(ptr(address))>>1)&0xfffffff
            start=0xa118124+12*spec+0x50000
            mid,ci,mi=struct.unpack("<iii",bytes(x^24 for x in raw[start:start+12]))
            assert (ci,mi)==(6867,-1) and db.execute("select name from methods where id=?",(mid,)).fetchone()==(wanted,)
    tables=PinnedTables()
    import UnityPy
    from arkengine.opening_scene import TIME_SETTINGS_SHA256
    settings=(LIB.parents[3]/"extracted/assets/bin/Data/globalgamemanagers").read_bytes()
    assert hashlib.sha256(settings).hexdigest()==TIME_SETTINGS_SHA256
    physics,=(x.read_typetree() for x in UnityPy.load(settings).objects if x.type.name=="Physics2DSettings")
    assert physics["m_AutoSyncTransforms"]
    modules={}
    for branch in ("X","Y"):
        c=resolve_caster_loadout(tables,"艾雅法拉",2,branch)
        modules[branch]=_ability(tables,c,_assets(tables,c))
    return dict(binary_sha256=DIGEST,methods=groups,skill_prefabs=modules,auto_sync_transforms=True,
                circle_overlap=native_circle_query())


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
