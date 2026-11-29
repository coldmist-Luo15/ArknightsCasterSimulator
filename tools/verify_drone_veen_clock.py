"""CN V079 periodic callbacks for attached skill drones and Veen's warfare damage."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.attached_drone_battle import _blast_profile
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB,DIGEST
from tools.verify_caster_special_start import INDEX


def verify():
    image=LIB.read_bytes()
    if hashlib.sha256(image).hexdigest()!=DIGEST:
        raise ValueError("国服V079原生库摘要不符")
    sites={
        "MultiFunnelHitBehaviour.Init takes owner attack time minus delta play time":{
            0x2e11b68:"bl #0x274ca04",0x2e11b88:"bl #0x2674630",0x2e11bb0:"bl #0x98a6e30",
            0x2e11bb8:"ldrb w2, [x20, #0x90]",0x2e11bc8:"bl #0x3e385a4"},
        "MultiFunnelHitBehaviour.OnTick waits for reach, tests timer, applies hit, then advances timer":{
            0x2e17c34:"bl #0x2948684",0x2e17c38:"tbz w0, #0, #0x2e17cc8",
            0x2e17c60:"ldp x9, x2, [x8, #0x190]",0x2e17c68:"tbz w0, #0, #0x2e17cc8",
            0x2e17c84:"ldr x9, [x8, #0x230]",0x2e17cbc:"ldp x2, x1, [x8, #0x1b0]"},
        "GdglowHitBehaviour.DealHitTarget explosion and ordinary paths":{
            0x2e11fcc:"bl #0x2e121fc",0x2e11ffc:"bl #0x2e124f4",0x2e12020:"bl #0x292b144",
            0x2e120b4:"bl #0x3056cd4",0x2e12108:"bl #0x2945620",0x2e1214c:"bl #0x29365ac",
            0x2e12380:"bl #0x26847ec",0x2e12398:"bl #0x2946bec"},
        "Goldenglow uses ability PRD, max count is guaranteed and skips item roll":{
            0x2e11f58:"bl #0x2933254",0x2e12020:"bl #0x292b144",0x292b228:"b #0x3afcfd4",
            0x3afd1a8:"tbz w24, #0, #0x3afd204",0x3afd1b0:"fmul s0, s0, s8",0x3afd1b8:"bl #0x3afce5c"},
        "Goldenglow delegates through the main attack and releases the active funnel after stop":{
            0x2fb6e94:"bl #0x2fb6fbc",0x2fb6ea0:"bic w8, w0, w8",0x2fb6ef4:"bl #0x305660c",
            0x2fb6f20:"bl #0x262bbc4",0x2fb6f6c:"blr x9",0x2fb6f98:"bl #0x305655c",
            0x2e12594:"bl #0x2674630",0x2e125bc:"bl #0x98a6e30",0x2e125e8:"b #0x2948dec",
            0x2e17e5c:"b #0x30574a4",0x3057d04:"bl #0x2695428",0x3057d60:"bl #0x6de32d8"},
        "Veen bouncer uses ordinary first-leg trace and reach-event callback, then changes hit mount":{
            0x2e62b30:"bl #0x2e5a350",0x2e62c4c:"b #0x293ba70",0x2e627a8:"bl #0x29396c4",
            0x2e627c8:"b #0x2948edc",0x2e04f80:"bl #0x294834c",0x2e04fb8:"blr x9",
            0x2e051b8:"b.lt #0x2e05518",0x2e051d8:"bl #0x2a63784",0x2e052b0:"bl #0x2e627cc",
            0x2e62898:"bl #0x2941ee0",0x2e628b4:"bl #0x274afcc"},
        "Veen reinitializes speed after first hit, reads delay from BB, defers movement per single-precision tick":{
            0x2e62e54:"ldr s0, [x19, #0x168]",0x2e62e60:"bl #0x2e599ec",0x2e62ec0:"bl #0x431f1ac",
            0x2e62ec4:"str s0, [x19, #0x178]",0x2e62944:"b #0x2e59df0",0x2e59e58:"str s8, [x19, #0x108]",
            0x2e5add4:"bl #0x98a366c",0x2e5ade4:"fsub s0, s0, s8",0x2e5ade8:"str s0, [x19, #0x108]"},
        "ObjectManager snapshots eligible updates before ticking newly emitted objects":{
            0x2932970:"mov w22, w0",0x2932abc:"cmp w23, #1",0x2932b10:"blr x9"},
        "AttachToTarget schedules Stop from its reached check, using the fixed wait iterator":{
            0x2e60aa8:"bl #0x293ba70",0x2e60c18:"bl #0x6609e94",0x6609ee4:"bl #0x660a1a0",
            0x6609f20:"b #0x2688634",0x77555fc:"bl #0x2695428",0x7755638:"blr x9",
            0x2e149d8:"ldrb w8, [x19, #0x92]",0x2e14a8c:"bl #0x2a1b548"},
        "Buff installs precise timer, dispatches trigger before expiry":{
            0x26da15c:"bl #0x3e38bc8",0x26da164:"str x20, [x0, #0xa8]!",
            0x26dfca4:"ldp x9, x2, [x8, #0x190]",0x26dfcdc:"bl #0x26dccd8",
            0x26dfd64:"bl #0x98a7bd8",0x26dfd7c:"bl #0x26dd190"},
        "NewBuff executes incoming OnStart before overriding, discards incoming duplicate":{
            0x26e8a18:"bl #0x26df92c",0x26e8aa4:"bl #0x26e7bf0",0x26e8ab4:"bl #0x26e9a68",
            0x26e7a10:"bl #0x431f3b0",0x26e7a18:"str w0, [x19, #0x1c]"},
        "Stack or cap refresh extends the first buff lifetime without resetting its periodic timer":{
            0x26e8018:"bl #0x26e57d8",0x26e5864:"str w8, [x19, #0x9c]",0x26e58a4:"bl #0x98aa008",
            0x26e58a8:"str x0, [x19, #0x88]",0x26e7f20:"bl #0x26e58c4",0x26e5984:"bl #0x98aa008",
            0x26e5988:"str x0, [x19, #0x88]",0x98aa058:"csel x0, x20, x19, gt"}}
    sites["AdvancedSelector per-candidate random weights and S1 late movement gate"]={
        0x2a38980:"bl #0x2a3efd4",0x2a56d9c:"mov w1, #0xe",0x2a56ff4:"mov w1, #0x3a",
        0x2a5a374:"bl #0x292a6f4",0x2a5a424:"bl #0x98a6c6c",0x2a5a42c:"str x8, [x19]",
        0x2a5e6c0:"bl #0x292a6f4",0x2a5e76c:"str x0, [x20]",0x2a5e794:"ldr x2, [x8, #0x740]",0x2a5e7a8:"br x2",
        0x2a3f138:"bl #0x66e8a58",0x66e8cb4:"cmp w24, w2",0x66e8d5c:"blr x8",0x66e8d60:"tbz w0, #0, #0x66e8e90",
        0x66e8e34:"bl #0x7eeec84",0x66e8e8c:"bl #0x7eeef1c",0x66e8e90:"add w24, w24, #1",
        0x7eeed4c:"mov x0, x21",0x7eeed5c:"bl #0x84c1d0c",0x7eeed64:"b.le #0x7eeedf4",
        0x2a566dc:"ldr x0, [x9, #0x10]",0x2a60868:"ldr x9, [x9, #0x68]",0x98a9d20:"mov x1, #0x3e800000000",
        0x98a9d34:"bl #0x98a6fa4",0x98a9d44:"str x0, [x9, #0x68]",0x84c23a8:"bl #0x98a6fa4",
        0x84c23cc:"bl #0x98aa510",0x84c24f0:"bl #0x98a7454"}
    proof=check_sites(image,sites,{0x26d8000:0,0x26e8000:0x50000,0x6608000:0x10000,0x2928000:-0x30000,
                                  0x2e58000:0,0x98a8000:-0x30000,0x2a38000:0x10000,0x2a58000:0,0x66e8000:0x50000})
    t=PinnedTables()
    with sqlite3.connect(INDEX.as_uri()+"?mode=ro",uri=True) as db:
        for slot,expected in ((0xcb23430,"_Filter_Random"),(0xcbd9c60,"_Filter_StayStillRandom")):
            ptr,=struct.unpack_from("<Q",image,slot-4096)
            tag,=struct.unpack_from("<Q",image,ptr-4096)
            assert tag>>29==3
            assert db.execute("select name from methods where id=?",((tag&0x1fffffff)>>1,)).fetchone()==(expected,)
    for slot,filter_id in ((1,58),(2,14)):
        ev=caster_prefab_evidence(t,"char_1038_whitw2",slot,module_id="uniequip_002_whitw2",module_level=3)
        sels=[r["fields"] for r in ev["character"]["components"] if r["script"]=="AdvancedSelector"
              and r["path"].startswith(f"Modes/S{slot}/Body/M{slot}FunnelRemoteAttack/S{slot}Funnel")]
        assert sels and all((s["_postFilter"],s["_limitTargetNum"],s["_maxNum"],s["_sortByTauntAtLast"])==(filter_id,1,1,0) for s in sels)
    fear=t.read("battle/buff_template_data.json")["whitw2_s[fear]"]["eventToActions"]["ON_BUFF_START"]
    assert [r["$type"].split("+")[-1].split(",")[0] for r in fear]==["CheckUnitAlive","IsCharacterOrTokenOrTrap","IfNot","Dice","CreateBuff"]
    v=caster_prefab_evidence(t,"char_4226_veen",2,module_id="uniequip_002_veen",module_level=3)
    action,=v["templates"]["veen_t_2[damage]"]["eventToActions"]["ON_BUFF_TRIGGER"]
    assert action["$type"].split(",")[0].endswith("+FixedValueDamage") and action["_damageType"]=="MAGICAL"
    update,=v["templates"]["veen_t_2[damage]"]["eventToActions"]["ON_BUFF_START"]
    nodes=update["_succeedNodes"]
    assert nodes[-3]["_addParamKey"]=="self_cnt" and nodes[-3]["_maxValueKey"]=="max_stack_cnt"
    assert nodes[-2]["_multiplyParamKey"]=="cnt" and nodes[-1]["_assignFirstBuff"]
    gg=caster_prefab_evidence(t,"char_377_gdglow",3,module_id="uniequip_002_gdglow",module_level=3)
    for i in range(1,4):
        variants=gg["projectiles"][f"projectile_chr_gdglow_funnel_s3_{i}"]
        for p in variants.values():
            behaviour,=[r for r in p["components"] if r["script"]=="GdglowHitBehaviour"]
            assert not behaviour["fields"]["_waitFirstPeriod"]
            assert _blast_profile(gg,behaviour["fields"],t.fixed_timestep())==(10,1.100000023841858)
    for p in v["projectiles"]["projectile_chr_veen_s3"].values():
        events={c["fields"]["_ev"]:json.loads(c["fields"]["_actions"]["SerializedState"])
                for c in p["components"] if c["script"]=="ProjectileActionBehaviour"}
        assert events[5][0]["_blackboardKey"]=="cache_atk" and events[5][1]["_inputKey"]=="base_atk_scale"
        assert events[0][0]["_succeedNodes"][0]["_inputKey"]=="bounce_atk_scale" and events[0][-1]["_damageKey"]=="cache_atk"
    return dict(lib_sha256=DIGEST,checked_instructions=proof,veen_source=v["character"]["source"],gg_source=gg["character"]["source"])


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
