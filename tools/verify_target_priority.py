"""Resolve Ebenholz's post-filter, route weight comparator and target tiebreak in CN V079."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.enemy_motion import apply_walking_stun
from arkengine.opening_replay import _motion_profiles, _instance_motion_events
from arkengine.opening_scene import PackageTables, bundle_environment, load_opening_scene
from arkengine.opening_spawns import first_wave_schedule
from arkengine.skill_assets import _script_classes
from arkengine.target_priority import remaining_route_priority
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify_route_cases(tables):
    scene = load_opening_scene(stage_id="act28side_ex07", tables=tables)
    def delay(enemy):
        obj = tables.enemy_birth(scene.enemies[enemy]["prefabKey"]["m_value"] or enemy)
        return None if obj["_onlyDelayToBornOnTileStart"] and obj["_delayToBorn"] else obj["_delayToBorn"]
    schedule = first_wave_schedule(scene.level, delay, tables.fixed_timestep())["events"]
    classes = _script_classes(tables)
    prefabs = {}
    for key, row in scene.enemies.items():
        src = tables.source["enemy_birth_prefabs"][key]
        env = bundle_environment(tables.verified_bundle(src["member"])[0])
        actor = env.container[src["container"]].deref().assets_file.objects[src["component_path_id"]]
        name, = classes[actor.serialized_type.old_type_hash.hex()]
        taunt = row["attributes"]["tauntLevel"]
        if name["name"] != "Enemy" or taunt["m_value"] != 0:
            raise ValueError("敌人仇恨实现或原始嘲讽等级发生变化")
        prefabs[key] = dict(script=name["name"], taunt=taunt, talent_keys=[v["key"] for v in row["talentBlackboard"]])
    types = ("enemy_1355_mrfly_2", "enemy_1357_erob_2", "enemy_1359_ekulsr_2")
    born = [next(b for b in schedule if b["kind"] == "spawn" and b["enemy_key"] == e) for e in types]
    motion = _motion_profiles(scene, tables, born, True, native_portals=True, round_position=True)
    history = defaultdict(list)
    actors = {}
    for b in born:
        key = b["instance_id"]
        actors[key] = dict(enemy=b["enemy_key"], route=b["route_index"], spawn_frame=b["frame"])
        route = motion["profiles"][motion["instance_profiles"][key]]
        for frame, kind, row in _instance_motion_events(route, b["frame"], None, 1):
            if frame <= 2620:
                history[frame].append((kind, dict(instance_id=key, **row)))
    flying, axe, cannon = actors
    assert apply_walking_stun(history, axe, 2171, 31, 2620)
    select = remaining_route_priority(scene, actors, history)
    cases = []
    for frame, candidates, expected in ((2170,(flying,axe),axe), (2190,(flying,axe),axe),
                                        (2480,(flying,axe),flying), (2610,(flying,axe,cannon),flying)):
        selected = select(candidates, frame)
        if not selected or selected["target"] != expected:
            raise ValueError((frame, expected, selected))
        cases.append(dict(frame=frame, **selected))
    still = cases[1]["candidate_distances_to_exit"]
    assert all(a == b for a,b in still.values()) and still[axe][0] == cases[0]["candidate_distances_to_exit"][axe][1]
    return dict(prefabs=prefabs, actors=actors, conditional_stun=dict(target=axe, frame=2171, held_ticks=31),
                scope="给定可选候选集合，比较自由飞行、路线等待和受眩晕暂停的直线路段。", cases=cases)


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("原生库版本不符")
    ptr, = struct.unpack_from("<Q",image,0xcac6c28-4096)
    tag, = struct.unpack_from("<Q",image,ptr-4096)
    path = LIB.parents[3]/"native-index/symbols.sqlite"
    if hashlib.sha256(path.read_bytes()).hexdigest() != "279a4f003005d4f6ef5dc2d1af6c8be2689853f2aa05b2a08e307310fa39c2e9":
        raise ValueError("索引版本不符")
    with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
        (target,), = db.execute("SELECT t.name||'.'||m.name FROM methods m JOIN types t ON m.type_id=t.id WHERE m.id=?",
                                ((tag&0x1fffffff)>>1,))
    if tag>>29 != 3 or target != "FilterUtil._Filter_HatredDes":
        raise ValueError("过滤器委托不符")
    tables = PackageTables()
    route_cases = verify_route_cases(tables)
    key = "char_4046_ebnhlz"
    configs = {mode: tables._component_fields("characters",key,
                ("_postFilter","_limitTargetNum","_maxNum","_sortByTauntAtLast"), "priority_"+mode,
                children=("Modes",mode,"Body","Attack","Trigger")) for mode in ("Default","S3")}
    if any(row!={"_postFilter":4,"_limitTargetNum":1,"_maxNum":1,"_sortByTauntAtLast":0} for row in configs.values()):
        raise ValueError("普攻或技能的索敌配置不符")
    values = [struct.unpack_from("<f",image,addr)[0] for addr in (0x9d85094,0x9d849bc,0x9d7e6cc)]
    if values != [-100000000.,100000000.,0.10000000149011612]:
        raise ValueError("优先级的钳位或同权重容差不符")
    checks = {
        "post_filter":{0x2a388f0:"ldrb w25, [x20, #0x105]",0x2a38900:"ldr w20, [x20, #0xc4]",
            0x2a38908:"cbz w25, #0x2a3895c",0x2a38980:"bl #0x2a3efd4",0x2a56c50:"adrp x8, #0xcac6000",
            0x2a56c54:"ldr x8, [x8, #0xc28]",0x2a56c68:"bl #0x2a619a0",0x2a56c70:"mov w1, #4",
            0x2a56c7c:"bl #0x8c3d3f8",0x2a58f28:"ldr x9, [x8, #0x440]",0x2a58f54:"bl #0x98a7b2c"},
        "weight_and_gap":{0x2afd4d4:"bl #0x2afc81c",0x2afd4ec:"fneg s0, s8",0x2afd54c:"bl #0x98aa15c",
            0x2afd55c:"bl #0x274d974",0x2afd564:"fmul s0, s0, s8",0x2afd58c:"b #0x98a6d98",
            0x2a3f0b4:"bl #0x2a565c4",0x2a56670:"mov w10, #0xd0",0x2a56680:"b.eq #0x2a566a0",
            0x2a56698:"ldr x0, [x9, #8]",0x2a60824:"ldr s8, [x8, #0x6cc]",0x2a60854:"str x0, [x9, #8]"},
        "ordinary_weight_comparison":{0x84c1f34:"bl #0x98a7454",0x84c1f38:"cbnz w0, #0x84c2514",
            0x84c1f68:"bl #0x98aa618",0x84c2280:"bl #0x98a7fd0",0x84c2310:"bl #0x98a7fd0",
            0x84c23a8:"bl #0x98a6fa4",0x84c23cc:"bl #0x98aa510",0x84c2410:"bl #0x98a6fa4",
            0x84c2418:"bl #0x98aa510",0x84c243c:"bl #0x98a2fbc",0x84c2440:"tbz w0, #0, #0x84c24d4",
            0x84c24f0:"bl #0x98a7454",0x26d6a30:"ldr w8, [x20, #0x18]",0x26d6a40:"ldr w1, [x19, #0x18]",
            0x26d6a44:"bl #0x9101520"},
        "cursor_estimate":{0x2afc8a4:"ldr x9, [x8, #0xf60]",0x2afc8fc:"ldp x2, x1, [x8, #0x1b0]",
            0x28f9f08:"bl #0x28f9b74",0x28fa02c:"b #0x28fce88",0x28fcf8c:"bl #0x28fc994",
            0x28fcf98:"ldr w19, [sp, #0x28]",0x28fcfb0:"bl #0x4122e2c",0x28fcfc0:"bl #0x28fd080",
            0x28fcfcc:"fadd s0, s0, s1",0x28fcfd4:"fadd s0, s0, s1",
            0x2904464:"bl #0x291a490",0x29044b8:"add w8, w8, w24",0x29044d4:"stur w8, [x9, #-8]",
            0x2906dfc:"ldr w9, [x8, #0x44]",0x2906e00:"add w9, w9, w21",0x2906e04:"str w9, [x8, #0x48]",
            0x29153b0:"mov w8, #0x3e8",0x29153b4:"csinc w0, w8, wzr, ne"}}
    checks["waiting_cursor_and_aerial_cost"] = {
        0x28f9fa8:"cmp x8, x1", 0x28f9fac:"b.eq #0x28fa008", 0x28f9fb0:"add w21, w21, #1",
        0x28f9fe8:"bl #0x2906e40", 0x290697c:"ldr w25, [x8, #0x10]", 0x29069dc:"str w25, [sp, #0x10]",
        0x29069f0:"bl #0x2903c6c", 0x2903e00:"bl #0x2903fdc", 0x29040d4:"ldr w8, [x21, #8]",
        0x29040e0:"str w8, [sp, #4]", 0x2904430:"ldr w8, [sp, #4]", 0x2904434:"cmp w8, #1",
        0x2904438:"b.ne #0x2904444", 0x290443c:"mov w24, #1", 0x2904440:"b #0x290446c"}
    checks["checkpoint_cell_without_next_node"] = {
        0x2904188:"strb wzr, [x24, #0x18]", 0x2904250:"str wzr, [x8, #0x44]",
        0x2904694:"ldr w9, [x8, #0x44]", 0x29046a0:"str w9, [x8, #0x48]", 0x29046b4:"cbz w8, #0x29047f4",
        0x28fd0c0:"ldrb w8, [x19, #0x20]", 0x28fd0c4:"cbz w8, #0x28fd178", 0x28fd1a8:"ldp s0, s1, [x8]"}
    # Raw V079 metadata positive zig-zag literals and the byval types in the native metadata usages.
    meta = (LIB.parents[2]/"assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    if hashlib.sha256(meta).hexdigest() != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("V079 枚举和类型元数据不符")
    def read_meta(offset, count):
        return bytes(byte ^ (0x66 if pos < 4096 or (pos-4096)%65536 < 16384 else 0)
                     for pos,byte in enumerate(meta[offset:offset+count], offset))
    with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
        for slot, cls in ((0xcb3e8e0,"MoveCheckpoint"), (0xcbccb98,"Vector2")):
            address, = struct.unpack_from("<Q", image, slot-4096)
            tag, = struct.unpack_from("<Q", image, address-4096)
            offset, = db.execute("select source_offset from types where name=?",(cls,)).fetchone()
            type_id, = struct.unpack("<I", read_meta(offset+8, 4))
            assert tag == (1<<29 | type_id<<1 | 1)
    assert read_meta(0x149c78d,2) == bytes((0,2)) and read_meta(0x149c712,1) == bytes((40,))
    slices={0x28f8000:0x30000,0x2a38000:0x10000,0x2a58000:0}
    return dict(native_sha256=DIGEST, selectors=configs, handler=target, distance_clamp=values[:2],
                gap=values[-1], controlled_routes=route_cases, sources=tables.source,
                instructions=check_sites(image,checks,slices),
                scope="相同嘲讽、普通权重的直线路段。不同路线分别累计剩余路段，两次相邻位置采样排序相同时可选定目标。同档时依据创建顺序。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(result,encoding="utf-8")
    else:
        print(result,end="")
