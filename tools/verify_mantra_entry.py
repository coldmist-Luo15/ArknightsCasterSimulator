"""Run V079's direction comparison on equal-distance starts and test the ordinary stage path."""
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json
import sqlite3
import struct
from pathlib import Path
from unittest.mock import patch
import zipfile

from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM, arm64_const as R

from arkengine.caster_stage import run_caster_stage
from arkengine.mantra_stage import entry_talent,entry_tile_priority
from arkengine.opening_scene import PackageTables,bundle_environment
from arkengine.continuous_ranged import prepare_continuous_ranged
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB,DIGEST


def verify():
    image=LIB.read_bytes()
    assert sha256(image).hexdigest()==DIGEST
    assert 0x2a7d074+4*struct.unpack_from("<H",image,0x9d84cac)[0]==0x2a7f774
    assert 0x2a8e938+4*image[0x9d84d0f]==0x2a8e9a8
    def pointer(address):
        return struct.unpack_from("<Q",image,address-4096)[0]
    with sqlite3.connect((LIB.parents[3]/"native-index/symbols.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        for usage,offset,expected in (
                (0xcb63dc8,0x10000,("IBattleRandom","Shuffle")),
                (0xcbc2f50,0x10000,("IBattleRandom","Shuffle")),
                (0xca7a6f8,-0x30000,("CollectionExtensions","StableBubbleSort"))):
            tag=pointer(pointer(usage))
            assert tag>>29==6
            address=0xa118124+12*((tag>>1)&0xfffffff)+offset
            method,=struct.unpack("<i",bytes(v^24 for v in image[address:address+4]))
            assert db.execute("SELECT t.name,m.name FROM methods m JOIN types t ON m.type_id=t.id WHERE m.id=?",
                              (method,)).fetchone()==expected
    sites=check_sites(image,{"post_filter_then_sort_and_take":{
        0x2a7f7a0:"bl #0x266d908",0x2a81244:"blr x8",0x2a8e4e8:"blr x9",0x2a8e57c:"bl #0x2a8e8a8",
        0x2a8e59c:"cbnz w9, #0x2a8e6e4",0x2a8e6f0:"bl #0x663f02c",0x2a8e9bc:"b #0x2a91538"},
        "global_tiles_in_row_column_order_and_full_shuffle":{
            0x2a2d078:"bl #0x28d8e6c",0x2a2d098:"bl #0x28d8de8",0x2a2d0b8:"bl #0x28e4e10",
            0x2a2d15c:"add w23, w23, #1",0x2a2d174:"add w22, w22, #1",
            0x2a7cff8:"adrp x17, #0xcb63000",0x2a7d02c:"ldr x17, [x17, #0xdc8]",
            0x2a7f7b4:"ldr w21, [x20, #0x18]",0x2a81240:"mov w2, w21",
            0x2a9174c:"mov w1, w20",0x2a91750:"mov w2, w22",0x2a91844:"add w20, w20, #1"},
        "manhattan_then_direction_and_center":{
        0x2a915d0:"bl #0x2a91628",0x2a91758:"bl #0x292aa14",0x2a91620:"b #0x665b6bc",
        0x2a91bb8:"bl #0x4122d98",0x2a91c08:"bl #0x4122d98",0x2a91c3c:"bl #0x27487c8",
        0x2a91e60:"bl #0x90dd2e4",0x2a91f10:"bl #0x90dd2e4"},
        "delayed_tile_enter_before_receiver_tick":{
        0x2fcafc0:"bl #0x2fcb06c",0x2fcb308:"bl #0x291b1e4",
        0x5bb0320:"mov w8, #1",0x5bb0338:"strb w8, [x0, #0x15]",
        0x2b14f14:"bl #0x5baee98",0x2b14f58:"ldr x9, [x8, #0x3c0]",
        0x2b14f80:"mov w1, #1",0x2b14f8c:"b #0x2b01efc",0x2b02120:"bl #0x291e140",
        0x29204bc:"bl #0x30d8c5c",0x30d8d40:"b #0x30d8b74",0x30d86c4:"bl #0x2750434",
        0x2ad03c8:"bl #0x2afe360",0x2ad03e0:"bl #0x2afd838",0x2ad03f0:"bl #0x2b56b7c",
        0x2ad0424:"b #0x4122f9c",0x45f94e4:"bl #0x8eacae4",0x45f9500:"str w20, [x19, #0x48]",
        0x275cf3c:"bl #0x45f975c",0x275cf54:"bl #0x26f3b70",0x26f3d88:"bl #0x26dfb60",
        0x26da15c:"bl #0x3e38bc8",0x26dfca8:"blr x9",0x26dfcdc:"bl #0x26dccd8"}},
        {0x2a88000:0,0x45f8000:0x30000,0x30d8000:0,0x26d8000:0,0x2fc8000:-0x40000})
    cpu=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    for base,size in ((0x100000,0x4000),(0x2a91000,0x1000),(0x90dd000,0x1000),(0xcae0000,0x1000),(0xd34f000,0x1000)):
        cpu.mem_map(base,size)
        if base in (0x2a91000,0x90dd000):
            cpu.mem_write(base,image[base:base+size])
    cpu.mem_write(0xcae0240,struct.pack("<Q",0x100000))
    cpu.mem_write(0x100000,struct.pack("<Q",0x101000))
    cpu.mem_write(0x1010e0,struct.pack("<I",1))
    cpu.mem_write(0xd34f658,b"\1")
    def grid(a):
        row,col=a
        return ((col & 0xffffffff)<<32) | (row & 0xffffffff)
    comparisons=0
    for direction,face in enumerate(("UP","RIGHT","DOWN","LEFT")):
        place=dict(row=0,col=0,direction=face)
        for a,b in combinations(((r,c) for r in range(-2,3) for c in range(-2,3)),2):
            if sum(map(abs,a))!=sum(map(abs,b)):
                continue
            cpu.reg_write(R.UC_ARM64_REG_SP,0x103000)
            cpu.reg_write(R.UC_ARM64_REG_X21,grid(a))
            cpu.reg_write(R.UC_ARM64_REG_W23,a[1]&0xffffffff)
            cpu.reg_write(R.UC_ARM64_REG_X0,grid(b))
            cpu.reg_write(R.UC_ARM64_REG_W22,direction)
            cpu.emu_start(0x2a91cdc,0x2a91b38,count=150)
            actual=struct.unpack("<i",struct.pack("<I",cpu.reg_read(R.UC_ARM64_REG_W0)))[0]
            pa,pb=entry_tile_priority(a,place),entry_tile_priority(b,place)
            assert actual==(pa>pb)-(pa<pb),(a,b,face,actual,pa,pb)
            comparisons+=1
    path=Path(__file__).resolve().parents[1]/"examples"/"S3-6-mantra-s2-x.json"
    request=json.loads(path.read_bytes())
    t=PackageTables()
    release=LIB.parents[4]/"2026-11-18-core-cn2791"/"hot-update"
    with zipfile.ZipFile(release/"anon_a42ae1e97aac2952c83832c971ba1e63.dat") as archive:
        raw=archive.read("anon/a42ae1e97aac2952c83832c971ba1e63.bin")
    assert sha256(raw).hexdigest()=="b8dee0ccfe9b0a8771368e78f222e21692889cf9aa8f40e89c256cb805e4dee4"
    options=json.loads(bundle_environment(raw).container["dyn/config/config.json"].deref().read().m_Script)
    assert "enableDelayUpdateTileForEnemy" not in options
    assert set(t.read("battle/battle_misc_table.json")["tileTypeDict"]["START"])=={"tile_start","tile_start_cooperate","tile_enemygoal"}
    full=run_caster_stage(t,request)
    grants=full["entry_talent"]["exact_stack_grant_frames"]
    assert list(grants.values())==[1285,1346,1407]
    for key,state in full["receivers"].items():
        assert state.get("palsy_stacks",0)==int(key in grants)
    # Stop before and exactly on the first grant to check receiver-tick ownership.
    for horizon in (1284,1285):
        r=run_caster_stage(t,dict(request,end_frame=horizon))
        g=r["entry_talent"]["exact_stack_grant_frames"]
        assert len(g)==int(horizon==1285)
    for deploy,expected in ((1282,{"w0-f1-a0-n0":1285}),(1283,{})):
        late=dict(request,actions=[dict(request["actions"][0],frame=deploy)],end_frame=1286)
        assert run_caster_stage(t,late)["entry_talent"]["exact_stack_grant_frames"]==expected
    cases={}
    for direction,expected in (("LEFT",(4,0)),("RIGHT",(6,10))):
        request["actions"]=[dict(request["actions"][0],row=2,col=6,direction=direction)]
        request["end_frame"]=request["actions"][0]["frame"]+15
        result=run_caster_stage(t,request)
        entry=result["entry_talent"]
        assert len(entry["nearest_start_tiles"])==2 and entry["selected_start_tile"]==expected
        cases[direction]=expected

    def symmetric_start(*args,**kwargs):
        prepared=prepare_continuous_ranged(*args,**kwargs)
        world=prepared[-1]
        world.scene.level=deepcopy(world.scene.level)
        rows=world.scene.level["mapData"]["map"]
        # Change only the selection fixture after loading and validating the real route geometry.
        rows[len(rows)-1-4][10]=rows[len(rows)-1-6][10]
        # The live replay requires a signed 32-bit seed. Exercise unresolved
        # ties only at the local selector, with no RNG stream attached.
        from arkengine.caster_prefabs import caster_prefab_evidence
        card, _, deploy, _, _ = prepared
        ev=caster_prefab_evidence(t,card["operator_id"],card["skill"],skill_level=card["skill_level"],
                                  module_id=card["module"],module_level=card["module_level"])
        local=entry_talent(t,card,ev,world,deploy,stream=None)
        assert local["selected_start_tile"] is None and local["entry_random_draws"] is None
        assert not local["exact_stack_grant_frames"] and local["unresolved"]
        return prepared

    tied_cases={}
    for slot,module in ((2,"mantra_chain_stage"),):
        tied=dict(request,squad=[dict(operator="真言",skill=slot,module="X")],
                  actions=[dict(request["actions"][0],row=5,col=7,direction="RIGHT")],end_frame=1410)
        expected_grants={"w0-f0-a0-n0":585,"w0-f0-a0-n1":646,"w0-f0-a1-n0":797,"w0-f0-a1-n1":858,
                         "w0-f0-a1-n2":919,"w0-f0-a2-n0":950,"w0-f0-a2-n1":981}
        with patch(f"arkengine.{module}.prepare_continuous_ranged",side_effect=symmetric_start):
            for seed,tile,expected in ((0,(4,10),{}),(1,(6,10),expected_grants)):
                result=run_caster_stage(t,dict(tied,battle_random_seed=seed))
                entry=result["entry_talent"]
                assert entry["priority_start_tiles"]==[(4,10),(6,10)]
                assert entry["selected_start_tile"]==tile
                assert entry["entry_random_draws"]==4
                assert entry["exact_stack_grant_frames"]==expected
                with patch("arkengine.ranged_operator_battle.prepare_continuous_ranged",side_effect=symmetric_start):
                    replay=run_caster_stage(t,dict(tied,battle_random_seed=seed,ordinary_team=True))
                events=replay["events"]
                assert [e["tile"] for e in events if e["kind"]=="mantra_entry_tile"]==[tile]
                assert {e["target"]:e["frame"] for e in events
                        if e["kind"]=="palsy_stack_grant" and e["source"]=="mantra_t_2"}==expected
            tied_cases[slot]=expected_grants
    return dict(native_instruction_counts={k:len(v) for k,v in sites.items()},native_pairs=comparisons,
                stages=cases,skill2_grants=grants,tied_start_grants=tied_cases)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
