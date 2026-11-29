"""Trace the live-source attack of Ebenholz's in-flight main and charge projectiles in V079."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.fixed import from_float32_bits, mul, ONE
from arkengine.opening_scene import PinnedTables
from arkengine.skill_assets import suspendable_buff
from tools.verify_mystic_rounding import LIB, DIGEST
from tools.v079_instructions import check_sites


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("客户端版本不符")
    tables = PinnedTables()
    key = "char_4046_ebnhlz"
    packets = {}
    for mode in ("Default", "S3"):
        for part, path in (("main", ("Modes", mode, "Body", "Attack")),
                           ("charge", ("Trait", "ChargeAttackGroup", "ExChargeAttack"+mode))):
            fields = ("_useCachedAtkOnly","_projectileKey") + (("_exProjectileKey",) if part == "charge" else ())
            name = mode+"_"+part
            fields = tables._component_fields("characters", key, fields, name, children=path)
            if fields["_useCachedAtkOnly"]:
                raise ValueError("此弹体只读取缓存攻击")
            packets[name] = dict(fields=fields, source=tables.source[name][key])
    buff = suspendable_buff(tables, "skchr_ebnhlz_3")
    modifiers = [r for r in buff["attribute_modifiers"] if r["attributeType"] == 1]
    if not buff["supported"] or len(modifiers) != 1 or modifiers[0]["formulaItem"] != 1:
        raise ValueError("三技能的攻击属性修正不符")
    level = tables.read("excel/skill_table.json")["skchr_ebnhlz_3"]["levels"][-1]
    bonus, = (v["value"] for v in level["blackboard"] if v["key"] == "atk")
    percent = from_float32_bits(struct.unpack("<I",struct.pack("<f",bonus))[0])
    checks = {
        "aim_at_cast_and_read_settled_face": {
            0x2ff3f40:"bl #0x274f900",0x274f9ac:"fsub s0, s9, s0",0x274f9b0:"fsub s1, s8, s1",
            0x274f9c4:"b.ls #0x274f9e8",0x264420c:"fmov s2, #0.25000000",0x264421c:"bl #0x2b82f08",
            0x2b83078:"fadd s0, s1, s0",0x2b83080:"csel w19, w22, w19, gt",
            0x2644260:"bl #0x2644388",0x2644480:"bl #0x98a36e4",0x26444b0:"bl #0x98a366c",
            0x2644380:"b #0x26444d0",0x2644550:"bl #0x2646834",0x2644564:"bl #0x264693c",
            0x26468e4:"tbz w21, #0, #0x2646914",0x2646924:"str w19, [x20, #0x24]",
            0x2646cc0:"bl #0x2646e84",0x2647104:"bl #0x98a6ee4",0x2647134:"bl #0x2688c58",
            0x26452b4:"cbz w20, #0x26452c0",0x26452b8:"ldp x1, x2, [x19, #0xf8]",
            0x26452c0:"ldp x2, x1, [x19, #0xf8]",0x26452dc:"b #0x26433ec",
            0x2642e94:"ldr x8, [x19, #0x148]",0x2642e98:"ldr x9, [x19, #0x100]"},
        "skill_buff_at_spell_start": {
            0x2fc4db8:"b #0x2fc4dbc", 0x2fc4f3c:"mov x25, xzr",
            0x2fc4f50:"ldr x22, [x28, x25, lsl #3]", 0x2fc4f5c:"bl #0x2626ab0",
            0x2fc4f6c:"mov x1, x22", 0x2fc4f88:"bl #0x2750434",
            0x2750518:"bl #0x2750314", 0x275042c:"b #0x26e8778",
            0x26e8a18:"bl #0x26df92c", 0x26e8a88:"bl #0x26d95f8", 0x26d96a4:"b #0x26d96a8",
            0x26d98d4:"b #0x26df428", 0x26df4b0:"bl #0x27484c4", 0x26df4c0:"bl #0x26994b8"},
        "packet_factory_and_preprocessing": {
            0x2fbe020:"ldrb w0, [x19, #0x242]", 0x2fbe728:"ldrb w8, [x21, #0x242]", 0x2fbe72c:"cbz w8, #0x2fbe80c",
            0x2fbe82c:"b #0x2ff45ac", 0x2ff4708:"bl #0x316b798", 0x316bce4:"bl #0x274cec8", 0x316bd18:"str x0, [x19, #0x28]"},
        "charge_projectiles_created_before_main": {
            0x2fb569c:"ldr x9, [x8, #0x9c0]",0x2fb56a4:"blr x9",0x2fb56cc:"b #0x2fb56d4",
            0x2faf7d0:"b #0x2facac8",0x2facb68:"bl #0x2fb56d4",
            0x2faf8cc:"bl #0x2faba98",0x2faf910:"bl #0x2faf5f0",
            0x2fafa0c:"bl #0x2683f9c",0x2fafb90:"b.lt #0x2faf958"},
        "damage_at_delivery": {
            0x316b4b4:"ldp x23, x22, [x19]", 0x316b4d8:"ldp x9, x3, [x8, #0x1d0]", 0x316b4e8:"blr x9",
            0x316b9b4:"tbz w0, #0, #0x316b9f0", 0x316b9c0:"bl #0x316b198", 0x316b9e8:"bl #0x2b7ca08",
            0x316b9fc:"ldr x22, [x21, #0x28]", 0x316ba7c:"bl #0x2b7cc40",
            0x2b7cafc:"bl #0x274cec8", 0x2b7cb14:"bl #0x26abf98", 0x2b7cb20:"bl #0x274cec8",
            0x2b7cb8c:"bl #0x26ab34c", 0x316b584:"bl #0x275a25c"},
        "combat_attack_precision": {
            0x274cf34:"bl #0x27484c4", 0x274cf40:"mov w1, #1", 0x274cf4c:"b #0x2698f08",
            0x2698f84:"b #0x269c078", 0x2698fc8:"bl #0x98a6c94", 0x269c3f8:"bl #0x98a6ee4",
            0x269c404:"bl #0x98a6d98", 0x269c410:"bl #0x98a6ee4", 0x269c444:"bl #0x98aa15c",
            0x269c458:"bl #0x98a6bc4", 0x269c67c:"bl #0x2698f08", 0x269c6ac:"b #0x98a2ae4"}}
    atk = mul(1685*ONE, ONE+percent)
    return dict(native_sha256=DIGEST, attacks=packets, modifiers=modifiers, level=10, attack_bonus=bonus,
                native_sites=check_sites(image, checks, {0x3168000:0x50000, 0x2698000:-0x30000,
                                                         0x26e8000:0x50000, 0x26d8000:0}),
                example=dict(default_atk_q32=1685*ONE, skill_atk_q32=atk, skill_atk=atk/ONE),
                rule="有效来源在命中建立普通伤害时读取当前定点攻击。节点内另有攻击缓存，来源为空分支才读取缓存。",
                activation="主动增益组件在 OnSpellStart 顺序添加配置的增益。第一个含攻击修正，启用回调同步调用 Attributes.AddModifier。第二个负责切换姿态。",
                scope="不含弹体附着天赋倍率的跨模式生命周期及来源空值下的附加效果")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    out = json.dumps(verify(), ensure_ascii=False, indent=2)+"\n"
    if args.output:
        args.output.write_text(out, encoding="utf-8")
    else:
        print(out, end="")
