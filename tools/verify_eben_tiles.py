"""Recheck CN V079 Ebenholz S2 tile-filter dispatch and its random suffix."""
from hashlib import sha256
from pathlib import Path
import sqlite3
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.verify_mystic_rounding import DIGEST,LIB
from tools.verify_caster_special_start import META,META_SHA
from tools.v079_instructions import check_sites
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.forced_motion import _plain_tile_without_box,enemy_push_profile
from arkengine.opening_scene import PackageTables,bundle_environment


def verify():
    image=LIB.read_bytes()
    assert sha256(image).hexdigest()==DIGEST
    case=struct.unpack_from("<H",image,0x9d84c80+2*(7-1))[0]
    assert 0x2a7d074+4*case==0x2a7ec70
    # Resolve the exact generic method bound to the x26 slot at the call site.
    ptr=lambda addr:struct.unpack_from("<Q",image,addr-4096)[0]
    spec=(ptr(ptr(0xcb347a8))>>1)&0xfffffff
    triple=lambda at:struct.unpack("<iii",bytes(v^24 for v in image[at:at+12]))
    assert spec==293508 and triple(0xa118124+12*spec+65536)==(72098,-1,616)
    assert triple(0xa3e0b64)==(72127,-1,75)
    with sqlite3.connect(LIB.parents[3]/"native-index/symbols.sqlite") as db:
        for index,owner in ((72098,"IBattleRandom"),(72127,"BattleRandomWrapper")):
            assert db.execute("select m.name from methods m join types t on m.type_id=t.id "
                "where t.namespace='Torappu.Battle' and t.name=? and m.token=?",
                (owner,0x06000000+index+1)).fetchone()==("AdvancedShuffle",)
        enemy_id,offset=db.execute("select id,source_offset from types where namespace='Torappu.Battle' and name='Enemy'").fetchone()
        method_id,token=db.execute("select id,token from methods where type_id=? and name='KnockBack'",(enemy_id,)).fetchone()
        collider_gate,gate_token=db.execute("select id,token from methods where type_id=? and name='get_onlyCollideWhenUnbalance'",
                                             (enemy_id,)).fetchone()
        offsets={name:off for name,off in db.execute("select name,source_offset from types where "
            "namespace like 'Torappu.Battle%' and name in "
            "('EbnhlzS2SpawnTokenAbility','Token','CastSkill','SelectorTrigger','MeleeAttack','DirectionCursor','Enemy',"
            "'TileSelector','ReplacementSkill')")}
        delegate=ptr(ptr(0xcbe1650))
        assert delegate>>29==3
        assert db.execute("select t.name,m.name from methods m join types t on m.type_id=t.id where m.id=?",
                          ((delegate&0x1fffffff)>>1,)).fetchone()==("TileSelector","_CheckHatredEnemyOnTile")
        for owner,name,entry in (("Tile","CompareTo",0x291a79c),("Tile","get_instanceUid",0x2917c9c),
                                 ("Map","_InitTilesAndWidgets",0x28eb7cc),("Map","get_width",0x28d8de8),
                                 ("Map","get_height",0x28d8e6c),("Tile","OnCharacterFinished",0x291d51c)):
            member,=db.execute("select m.token from methods m join types t on m.type_id=t.id "
                               "where t.namespace='Torappu.Battle' and t.name=? and m.name=?",(owner,name)).fetchone()
            assert struct.unpack_from("<Q",image,0xccd2db8+8*((member&0xffffff)-1))[0]==entry
        slot_names=dict(db.execute("select m.id,t.name||'.'||m.name from methods m join types t on t.id=m.type_id "
            "where m.name in ('OnCastOnTile','DoSpawnOnTile','OnTick','CompareTo','get_canCastCheck','Search',"
            "'get_selectTargetTiming','UpdateTargets','CheckReached','get_alive','FinishMe','OnFinish','Withdraw',"
            "'FindTiles','OnPostFilter','get_spEnough')"))
        for address,operation in ((0xca7f840,"Add"),(0xcb86498,"get_Item")):
            tag=ptr(ptr(address))
            assert tag>>29==6
            index=(tag&0x1fffffff)>>1
            mid,owner,args=struct.unpack_from("<iii",image,0xa118124+12*index)
            assert (owner,args)==(7205,-1)
            assert db.execute("select t.name,m.name from methods m join types t on t.id=m.type_id where m.id=?",
                              (mid,)).fetchone()==("PriorityQueue`1",operation)
        for owner,name,table,address in (("Rigidbody2D","GetAttachedColliders",0xd337f48,0x9b9b200),
                                        ("Collider2D","get_isTrigger",0xd337f48,0x9b9b290),
                                        ("Behaviour","set_enabled",0xd32a670,0x9b3fa60)):
            member,=db.execute("select m.token from methods m join types t on t.id=m.type_id "
                               "where t.namespace='UnityEngine' and t.name=? and m.name=?",(owner,name)).fetchone()
            assert struct.unpack_from("<Q",image,table-4096+8*((member&0xffffff)-1))[0]==address
    metadata=bytearray(META.read_bytes())
    assert sha256(metadata).hexdigest()==META_SHA
    xor=bytes(value^0x66 for value in range(256))
    metadata[:4096]=metadata[:4096].translate(xor)
    for start in range(4096,len(metadata),65536):
        metadata[start:start+16384]=metadata[start:start+16384].translate(xor)
    vtables,=struct.unpack_from("<I",metadata,36*4)
    for owner,bindings in {"EbnhlzS2SpawnTokenAbility":{0x890:"AbstractSpawnTokenOnTileAbility.OnCastOnTile",
                                                      0x8a0:"EbnhlzS2SpawnTokenAbility.DoSpawnOnTile"},
                           "Token":{0x250:"BObject.CompareTo",0x260:"BObject.CompareTo",0x2f0:"Character.OnTick",
                                    0x3c0:"Character.get_alive",0x890:"Character.FinishMe",0xfd0:"Character.Withdraw"},
                           "CastSkill":{0x440:"CastSkill.get_canCastCheck"},"SelectorTrigger":{0x210:"SelectorTrigger.Search"},
                           "TileSelector":{0x280:"RangeSelector.FindTiles",0x3d0:"TileSelector.OnPostFilter"},
                           "ReplacementSkill":{0x3b0:"BasicSkill.get_spEnough"},
                           "DirectionCursor":{0x1d0:"DirectionCursor.CheckReached"},
                           "Enemy":{0x3c0:"Entity.get_alive",0x890:"Enemy.FinishMe",0x8f0:"Enemy.OnFinish"},
                           "MeleeAttack":{0x5b0:"AbstractAnimatedAbility.get_selectTargetTiming",0x700:"MeleeAttack.UpdateTargets"}}.items():
        row=struct.unpack_from("<17I8H2I",metadata,offsets[owner])
        for slot,name in bindings.items():
            index=(slot-0x140)//16
            tag,=struct.unpack_from("<I",metadata,vtables+4*(row[14]+index))
            assert index<row[22] and tag>>29==3 and slot_names[(tag&0x1fffffff)>>1]==name
    enemy_type=struct.unpack_from("<17I8H2I",metadata,offset)
    slot=(0xfd0-0x140)//16
    assert slot<enemy_type[22]
    assert struct.unpack_from("<I",metadata,vtables+4*(enemy_type[14]+slot))[0]==0x60000000|(method_id<<1)|1
    slot=(0xec0-0x140)//16
    assert struct.unpack_from("<I",metadata,vtables+4*(enemy_type[14]+slot))[0]==0x60000000|(collider_gate<<1)|1
    assert struct.unpack_from("<Q",image,0xccd2db8+8*((gate_token&0xffffff)-1))[0]==0x2afc1ec
    assert struct.unpack_from("<Q",image,0xccd2db8+8*((token&0xffffff)-1))[0]==0x2b04154
    assert struct.unpack_from("<II",image,0xa7b5338)==(226864,207358)
    assert ptr(0xc6f03b0+8*207358)==0x6617b04
    tables=PackageTables()
    evidence=caster_prefab_evidence(tables,"char_4046_ebnhlz",2)
    token_id,=evidence["tokens"]
    token=tables.read("excel/character_table.json")[token_id]
    assert [row["value"] for talent in token["talents"] for candidate in talent["candidates"]
            for row in candidate["blackboard"] if row["key"]=="duration"]==[30]
    assert any(buff["buffKey"]=="token_ebnhlz_born[withdraw]" and buff["lifeTimeType"]==1
               and buff["templateKey"]=="suicide_after_buff[switch_to_dead]"
               for part in evidence["tokens"][token_id]["components"] if part["script"]=="PassiveBuffAbility"
               for buff in part["fields"]["_buffs"])
    assert evidence["templates"]["suicide_after_buff[switch_to_dead]"]["eventToActions"]["ON_BUFF_FINISH"]==[
        {"$type":"Torappu.Battle.Action.Nodes+Withdraw, Assembly-CSharp",
         "_withdrawSource":True,"_switchToDeadState":True,"_force":True,"_needLog":False}]
    for prefab in ("enemy_1007_slime","enemy_1002_nsabr"):
        profile=enemy_push_profile(tables,prefab)
        assert (profile.collision_layer,profile.collision_mask)==(19,0xabf021c8)
        assert not profile.collision_mask & (1 << profile.collision_layer)
    tiles,_=tables.verified_bundle("battle/prefabs/[uc]tiles.ab")
    root=bundle_environment(tiles).container["dyn/battle/prefabs/[uc]tiles/tile_forbidden.prefab"].deref()
    fields=[root.assets_file.objects[row["component"]["m_PathID"]] for row in root.read_typetree()["m_Component"]]
    tile,=(data for obj in fields if obj.type.name=="MonoBehaviour" and "_forceBoxCollider" in (data:=obj.read_typetree()))
    assert tile["_tileKey"]=="tile_forbidden" and not tile["_forceBoxCollider"]
    assert not any(obj.type.name=="BoxCollider2D" for obj in fields)
    assert _plain_tile_without_box(tables,"tile_wall")
    assert not _plain_tile_without_box(tables,"tile_deepwater")
    assert struct.unpack_from("<f",image,0x9d854a4)[0]==0.004999999888241291
    assert struct.unpack_from("<f",image,0x9d7e6d4)[0]==0.009999999776482582
    return check_sites(image,{
        "ordinary_enemy_spawn_consumes_both_route_axes":{
            0x2b09420:"bl #0x29070a0",0x2b09474:"bl #0x2907038",
            0x29070c0:"bl #0x28eb100",0x2907100:"bl #0x292acf4",0x292ada8:"b #0x3afcb64",
            0x3afcbc0:"bl #0x3afc9d0",0x3afcbd4:"bl #0x3afc9d0",
            0x3afca24:"bl #0x3afc938",0x3afca30:"fsub s1, s9, s8",
            0x3afc968:"blr x9",0x3afc96c:"fcvt s0, d0"},
        "first_tile_trigger":{0x2acc8cc:"mov w1, #5",0x2acc8d0:"mov w2, wzr",0x2acc8dc:"bl #0x2929dd0",
            0x2929df0:"and w2, w19, #1",0x2929f0c:"bl #0x3e38198",0x3e381b8:"csel w8, w20, wzr, ne",
            0x3e38188:"ldr w8, [x0, #0x14]",0x3e38190:"cset w0, eq",0x3e3820c:"b.lt #0x3e38218",
            0x3e38238:"str w8, [x0, #0x14]",0x2acc614:"bl #0x2929cf0",0x2acc634:"bl #0x292a344",
            0x29f0260:"bl #0x2627c24",0x29f0264:"tbz w0, #0, #0x29f033c",0x29f0308:"blr x9",
            0x29f080c:"mov w0, wzr",0x29f1a60:"b #0x29f03b4"},
        "remnant_expiry_before_coroutines":{
            0x2aeaf90:"bl #0x2b52eac",0x275cf54:"bl #0x26f3b70",
            0x26dfd40:"bl #0x98a6e30",0x26dfd48:"str x0, [x19, #0x88]",
            0x26dfd64:"bl #0x98a7bd8",0x26dfd7c:"bl #0x26dd190",
            0x315a048:"ldr x9, [x8, #0xfd0]",0x315a064:"blr x9",
            0x2ae2c9c:"mov w1, #5",0x2ae2cdc:"ldr x9, [x8, #0x890]",
            0x2ae6f00:"mov w1, #6",0x2ae6f08:"bl #0x6e1e408",
            0x2af7598:"bl #0x29d8e80",0x2a7ecf4:"bl #0x2910cd0",0x2a7ed38:"bl #0x7519a38"},
        "replacement_trigger_queries_and_idle_start":{
            0x2acc684:"ldr x9, [x8, #0x280]",0x2acc68c:"blr x9",
            0x2a6ab08:"ldr x9, [x8, #0x3d0]",0x2a6ab10:"blr x9",0x2a8e4e8:"blr x9",
            0x29effcc:"bl #0x29d31d8",0x29efffc:"blr x9",0x29f10dc:"bl #0x2ae9384",
            0x2aeaf90:"bl #0x2b52eac",0x2aeb208:"b #0x29d7cf4",
            0x2af335c:"bl #0x2ae9cbc",0x2af3368:"mov w1, #2",0x2af6aac:"bl #0x2ae9cbc",
            0x2ae9e14:"bl #0x29f158c",0x29f1674:"mov w1, #1",0x29f1688:"blr x9",
            0x29efdac:"ldr x9, [x8, #0x270]",0x29efdb8:"tbz w0, #0, #0x29efe98",
            0x29d19bc:"ldr x9, [x8, #0x3b0]"},
        "register_replacement_and_search_again_after_attack_finishes":{
            0x29f18c0:"ldr x9, [x8, #0x270]",0x29f18c8:"blr x9",0x29f18cc:"tbz w0, #0, #0x29f1900",
            0x29f18fc:"br x2",0x29f10dc:"bl #0x2ae9384",0x2af6aac:"bl #0x2ae9cbc",
            0x2af6ab0:"tbz w0, #0, #0x2af6ac4",0x2af6abc:"bl #0x2af6494"},
        "remnant_tile_available_on_following_owner_tick":{
            0x2acc634:"bl #0x292a344",0x2acc868:"b #0x292a260",0x292a2ac:"b #0x3e38204",
            0x2ae6f60:"b #0x27577a4",0x2757888:"blr x9",0x2aec7dc:"bl #0x291d51c",
            0x29f135c:"bl #0x29d9c8c",0x2af7100:"b #0x2af6a08"},
        "remnant_traction":{0x31fdd00:"bl #0x274da00",0x31fdd10:"bl #0x2b5b284",
            0x31fdd38:"bl #0x2b5b284",0x31fdd40:"fsub s10, s8, s0",0x31fdd44:"fsub s8, s9, s1",
            0x31fdd68:"bl #0x98a4ed4",0x31fdd7c:"bl #0x2afdb30",0x31fdd98:"add w0, w22, w20",
            0x31fdda4:"bl #0x26ac6d0",0x31fdddc:"ldr x9, [x8, #0xfd0]",0x31fddec:"blr x9",
            0x26ac778:"sub w11, w20, w19",0x26ac788:"csel w11, w11, w9, gt",
            0x26ac794:"cmp w9, w10",0x26ac7a0:"ldr s0, [x8, #0x20]",0x2b04368:"bl #0x9b9b154"},
        "remnant_traction_resume":{0x2b1b9b0:"bl #0x2b0cbe0",0x2b1ba10:"b #0x2b1be14",
            0x2b0cc7c:"bl #0x2affef8",0x2b0ccc4:"bl #0x9b9ae34",0x2b0cdb4:"bl #0x2b01260",
            0x2b0cde4:"b #0x2b144a8",0x2b0bfb0:"ldr x9, [x8, #0xf60]",0x2b0bfdc:"b #0x2b0bfe0"},
        "selected_tile_order_to_same_frame_remnant_callbacks":{
            0x2fd0400:"mov w23, wzr",0x2fd040c:"bl #0x75173a0",0x2fd0434:"ldr x9, [x8, #0x890]",
            0x2fd0478:"add w23, w23, #1",0x2fd0480:"b.lt #0x2fd0404",0x2fc94d4:"ldr x3, [x8, #0x8a0]",
            0x2fc94ec:"br x3",0x2fde8a0:"bl #0x2fddfb8",0x2fde3e0:"bl #0x26815ac",0x26816e0:"bl #0x272149c",
            0x2721708:"bl #0x2720e6c",0x2721130:"bl #0x27217e8",
            0x26d7244:"add w9, w9, #1",0x26d724c:"str w9, [x19, #0x18]",0x26d7274:"b #0x267eb68",
            0x267ec08:"b #0x2932568",0x29325dc:"bl #0x7eef7f0",0x7eef91c:"blr x8",0x7eef924:"b.le #0x7eef9a8",
            0x26d6a30:"ldr w8, [x20, #0x18]",0x26d6a40:"ldr w1, [x19, #0x18]",0x26d6a44:"bl #0x9101520",
            0x9101534:"cset w0, hi",
            0x29329c8:"bl #0x7eef404",0x2932a60:"str x25, [x0, #0x20]!",0x2932aa4:"add w23, w23, #1",
            0x2932b08:"ldr x9, [x8, #0x2f0]",0x2932b14:"add w21, w21, #1",0x267e270:"bl #0x29328c0",
            0x267e44c:"bl #0x2696c48",0x269729c:"str x21, [x0, #0x20]!",0x2696cfc:"bl #0x7517990",
            0x2696d44:"bl #0x2696da0",0x2696d80:"add w20, w20, #1"},
        "trigger_before_physics_and_spell_reselection_after_physics":{
            0x29e5930:"ldr x9, [x8, #0x440]",0x29e5938:"blr x9",0x29e44d0:"ldr x9, [x8, #0x210]",
            0x29e44d8:"blr x9",0x2ac4524:"bl #0x2a79ae4",0x267e270:"bl #0x29328c0",0x267e338:"bl #0x9b994b8",
            0x267e38c:"bl #0x2b1c63c",0x267e44c:"bl #0x2696c48",0x26347b4:"ldr x9, [x8, #0x5b0]",
            0x26347c0:"cmp w0, #1",0x26347e4:"ldr x9, [x8, #0x700]",0x26347ec:"blr x9",
            0x2ff313c:"ldr w0, [x19, #0x13c]",0x2fa4574:"bl #0x2631ff0",0x2634a38:"ldr x9, [x8, #0x670]"},
        "buff_tick_and_route_exit_before_remnant_spell_reselection":{
            0x2b10324:"bl #0x2b52eac",0x2b52f34:"bl #0x275ce70",0x275cf54:"bl #0x26f3b70",
            0x2b1035c:"ldr x9, [x8, #0x3c0]",0x2b10368:"tbz w0, #0, #0x2b10524",
            0x2b10460:"bl #0x2901748",0x2b104a8:"ldp x9, x1, [x8, #0x1d0]",0x2b104b8:"bl #0x2b0d144",
            0x2b10500:"ldr x3, [x8, #0x890]",0x2b10518:"mov w1, #1",0x2b10520:"br x3",
            0x2b0bc84:"bl #0x27577a4",0x2757854:"bl #0x45f9750",0x45f9750:"mov w1, #-1",
            0x45f9574:"str xzr, [x19, #0x50]",0x2757888:"blr x9",0x2b0ff4c:"bl #0x268bf88",
            0x268c08c:"bl #0x2cfbb3c",0x2cfbbd8:"bl #0x2afd928",0x2cfbc04:"b #0x267a060",
            0x2a26b3c:"bl #0x2a1b548",0x2a1ba8c:"ldr x9, [x8, #0x3c0]",0x2a1ba94:"blr x9",
            0x2a1ba98:"tbz w0, #0, #0x2a1bbfc",0x2747d68:"bl #0x45f9108",
            0x2747d6c:"tbz w0, #0, #0x2747dd0",0x2747dd4:"mov w0, wzr"},
        "ordinary_enemy_solid_collider_lifetime":{
            0x2b0f678:"add x20, x19, #0x428",0x2b0f7ac:"bl #0x9b9b200",0x2b0f7e0:"bl #0x9b9b290",
            0x2b0f7e4:"tbz w0, #0, #0x2b0f7f8",0x2b0f80c:"str x1, [x20]",0x2b0f82c:"b #0x2b0cbe0",
            0x2afc258:"mov w0, #1",0x2b0cd64:"ldr x9, [x8, #0xec0]",0x2b0cd74:"ldr x0, [x19, #0x428]",
            0x2b0cd7c:"mov w1, wzr",0x2b0cd84:"bl #0x9b3fa60",
            0x2b1b664:"ldr x0, [x0, #0x428]",0x2b1b66c:"mov w1, #1",0x2b1b674:"bl #0x9b3fa60"},
        "highland_tile_collider_and_contact_callbacks":{
            0x291e7f8:"bl #0x29191cc",0x291e7fc:"tbnz w0, #0, #0x291e808",0x291e800:"ldrb w8, [x19, #0x28]",
            0x291e804:"cbz w8, #0x291e8ac",0x291e820:"bl #0x66f4ff8",0x291e868:"bl #0x9b9b3a0",
            0x291e8a8:"b #0x9b9be30",0x2b1bb5c:"bl #0x9b9b42c",0x2b1bcd0:"bl #0x2918ebc",
            0x2b1bcd4:"cmp w0, #1",0x2b1c030:"bl #0x2b1ba18",0x2b1c058:"bl #0x27073e8",
            0x2b1c078:"bl #0x2b1ba18",0x2b1c0a4:"mov w1, #0x2e",0x2b1c0b0:"bl #0x6cdbe40",
            0x2b1c6dc:"bl #0x2b5b284",0x2b1c6f8:"b #0x2b5b464"},
        "physics_tile_scan":{
            0x2a28f44:"bl #0x2a1c06c",0x2a1c14c:"mov w22, wzr",0x2a1c164:"mov w23, wzr",
            0x2a1c16c:"mov w1, w22",0x2a1c170:"mov w2, w23",0x2a1c178:"bl #0x28e4e10",
            0x2a1c1b4:"bl #0x2a1c2c0",0x2a1c210:"str x24, [x0, #0x20]!",
            0x2a1c25c:"add w23, w23, #1",0x2a1c260:"bl #0x28d8de8",0x2a1c274:"add w22, w22, #1",
            0x2a1c278:"bl #0x28d8e6c"},
        "occupied":{0x2a7cfc4:"sub w8, w21, #1",0x2a7ecf4:"bl #0x2910cd0",
            0x2a7edac:"bl #0x2914018",0x2a7edb8:"bl #0x2a8b7bc",0x2a7eddc:"bl #0x67470e4",
            0x2a80698:"bl #0x2a55f6c",0x2a55bec:"bl #0x67470e4",0x2a900fc:"ldr x9, [x8, #0x440]",0x2a90104:"blr x9",
            0x2a90150:"bl #0x98a7bb4",0x2a90160:"str x22, [x21]"},
        "occupied_tile_weight_and_uid":{
            0x2a8063c:"ldr x8, [x8, #0x650]",0x2a80654:"bl #0x2a6205c",
            0x2a90124:"bl #0x98a7b2c",0x98a7b8c:"neg x0, x19",0x98a7bb8:"cset w0, gt",
            0x2a90158:"tbz w0, #0, #0x2a8ffb4",0x2a6086c:"str x9, [x8, #0x10]",
            0x98a9d20:"mov x1, #0x3e800000000",0x98a9d34:"bl #0x98a6fa4",
            0x98a9d44:"str x0, [x9, #0x68]",0x2a56014:"ldr x4, [x9, #0x10]",
            0x2a55a4c:"str x23, [x8]",0x2a55b28:"bl #0x7eeec84",
            0x7eeed5c:"bl #0x84c1d0c",0x7eeed64:"b.le #0x7eeedf4",
            0x84c23a8:"bl #0x98a6fa4",0x84c23cc:"bl #0x98aa510",0x98aa554:"and x0, x19, #0xffffffff00000000",
            0x84c243c:"bl #0x98a2fbc",0x84c2440:"tbz w0, #0, #0x84c24d4",0x84c2510:"blr x8",
            0x291a83c:"bl #0x2917c9c",0x291a84c:"bl #0x2917c9c",0x291a85c:"bl #0x9101520",
            0x2917cf4:"ldr w0, [x19, #0x128]",0x290fc98:"add w1, w9, #1",0x290fca0:"bl #0x2917d04",
            0x28eb95c:"bl #0x28f68ec",0x28eb9c8:"blr x9",0x28eba74:"bl #0x28d8de8",
            0x28eba88:"bl #0x28d8e6c"},
        "nearest":{0x2a806fc:"blr x9",0x2a8074c:"bl #0x75173a0",0x2a8075c:"bl #0x2a8f148",
            0x2a8f2e8:"fadd s0, s0, s1",0x2a8f2f0:"fadd s0, s1, s0",0x2a8f300:"b.pl #0x2a8f320",
            0x2a807ac:"b.lt #0x2a807d0",0x2a807c8:"bl #0x67470e4"},
        "advanced_shuffle":{0x2a819ac:"sub w19, w21, w20",0x2a819d4:"bl #0x266d908",
            0x2a8335c:"mov w2, w19",0x2a83360:"mov w3, w24",0x2a83364:"mov w4, w20",
            0x2a83368:"blr x8",0x6617c88:"b #0x67eb124",0x67eb218:"csel w22, w0, w9, lt",
            0x67eb2a4:"csel w23, w0, w8, lt",0x67eb2cc:"mov w1, w20",0x67eb2d0:"mov w2, w23",
            0x67eb2d8:"bl #0x3afc97c",0x67eb484:"blr x8",0x67eb514:"blr x8",0x67eb518:"add w20, w20, #1",
            0x67eb520:"b.lt #0x67eb2b0"}},
        {0x67e8000:0x50000,0x2a28000:-0x30000,0x2b18000:-0x30000,0x2b08000:0x10000,
         0x2928000:-0x30000,0x3e38000:0x10000,0x2fc8000:-0x40000,
         0x45f8000:0x30000,0x2cf8000:0x30000,0x2a18000:-0x30000,0x2918000:-0x30000,
         0x98a8000:-0x30000,0x28e8000:0x50000,0x2ae8000:0x50000,0x3158000:0,0x2a68000:0x50000})


if __name__=="__main__":
    print({key:len(rows) for key,rows in verify().items()})
