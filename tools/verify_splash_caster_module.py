"""Replay SPC-X's range extension and Purgatory's ordinary damage in S3-6."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.attack_range import RangeContacts
from arkengine.fixed import ONE
from arkengine.opening_cards import resolve_card
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify():
    tables = PinnedTables()
    native = LIB.read_bytes()
    assert hashlib.sha256(native).hexdigest() == DIGEST
    instructions = check_sites(native,dict(born_clip_speed={
        0x2af2d00:"add x1, x19, #0x18",0x2af2d1c:"b #0x2ae0408",0x2ae0514:"ldr x9, [x8, #0x7d0]",
        0x2ae052c:"ldrb w8, [x19, #0x2d3]",0x2ae0530:"ldr s0, [sp, #0xc]",0x2ae053c:"cmp w8, #0",
        0x2ae0540:"fmov s1, #1.00000000",0x2ae0544:"fcsel s8, s0, s1, eq",
        0x2ae0564:"ldr x9, [x8, #0x7b0]",0x2ae056c:"mov v0.16b, v8.16b",0x2ae0574:"blr x9",
        0x2656810:"fmul s8, s10, s8",0x2656a3c:"fdiv s9, s0, s8",0x2ae0598:"str x0, [x21]",
        0x2af2e18:"fcmp s0, #0.0",0x2af2e1c:"b.le #0x2af2e70",0x2af2e74:"ldr x21, [x19, #0x18]"}),{})
    tab = tables.read("excel/uniequip_table.json")
    units = tables.read("excel/character_table.json")
    expanded = {}
    placement = dict(row=6,col=4,direction="RIGHT")
    for mid,item in tab["equipDict"].items():
        if item["typeIcon"] != "spc-x" or item["isSpecialEquip"]:
            continue
        key = item["charId"]
        if units[key]["isNotObtainable"]:
            continue
        phase = units[key]["phases"][2]
        for level in (1,2,3):
            card = resolve_card(tables,key,elite=2,level=phase["maxLevel"],potential=6,skill=1,skill_level=7,
                                module=mid,module_level=level)
            contact = RangeContacts()
            contact.deploy(tables,card,placement,8,11)
            assert (6,7) in contact.cells and (5,7) not in contact.cells and len(contact.cells)==10
            assert contact.report["range_id"] == "3-1" and contact.report["module_range_override"] == mid
        expanded[key] = mid
    assert len(expanded)==5
    cases = []
    for level,damage in ((0,888),(1,931),(2,943),(3,950)):
        key = "char_1011_lava2"
        request = dict(stage_id="sub_03-3-1",squad=[dict(operator_id=key,elite=2,level=80,potential=6,
            skill=1,skill_level=10,module="SPC-X" if level else None,module_level=level or None)],
            actions=[dict(operator_id=key,frame=670,**placement)],end_frame=985,
            clock=dict(fragment_start_frame=490,spawn_schedule="native_wave",cost_input_order="cost_before_input"),
            movement=dict(first_born_tick_delay_frames=1),track_attack_range=True,track_ordinary_attack=True,track_damage=True)
        result=run_opening(request,tables=tables)
        reach=result["attack_ranges_by_operator"][key]
        assert reach["first_contact"]["frame"] == (730 if level else 790)
        assert result["ordinary_attack"]["first_idle_frame"] == 702
        assert result["volley_damage"]["attack_q32"] == damage*ONE and result["caster_repeat"]["stop"] == "second_impact"
        for s in result["volley_damage"]["scenarios"]:
            assert s["impact_frame"] == (747 if level else 807) and len(s["hits"])==2
            assert all(h["guaranteed"] and abs(h["hp_upper_after_q32"]/ONE-(1550-damage))<.0001 for h in s["hits"])
        cases.append(dict(request=request,range_id=reach["range_id"],first_contact=reach["first_contact"]["frame"],
                          first_impact=result["volley_damage"]["scenarios"][0]["impact_frame"],ordinary_attack=damage,
                          second_impacts=sorted({s["impact_frame"] for s in result["caster_repeat"]["damage"]["scenarios"]})))
    return dict(expanded_ranges=expanded,levels_verified=[1,2,3],stage="S3-6",cases=cases,native_birth=instructions,
                module_bundle=tables.source["splash_module_prefabs"],reference="https://prts.wiki/w/干员模组一览/简表")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    path = parser.parse_args().output
    result=json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if path:
        path.write_text(result,encoding="utf-8")
    else:
        sys.stdout.write(result)
