"""Check the V079 enemy EP and damage code sites against the pinned program and tables."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.opening_scene import PinnedTables
from arkengine.enemy_elements import ELEMENTS_BY_ID
from tools.verify_caster_special_start import INDEX, INDEX_SHA, META, META_SHA
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB, DIGEST


SITES = {
    "confirmed_projectile_living_trace_and_ordered_attachments_before_main": {
        0x2946064:"bl #0x661d7b8",0x2946068:"tbz w0, #0, #0x2946094",
        0x2939038:"bl #0x29499d8",0x2949b2c:"bl #0x262b8b0",0x262ba48:"bl #0x262b664",
        0x262b744:"mov x24, xzr",0x262b760:"add x8, x8, x24, lsl #3",0x262b768:"ldr x1, [x8, #0x20]",
        0x262b788:"bl #0x2750434",0x262b790:"add x24, x24, #1",0x262b794:"cbnz x8, #0x262b748",
        0x2949b30:"b #0x2949a3c",0x2949a60:"b #0x294a1fc",0x294a348:"bl #0x32f5f78"},
    "separate_element_gauge_and_first_zero": {0x275c258:"bl #0x292c1e4",0x275c25c:"mov w2, w0",
        0x275c26c:"bl #0x275c290",0x275c350:"bl #0x2748344",0x275c37c:"add x9, x23, w0, sxtw #3",
        0x275c384:"ldr x23, [x9, #0x20]",0x275c3e0:"mov w3, w20",0x275c3e4:"bl #0x2757424",
        0x27576dc:"mov w1, w19",0x275779c:"b #0x2761858",0x276193c:"mov w1, w19",
        0x276195c:"str w19, [x20, #0x10]",0x276176c:"mov w1, #1",0x2760b14:"bl #0x26994b8",
        0x2761ef8:"mov w0, #0x15",0x274ec08:"mov w1, #0x15",0x274ec14:"b #0x269c6b0",
        0x275bfc0:"bl #0x274eb90",0x275bfc4:"tbnz w0, #0, #0x275c274",0x2760b78:"bl #0x269adbc",
        0x27573d0:"mov w22, #1",0x27573f0:"bl #0x2757424",0x27573fc:"add w22, w22, #1"},
    "minimum_ep_type_ascending_id_strict_comparison": {0x274c700:"mov w21, wzr",0x274c704:"mov w26, #5",
        0x274c718:"sub x9, x26, #4",0x274c728:"ldr x22, [x0, x26, lsl #3]",0x274c748:"bl #0x98a7bc0",
        0x98a7bc4:"cset w0, lt",0x274c74c:"tbz w0, #0, #0x274c764",0x274c754:"sub w0, w26, #4",
        0x274c760:"mov x20, x22",0x274c774:"add x26, x26, #1",0x274c77c:"b.lt #0x274c708"},
    "ep_modifier_and_zero": {0x2757624:"bl #0x98aa15c",0x2757658:"str x21, [x8, #0x20]",
        0x2757684:"bl #0x98a2800",0x27576e0:"bl #0x2757708",
        0x276191c:"bl #0x27609b8",0x2761920:"tbnz w0, #0, #0x27618fc",
        0x2761944:"bl #0x2b8ce9c",0x2761954:"bl #0x2761a8c",0x2761980:"bl #0x26fc00c",
        0x2761990:"bl #0x2761454",0x276199c:"bl #0x27616c0",0x2761608:"bl #0x2750ca0"},
    "ep_recovery": {0x2761754:"bl #0x98a6c6c",0x2761774:"bl #0x2760a20",0x276179c:"bl #0x27572d0",
        0x2760f24:"bl #0x98a6ee4",0x2760f34:"bl #0x98a6d98",0x2760f44:"bl #0x98a7bcc",
        0x2760f98:"bl #0x27572d0",0x2760fe0:"b #0x2760a20",0x2761004:"bl #0x98a6fa4",
        0x2761014:"bl #0x98a6ee4",0x2761034:"b #0x27572d0"},
    "ep_resistance_and_floor": {0x317e084:"bl #0x26ac2ec",0x317e0bc:"bl #0x292ddc8",
        0x26ac1e0:"ldr x21, [x9]",0x26ac1fc:"bl #0x98a6ee4",0x26ac248:"bl #0x274d0f8",
        0x26ac270:"bl #0x98aa008",0x26ac278:"ldr s0, [x8, #0x6d4]",0x26ac294:"bl #0x98a6ee4",
        0x26ac2c4:"bl #0x98a6ee4",0x26ac2e4:"b #0x98aa008",0x26accc0:"ldr s0, [x8, #0xc80]",
        0x26accd8:"str x0, [x8]"},
    "elemental_hp_resistance_branch": {0x316ea74:"bl #0x2b7cc40",0x26abaf4:"bl #0x98a6ee4",
        0x26abb0c:"mov w0, #0x64",0x26abb38:"bl #0x274d06c",0x26abb70:"bl #0x98a6e30",
        0x26abb90:"bl #0x98a6ee4",0x26abb98:"ldr s0, [x8, #0x6d4]",0x26abbb4:"bl #0x98a6ee4",
        0x26abbc0:"b #0x26abd04",0x26abd20:"b #0x98aa008"},
    "damage_sample": {0x311a0ec:"ldrb w8, [x20, #0x28]",0x311a13c:"bl #0x292b594",
        0x311a164:"ldrb w8, [x20, #0x18]",0x311a16c:"cbnz w8, #0x311a1cc",
        0x317f7c4:"bl #0x292b594",0x317f814:"bl #0x26ac120",0x317f82c:"bl #0x292ddc8"},
    "buff_order": {0x26e89fc:"bl #0x8aacf68",0x26e8a18:"bl #0x26df92c",0x275cf54:"bl #0x26f3b70",
        0x275cfc0:"bl #0x2760e20",0x26f3d88:"bl #0x26dfb60",0x26dfcdc:"bl #0x26dccd8",
        0x26dfd64:"bl #0x98a7bd8",0x26dfd7c:"bl #0x26dd190",0x26dd2e0:"b #0x26dce74",
        0x26dcf10:"bl #0x26dcf3c",0x26dab58:"ldrb w2, [x8, #0xa0]",0x26dab64:"bl #0x3e385a4",
        0x26dabf8:"bl #0x3e38870"}
}
SLICES = {0x26a8000:-0x30000,0x3118000:-0x30000,0x26e8000:0x50000,0x26d8000:0,0x2758000:0,
          0x2938000:0x10000,0x2948000:-0x40000,0x2628000:-0x30000}


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest()!=DIGEST:
        raise ValueError("国服 V079 基础包哈希不符")
    if any(struct.unpack_from("<I",image,addr)[0]!=value for addr,value in
           ((0x9d7fc80,0x3d4ccccd),(0x9d7e6d4,0x3c23d70a))):
        raise ValueError("伤害保底或百分比常量变化")
    checked = check_sites(image,SITES,SLICES)
    metadata = bytearray(META.read_bytes())
    if hashlib.sha256(metadata).hexdigest()!=META_SHA or hashlib.sha256(INDEX.read_bytes()).hexdigest()!=INDEX_SHA:
        raise ValueError("元素枚举的 V079 元数据或字段索引不符")
    xor = bytes(b^0x66 for b in range(256))
    metadata[:4096] = metadata[:4096].translate(xor)
    for start in range(4096,len(metadata),65536):
        metadata[start:start+16384] = metadata[start:start+16384].translate(xor)
    header = struct.unpack_from("<68I",metadata)
    with sqlite3.connect(INDEX.as_uri()+"?mode=ro",uri=True) as db:
        fields = dict(db.execute("select id,name from fields where type_id=9971"))
    enums = {fields[field]:metadata[header[18]+offset] for field,_,offset in
             struct.iter_unpack("<3I",metadata[header[16]:header[16]+header[17]]) if field in fields}
    expected_enums = {name:idx for idx,name in enumerate(("NONE",*ELEMENTS_BY_ID,"E_NUM"))}
    if enums!={name:2*idx for name,idx in expected_enums.items()}:
        raise ValueError("客户端 EP 枚举值与判定顺序发生变化")
    t = PinnedTables()
    rules = t.read("battle/ep_breakbuff_table.json")
    buffs = t.read("buff_table.json")
    templates = t.read("battle/buff_template_data.json")
    names = ("ep_break_dark_enemy","ep_break_fire_enemy","ep_break_sanity_enemy","ep_break_water_enemy","ep_break_anger_enemy")
    def nodes(item):
        if isinstance(item,list):
            for child in item:
                yield from nodes(child)
        if isinstance(item,dict):
            if "$type" in item:
                yield item
            for child in item.values():
                yield from nodes(child)
    for key,element in (("ebnhlz_e_004_tr","DARK"),("ebnhlz_e_004_tr[token]","DARK"),
                        ("logos_e_002_tr","DARK"),("ifrit_e_003_tr","FIRE")):
        graph = list(nodes(templates[key]["eventToActions"]["ON_AFTER_OUTPUT_DAMAGE"]))
        sample, = [n for n in graph if "AssignDamageValueToBlackboard" in n["$type"]]
        applied, = [n for n in graph if "+ApplyElementDamage," in n["$type"]]
        if sample["_assignRealDelta"] or not sample["_assignValueWithoutCalculate"] or applied["_elementDamageType"]!=element:
            raise ValueError("模组的元素损伤取样变化")
    token_key = "ebnhlz_e_004_tr[token]"
    sequence = templates[token_key]["eventToActions"]["ON_AFTER_OUTPUT_DAMAGE"]
    kinds = [node["$type"].split("+")[-1].split(",")[0] for node in sequence]
    if (kinds != ["FilterDamageModifer","AssignDamageValueToBlackboard","CalculateBlackboardValueViaParams","ApplyElementDamage"]
            or sequence[0]["_damageMask"]!="MAGICAL" or sequence[2]["_multiplyParamKey"]!="ep_damage_ratio"
            or sequence[3]["_sourceType"]!="BUFF_OWNER" or sequence[3]["_targetType"]!="MODIFIER_TARGET"):
        raise ValueError("残影的法伤取样、倍率或凋亡来源发生变化")
    from arkengine.caster_prefabs import caster_prefab_evidence
    for level in (1,2,3):
        spec = caster_prefab_evidence(t,"char_4046_ebnhlz",2,module_id="uniequip_004_ebnhlz",module_level=level)
        parts = [component for asset in spec["equipment"].values() for component in asset["components"]
                 if component["enabled"] and component["active"]]
        aura, = [c["fields"] for c in parts if c["script"]=="GlobalAuraAbility"]
        validator, = [c for c in parts if c["id"]==aura["_targetValidator"]["m_PathID"]]
        if (validator["script"]!="TokenOrHostTargetValidator" or [b["templateKey"] for b in aura["_buffs"]]!=[token_key]
                or [b["templateKey"] for b in aura["_passiveBuffs"]]!=["ebnhlz_e_004_tr"]):
            raise ValueError("残影与本体的模组光环挂载发生变化")
    return dict(build="CN V079",native_sha256=DIGEST,metadata_sha256=META_SHA,element_type_ids=expected_enums,
                instructions=checked,source=t.source,
                prts="https://prts.wiki/w/元素",burst_data=rules,
                boards={n:{r["key"]:r["value"] for r in buffs[n]["blackboard"]} for n in names},
                scope="ordinary_initialized_enemy; HP arithmetic block checked independently of encoded switch table")


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output",type=Path)
    args = p.parse_args()
    data = json.dumps(verify(),indent=2,ensure_ascii=False)+"\n"
    if args.output:
        args.output.write_text(data,encoding="utf-8")
    else:
        print(data)
