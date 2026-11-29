"""Verify the CN V079 Harmonie S1 stored projectile binding and its native damage scale."""
import hashlib
from pathlib import Path
import sqlite3
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_prefabs import _prefab
from arkengine.opening_scene import PinnedTables
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites
from tools.verify_caster_special_start import META, INDEX, META_SHA, INDEX_SHA


def target_enums():
    meta = bytearray(META.read_bytes())
    assert hashlib.sha256(meta).hexdigest() == META_SHA
    assert hashlib.sha256(INDEX.read_bytes()).hexdigest() == INDEX_SHA
    xor = bytes(v^0x66 for v in range(256))
    meta[:4096] = meta[:4096].translate(xor)
    for start in range(4096,len(meta),65536):
        meta[start:start+16384] = meta[start:start+16384].translate(xor)
    header = struct.unpack_from("<68I",meta)
    with sqlite3.connect(INDEX.as_uri()+"?mode=ro",uri=True) as conn:
        fields = dict(conn.execute("select id,name from fields where type_id in (10014,10015)"))
    result = {fields[k]:meta[header[18]+value]//2 for k,_,value in
              struct.iter_unpack("<3I",meta[header[16]:header[16]+header[17]]) if k in fields}
    assert result["FROM_OWNER"] == result["BEFORE_SPELL_START"] == 1
    assert result["INPUT_TARGET"] == 2 and result["AT_BEGINING"] == 0
    return result


def verify():
    tables = PinnedTables()
    char = _prefab(tables, "characters", "char_297_hamoni")
    main, = [c for c in char["components"] if c["script"]=="MultiChargeRangedAttack" and c["path"]=="Modes/S1/Body/Attack"]
    group, = [c for c in char["components"] if c["script"]=="AbilityChargeableGroup"]
    charge, = [c for c in char["components"] if c["id"]==main["fields"]["_chargeAbility"]["m_PathID"]]
    assert charge["script"] == "ChargeRangedAttack" and charge["path"] == "Trait/ChargableAttackGroup/ChargeAttackS1"
    assert {"m_FileID":0, "m_PathID":charge["id"]} in group["fields"]["_abilities"]
    assert group["id"] == main["fields"]["_chargeableGroup"]["m_PathID"]
    assert main["fields"]["_projectileKey"]=="projectile_chr_hamoni_s1"
    assert charge["fields"]["_projectileKey"]=="projectile_chr_hamoni_s1_ball"
    assert main["fields"]["_atkScaleKey"]==charge["fields"]["_atkScaleKey"]=="atk_scale"
    assert charge["fields"]["_atkScale"] == 1
    skill = _prefab(tables,"[uc]skills","skchr_hamoni_1")
    control, = [c for c in skill["components"] if c["script"]=="CastSkill"]
    assert control["fields"]["_attackBlackboardModeIndex"] == 1
    unit = tables.read("excel/character_table.json")["char_297_hamoni"]
    assert all({item["key"] for item in row["blackboard"]} == {"times"} for row in unit["trait"]["candidates"])
    equips = tables.read("excel/battle_equip_table.json")["uniequip_002_hamoni"]["phases"]
    for phase in equips:
        for part in phase["parts"]:
            if part["target"]=="TRAIT_DATA_ONLY":
                assert all({b["key"] for b in r["blackboard"]}=={"times"}
                           for r in part["overrideTraitDataBundle"]["candidates"])
    native = LIB.read_bytes()
    assert hashlib.sha256(native).hexdigest() == DIGEST
    sites = {
        "DoSetData_reads_AtkScale": {0x2fa2ab4:"str x0, [x19, #0x1f0]",0x2fa2af8:"bl #0x431f1ac",
                                     0x2fa2b2c:"str x0, [x19, #0x1f0]"},
        "OnAttached_passes_main_scale_to_charge": {0x2fb50cc:"ldr x0, [x19, #0x278]",
                0x2fb50d4:"ldr x1, [x19, #0x1f0]",0x2fb50dc:"bl #0x2fac5e4"},
        "MergeAtkScale_updates_charge_ApplyDamage": {0x2fac690:"ldr x1, [x19, #0x1f0]",
                0x2fac69c:"bl #0x2b7c340",0x2fac748:"bl #0x316b200"},
        "MergeScale_max_zero_FP_product": {0x2b7c3e0:"mov w0, wzr",0x2b7c3e8:"bl #0x98a7fd0",
                                         0x2b7c3fc:"bl #0x98a6ee4",0x2b7c430:"b #0x98aa008"},
        "OnDetached_resets_scale": {0x2fb51b8:"bl #0x2fac7e4",0x2fac91c:"ldr x1, [x19, #0x1f0]",
                                    0x2fac928:"bl #0x316b200"}}
    sites.update({
        "pre_delay_for_unbound_animation": {
            0x2659a78:"bl #0x899af50",0x2659a7c:"tbz w0, #0, #0x2659a94",0x2659a94:"mov x0, xzr",
            0x2656ec0:"cbz x0, #0x2656ee0",0x2656ee0:"mov w8, #0x3f800000",
            0x2ff4c14:"fmov v0.2s, #1.00000000",0x2ff4c20:"str d0, [x20, #0x1b8]",
            0x2ff4c54:"ldr x9, [x8, #0x7e0]",0x2ff4c6c:"tbz w0, #0, #0x2ff4e44",
            0x2ff4e50:"tbnz w0, #0, #0x2ff4eac",0x2ff4e5c:"ldr s8, [x20, #0x188]",
            0x2ff4e60:"ldr s9, [x20, #0x1b8]",0x2ff4e74:"fmul s0, s8, s9",
            0x2ff4ea4:"bl #0x98aa06c",0x2ff4eac:"str x21, [x20, #0x1a8]"},
        "pre_delay_wait_counter": {0x2ff32fc:"ldr x0, [x19, #0x1a8]",0x2ff7698:"tbz w0, #0, #0x2ff76c8",
            0x2ff76cc:"cbz w8, #0x2ff7758",0x2ff7778:"ldr x9, [x8, #0x7b0]",0x2ff7788:"bl #0x2695760",
            0x2696598:"bl #0x26746b8",0x26965c8:"bl #0x98a6fa4",0x26965ec:"bl #0x98a2ae4",
            0x26965f8:"stp w8, wzr, [x19, #0x28]",0x269660c:"add w8, w8, #1",0x2696618:"b.ge #0x2696658"},
    })
    checks = check_sites(native,sites,{0x2658000:0})
    return {"native":DIGEST, "checks":checks,"main_id":main["id"],"charge_id":charge["id"],
            "group_id":group["id"],"target_enums":target_enums(),"source":char["source"]}


if __name__=="__main__":
    import json
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
