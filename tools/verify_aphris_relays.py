"""Check the V079 token-card, beam-segment and damage callbacks on the two public replay entries."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import struct

from arkengine.aphris_relays import AphrisRelays
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB

ROOT = Path(__file__).resolve().parents[1]
UID = "char_4229_aphris"


def source_checks(evidence):
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    sites = check_sites(image,{
        "entity_sp_then_cast_skill_tick_and_auto_use": {
            0x2aeaf90:"bl #0x2b52eac",0x2b52f34:"bl #0x275ce70",
            0x275cf54:"bl #0x26f3b70",0x275cfac:"bl #0x275d094",0x2aeb208:"b #0x29d7cf4",
            0x29e5888:"bl #0x29d3ca4",0x29e58c0:"ldr x9, [x8, #0x3c0]",
            0x29e58cc:"tbz w0, #0, #0x29e5988",0x29e5908:"ldr x9, [x8, #0x270]",
            0x29e5930:"ldr x9, [x8, #0x440]",0x29e5974:"ldr x3, [x8, #0x4a0]",0x29e5984:"br x3"},
        "store_bend_and_extension_separately": {0x2a18620:"str w23, [x8, #0x20]",0x2a18698:"str w22, [x8, #0x20]",
            0x2a188ac:"add w22, w22, #1",0x2a188b8:"add w27, w8, w27",0x2a188d0:"b.eq #0x2a18918",
            0x2a18914:"cinc w23, w23, ne"},
        "segmented_attacks": {0x303bd38:"bl #0x2fa4480",0x303bdc8:"bl #0x2a165b8",0x303be68:"bl #0x2a19278",
            0x303c380:"cmp w25, w0",0x303c384:"b.ne #0x303c4d4",0x303c420:"ldr x9, [x8, #0x620]",
            0x303c79c:"bl #0x2695428"},
        "apply_damage_before_attached_behaviour": {0x26300ac:"ldr x9, [x8, #0x630]",0x26300b4:"blr x9",
            0x26303e0:"bl #0x32f5f78",0x2630150:"ldp x9, x2, [x8, #0x1f0]",0x2630154:"blr x9",
            0x30795e0:"bl #0x2750434"},
        "skill_switch_and_token_card": {0x272052c:"bl #0x2736c14",0x2720604:"bl #0x272062c",
            0x2736d54:"bl #0x2736244",0x2736dbc:"bl #0x27361a8",0x2736e4c:"str w8, [x19, #0x18]",
            0x2736ea8:"str w8, [x19, #0x170]",0x2722e58:"subs w8, w8, #1",0x272319c:"bl #0x3e385a4",
            0x2fc43e0:"bl #0x2750f3c",0x2b42998:"cbz x0, #0x2b429b0",0x2b429b8:"ret"},
        "empty_reselection_before_spell_on": {0x2634818:"cmp w0, #3",0x2634828:"cbnz w0, #0x2634858",
            0x2634854:"tbz w0, #0, #0x2634b9c",0x2634bb0:"mov w1, #3",0x2634bbc:"mov x0, x19",
            0x2632d10:"cset w0, gt",0x26307f4:"bl #0x262d05c",0x2fa4574:"bl #0x2631ff0",
            0x303c2f0:"tbz w0, #0, #0x303c4d4",0x303c32c:"tbnz w0, #0, #0x303c4d4"},
        "sampling_aura_on_attachment_and_range_update": {0x2ffd404:"bl #0x2ffd8a4",0x2ffda8c:"bl #0x2ffec80",
            0x2ffda9c:"bl #0x2ffee9c",0x2ffdb10:"bl #0x2750930",0x2fff350:"b #0x2a17244",
            0x3000548:"b #0x2fff6ac"},
    },{0x2ae8000:0x50000,0x2a18000:-0x30000,0x3038000:0x10000,0x3078000:0x30000})
    base = LIB.parents[3]
    meta = (base/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    assert hashlib.sha256(meta).hexdigest() == "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    def unpack(fmt,offset):
        size = struct.calcsize(fmt)
        return struct.unpack(fmt,bytes(meta[i]^(102 if i<4096 or (i-4096)%65536<16384 else 0)
                                      for i in range(offset,offset+size)))
    header = unpack("<68I",0)
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        for typ,slot,name in (("AphrisMeleeAttack",0x620,"AbilityStandard.OnCastOnTarget"),
                              ("AphrisMeleeAttack",0x630,"AbilityStandard.DoApplyActionsOnTarget"),
                              ("BuffToCastTargets",0x1f0,"BuffToCastTargets.OnCastOnTarget")):
            offset, = db.execute("select source_offset from types where name=? and image_id=0",(typ,)).fetchone()
            start = unpack("<17I8H2I",offset)[14]
            word, = unpack("<I",header[36]+4*(start+(slot-0x140)//16))
            actual, = db.execute("select t.name||'.'||m.name from types t join methods m on t.id=m.type_id where m.id=?",
                                 ((word&0x1fffffff)>>1,)).fetchone()
            assert actual == name
    templates = evidence["templates"]
    actions = templates["aphris_sk3"]["eventToActions"]["ON_BUFF_START"]
    assert [a["$type"].split("+")[-1].split(",")[0] for a in actions] == [
        "AssignAphrisRangeInfoToBB","IfConditions","CalculateBlackboardValueViaParams","CreateBuff","Loop"]
    assert actions[0]["_extendTimesBbKey"]=="extendTimes" and actions[1]["_succeedNodes"][0]["_maxValueKey"]=="max_times"
    assert actions[3]["_buff"]["buffKey"]=="sluggish" and actions[4]["_loopBody"][0]["_atkScaleVar"]=="extra_atk_scale"
    for key,event in (("aphris_sk3[token-withdraw]","ON_BUFF_START"),("aphris_sk3[on_finish]","ON_BUFF_FINISH")):
        nodes = templates[key]["eventToActions"][event]
        assert [n["$type"].split("+")[-1].split(",")[0] for n in nodes][-4:]==[
            "ForceRechargeToken","WithdrawTokens","AlwaysNext","ResetTokenRespawnTime"]
    return {k:len(v) for k,v in sites.items()}


def deploy(frame,key,row,col,direction):
    return dict(kind="relay_deploy",frame=frame,relay=key,row=row,col=col,direction=direction)


def verify():
    tables = PinnedTables()
    def assets(slot,module,level=None):
        card = resolve_caster_loadout(tables,UID,slot,module,module_level=level)
        evidence = caster_prefab_evidence(tables,UID,slot,module_id=card["module"],module_level=card["module_level"],skill_level=10)
        return card,evidence
    card,evidence = assets(3,"Y")
    native = source_checks(evidence)
    _, mapping = assets(1,"Y")
    action, = mapping["templates"]["aphris_sk1"]["eventToActions"]["ON_BUFF_START"]
    assert "CreateBuffToToken" in action["$type"] and action["_buffData"]["buffKey"] == "aphris_sk1_token"
    attacks = [x["fields"] for x in mapping["character"]["components"] if x["script"] == "AphrisMeleeAttack"
               and x["path"].split("/")[1] in ("Default","Sk1","Sk1_Down")]
    assert len(attacks)==3 and all({k:v for k,v in a.items() if k!="_selector"} ==
        {k:v for k,v in attacks[0].items() if k!="_selector"} for a in attacks)
    profiles = []
    for module,level in ((None,None),("Y",1),("Y",2),("Y",3)):
        c,e = assets(2,module,level)
        relay = AphrisRelays(tables,c,e)
        profiles.append((relay.duration,relay.cooldown,relay.atk_bonus,relay.extra))
    assert profiles == [(751,901,.25,0),(751,901,.25,0),(1051,901,.3,0),(1051,601,.35,0)]
    for elite,seconds,atk in ((0,15,0),(1,20,.15),(2,25,.25)):
        c,e = assets(2,None)
        relay = AphrisRelays(tables,dict(c,elite=elite,level=1,potential=1),e)
        assert (relay.duration,relay.atk_bonus)==(seconds*30+1,atk)

    q = json.loads((ROOT/"examples/S3-6-aphris-relays.json").read_bytes())
    long = run_caster_stage(tables,q)
    events = long["events"]
    assert next(e["frame"] for e in events if e.get("cause")=="skill_start") == 911
    reset = next(e for e in events if e["kind"]=="relay_ready")
    assert (reset["frame"],reset["ready"]) == (912,3)
    assert next(e for e in events if e.get("relay")=="fourth")["reason"] == "no_stock"
    assert len(long["relay_card"]["deployed"])==3 and all(r["expires_frame"] is None for r in long["relay_card"]["deployed"])
    first = next(e for e in events if e["kind"]=="beam_spell")
    hit = next(e for e in events if e["kind"]=="beam_impact")
    assert (first["frame"],hit["frame"],hit["extension_count"]) == (1516,1518,2)
    assert long["magazine"]["remaining"] == 11
    loss = deepcopy(q)
    loss["end_frame"] = 1540
    for withdrawn in (1515,1517):
        lost = deepcopy(loss)
        lost["actions"].append(dict(kind="relay_withdraw",relay="bend",frame=withdrawn))
        replay = run_caster_stage(tables,lost)
        if withdrawn==1515:
            failed, = [e for e in replay["events"] if e["kind"]=="beam_cast_failed"]
            assert (failed["frame"],failed["finish_reason"],failed["remaining_ammo"])==(1516,"TARGET_DEAD",20)
            assert replay["stop"]=="horizon"
        else:
            delayed, = [e for e in replay["events"] if e["kind"]=="beam_impact"]
            assert delayed["frame"]==1518 and delayed["extension_count"]==0 and replay["magazine"]["remaining"]==19
    q["actions"] += [dict(kind="skill",operator_id=UID,phase="after_tick",frame=f) for f in (950,1835)]
    closed = run_caster_stage(tables,q)
    assert [e["kind"] for e in closed["events"] if e["kind"].startswith("discard")] == ["discard_rejected","discard_ammo"]
    assert [e["relay"] for e in closed["events"] if e.get("cause")=="skill_finish"] == ["straight","bend","off_line"]
    assert not closed["relay_card"]["deployed"] and closed["relay_card"]["ready"]==1
    assert any(e["kind"]=="ordinary_beam_impact" for e in closed["events"])

    stationary = json.loads((ROOT/"examples/aphris-s3-magazine.json").read_bytes())["events"][0]
    stationary.pop("skill_press_frame")
    stationary["frame"] = 120
    stationary["target"].update(hp=300000,resistance=25)
    scenarios = []
    for relays,target,bend,extension in (([],(3,4),0,0),([deploy(0,"s",3,3,"RIGHT")],(3,4),0,1),
          ([deploy(0,"s",3,3,"RIGHT"),deploy(0,"b",3,4,"UP")],(4,4),1,2)):
        s = deepcopy(stationary)
        s["target"].update(row=target[0],col=target[1])
        s["relays"] = [{k:v for k,v in r.items() if k not in ("frame","kind")} for r in relays]
        result = execute_caster_event(tables,card,s)
        first = result["hits"][0]
        assert (first["first_spell_frame"],first["impact_frame"],first["extension_count"]) == (127,127+bend*2,extension)
        assert len(first["packets"])==1+int(extension>0) and abs(first["sluggish_seconds"]-(.8 if extension else .4))<1e-6
        assert len(result["hits"])==20 and not result["relay_card"]["deployed"] and result["relay_card"]["capacity"]==1
        assert len([e for e in result["relay_events"] if e.get("cause")=="skill_finish"]) == len(relays)
        scenarios.append((first["packets"][0]["damage_q32"],first["damage_q32"]))
    assert scenarios[0][0] < scenarios[1][0] and scenarios[1]==scenarios[2]

    s2 = json.loads((ROOT/"examples/S3-6-aphris-s2.json").read_bytes())
    s2["actions"] += [deploy(1250,"turn",2,3,"RIGHT"),dict(kind="relay_withdraw",relay="turn",frame=1370)]
    channel = run_caster_stage(tables,s2)
    assert [e["frame"] for e in channel["beam_changes"]]==[1235,1250,1370]
    assert [(h["frame"],h["tile"]) for h in channel["hits"]]==[(1310,[2,5]),(1370,[1,3]),(1445,[4,3])]
    assert channel["hits"][0]["attack_q32"]>channel["hits"][1]["attack_q32"]
    assert channel["relay_events"][0]["paid"]==3
    assert not channel["pulse_targets"][0]["targets"] and any(p["targets"] for p in channel["pulse_targets"][1:])
    _,s2_evidence = assets(2,"Y")
    ch, = (p["fields"] for p in s2_evidence["skill"]["components"] if p["script"]=="ChannelingMeleeAttack")
    assert (ch["_allowNoTarget"],ch["_selectTargetTiming"],ch["_interuptIfTargetDead"])==(1,1,0)

    sampling, = json.loads((ROOT/"examples/aphris-sampling-ally.json").read_bytes())["events"]
    observed = execute_caster_event(tables,card,sampling)
    ally_hits = [e for e in observed["events"] if e["kind"]=="ally_arts_impact"]
    assert [(h["frame"],h["fixed_res_penetration"],h["damage_q32"]) for h in ally_hits] == [
        (57,13,1008844845608),(95,0,850833002320)]
    assert ally_hits[1]["hp_before_q32"] == ally_hits[0]["hp_after_q32"]
    low_res = execute_caster_event(tables,card,dict(sampling,target=dict(sampling["target"],resistance=5)))
    assert [h["damage_q32"] for h in low_res["events"] if h["kind"]=="ally_arts_impact"][0] <= 283*ONE
    return dict(native_instruction_groups=native,module_profiles=profiles,straight_vs_extended_damage_q32=scenarios,
                moving_wave_first_spell=1516,moving_wave_first_impact=1518,ordinary_after_manual_close=True,
                ally_damage_q32=[h["damage_q32"] for h in ally_hits])


if __name__ == "__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
