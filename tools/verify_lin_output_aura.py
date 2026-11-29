"""Trace Lin's per-mode Y talent, queued contacts and receiver finish on V079."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.lin_output_aura import verify_aura
from arkengine.opening_scene import PinnedTables
from arkengine.unity_box_contact import range_boxes
from tools.v079_instructions import check_sites
from tools.verify_caster_special_start import META, META_SHA, INDEX, INDEX_SHA
from tools.verify_enemy_aura import native_calls
from tools.verify_module_clock_origin import GROUPS,SLICES
from tools.verify_mystic_rounding import LIB,DIGEST


def verify():
    image,meta = LIB.read_bytes(),META.read_bytes()
    if any(hashlib.sha256(blob).hexdigest()!=digest for blob,digest in
           ((image,DIGEST),(meta,META_SHA),(INDEX.read_bytes(),INDEX_SHA))):
        raise ValueError("V079 基础包、元数据或索引哈希不符")
    def unpack(fmt,offset):
        return struct.unpack(fmt,bytes(meta[n]^(0x66 if n<4096 or (n-4096)%65536<16384 else 0)
                                    for n in range(offset,offset+struct.calcsize(fmt))))
    h = unpack("<68I",0)
    slots = {"Talent":{0x210:"get_applyTalentRangeBySkill",0x290:"AssignData"},
             "Character":{0xa70:"get_talentRange",0xb50:"get_defaultRangeId",0xc70:"GetModeRangeId"}}
    with sqlite3.connect(INDEX.as_uri()+"?mode=ro",uri=True) as db:
        for name,fields in slots.items():
            off, = db.execute("select source_offset from types where name=? and namespace='Torappu.Battle'",(name,)).fetchone()
            typ = unpack("<17I8H2I",off)
            for slot,expected in fields.items():
                tag, = unpack("<I",h[36]+4*(typ[14]+(slot-0x140)//16))
                actual, = db.execute("select name from methods where id=?",((tag&0x1fffffff)>>1,)).fetchone()
                if tag>>29!=3 or expected!=actual:
                    raise ValueError(f"虚槽不符 {name} {slot:#x} {actual}")
    common = {k:{int(row.split()[0],16):row.split(" ",1)[1] for row in text.strip().splitlines()}
              for k,text in GROUPS.items() if k in ("new_mode_talent","parent_assignment_and_switch")}
    sites = dict(common,
        mode_range={0x29f895c:"tbz w0, #0, #0x29f8994",0x29f899c:"bl #0x8f1fc68",
            0x29f89dc:"tbz w0, #0, #0x29f8a2c",0x29f8a5c:"ldr x9, [x8, #0xc70]",0x29f8a64:"blr x9",
            0x29f8bc0:"str x22, [sp, #0x50]",0x29f8c08:"bl #0x2628354",0x2ae44a4:"bl #0x29d4cf0",
            0x2ae450c:"ldr x22, [x0, #0x20]",0x2ff85a4:"ldr x1, [x21, #0x10]",0x2ff8648:"bl #0x2a348fc",
            0x2a1624c:"bl #0x2a156a8",0x2a15f1c:"bl #0x44067e8",0x2a15f34:"bl #0x44068f0"},
        generated_sensor_box={0x2a15f04:"mov w1, #1",0x2a15f10:"bl #0x9b9b2cc",0x2a15f28:"bl #0x9b9b3a0",
            0x2a15f40:"bl #0x9b9be30",0x9b9b2ec:"add x0, x0, #0x4a5",0x9b9b3c0:"add x0, x0, #0x5c4",
            0x9b9be50:"add x0, x0, #0xc7e"},
        range_rectangles={0x4122fc4:"subs w0, w9, w1",0x4122fd4:"sub w0, w8, w9",
            0x4123594:"str x10, [x9, #0x10]",0x41235a0:"str x10, [x9, #0x18]",
            0x4405f14:"bl #0x7453670",0x440607c:"bl #0x44061a8",0x4406270:"ldr w8, [x0, #0xe0]",
            0x440628c:"ldr x1, [x8, #0x10]",0x44062a8:"bl #0x6dbaca4",0x44062bc:"bl #0x6dbaf18",
            0x44062d0:"add w24, w20, #1",0x440632c:"bl #0x4122e3c",0x440633c:"bl #0x6dbaf18",
            0x4406370:"ldr x1, [x8, #0x18]",0x44063c4:"fmov s2, #-0.50000000",0x440644c:"bl #0x4406490"},
        receiver_finish={0x27597d8:"bl #0x26f7454",0x27597f0:"bl #0x26f4304",0x26f4538:"bl #0x26f4a10",
            0x26f4ad4:"bl #0x26dfa20",0x26dfad4:"bl #0x26df51c",0x3130e9c:"bl #0x27511a0",
            0x26ebbc4:"bl #0x26dd190"},
        s1_contacts_follow_queued_attack={
            0x2ffab5c:"b #0x267d928",0x2ffac54:"b #0x267d928",
            0x267dab0:"b #0x6d34e10",0x6d35038:"bl #0x2695a58",
            0x2695af4:"bl #0x6609fa8",0x660a024:"b #0x2688634",0x268873c:"bl #0x26971a0",
            0x2697250:"bl #0x2696da0",0x269729c:"str x21, [x0, #0x20]!",
            0x267e270:"bl #0x29328c0",0x267e338:"bl #0x9b994b8",0x267e44c:"bl #0x2696c48",
            0x2696cfc:"bl #0x7517990",0x2696d44:"bl #0x2696da0",0x2696d80:"add w20, w20, #1",
            0x262c6b8:"bl #0x2688634",0x269fa40:"bl #0x6cdbe40",
            0x2ff70fc:"strb w8, [x19, #0x128]",0x2ff7168:"ldrb w8, [x19, #0x128]",
            0x2631e14:"ldr x9, [x8, #0x620]",0x2631e24:"blr x9"})
    tables = PinnedTables()
    card = resolve_caster_loadout(tables,"char_4080_lin",3,"Y")
    s1 = resolve_caster_loadout(tables,"char_4080_lin",1,"Y")
    cfg = verify_aura(tables,card)
    s1_cfg = verify_aura(tables,s1)
    if s1["skill_range"] is not None or s1["base_range"]["id"]!=card["base_range"]["id"]:
        raise ValueError("玲珑的两套光环不再共用基础范围")
    boxes={r["id"]:range_boxes(r) for r in (card["base_range"],card["skill_range"])}
    if boxes!={"x-1":((0,0,5,1),(0,0,3,3),(0,0,1,5)),"x-2":((0,0,5,3),(0,0,3,5))}:
        raise ValueError("林基础与技能范围的原生碰撞盒发生变化")
    sensor_bindings={0xa0254a5:b"Collider2D::set_isTrigger(System.Boolean)",
                     0xa0255c4:b"Collider2D::set_offset_Injected(UnityEngine.Vector2&)",
                     0xa025c7e:b"BoxCollider2D::set_size_Injected(UnityEngine.Vector2&)"}
    for location,method in sensor_bindings.items():
        if image[location:image.index(b"\0",location)]!=b"UnityEngine."+method:
            raise ValueError("V079 光环触发盒的 Unity 接口发生变化")
    aura,_ = native_calls()
    return dict(build="CN V079",native_sha256=DIGEST,checks=check_sites(image,sites,
        {**SLICES,0x2688000:0x10000,0x2ff8000:0x30000,0x2758000:0,0x26e8000:0x50000,
         0x6608000:0x10000,0x9b98000:-0x30000}),virtuals=slots,
        contact_callbacks=aura,binding=cfg,s1_binding=s1_cfg,base_range=card["base_range"]["id"],
        s3_range=card["skill_range"]["id"],sensor_boxes=boxes)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(data,encoding="utf-8")
    else:
        print(data)
