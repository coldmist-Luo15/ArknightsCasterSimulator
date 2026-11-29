"""Validate the V079 three initial wolves, in-flight aura and attached-loss RNG."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB,DIGEST


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    checks={
        "cast_and_initial_formation":{0x2fc1b24:"b #0x2fc1b28",0x2fc1bc8:"bl #0x2fc1ee8",
            0x2fc1c14:"bl #0x2fc2344",0x2fc201c:"bl #0x27494d0",0x2fc2038:"sub w8, w8, w9",
            0x2fc2070:"fdiv s2, s3, s2",0x2fc2234:"bl #0x2b835c4",0x2fc2498:"b #0x2683f9c"},
        "extra_wolf_while_active":{0x327d060:"bl #0x3055f98",0x327d258:"bl #0x2fc2960",
            0x2fc2a88:"cmp w8, #1",0x2fc2a98:"bl #0x2fc1b28"},
        "controller_before_motion_switch_and_preserved_direction":{0x2e6ad98:"blr x9",0x2e6ada0:"bl #0x2e6a304",
            0x2e7121c:"mov w2, #1",0x2e71228:"bl #0x2e6d22c",0x2e6d2b4:"bl #0x29394b4",
            0x2e6d2e0:"bl #0x293c5f8",0x2e5a94c:"bl #0x293c024",0x2e5a978:"bl #0x2e5ae78"},
        "range_priority_and_empty_field":{0x2e70bbc:"bl #0x2e7117c",0x2e70d08:"bl #0x293def0",
            0x2e70d10:"mov w1, #2",0x2e70d7c:"bl #0x2e71514",0x2e710a8:"mov w1, #3",
            0x2e6c02c:"bl #0x431f1ac",0x2e6c048:"bl #0x431f1ac",0x2e71a04:"fadd s9, s0, s1",
            0x2e71a14:"bl #0x98a36e4",0x2e71154:"b #0x2e5c6e0"},
        "attached_loss_draws_in_order":{0x2e70cb0:"bl #0x266d908",0x2e70cf4:"bl #0x292aacc",
            0x2e70f30:"bl #0x292aacc",0x2e70fe0:"bl #0x2b5b2a4",0x2e70ff4:"fadd s0, s0, s3",
            0x2e71004:"bl #0x2b5b4dc",0x2e71024:"blr x9",0x2e71028:"tbz w0, #0, #0x2e710a8",
            0x2e7102c:"mov w1, #1",0x2e710a8:"mov w1, #3",0x2e710cc:"b #0x2e7117c"},
        "hover_keeps_heading_and_enters_the_full_circle_after_a_semicircle":{
            0x2e6c1b8:"ldrb w8, [x19, #0xb4]",0x2e6c1d8:"bl #0x29394b4",0x2e6c208:"bl #0x1de51a0",
            0x2e6c218:"fadd s9, s0, s1",0x2e6c250:"fdiv s0, s0, s2",0x2e6c25c:"fdiv s0, s3, s0",
            0x2e6c2bc:"b.le #0x2e6c318",0x2e6c2d0:"fdiv s0, s0, s1",0x2e6c344:"fmov s3, #0.50000000"},
        "fear_buff_source":{0x2fc2420:"bl #0x2627024",0x2fc2434:"mov x25, x0",0x2fc2474:"mov x2, x25",
            0x294ab58:"bl #0x2935638",0x294ab70:"bl #0x2933254",0x294ab9c:"bl #0x2750434"},
        "physics_queue_and_same_frame_coroutines":{0x2ffab5c:"b #0x267d928",0x267da3c:"bl #0x266a444",
            0x267dab0:"b #0x6d34e10",0x6d35038:"bl #0x2695a58",0x2695af4:"bl #0x6609fa8",
            0x6609fec:"bl #0x660a2ec",0x660a354:"bl #0x7755a6c",0x660a024:"b #0x2688634",
            0x7755afc:"ldr x1, [x8]",0x7755b34:"blr x9",0x2697250:"bl #0x2696da0",
            0x2696cfc:"bl #0x7517990",0x2696d44:"bl #0x2696da0"},
    }
    checked=check_sites(image,checks,{0x2e68000:0x50000,0x2e58000:0,0x2ff8000:0x30000,0x6608000:0x10000,
                                    0x2948000:-0x40000})
    tables=PinnedTables()
    meta=(LIB.parents[3]/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    def metadata(fmt,offset):
        return struct.unpack(fmt,bytes(meta[i]^(0x66 if i<4096 or (i-4096)%65536<16384 else 0)
                                       for i in range(offset,offset+struct.calcsize(fmt))))
    header=metadata("<68I",0)
    for va,key in ((0xca79010,b"projectile_move_speed"),(0xcae2030,b"range_radius")):
        pointer,=struct.unpack_from("<Q",image,va-4096)
        value,=struct.unpack_from("<Q",image,pointer-4096)
        index=(value>>1)&0xfffffff
        length,offset=metadata("<II",header[2]+8*index)
        assert metadata(f"<{length}s",header[4]+offset)[0]==key
    p=caster_prefab_evidence(tables,"char_1038_whitw2",3,skill_level=10,module_id="uniequip_002_whitw2",module_level=3)
    c=p["character"]["components"]
    attack,=[r["fields"] for r in c if r["script"]=="Whitw2Skill3FunnelRangedAttack"]
    for parent,child in zip(attack["_cruiseProjectileKeys"],attack["_funnelProjectileKeys"],strict=True):
        objects=p["projectiles"][parent]["logic"]["components"]
        controller,=[r["fields"] for r in objects if r["script"]=="MovementSwitchControllerForWhitw2"]
        assert controller["_movementTypes"]==[0,1,2,3] and controller["_periodTimeBBKeys"]==["times"]
        assert controller["_randomOffsetMin"]==dict(x=-.75,y=-.75,z=0) and controller["_randomOffsetMax"]==dict(x=.75,y=.75,z=0)
        hover,=[r["fields"] for r in objects if r["script"]=="HoveringInPlaceMovement"]
        assert hover["_initKeepLastDirection"]
        action,=[r["fields"]["_actionController"] for r in objects if r["script"]=="SimpleProjectile"]
        assert action["_addExtraBuffsWhenReached"]
        parts=p["projectiles"][child]["base"]["components"]
        hit,=[r["fields"] for r in parts if r["script"]=="MultiFunnelHitBehaviour"]
        assert not hit["_waitFirstPeriod"]
    actions=p["templates"]["whitw2_s3_p[create_projectile]"]["eventToActions"]["ON_BUFF_START"]
    assert actions[1]["_conditionNode"]["$type"].split(",")[0].endswith("+IsCharacterOrTokenOrTrap")
    assert actions[1]["_failNodes"][0]["_buff"]["buffKey"]=="fear"
    assert actions[-1]["$type"].split(",")[0].endswith("+Whitw2Skill3EmitFunnelProjectile")
    return dict(lib_sha256=DIGEST,checked_instructions=checked,character=p["character"]["source"],
                projectile_keys=attack["_cruiseProjectileKeys"],attached_keys=attack["_funnelProjectileKeys"])


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
