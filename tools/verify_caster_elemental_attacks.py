"""Verify the common attack-SP, Logos targeting and talent projectile paths in CN V079."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify():
    raw = LIB.read_bytes()
    base = LIB.parents[3]
    meta = (base/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DIGEST or hashlib.sha256(meta).hexdigest()!="cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("游戏程序或元数据版本不符")
    def data(offset,n):
        return bytes(meta[i]^(102 if i<4096 or (i-4096)%65536<16384 else 0) for i in range(offset,offset+n))
    header = struct.unpack("<68I",data(0,272))
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        slots = []
        for typ,method,expected in (("AbilityStandard","OnOutputAttackOrHeal",0x780),
                                    ("BuffToCastTargets","OnCastOnTarget",0x1f0)):
            offset, = db.execute("select m.source_offset from methods m join types t on t.id=m.type_id where t.name=? and m.name=?",
                                (typ,method)).fetchone()
            slot = struct.unpack("<6I4H",data(offset,32))[8]*16+0x140
            if slot!=expected:
                raise ValueError("能力虚调用槽位不符")
            slots.append((typ,method,hex(slot)))
        field_names = dict(db.execute("select f.id,f.name from fields f join types t on t.id=f.type_id where t.name='MountPointType' and f.name like 'SPECIAL_%'"))
    enum = {}
    for off in range(header[16],header[16]+header[17],12):
        fid,type_index,offset = struct.unpack("<iii",data(off,12))
        if fid in field_names and field_names[fid] in ["SPECIAL_"+str(i) for i in range(6)]:
            value, = data(header[18]+offset,1)
            if value&1 or value>=128:
                raise ValueError("枚举值不是小非负压缩整数")
            enum[field_names[fid]]=value//2
    if list(enum.values())!=[5,6,8,9,10,11]:
        raise ValueError("天赋六个发射挂点的枚举发生变化")
    sites = {
        "mantra_main_lightning_at_reach":{0x2e08bb4:"bl #0x2e49d28",0x2e49da4:"bl #0x2948260",
            0x2e49db0:"bl #0x2b5b284",0x2e07ff8:"bl #0x2e47f50",0x2e08008:"bl #0x2e081cc",
            0x2e08540:"bl #0x2945620"},
        "mantra_stops_at_mount_and_immediately_redirects":{0x2e626f4:"tbz w0, #0, #0x2e62704",
            0x2e6270c:"bl #0x2e596ec",0x2e62770:"tbnz w0, #0, #0x2e6277c",0x2e62794:"ldr x9, [x8, #0x2c0]",
            0x2e627a8:"bl #0x29396c4",0x2e627c8:"b #0x2948edc",0x2e04f74:"bl #0x2e057e0",
            0x2e051d8:"bl #0x2a63784",0x2e052b0:"bl #0x2e627cc",0x2e6287c:"bl #0x274afcc",
            0x2e62898:"bl #0x2941ee0",0x2e62944:"b #0x2e59df0"},
        "blaze_field_attaches_to_primary_tile_at_impact":{0x2fcae80:"bl #0x262c314",0x2fcaf40:"bl #0x2b5b284",
            0x2fcafc0:"bl #0x2fcb06c",0x2fcb308:"bl #0x291b1e4",0x2fcb3f0:"ldp x9, x3, [x8, #0x1d0]",
            0x30d808c:"bl #0x2914018",0x30d81d4:"bl #0x30d8354"},
        "blaze_attached_shell_times_out_then_hits":{0x294b8c0:"ldrb w8, [x19, #0x199]",0x294bc98:"ldr s8, [x19, #0x19c]",
            0x2938958:"bl #0x293f3fc",0x293896c:"bl #0x98a7bcc",0x98a7bd0:"cset w0, ge",
            0x29389cc:"ldr x9, [x8, #0x250]",0x29394b0:"ret",0x2938a58:"b #0x29357f8",
            0x2935460:"bl #0x2945fe8",0x2634bf0:"mov w1, #5",0x2634bfc:"bl #0x262d05c"},
        "first_ability_spell_attack_sp":{0x2630960:"bl #0x262befc",0x2630964:"cbnz w0, #0x263098c",
            0x2630980:"ldr x9, [x8, #0x780]",0x2630988:"blr x9",0x26339a8:"b #0x275b92c",
            0x275b9d4:"b #0x275b9dc",0x275ba68:"tbnz w8, #1, #0x275ba80",0x275baf4:"b #0x275f8bc"},
        "accumulated_final_attribute_scalers":{0x269c2f4:"bl #0x98a6d98",0x269c30c:"bl #0x98a6ee4",
            0x269c404:"bl #0x98a6d98",0x269c410:"bl #0x98a6ee4",0x269c444:"bl #0x98aa15c"},
        "read_talent_emit_count_and_select_receiver":{0x32012bc:"bl #0x431f3b0",0x32012dc:"cmp w8, #1",
            0x320132c:"bl #0x2a79ae4",0x3201398:"bl #0x320175c"},
        "lock_scale_and_callback_order":{0x262fed0:"bl #0x262b8b0",0x26300ac:"ldr x9, [x8, #0x630]",
            0x26300b4:"blr x9",0x2630150:"ldp x9, x2, [x8, #0x1f0]",0x2630154:"blr x9",
            0x26301b4:"bl #0x275cdc4",0x307954c:"bl #0x2750930",0x3174084:"bl #0x2751cdc",
            0x31740e0:"bl #0x98a6ee4",0x31740f0:"bl #0x98a6d98",0x317410c:"bl #0x2fa1da8"},
        "curse_before_magic_mitigation":{0x26ab43c:"bl #0x2759e98",0x26ab478:"bl #0x2759fec",
            0x26ab4b8:"bl #0x26ab520",0x31730a8:"bl #0x98a6d98",0x31730ac:"str x0, [x19, #0xf0]",
            0x26ab9a0:"bl #0x26abd64",0x26abe64:"bl #0x98a6ee4",0x26abe70:"bl #0x98a6d98"},
        "empty_animation_uses_raw_predelay":{0x2ff4c10:"str x0, [x20, #0x1b0]",0x2ff4c20:"str d0, [x20, #0x1b8]",
            0x2ff4c6c:"tbz w0, #0, #0x2ff4e44",0x2ff4e74:"fmul s0, s8, s9",0x2ff4ea4:"bl #0x98aa06c"},
        "talent_delayed_birth_and_next_coroutine_pass":{0x2940eb0:"bl #0x294244c",0x2940f04:"bl #0x292aacc",
            0x294102c:"b #0x2695948",0x26959f0:"bl #0x6609e94",0x2696cf4:"ldr x1, [x19, #0x20]",
            0x2696cfc:"bl #0x7517990",0x2696d00:"ldr x0, [x19, #0x28]",0x2696d44:"bl #0x2696da0",
            0x2697250:"bl #0x2696da0",0x2697258:"ldr x22, [x19, #0x20]"},
        "dice_first_then_shuffle_one_then_mount_then_birth":{0x320814c:"bl #0x266d908",0x320818c:"b #0x292b098",
            0x292b140:"b #0x3afcf34",0x3afcfbc:"bl #0x3afce5c",0x320132c:"bl #0x2a79ae4",0x3201398:"bl #0x320175c",
            0x2a6bdb8:"b.lt #0x2a6bed0",0x2a6bdd4:"csel w21, w2, w8, lt",0x2a6bdec:"bl #0x266d908",
            0x2a6beb8:"mov w2, w21",0x2a6bebc:"blr x8",0x66185e0:"b #0x67ed140",0x67ed224:"cmp w29, #1",
            0x67ed228:"b.lt #0x67ed530",0x67ed2e4:"bl #0x3afc97c",0x3afc9bc:"ldp x4, x3, [x8, #0x1a0]",
            0x96d1be8:"subs w21, w2, w1",0x96d1bf4:"cmp w21, #2",0x96d1bf8:"b.lo #0x96d1c44",
            0x96d1c44:"mov w0, w19",0x320187c:"bl #0x3201a78",
            0x3201aec:"b #0x2762610",0x27626a4:"bl #0x266d908",0x27626e4:"bl #0x292aa14",
            0x3201938:"bl #0x2683f9c",0x2940e6c:"bl #0x266a444",0x2940e8c:"tbz w20, #0, #0x2940e98",
            0x2940e90:"bl #0x266d908",0x2e779d0:"cbz w8, #0x2e77a20",0x2e77bf0:"cbz w8, #0x2e77c48",
            0x3afca24:"bl #0x3afc938",0x3afca34:"fmul s0, s1, s0",0x3afca38:"fadd s0, s0, s8"}}
    ptr = lambda addr:struct.unpack_from("<Q",raw,addr-4096)[0]
    spec = (ptr(ptr(0xcbc2f50))>>1)&0xfffffff
    # RandomSelector invokes IBattleRandom.Shuffle<T>(list, count) on its concrete
    # BattleRandomWrapper. The reference-typed shared instantiation delegates to the
    # partial shuffle loop even for count/list length both equal to one.
    record = lambda off,fmt,mask:struct.unpack(fmt,bytes(v^mask for v in raw[off:off+struct.calcsize(fmt)]))
    assert spec==293519 and record(0xa118124+12*spec+65536,"<iii",24)==(72097,-1,455)
    assert record(0xa3e0bc4,"<iii",24)==(72126,-1,75) and record(0xa7b53b8,"<IIII",0)[:2]==(226872,207366)
    assert ptr(0xc6f03b0+8*207366)==0x6618498
    return dict(build="CN V079",sha256=DIGEST,slots=slots,logos_mount_enum=enum,
                instructions=check_sites(raw,sites,{0x2758000:0,0x3078000:0x30000,0x26a8000:-0x30000,
                    0x3208000:0x10000,0x2928000:-0x30000,0x2a68000:0x50000,0x6618000:-0x30000,
                    0x2fc8000:-0x40000,0x30d8000:0,0x2938000:0x10000,0x2948000:-0x40000,
                    0x2e08000:0x10000,0x2e48000:-0x40000}))


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output",type=Path)
    args = ap.parse_args()
    result = json.dumps(verify(),indent=2,ensure_ascii=False)+"\n"
    if args.output:
        args.output.write_text(result,encoding="utf-8")
    else:
        print(result)
