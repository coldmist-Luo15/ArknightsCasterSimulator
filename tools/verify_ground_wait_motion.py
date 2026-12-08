"""Check the ordinary V079 WAIT path and its effect on the CV-EX-7 bombardier's first two turns."""
import argparse
import hashlib
import json
from math import hypot
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.blacksteel_threats import BOMBER, _bomber_rules
from arkengine.baked_mount import mount_parents, transform_point
from arkengine.enemy_motion import _continued_move, _last_velocity, coast_during_wait, project_first_leg
from arkengine.lin_interactions import LIN
from arkengine.opening_scene import PackageTables, bundle_environment, load_opening_scene
from arkengine.route_timing import checkpoint_sequence
from arkengine.routes import compile_route
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def foot_offset(tables):
    fields = tables._component_fields("enemies", BOMBER, ("_skeleton",), "bombardier_foot", children=("Graphic",))
    source = tables.source["bombardier_foot"][BOMBER]
    root = bundle_environment(tables.verified_bundle(source["member"])[0]).container[source["container"]].deref()
    objects = root.assets_file.objects
    skeleton = objects[fields["_skeleton"]["m_PathID"]].read_typetree()
    go = objects[skeleton["m_GameObject"]["m_PathID"]].read_typetree()
    tr = objects[go["m_Component"][0]["component"]["m_PathID"]].read_typetree()
    return transform_point([tr["m_LocalPosition"][k] for k in "xyz"], mount_parents(objects, tr, root.path_id))


def obstacle_candidates(scene, samples, foot, half_width):
    # V079 gates X with the matching body edge, Y with the foot. Diagonal
    # neighbors require penetration on both axes, cardinal neighbors on one.
    cells = set()
    for p in samples:
        row, col = p["row"], p["col"]
        center_row, center_col = round(row), round(col)
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if not dr and not dc:
                    continue
                x = (col + foot[0] - center_col + dc * half_width) * dc
                y = (row + foot[1] - center_row) * dr
                if (not dc or x > .25) and (not dr or y > .25):
                    a, b = center_row + dr, center_col + dc
                    if 0 <= a < len(scene.level["mapData"]["map"]) and 0 <= b < len(scene.level["mapData"]["map"][0]):
                        cells.add((a, b))
    return [dict(row=a, col=b, tile=scene.tile(a,b)["tileKey"], passable_mask=scene.tile(a,b)["passableMask"])
            for a,b in sorted(cells)]


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("原生库版本不符")
    sites = check_sites(image, {
        "wait_timer": {0x28fdd40: "ldr s8, [x8, #0x14]", 0x28fdd5c: "bl #0x98a6c6c",
                       0x28fddf8: "bl #0x98a6e30", 0x28fde20: "bl #0x98aa008",
                       0x28fdcac: "b #0x98a7bd8", 0x2b10460: "bl #0x2901748",
                       0x2901828: "blr x9", 0x2901864: "blr x9", 0x2901880: "b #0x28fbcb4"},
        "cursor": {0x28fdce4: "ldp s0, s1, [x8]", 0x28fc620: "add w0, w1, #1",
                   0x28ff978: "blr x9", 0x28ff9dc: "ldr x9, [x8, #0x220]",
                   0x28ff3d0: "bl #0x98a4534", 0x28ff3d4: "fcmp s9, s0",
                   0x28f9bd4: "bl #0x2b5b284", 0x28f9bdc: "fadd s0, s0, s2",
                   0x2b09420: "bl #0x29070a0", 0x2b094f0: "fneg s0, s9", 0x2b09524: "bl #0x28f9d10"},
        "movement": {0x2b15c5c: "blr x9", 0x2b15c68: "bl #0x2b15464",
                     0x2b0c14c: "fmul s9, s0, s8", 0x2b0c178: "blr x9", 0x2b0c1ac: "bl #0x2b5b464",
                     0x2b0c2d8: "blr x9", 0x2b0c324: "blr x9", 0x2930884: "ldp s1, s2, [x19, #0x38]",
                     0x2930890: "fsub s0, s3, s1", 0x29308ac: "fmul s0, s0, s2",
                     0x29303cc: "fmul s9, s0, s8", 0x29303e8: "fadd s11, s11, s9",
                     0x2930460: "stp s11, s10, [x19, #0x38]", 0x2930464: "fmul s0, s11, s8"},
        "attack_and_cursor": {0x2b15ae0: "bl #0x2b0cee4", 0x2b15ae4: "tbz w0, #0, #0x2b15af4",
                              0x2b15aec: "mov w1, #2", 0x2b10324: "bl #0x2b52eac",
                              0x2b1035c: "ldr x9, [x8, #0x3c0]", 0x2b10368: "tbz w0, #0, #0x2b10524",
                              0x2b10430: "ldr x9, [x8, #0xf60]", 0x2b10448: "bl #0x2b0d3c0",
                              0x290182c: "tbz w20, #0, #0x2901884"},
        "obstacle": {0x29300f0: "bl #0x2aff0ac", 0x2930144: "stp s0, s1, [x19, #0x30]",
                     0x2930a4c: "bl #0x3e38204", 0x2930aa0: "bl #0x2aff138",
                     0x2930ab0: "bl #0x2930d00", 0x2930b14: "bl #0x2930e50",
                     0x2930b30: "fsub s0, s0, s3", 0x2930b38: "stp s0, s1, [x20, #0x40]",
                     0x29310d4: "bl #0x28ef11c", 0x2931150: "fmov s0, #-0.25000000",
                     0x2931194: "fmov s0, #-0.25000000", 0x2b0c3b0: "bl #0x28eef68",
                     0x264facc: "ldr x0, [x19, #0xf0]", 0x26511b0: "ldr x0, [x19, #0xf0]",
                     0x28ef1a8: "bl #0x28eef68", 0x2915450: "cmp w0, #0x3e7",
                     0x29153b0: "mov w8, #0x3e8", 0x29153b4: "csinc w0, w8, wzr, ne"},
    }, {0x28f8000:0x30000, 0x2b08000:0x10000})
    t = PackageTables()
    scene = load_opening_scene(tables=t, stage_id="act28side_ex07")
    route, steering, step = compile_route(scene, 10, BOMBER), t.enemy_steering(BOMBER), t.fixed_timestep()
    foot = foot_offset(t)
    half_width = steering["_halfBodyWidth"]
    approach = project_first_leg(scene, route, steering, sample_period=1)
    candidates = dict(approach=obstacle_candidates(scene, approach["samples"], foot, half_width))
    arrival = approach["samples"][-1]
    position = {axis:arrival[axis] for axis in ("row", "col")}
    velocity = _last_velocity(approach)
    gun_radius, _ = _bomber_rules(t, scene)
    shape = t._component_fields("characters", LIN, ("m_Radius","m_Offset","m_Enabled"),
                                "bombardier_receiver_body", component_type="CircleCollider2D")
    assert shape["m_Enabled"] and not any(shape["m_Offset"].values())
    radius_sum = gun_radius + shape["m_Radius"]
    waiting = checkpoint_sequence(route["commands"], 1, position, timestep=step)
    assert [e["command"] for e in waiting["events"]] == ["WAIT_FOR_SECONDS", "WAIT_FOR_SECONDS"]
    outcomes = []
    for rounded in (False, True):
        coast = coast_during_wait(position, velocity, waiting["next_offset"], steering, step, round_position=rounded)
        for model, start, speed in (("zero_on_enter", position, (0., 0.)),
                                    ("zero_desired_velocity", coast["position"], coast["velocity"])):
            first = _continued_move(scene, route, steering, route["commands"][2], start, speed, step, 1,
                                    round_position=rounded)
            second = _continued_move(scene, route, steering, route["commands"][3], first["samples"][-1],
                                     first["final_velocity"], step, 1, round_position=rounded)
            if model == "zero_desired_velocity" and rounded:
                candidates["wait"] = obstacle_candidates(scene, coast["samples"], foot, half_width)
                candidates["to_first_turn"] = obstacle_candidates(scene, first["samples"], foot, half_width)
                entry = next(s for s in coast["samples"] if hypot(s["row"]-3,s["col"]-7) < radius_sum)
                prior = coast["samples"][entry["active_ticks"]-1]
            outcomes.append(dict(round_position=rounded, model=model, wait_end=start,
                                 to_first_turn=first["arrival_ticks"], first_turn_to_second=second["arrival_ticks"]))
    return dict(stage=scene.stage["stageId"], enemy=BOMBER, route=10, native_sha256=DIGEST, checked_instructions=sites,
                approach_ticks=approach["arrival_ticks"], entry_position=position, entry_velocity=velocity,
                waiting_ticks=waiting["next_offset"], step_seconds=step, steering=steering,
                following_moves=[cmd["target"] for cmd in route["commands"][2:4]], variants=outcomes,
                foot_offset_xyz=foot, possible_obstacle_neighbors=candidates,
                lin_circle=dict(radius_sum=radius_sum, lin_position=[3,7],
                                last_outside=prior, first_inside=entry, search_phase="before_MOVE"),
                state_and_timer="MoveState空搜时照常行走；搜到时在行走之前进入ATTACK。存活敌人在Unit.OnTick后仍更新普通路线游标，WAIT计时继续。",
                conditions=["连续普通MOVE，每次等待方向为零，下一位置目标在单步可吸附距离之外。",
                            "数值对照假设无其他施力。避障分支依赖当次检测的脚点、地图障碍和缓存的横向力。"],
                conclusion="自由行动时四个分支抵达两个拐点的步数相同。等待第4次余移越过林的碰撞范围，随后的攻击停步必须另行计入。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf8")
    else:
        print(data)
