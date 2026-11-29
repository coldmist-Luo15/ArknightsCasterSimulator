"""核对 V079 黑键普通/三技能五种弹体，在同一精英路线测试两种齐射。"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.animation_assets import read_skin_actions
from arkengine.mystic_cycle import baked_key_sample, ordinary_profile
from arkengine.mystic_projectiles import ordinary_projectiles_for_releases
from arkengine.mystic_timing import ebenholz_timing
from arkengine.opening_replay import _instance_motion_events, _motion_profiles
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.opening_spawns import first_wave_schedule
from arkengine.projectile_scene import enemy_hit_mount, stage_tile_positions
from arkengine.baked_mount import baked_position, transform_point
from arkengine.trace_motion import ordinary_trace_step
from arkengine.volley_damage import first_volley_damage
from verify_mystic_rounding import DIGEST, LIB
from v079_instructions import check_sites


def verify_homing(raw, dt):
    # The active type-1 path dispatches virtual slot 24 (GetTraceTargetMapPosition)
    # and slot 33 (_TryCommitPosition), followed by slot 20 (DoCheckReached).
    case_entry = 0x2e5a4c0 + raw[0x9d87205] * 4
    radius, = struct.unpack_from("<f", raw, 0x9d7e6cc)
    if case_entry != 0x2e5a6a4 or radius != 0.10000000149011612:
        raise ValueError("追踪弹类型 1 的分支或到达半径不符")
    sites = {
        "component_tick_and_target_sample": {
            0x2938ad0:"bl #0x98a6ee4", 0x2938b10:"ldp x9, x2, [x8, #0x190]", 0x2938b14:"blr x9",
            0x2e5a430:"bl #0x2e5acf8", 0x2e5a480:"sub w8, w8, #1", 0x2e5a4a4:"ldrb w11, [x9, x8]",
            0x2e5a6bc:"ldr x9, [x8, #0x2c0]", 0x2e5a6c4:"blr x9", 0x293bd60:"bl #0x292f790",
            0x293bd70:"bl #0x292f8b8", 0x293bd78:"ldp s0, s1, [x19, #0x5c]",
            0x2e5a6dc:"stp s0, s1, [x19, #0x5c]", 0x2e5a6e0:"str s2, [x19, #0x64]"},
        "advance_toward_sample_then_commit": {
            0x2e5a744:"fsqrt s10, s0", 0x2e5a750:"fdiv s0, s11, s10", 0x2e5a8d8:"bl #0x293951c",
            0x2e5aa94:"bl #0x2e5afe0", 0x2e5aacc:"fmul s0, s8, s12", 0x2e5aad0:"fcmp s10, s0",
            0x2e5aad4:"b.ls #0x2e5ac18", 0x2e5ab14:"fadd s13, s9, s0",
            0x2e5ac18:"ldp s13, s14, [x19, #0x5c]", 0x2e5ac40:"ldr x9, [x8, #0x350]",
            0x2e5ac4c:"blr x9", 0x2e5c0d8:"bl #0x29396c4"},
        "three_dimensional_reach_after_move": {
            0x2e5ace4:"ldr x9, [x8, #0x280]", 0x2e5acec:"blr x9", 0x2e5bf44:"cmp w8, #9",
            0x2e5bf48:"b.ne #0x2e5bf9c", 0x2e5bfac:"bl #0x29395b8", 0x2e5bfcc:"ldr s6, [x20, #0x6cc]",
            0x2e5bfec:"bl #0x98a4ea4", 0x98a4ec4:"fmul s1, s6, s6", 0x98a4ec8:"fcmp s0, s1",
            0x98a4ecc:"cset w0, ls"},
    }
    checks = check_sites(raw, sites, {0x2938000:0x10000, 0x2e58000:0})
    examples = []
    for velocity in (-2, 0, 2):
        pos = (0, 0, 0)
        for tick in range(1, 31):
            dest = (3 + velocity * tick * dt, 0, 0)
            step = ordinary_trace_step(pos, dest, effective_dt=dt, round_position=True)
            pos = step.position
            if step.reached:
                examples.append(dict(enemy_velocity=velocity, first_reach_tick=tick))
                break
    if [row["first_reach_tick"] for row in examples] != [8, 9, 11]:
        raise ValueError("迎面、静止、背离的追及用例不符")
    return dict(case_entry=hex(case_entry), reach_radius=radius, instructions=checks,
                controlled_cases=dict(initial_distance=3, speed=10, dt=dt, results=examples))


def verify():
    raw = LIB.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("V079 原生库摘要不符")
    windows = {0x2628000: -0x30000, 0x2b58000: 0, 0x2fa8000: -0x30000, 0x2fe8000: 0x50000,
               0x2948000: -0x40000, 0x3168000: 0x50000}
    calls = {0x2fe9368: "bl #0x2628354", 0x26285bc: "bl #0x431fa2c", 0x26285c8: "bl #0x2627494",
             0x2b5a09c: "bl #0x2b5a16c", 0x2b5a2d4: "cmp w8, #1", 0x2b5a2d8: "b.eq #0x2b5a304",
             0x2b5a310: "cmp w8, #2", 0x2b5a314: "b.eq #0x2b5a3cc", 0x2b5a3dc: "fmul s0, s1, s0",
             0x2b5a40c: "bl #0x431d988", 0x2faf8cc: "bl #0x2faba98", 0x2faf910: "bl #0x2faf5f0",
             0x2faf968: "ldr x23, [x20, #0x290]", 0x2faf98c: "ldr x8, [x20, #0x2b0]",
             0x2faf9ac: "bl #0x7484138", 0x2faf9dc: "ldr x9, [x8, #0x710]", 0x2fafa0c: "bl #0x2683f9c",
             0x2fac69c: "bl #0x2b7c340", 0x2fac748: "bl #0x316b200",
             0x2fa2af8: "bl #0x431f1ac", 0x2fa2b28: "bl #0x2b7c340", 0x2fa2b2c: "str x0, [x19, #0x1f0]",
             0x2b7c3fc: "bl #0x98a6ee4", 0x2fb50d4: "ldr x1, [x19, #0x1f0]", 0x2fb50dc: "bl #0x2fac5e4",
             0x2fb51b8: "bl #0x2fac7e4", 0x2fac91c: "ldr x1, [x19, #0x1f0]", 0x2fac928: "bl #0x316b200",
             0x316b880: "str x21, [x25, #0x30]", 0x316b1f0: "ldr x0, [x19, #0x30]",
             0x2949458: "blr x9", 0x294946c: "bl #0x29495e4", 0x2949780: "b #0x7517990",
             0x2754dc8: "ldr x0, [x8, #0x20]", 0x29493e0: "str x1, [x0, #0x38]!",
             0x2755080: "ldr x0, [x8, #0x20]", 0x2755090: "bl #0x75196dc",
             0x2754f00: "ldr x23, [x8, #0x20]", 0x2754f38: "str w10, [x23, #0x18]",
             0x2754f3c: "str x20, [x0, #0x20]!", 0x2949af0: "ldr x21, [x20, #0x38]",
             0x2949b2c: "bl #0x262b8b0"}
    cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for addr, expected in calls.items():
        delta = windows.get(addr & ~0x3fff)
        code = raw[addr:addr+4] if delta is None else bytes(v ^ 0x18 for v in raw[addr+delta:addr+delta+4])
        inst, = cs.disasm(code, addr)
        if f"{inst.mnemonic} {inst.op_str}" != expected:
            raise ValueError(f"指令不符 {addr:#x}")
    t = PinnedTables()
    scene = load_opening_scene(stage_id="act28side_ex07", tables=t)
    def delay(enemy):
        resource = scene.enemies[enemy]["prefabKey"]["m_value"] or enemy
        birth = t.enemy_birth(resource)
        return None if birth["_delayToBorn"] and birth["_onlyDelayToBornOnTileStart"] else birth["_delayToBorn"]
    schedule = first_wave_schedule(scene.level, delay, t.fixed_timestep())
    birth = next(b for b in schedule["events"] if b["kind"] == "spawn" and b["enemy_key"] == "enemy_1357_erob_2")
    target, born = birth["instance_id"], birth["frame"]
    motion = _motion_profiles(scene, t, [birth], True, native_portals=True, round_position=True)
    track = motion["profiles"][motion["instance_profiles"][target]]
    end, launch = born+100, born+64
    history = defaultdict(list)
    for f, kind, fields in _instance_motion_events(track, born, None, 1):
        if f <= end:
            history[f].append((kind, dict(instance_id=target, **fields)))
    card = dict(operator_id="char_4046_ebnhlz", elite=2, level=90, potential=2, module="MSC-Y",
                module_ids=["uniequip_003_ebnhlz"], module_level=3, skill_id="skchr_ebnhlz_3", skill_level=10,
                battle_skin="char_4046_ebnhlz_boc#6")
    attack = ordinary_profile(t, card, ebenholz_timing(t, card))
    placements = dict(row=6, col=7, direction="DOWN")
    spawned = {target: dict(spawn_frame=born, enemy=birth["enemy_key"])}
    examples = {}
    actions = read_skin_actions(t, "skinpack/char_4046_ebnhlz.ab", card["battle_skin"],
                                ("Attack", "Skill_3_A"))["views"]["front"]["actions"]
    for mode, normal, extra, clip, speed in (("Default", 3, 1, "Attack", 130), ("S3", 0, 4, "Skill_3_A", 210)):
        bake = t.read(attack["bake_file"])["bakedAnimDatas"]["Front"]["bakedEvents"][clip]
        duration = actions[clip]["duration"]
        _, time = baked_key_sample(bake["eventTime"][0], duration/(3*100/speed), attack["step_seconds"])
        traces = ordinary_projectiles_for_releases(t, scene, placements, attack, [(target, launch, normal, time)],
                                                  spawned, history, end, mode=mode, extra_count=extra)
        if traces["status"] != "conditional_projectile_reach":
            raise ValueError(traces)
        for scenario in traces["scenarios"]:
            if ([s["mount"] for s in scenario["shots"]] != [2,5,6,8,10] and mode == "Default") or (
                    [s["mount"] for s in scenario["shots"]] != [2,5,6,8,9] and mode == "S3"):
                raise ValueError("实际挂点与已核对仓位分配不符")
            if any(a["stop"] != "ordinary_reach" for s in scenario["shots"] for a in s["arrivals"]):
                raise ValueError("敌方挂点不可达")
        damage = first_volley_damage(t, scene, card, spawned, traces, end, history=history)
        if damage["status"] != "conditional_target_hp_upper_bounds":
            raise ValueError(damage)
        first = min(a["frame"] for scenario in traces["scenarios"] for s in scenario["shots"] for a in s["arrivals"])
        other = "Default" if mode == "S3" else "S3"
        crossed = first_volley_damage(t, scene, card, spawned, traces, end, history=history,
                                      source_mode_by_impact_frame={first+1:other})
        observed = {row["source_attack_mode"] for s in crossed["scenarios"]
                    for case in s["resistance_cases"] for row in case["frames"]}
        if observed != {mode, other}:
            raise ValueError("用例没有覆盖同帧命中及切换后命中")
        examples[mode] = dict(launch_frame=launch, normal_fired=normal, extra_fired=extra, projectiles=traces,
                              damage=damage, conditional_button_after_first_hit=first, cross_mode_damage=crossed)
    drone = next(b for b in schedule["events"] if b["kind"] == "spawn" and b["enemy_key"] == "enemy_1355_mrfly_2")
    air = verify_flight(raw, t, scene, drone, attack, actions["Attack"]["duration"])
    return dict(build="CN V079 / 2.7.91", native_sha256=DIGEST, native={hex(k):v for k,v in calls.items()},
                homing=verify_homing(raw, t.fixed_timestep()), airborne_receiver=air,
                conditions=["抽取 CV-EX-7 原生时序第一名精英与其实际路线，固定到位时刻，保持黑键模式并移除其他单位。",
                            "两种模式的已满蓄能发射是比较用的输入；结果是受控模型回归。"],
                birth=birth, placement=placements, cases=examples, sources=t.source)


def verify_flight(raw, tables, scene, birth, profile, duration):
    sites = {
        "route_xy_and_actor_height": {
            0x2b09464:"bl #0x28fafc0", 0x2b09474:"bl #0x2907038", 0x2b09478:"ldr s10, [x19, #0x308]",
            0x2b094b0:"mov v2.16b, v10.16b", 0x2b094b8:"bl #0x2755d44", 0x2755d7c:"mov v8.16b, v2.16b",
            0x2756384:"mov v2.16b, v8.16b", 0x275638c:"bl #0x26d6c74", 0x26d6c90:"bl #0x2b5b53c",
            0x2b5b560:"fneg s10, s2"},
        "normal_cruise_height": {
            0x2b25328:"fneg s0, s8", 0x2b25910:"bl #0x2748e1c", 0x2b2593c:"bl #0x2b32d84",
            0x2b32e00:"cbz w8, #0x2b32e18", 0x2b32e20:"mov v0.16b, v8.16b", 0x2b2598c:"fmov s0, wzr",
            0x2b259a0:"bl #0x2b0d5cc", 0x291bc9c:"cbz x8, #0x291bcb4", 0x2b259ac:"fsub s8, s8, s0",
            0x2b5b5d4:"fneg s8, s8"}}
    checked = check_sites(raw, sites, {0x2b08000:0x10000, 0x2b58000:0, 0x2918000:-0x30000})
    target, born, enemy = birth["instance_id"], birth["frame"], birth["enemy_key"]
    motion = _motion_profiles(scene, tables, [birth], True, native_portals=True, round_position=True)
    track = motion["profiles"][motion["instance_profiles"][target]]
    starts = (born+36, born+256)
    history = defaultdict(list)
    for frame, kind, fields in _instance_motion_events(track, born, None, 1):
        if frame <= starts[-1]+20:
            history[frame].append((kind, dict(fields, instance_id=target)))
    spawned = {target:dict(spawn_frame=born, enemy=enemy, route=birth["route_index"])}
    placement = dict(row=6, col=7, direction="RIGHT")
    assert scene.tile(6, 7)["buildableType"] == "RANGED"
    receiver = enemy_hit_mount(tables, enemy)
    dt = profile["step_seconds"]
    mount = transform_point(baked_position(receiver["hit_track"], 0, dt), receiver["parents"])
    assert abs(receiver["height"]-1.2) < 1e-6 and not receiver["spine_height_update"]
    z = mount[2]-receiver["height"]
    bake = tables.read(profile["bake_file"])["bakedAnimDatas"]["Front"]["bakedEvents"]["Attack"]
    _, key = baked_key_sample(bake["eventTime"][0], duration/(3*100/130), dt)
    tiles = stage_tile_positions(tables, scene)
    cases = []
    for launch in starts:
        traces = ordinary_projectiles_for_releases(tables, scene, placement, profile, [(target, launch, 0, key)],
                                                  spawned, history, launch+20)
        assert traces["status"] == "conditional_projectile_reach", traces
        _, sample = next((k, s) for k, s in history[launch] if "col" in s)
        tile = tiles[round(sample["row"]), round(sample["col"])]
        arrivals = {s["face"]:s["shots"][0]["arrivals"][0] for s in traces["scenarios"]}
        assert all(s["receiver_flight_height"] == receiver["height"] for s in traces["scenarios"])
        assert all(a["stop"] == "ordinary_reach" for a in arrivals.values()), arrivals
        cases.append(dict(launch_frame=launch, receiver_xy=[sample["col"], sample["row"]],
                          ground_tile_z=tile["position"]["z"], arrival_by_facing=arrivals))
    assert cases[0]["ground_tile_z"] == 0 and cases[1]["ground_tile_z"] < 0
    for case, ticks in zip(cases, (6, 3)):
        if any(a["frame"] != case["launch_frame"] + ticks for a in case["arrival_by_facing"].values()):
            raise ValueError("对自由飞行的护障·P 发射，主弹三维到达时刻不符")
    return dict(instructions=checked, birth=birth, placement=placement, normal_flight_height=receiver["height"],
                hit_mount_offset=mount, hit_mount_z=z, cases=cases,
                scope="受控普通主弹，CV-EX-7 护障·P 自由飞行，地块静止，无落地和浮空效果。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    out = parser.parse_args().output
    encoded = json.dumps(verify(), ensure_ascii=False, indent=2) + "\n"
    if out:
        out.write_text(encoded, encoding="utf-8")
    else:
        print(encoded, end="")
