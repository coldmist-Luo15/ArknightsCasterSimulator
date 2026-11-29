"""Verify V079 regular caster skill activation against the native library and IL2CPP metadata."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    image = LIB.read_bytes()
    base = LIB.parents[3]
    meta = (base/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    metadata_digest = hashlib.sha256(meta).hexdigest()
    if hashlib.sha256(image).hexdigest()!=DIGEST or metadata_digest!="cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("版本与已核验的V079程序或元数据不符")

    def metarow(fmt, off):
        data = bytes(meta[i]^(0x66 if i<4096 or (i-4096)%65536<16384 else 0)
                     for i in range(off,off+struct.calcsize(fmt)))
        return struct.unpack(fmt,data)

    header = metarow("<68I",0)
    entries = {}
    slots = {}
    offsets = {}
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        def method(mid):
            name, token, off = db.execute("select t.name||'.'||m.name,m.token,m.source_offset from methods m "
                "join types t on t.id=m.type_id where m.id=? and t.image_id=0",(mid,)).fetchone()
            metadata_method = metarow("<6I4H",off)
            assert token==metadata_method[5] and token>>24==6
            pointer, = struct.unpack_from("<Q",image,0xccd2db8+8*((token&0xffffff)-1))
            return dict(id=mid,name=name,va=hex(pointer),token=hex(token)), metadata_method[8]

        expected = {65660:0x267fd3c,65676:0x2681f10,65836:0x26a7908,65838:0x26a7600,
            77249:0x2ae21dc,77251:0x2ae24d0,77253:0x2ae2788,77255:0x2ae0e54,
            73800:0x29d51ac,73801:0x29d5278,74113:0x29e5394,74114:0x29e5510,
            74220:0x29e9f2c,74195:0x29e8ffc,74196:0x29e90cc,77508:0x2af6b4c,
            77515:0x2af711c,77518:0x2af75f8,73895:0x29d92bc,73854:0x29d75b8,
            73855:0x29d775c,73856:0x29d76c4,73892:0x29d9084,73946:0x29dbf10,
            73891:0x29d8ff0,73866:0x29d0088,74111:0x29e4b30,73905:0x29d31d8,
            73883:0x29d37bc,65099:0x2695428,65104:0x2695760,92989:0x2fc4d3c,
            92319:0x2fa3b1c,92835:0x2fb56d4,93826:0x2ff1738,93835:0x2ff14f4,
            73811:0x29cfa00,73750:0x29d1c4c,73759:0x29d3ab8,73761:0x29d2148,92869:0x2fbed08,
            93886:0x2ff3414,93893:0x2ff3a98,93903:0x2ff4acc,93883:0x2ff32a4,93904:0x2ff4b34,93928:0x2ff57a8,93937:0x2ff5fd4,
            93968:0x2ff6df0,93973:0x2ff7090,96205:0x3073e90,96210:0x307494c,96223:0x3074d24,
            102060:0x3282a3c,96341:0x307a5ac,96339:0x307a360,93370:0x2fd9770,93371:0x2fd9850,
            72517:0x294023c,72548:0x2938bd0,66011:0x26d6b84,72259:0x29328c0,72260:0x2932b48,
            88806:0x2e60964,72402:0x293b878,72553:0x29460a0,88214:0x2e14418,
            72533:0x293e5b8,88465:0x2e49e10,98601:0x3146340,66132:0x26e0074,
            66095:0x26d9fdc,66131:0x26dfb60,26438:0x3e38b30,26442:0x3e38cc4,
            96328:0x3079bec,96329:0x3079e20,64195:0x2634620,93393:0x2fd9d94,93994:0x2ff7800,
            74193:0x29e8dc8,74175:0x29e75ac,96419:0x307f6b0,96422:0x307fa88,96424:0x307fcf8,
            96432:0x3080490,96436:0x308057c,96439:0x3080634,96463:0x30a5070,96465:0x30a52cc,96466:0x30a5110,
            96467:0x30a543c,96468:0x30a54a4,95166:0x303bc60,95167:0x303c004,95170:0x303c524,
            93965:0x2ff6a9c,93966:0x2ff3d28,93969:0x2ff6ee8,93970:0x2ff6fbc,93988:0x2ff75ec,
            100929:0x322c928,74201:0x29e96d0,96413:0x307f458,93833:0x2ff2044,93936:0x2ff5f48,
            93938:0x2ff6174,93939:0x2ff5dbc,93011:0x2fc54d8,77474:0x2af30fc,77475:0x2af3204,79021:0x2b51cf8,
            99243:0x31756a0,72630:0x29499d8,66306:0x26e8778,99192:0x3171760,98043:0x311b570,
            93017:0x2fc5600,77522:0x2af7974}
        expected.update({92768:0x2fbafc0,92774:0x2fbb0b0,92731:0x2fb99b4,78051:0x2b1a980,
                         78052:0x2b1ad98,78243:0x2b25884,78244:0x2b25d08,77977:0x2b158bc,72563:0x2945fe8})
        for mid, va in expected.items():
            entry,_ = method(mid)
            assert int(entry["va"],16)==va, (entry,hex(va))
            entries[mid] = entry
        for tid, bindings in {
            11065:{0x270:74098,0x420:73849,0x430:73855,0x480:74111,0x4a0:74113,0x4f0:74107,0x550:73883},
            11068:{0x2e0:73811,0x330:74175,0x4a0:74195},11069:{0x2e0:73811,0x4a0:74220},
            11052:{0x2e0:73750,0x550:73757,0x620:73906},
            11087:{0x2e0:73811,0x550:73883,0x620:73906},11088:{0x2e0:73811,0x550:73883,0x620:73906},
            13349:{0x280:63997},13344:{0x280:63997},13305:{0x280:63997},13292:{0x280:63997},
            13556:{0x640:93969,0x650:93970,0x710:95167,0x7c0:93965,0x7d0:93903},
            13396:{0x280:63997},13304:{0x280:63997,0x630:64119},13430:{0x280:93924},
            11492:{0x7b0:78971},11479:{0x1f0:77508},11539:{0x3c0:67353},
            10908:{0x2c0:66011,0x2f0:72531,0x300:66022,0x420:72533,0x480:72548},
            13673:{0x240:96424,0x250:96425,0x260:96426},13676:{0x240:96465,0x250:96468,0x260:96467},
        }.items():
            typ,off = db.execute("select name,source_offset from types where id=?",(tid,)).fetchone()
            row = metarow("<17I8H2I",off)
            slots[typ] = {}
            for byte, mid in bindings.items():
                slot = (byte-0x140)//16
                word, = metarow("<I",header[36]+4*(row[14]+slot))
                entry,declared = method(mid)
                assert declared==slot<row[22] and word==0x60000001+2*mid, (typ,hex(byte),word,entry)
                slots[typ][hex(byte)] = entry
        for tid, expected_fields in {
            11056:{"_playSkillBeginAnim":0x5e,"m_beginAnim":0x100,"m_beginAnimDown":0x108},
            11065:{"_switchToState":0x128,"_canSwitchDuringBorn":0x12a,"_canCastDuringBorn":0x12b,
                   "_checkHasTargetBeforeDoCast":0x12c,"_allowNoTarget":0x12e},
            11068:{"_canDiscardRemainingCount":0x17a},13360:{"_waitForCasting":0x140,"_preDelay":0x144}
        }.items():
            ptr, = struct.unpack_from("<Q",image,0xcbe6800-4096+8*tid)
            for i,(name,) in enumerate(db.execute("select name from fields where type_id=? order by id",(tid,))):
                if name in expected_fields:
                    val, = struct.unpack_from("<I",image,ptr+4*i)
                    assert val==expected_fields[name]
                    offsets[f"{tid}.{name}"] = hex(val)
    # The generic check preceding the primary-ability fallback is GetBehaviour<SkillDataProvider>.
    # Its two pointers and instantiated type reside in the pinned IL2CPP registration tables.
    def ptr(va):
        return struct.unpack_from("<Q",image,va-4096)[0]
    spec_index = (ptr(ptr(0xcbc63b0)) >> 1) & 0x0fffffff
    pos = 0xa118124+12*spec_index-0x30000
    generic_id,klass_inst,method_inst = struct.unpack("<iii",bytes(b^24 for b in image[pos:pos+12]))
    instance = ptr(ptr(0xc898c68)+8*method_inst)
    actual_type = ptr(ptr(ptr(instance+8)))
    assert (spec_index,generic_id,klass_inst,method_inst,ptr(instance),actual_type)==(282314,73877,-1,24555,1,11062)
    enum_fields={69678:("Ability.ON_DETACHED",1),69680:("Ability.ON_CAST_END",3),69681:("Ability.ON_SPELL_ON",4),69682:("Ability.ON_SPELL_END",5),
                 72660:("Buff.ON_BUFF_LATE_ENABLE",32),81535:("Projectile.ON_HIT_TILE",2)}
    enum_fields.update({69693:("SelectTargetTiming.AT_BEGINING",0),69694:("SelectTargetTiming.BEFORE_SPELL_START",1),
                        69695:("SelectTargetTiming.RESELECT_IF_TARGET_DEAD",2),69696:("SelectTargetTiming.BEFORE_FIRST_SPELL_START",3)})
    enum_values={}
    defaults,=metarow(f"<{header[17]}s",header[16])
    for fid,_,at in struct.iter_unpack("<IIi",defaults):
        if fid in enum_fields:
            name,value=enum_fields[fid]
            encoded,=metarow("<B",header[18]+at)
            assert encoded==2*value, (name,encoded)
            enum_values[name]=value
    assert len(enum_values)==len(enum_fields)
    ammo_keys={}
    for va,name in ((0xcb622f0,"trigger_time"),(0xca64510,"another_trigger_time")):
        idx=(ptr(ptr(va))>>1)&0xfffffff
        length,offset=metarow("<II",header[2]+8*idx)
        raw,=metarow(f"<{length}s",header[4]+offset)
        assert raw.decode()==name
        ammo_keys[hex(va)]=name
    sites = {
      "hoolheyak_extra_round_wait_live_receiver_lift_height_and_state_exit":{
        0x2fbaff4:"bl #0x2ff6ee8",0x2fbb1bc:"fmul s0, s0, s1",0x2fbb1c0:"bl #0x2695428",
        0x2fb9a80:"cmp w8, w20",0x2fb9a84:"b.ge #0x2fb9a90",0x2946064:"bl #0x661d7b8",
        0x2946068:"tbz w0, #0, #0x2946094",0x661d8dc:"ldr x9, [x8, #0x3c0]",0x661d8e4:"blr x9",
        0x2b159ac:"bl #0x2748e1c",0x2b159b8:"mov w1, #0xe",0x2b1aa38:"bl #0x2b05b60",
        0x2b1ab48:"bl #0x2b1ab60",0x2b1aca0:"bl #0x2b0d990",0x2b25ed4:"fadd s8, s9, s0",
        0x2b25ef0:"fneg s0, s8",0x2b25efc:"bl #0x2b0d480",0x2b1ae44:"bl #0x2748e1c",
        0x2b1aebc:"mov w1, wzr",0x2b1aecc:"b #0x82b2558",0x2b13778:"bl #0x2b13c00",
        0x2b13780:"mov w1, #1",0x2b13784:"mov w3, #1",0x2b13790:"bl #0x6e1e444",
        0x275cf3c:"bl #0x45f975c",0x275cf54:"bl #0x26f3b70",0x2b25910:"bl #0x2748e1c"},
      "ceobe_projectile_attachments_before_main_and_mode_finish": {
        0x2949adc:"bl #0x2949b38",0x2949b2c:"bl #0x262b8b0",0x2949b30:"b #0x2949a3c",
        0x294a348:"bl #0x32f5f78",0x26e8a18:"bl #0x26df92c",0x26e8a34:"bl #0x26d98f4",
        0x26e8ab4:"bl #0x26e9a68",0x26e9b38:"b #0x26f4a10",0x31719b8:"bl #0x2b7cff8",
        0x3171a64:"bl #0x275a25c",0x311b7c4:"bl #0x431f1ac",0x311b7e0:"fadd s8, s8, s0",
        0x311b874:"bl #0x431d988",0x2fc56b8:"cbz w8, #0x2fc57c4",0x2fc57e8:"ldr x1, [x8]",
        0x2fc57ec:"str x1, [x0, #0x18]!",0x2af7a88:"mov w1, #1",0x2af7a98:"b #0x82b2558"},
      "main_attack_ammo_count_ready_to_reset_and_stop_request":{
        0x307f798:"bl #0x431f3b0",0x307f7a0:"str w0, [x19, #0x4c]",0x307fb80:"cmp w8, w20",
        0x307fb98:"tbz w0, #0, #0x307fbc0",0x307fbb4:"ldr x9, [x8, #0x240]",0x307fd84:"ldr x9, [x8, #0x250]",
        0x307fd94:"str w8, [x19, #0x48]",0x307fbc0:"orr w8, w20, #2",0x307fbc4:"cmp w8, #3",
        0x307fbdc:"bl #0x307f104",0x307fbec:"strb w9, [x19, #0x58]",0x29e8e5c:"bl #0x29e5804",
        0x29e8e64:"bl #0x29e7d68",0x29e8e9c:"ldr x9, [x8, #0x330]",0x29e8f50:"bl #0x3080490",
        0x30804e8:"ldrb w8, [x19, #0x58]",0x30804f4:"bl #0x307f804",0x29e8f84:"ldr x9, [x8, #0x3f0]",
        0x29e8fc0:"ldr x9, [x8, #0x3c0]",0x29e9324:"mov w1, wzr",0x29e9328:"mov w2, wzr",0x29e9330:"bl #0x308057c",
        0x3080610:"str w0, [x19, #0x48]",0x308061c:"strb w8, [x19, #0x58]",0x3080888:"str w8, [x19, #0x48]"},
      "aphris_charge_child_end_then_switch_mode_and_restart_idle":{
        0x2ff5ee4:"bl #0x431f1ac",0x2ff61f8:"bl #0x2ff442c",0x2ff623c:"bl #0x2628b3c",
        0x2ff2178:"bl #0x2ff14f4",0x2ff2210:"ldr x9, [x8, #0x380]",0x2ff221c:"blr x9",
        0x2fc5540:"bl #0x2ff6ee8",0x2b51da0:"bl #0x45f9750",0x2b51db4:"bl #0x45f9210",
        0x2af3194:"bl #0x2ae9ef8",0x2af3310:"bl #0x2ae9be4",0x2af335c:"bl #0x2ae9cbc"},
      "ifrit_x_distance_uses_both_actors_map_positions_on_modifier_output":{
        0x31759f0:"bl #0x2b5b284",0x3175a08:"bl #0x2b5b284",0x3175a3c:"fsub s10, s8, s10",
        0x3175a40:"fsub s8, s9, s11",0x3175a70:"fsqrt s8, s0",0x3175a94:"bl #0x98a6c6c",
        0x3175abc:"bl #0x98aa06c",0x3175b04:"bl #0x98a6e30",0x3175b24:"bl #0x98aa008",
        0x3175b48:"bl #0x292b594",0x3175b70:"bl #0x98a6ee4",0x3175b94:"bl #0x98a6fa4",
        0x3175bb8:"bl #0x98a6d98",0x3175bc8:"bl #0x98a6ee4",0x3175bd8:"bl #0x292c678"},
      "aphri_straight_attack_postdelay_and_callback":{
        0x303bdc8:"bl #0x2a165b8",0x303bdd8:"str w0, [x19, #0x228]",0x303c078:"ldr w8, [x20, #0x228]",
        0x303c07c:"cmp w8, w19",0x303c080:"cset w0, ge",0x2634a5c:"add w21, w0, #1",
        0x2634a88:"ldr x9, [x8, #0x710]",0x2634a94:"tbz w0, #0, #0x2634bf0",0x2634b48:"mov w1, #2",
        0x2634bf0:"mov w1, #5",0x2634bfc:"bl #0x262d05c",0x2634ca8:"ldr x9, [x8, #0x650]",
        0x2ff7684:"bl #0x266d70c",0x2ff768c:"str x0, [x20, #0x130]",0x2ff6b58:"ldr x21, [x19, #0x120]",
        0x2ff6b78:"ldr x1, [x19, #0x130]",0x2ff7850:"ldr x9, [x8, #0x7c0]",0x303c5b0:"bl #0x2fa3380"},
      "ammo_recover_skip_budget_still_caps_at_full_magazine":{
        0x322cd08:"ldrb w2, [x19, #0x35]",0x322cd18:"bl #0x29e96d0",0x29e9764:"b #0x3080634",
        0x30806c0:"ldrb w8, [x19, #0x58]",0x30806c8:"mov w20, wzr",0x30806d8:"tbz w21, #0, #0x3080710",
        0x30806e0:"ldr w21, [x19, #0x48]",0x3080704:"cmp w21, w20",0x3080708:"csel w20, w21, w20, lt",
        0x3080710:"ldr w24, [x19, #0x64]",0x3080718:"bl #0x307f458",0x307f4d4:"b #0x307efbc",
        0x3080878:"str w8, [x19, #0x64]",0x3080884:"sub w8, w8, w20",0x3080888:"str w8, [x19, #0x48]"},
      "veen_multicharge_reservation_and_real_expenditure":{
        0x30a50e4:"bl #0x307fa88",0x30a50e8:"cbz w20, #0x30a50fc",0x30a510c:"b #0x30a5110",
        0x30a51cc:"bl #0x2fac384",0x30a5214:"bl #0x98a42e8",0x30a5228:"stp w0, w0, [x19, #0x88]",
        0x30a5380:"bl #0x2fac57c",0x30a5384:"tbz w0, #0, #0x30a5418",0x30a53c8:"sub w0, w20, w22",
        0x30a53d4:"bl #0x98a42e8",0x30a5410:"stp w9, w8, [x19, #0x88]",0x30a5420:"bl #0x307fcf8",
        0x30a5424:"str xzr, [x19, #0x88]",0x30a54fc:"ldr w0, [x19, #0x88]",0x30a5494:"ldr w0, [x19, #0x8c]"},
      "repeated_buffs_keep_residual_and_mana_check_uses_late_tick":{
        0x26da15c:"bl #0x3e38bc8",0x26da164:"str x20, [x0, #0xa8]!",0x26dfca4:"ldp x9, x2, [x8, #0x190]",
        0x26dfcd0:"ldp x9, x1, [x8, #0x1b0]",0x26dfcdc:"bl #0x26dccd8",0x3e38bc4:"b #0x98a2800",
        0x3e38d44:"bl #0x98a6d98",0x3e38d48:"str x0, [x19, #0x18]",0x26e0110:"mov w1, #0x20",
        0x26e0120:"bl #0x26df51c",0x2634b78:"ldr x9, [x8, #0x640]",0x2fd9e74:"cbz w8, #0x2fda07c",
        0x2fda084:"bl #0x2ff6fbc",0x2ff7860:"bl #0x2695760",0x26315b8:"mov w1, #3",0x26315c4:"b #0x262d05c",
        0x3079dcc:"cmp w8, w20",0x3079dfc:"bl #0x3079e20",0x3079f9c:"bl #0x2750434"},
      "marcil_spell_buff_direct_cast_and_spawn":{
        0x307a63c:"bl #0x307a360",0x307a49c:"bl #0x2750930",0x3282d48:"ldr x9, [x8, #0x380]",
        0x262ca5c:"bl #0x262aefc",0x262ca64:"bl #0x262c6e8",0x262ca8c:"bl #0x2688634",
        0x2fd99b0:"bl #0x2683f9c",0x2684060:"bl #0x2684080",0x2684304:"bl #0x294023c",
        0x2940660:"bl #0x2940bbc",0x2941050:"ldr x2, [x8, #0x480]",0x294106c:"br x2",
        0x2938d88:"ldr x9, [x8, #0x2c0]",0x26d6bbc:"strb w8, [x19, #0x25]"},
      "projectile_registration_and_next_object_tick":{
        0x29401ac:"bl #0x26d71e8",0x26d7274:"b #0x267eb68",0x29329d4:"bl #0x26d6984",
        0x2932b08:"ldr x9, [x8, #0x2f0]",0x2932d90:"ldr x9, [x8, #0x300]"},
      "marcil_immediate_reach_damage_and_shard_at_lifetime":{
        0x2e60aa8:"bl #0x293ba70",0x2e617cc:"ldrb w8, [x19, #0xc4]",0x2e617f4:"ldr x9, [x8, #0x2a0]",
        0x293b970:"b #0x2948e64",0x29461a4:"bl #0x2946310",0x2946410:"blr x9",
        0x2e147cc:"ldr x9, [x8, #0x230]",0x2e147d4:"blr x9",0x2e15218:"bl #0x29365ac",
        0x294b938:"cmp w8, #2",0x294b93c:"cset w0, ne",0x294b8c8:"cmp w8, #1",0x294b8cc:"cset w0, eq",
        0x293894c:"bl #0x98a6d98",0x293896c:"bl #0x98a7bcc",0x98a7bd0:"cset w0, ge",
        0x2938a34:"ldr x9, [x8, #0x420]",0x293e614:"mov w0, #1",0x2938a58:"b #0x29357f8",
        0x2e49e98:"ldrb w8, [x19, #0x41]",0x2e49ee8:"ldr x2, [x8, #0x270]",0x2e49efc:"br x2",
        0x2e55074:"bl #0x4123058",0x2e551cc:"bl #0x2946c84",0x3146630:"bl #0x2a2f298",0x3146784:"bl #0x2750434"},
      "ifrit_attachment_before_arts_and_self_hp":{
        0x262fed0:"bl #0x262b8b0",0x262ba48:"bl #0x262b664",0x262b788:"bl #0x2750434",
        0x263007c:"bl #0x2750314",0x26300ac:"ldr x9, [x8, #0x630]",0x26300b4:"blr x9",
        0x307846c:"bl #0x3078504",0x30784e4:"bl #0x2750930",0x30785d4:"b #0x3078504"},
      "primary_ability_affecting_and_attach_expiry":{
        0x29cfa88:"bl #0x6616dac",0x29cfb0c:"bl #0x29cfe8c",0x29cfb30:"ldr x2, [x8, #0x280]",
        0x29cfee4:"ldr x0, [x19, #0xc0]",0x2627d54:"b #0x2627d58",0x29d3b34:"bl #0x29d3ca4",
        0x29d3bc8:"bl #0x98a6e30",0x29d3c04:"b #0x29d2148",0x29d1cbc:"b #0x2627a70",
        0x29d21e4:"bl #0x2628b3c",0x29d2238:"ldr x9, [x8, #0x620]",0x29f3e84:"b #0x29d0088",
        0x29f3b64:"bl #0x29f3948",0x29f3b7c:"bl #0x2aeda28",0x29d386c:"bl #0x29d704c",
        0x29d36b0:"bl #0x29d37bc",0x29d9c6c:"ldr x9, [x8, #0x2e0]",0x29d9c88:"b #0x29d704c"},
      "animated_channel_and_wrapper_end":{
        0x2ff3b40:"ldr x9, [x8, #0x7d0]",0x2ff3b48:"blr x9",0x2ff4e34:"fmul s0, s9, s10",
        0x2ff4e40:"str x0, [x20, #0x1b0]",0x2ff4b24:"ldr x0, [x19, #0x1b0]",0x2ff3db4:"blr x9",
        0x2ff3db8:"str x0, [x19, #0x120]",0x2ff558c:"bl #0x2627cf0",0x2ff5d98:"bl #0x2ff5dbc",
        0x2fa3998:"bl #0x262c130",0x2fa3a08:"bl #0x98a6e30",0x2fa3a44:"b #0x98a7bb4",
        0x2fbee10:"tbz w0, #0, #0x2fbeff0",0x2fbeff8:"bl #0x2ff6fbc",
        0x2ff6b74:"bl #0x266d70c",0x2ff6b80:"bl #0x98a6e30",0x2ff6b90:"bl #0x98a6e30",0x2ff7860:"bl #0x2695760",
        0x2fde738:"bl #0x2fcfb58",0x2fde890:"bl #0x2fafbbc",0x2fde8a0:"bl #0x2fddfb8"},
      "manual_operation_queue_and_gate":{
        0x338873c:"bl #0x267fd3c",0x267ff4c:"bl #0x26a7908",0x26a79cc:"cbz w8, #0x26a7a24",
        0x26a7a18:"bl #0x7f11ce4",0x26a7a2c:"bl #0x26a7600",0x26a76fc:"b #0x2681f10",
        0x2682090:"b #0x2ae21dc",0x2ae2308:"bl #0x29d5278",0x2ae230c:"tbz w0, #0, #0x2ae23c4",
        0x2ae233c:"ldr x9, [x8, #0x4a0]",0x2ae234c:"blr x9",0x267e300:"bl #0x268f258",0x267e44c:"bl #0x2696c48"},
      "automatic_and_repeated_operation":{
        0x2ae2558:"bl #0x29d51ac",0x2ae259c:"ldr x3, [x8, #0x4a0]",0x2ae25a8:"br x3",
        0x29e55b4:"bl #0x29d51ac",0x29e56cc:"ldr x9, [x8, #0x4a0]",0x29e56d4:"blr x9",
        0x29e9fd8:"ldr x9, [x8, #0x2e0]",0x29e9fe4:"tbz w0, #0, #0x29ea160",
        0x29ea0d0:"ldr x9, [x8, #0x3f0]",0x29ea180:"b #0x29e5394",
        0x29e9064:"ldrb w8, [x20, #0x17a]",0x29e9098:"tbz w0, #0, #0x29e90b0",
        0x29e90ac:"b #0x29e90cc",0x29e90c8:"b #0x29e5394"},
      "direct_or_skill_state_and_birth":{
        0x29e540c:"ldrb w8, [x19, #0x128]",0x29e5410:"cbz w8, #0x29e5444",
        0x29e541c:"bl #0x29d5580",0x29e542c:"bl #0x29d7904",0x29e543c:"bl #0x29d8ff0",
        0x29e5444:"ldrb w8, [x19, #0x12b]",0x29e5460:"bl #0x2ae0e54",0x29e5464:"tbnz w0, #0, #0x29e54bc",
        0x29e5484:"b #0x29d0088",0x29e5498:"ldrb w8, [x19, #0x12a]",0x29e54b4:"bl #0x2ae0e54",
        0x29e54d8:"bl #0x2ae2788",0x2ae2848:"mov w1, #4",0x2ae2850:"bl #0x6e1e408",
        0x6e1e43c:"b #0x45f97b4",0x45f9494:"cmp w20, w1",0x45f9498:"b.eq #0x45f9590",
        0x45f94cc:"bl #0x8eae4bc",0x45f94d0:"tbz w0, #0, #0x45f9590",0x45f94e4:"bl #0x8eacae4",
        0x8ead470:"b #0x2af6b4c",0x2af6c6c:"ldr x9, [x8, #0x3a0]",0x2af6c74:"blr x9"},
      "conditional_begin_and_selected_animation":{
        0x2af7278:"b #0x29d92bc",0x29d9384:"ldr x9, [x8, #0x420]",0x29d93cc:"bl #0x29d75b8",
        0x29d7690:"ldrb w8, [x19, #0x5e]",0x29d93d0:"tbz w0, #0, #0x29d94fc",
        0x29d93f0:"ldr x9, [x8, #0x270]",0x29d93fc:"tbz w0, #0, #0x29d94fc",
        0x29d9418:"ldr x9, [x8, #0x4f0]",0x29d9424:"tbz w0, #0, #0x29d94fc",
        0x29d94b4:"bl #0x29d76c4",0x29d94c8:"tbz w21, #0, #0x29d951c",0x29d9518:"br x2",
        0x29d9520:"bl #0x29d9084",0x29d9548:"bl #0x2688634",
        0x29d781c:"bl #0x27494d0",0x29d7820:"cmp w0, #2",0x29d7828:"ldr x0, [x19, #0x108]",
        0x29d7830:"ldr x0, [x19, #0x100]",0x29dbfbc:"ldr x9, [x8, #0x430]",
        0x29dbff8:"ldr x9, [x8, #0x7b0]",0x29dc008:"blr x9",0x29dc03c:"bl #0x2695428",
        0x2695c00:"fdiv s9, s9, s8",0x2695c54:"cmp w8, w9",0x2695c5c:"b.lt #0x2695cc8",
        0x29dc070:"bl #0x29d8ff0",0x29d905c:"blr x9"},
      "success_cast_sp_and_active_buff_wait":{
        0x2af770c:"bl #0x2aed4cc",0x2af7780:"bl #0x29d0088",0x29d0158:"ldr x9, [x8, #0x480]",
        0x29d0164:"tbz w0, #0, #0x29d0194",0x29d0180:"ldr x9, [x8, #0x550]",
        0x29e50ac:"tbz w20, #0, #0x29e50d0",0x29e50c4:"bl #0x29d31d8",
        0x2fc5534:"ldrb w8, [x0, #0x140]",0x2fc5538:"cbz w8, #0x2fc5560",0x2fc5540:"bl #0x2ff6ee8",
        0x2ff7698:"tbz w0, #0, #0x2ff76c8",0x2ff76cc:"cbz w8, #0x2ff7758",
        0x2ff7788:"bl #0x2695760",0x26965f4:"csinc w8, w0, wzr, gt",0x26965fc:"b #0x269661c",
        0x2fc5584:"ldr x1, [x8]",0x2fc5588:"str x1, [x0, #0x18]!",0x2fc4f88:"bl #0x2750434"},
      "first_ability_wrapped_or_ranged_or_target_action":{
        0x2ff17ec:"bl #0x2ff14f4",0x2ff17f0:"tbz w0, #0, #0x2ff1918",
        0x2ff12cc:"bl #0x2ff14f4",0x2ff18c0:"blr x9",0x2ff18c4:"tbz w0, #0, #0x2ff1918",
        0x2ff581c:"ldr s8, [x19, #0x150]",0x2ff60d0:"ldr x0, [x19, #0x138]",
        0x2ff6114:"bl #0x2628a7c",0x2ff6140:"bl #0x26293a8",
        0x2ff76a0:"mov w1, #0x13",0x2ff76a8:"bl #0x2ff6df0",0x2ff7560:"bl #0x26957f0",
        0x2ff70fc:"strb w8, [x19, #0x128]",0x2ff7168:"ldrb w8, [x19, #0x128]",
        0x2696824:"tbz w0, #0, #0x269683c",0x269683c:"mov w0, wzr",
        0x2634a38:"ldr x9, [x8, #0x670]",0x26305c8:"ldr x9, [x8, #0x680]",
        0x2630914:"ldr x9, [x8, #0x6f0]",0x2fb70a0:"bl #0x2631ca8",0x2fb5a8c:"ldr x9, [x8, #0x8c0]",
        0x2ff4bc8:"sub w8, w21, #1",0x2ff4bcc:"cmp w8, #1",0x2ff4bd0:"b.hi #0x2ff4be4",
        0x2ff4bd4:"mov w8, #0x3f800000",0x2ff4bdc:"str w8, [x19]",0x2ff4db0:"fdiv s0, s0, s9",
        0x2ff4db4:"fmaxnm s10, s0, s1",0x2ff4e1c:"fcsel s10, s10, s8, mi",
        0x2ff4e74:"fmul s0, s8, s9",0x2ff4ea4:"bl #0x98aa06c",0x2ff4eac:"str x21, [x20, #0x1a8]",
        0x2ff32fc:"ldr x0, [x19, #0x1a8]",0x2fa3b94:"ldrb w8, [x19, #0x226]",
        0x2fa3c20:"b #0x2ff32a4",0x26965ec:"bl #0x98a2ae4",0x2696618:"b.ge #0x2696658"},
      "three_part_first_key_and_update_phases":{
        0x3074110:"bl #0x3074174",0x307411c:"bl #0x307426c",0x3074144:"bl #0x2688634",
        0x3074200:"cmp w0, #2",0x3074204:"b.ne #0x3074214",0x307423c:"ldr q0, [x20, #0x20]",
        0x3074b40:"fadd s4, s1, s2",0x3074b48:"fcmp s4, s0",0x3074b4c:"fdiv s0, s0, s4",
        0x3074b58:"fcsel s0, s3, s0, lt",0x3074b60:"stp s0, s1, [x20, #0x90]",
        0x3075528:"fdiv s8, s1, s0",0x3075548:"ldr x9, [x8, #0x7b0]",0x307555c:"blr x9",
        0x267e270:"bl #0x29328c0",0x267e44c:"bl #0x2696c48",0x267e4d8:"bl #0x2932b48",
        0x269f2d0:"fmul s0, s9, s0",0x269f2d4:"fadd s0, s10, s0",0x269f9f0:"b.le #0x269fa60"}
    }
    windows = {0x3388000:0x10000,0x2688000:0x10000,0x29e8000:0x50000,0x29d8000:0,0x45f8000:0x30000,
               0x2628000:-0x30000,0x3078000:0x30000,0x2fd8000:0,0x2938000:0x10000,
               0x2948000:-0x40000,0x2e48000:-0x40000,0x26d8000:0,0x3e38000:0x10000,0x3038000:0x10000}
    windows.update({0x26e8000:0x50000,0x3118000:-0x30000,0x2fb8000:0x10000,0x2b18000:-0x30000})
    sites["cerber_replacement_selector_and_sp_modifier"]={
        0x29f0260:"bl #0x2627c24",0x29f02a4:"bl #0x29ef9ac",0x2ac42f4:"b #0x292a13c",
        0x2ac44c0:"bl #0x2929cf0",0x2ac44e8:"bl #0x292a344",0x29effcc:"bl #0x29d31d8",
        0x29f10dc:"bl #0x2ae9384",0x29f1138:"b #0x2629660",0x29d386c:"bl #0x29d704c",
        0x29d3d5c:"ldr x9, [x8, #0x620]",0x29d9c6c:"ldr x9, [x8, #0x2e0]",0x29d9c88:"b #0x29d704c"}
    sites["cerber_root_holds_walking_delta_and_retains_velocity"]={
        0x274a754:"bl #0x274a78c",0x274a800:"mov w1, #0xd",0x274a808:"bl #0x269c6b0",
        0x29303a8:"bl #0x274a6dc",0x29303ac:"tbz w0, #0, #0x2930488",
        0x2930460:"stp s11, s10, [x19, #0x38]",0x2930488:"mov w19, #1"}
    windows[0x2748000]=-0x40000
    sites["mantra_s2_nearest_and_bounce_after_primary_death"]={
        0x2a67b08:"cbz w8, #0x2a67b44",0x2a67b44:"mov w8, #0x80",
        0x2a67dc8:"bl #0x2b5b284",0x2a67df8:"bl #0x2b5b284",0x2a67e30:"bl #0x98a36e4",0x2a67e5c:"bl #0x98a366c",
        0x2e04bfc:"bl #0x294834c",0x2e04c08:"bl #0x2b5b284",0x2e04c78:"mov v9.16b, v0.16b",0x2e04fb8:"blr x9",
        0x2e05174:"bl #0x2e05908",0x2e05974:"ldr x20, [x19, #0xd8]",0x2e0599c:"mov w0, wzr",
        0x2e051d8:"bl #0x2a63784",0x2e05320:"bl #0x727b274",0x2e05324:"tbz w0, #0, #0x2e0534c",
        0x2e05370:"bl #0x2e627cc",0x2e627a8:"bl #0x29396c4",0x2e627c8:"b #0x2948edc",
        0x2e6287c:"bl #0x274afcc",0x2e62898:"bl #0x2941ee0"}
    sites["passenger_chain_and_projectile_wait"]={
        0x2e07ff8:"bl #0x2e47f50",0x2e08008:"bl #0x2e081cc",0x2a4eef8:"bl #0x2a34c74",
        0x2a4ef10:"bl #0x2a4f4e8",0x2a4f0dc:"bl #0x2b5b284",0x2a4f134:"bl #0x2a34c74",
        0x2a4f1c8:"bl #0x2b5b284",0x2a4f1d4:"bl #0x2a4f4e8",0x2a4fa94:"bl #0x2b5b284",
        0x2a4fad8:"bl #0x98a36e4",0x2e5b34c:"bl #0x293ba70",0x2e5b3c8:"tbz w0, #0, #0x2e5b418",
        0x2e5b428:"b #0x2948dec",0x2948e5c:"b #0x29357f8",0x29358a8:"b #0x26d70d8",0x26d712c:"b #0x49d2888",
        0x2fbee70:"bl #0x26957f0",0x2fbea60:"tbz w0, #0, #0x2fbeaa0",0x2fbef0c:"ldr x21, [x20, #0x120]",
        0x2fbef28:"bl #0x266d70c",0x2fbef30:"ldr x22, [x20, #0x130]",0x2fbef54:"bl #0x98a6e30",
        0x2fbef64:"bl #0x98a6e30",0x2fbef70:"cbz w8, #0x2fbf018",
        0x2fbf064:"tbz w0, #0, #0x2fbf094",0x2fbf070:"bl #0x2695760"}
    windows.update({0x2e08000:0x10000,0x2e58000:0})
    sites["aphris_s3_refresh_beam_targets_and_relay_counts"]={
        0x303bd38:"bl #0x2fa4480",0x303bd8c:"bl #0x303bedc",0x303bdc8:"bl #0x2a165b8",
        0x303be68:"bl #0x2a19278",0x303c290:"bl #0x262befc",0x303c4bc:"bl #0x2a7a050",0x303c4f8:"bl #0x2631ca8"}
    instructions = check_sites(image,sites,windows)
    return dict(library_sha256=DIGEST, metadata_sha256=metadata_digest, methods=entries,virtual_slots=slots,
                field_offsets=offsets, enum_values=enum_values,ammo_count_blackboard_keys=ammo_keys,instructions=instructions,
                affecting_override_generic=dict(spec_index=spec_index,method_definition_index=generic_id,
                                               type_definition_index=actual_type,type_name="SkillDataProvider"),
                reference="CN 2.7.91 V079 native default paths")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path)
    result=json.dumps(verify(),indent=2,ensure_ascii=False)+"\n"
    dest=p.parse_args().output
    if dest:
        dest.write_text(result,encoding="utf8")
    else:
        print(result,end="")
