"""Check the V079 3-14 query geometry and reconstruct rectangles from the native grid builder."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import UC_HOOK_CODE, arm64_const as reg
import UnityPy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from arkengine.attack_range import circle_in_range, range_cells
from arkengine.enemy_motion import _continued_move
from arkengine.opening_scene import PackageTables, TIME_SETTINGS_SHA256, bundle_environment, load_opening_scene
from arkengine.routes import compile_route
from arkengine.skill_assets import _script_classes
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.verify_wang_queues import NativeCheck


def verify():
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != DIGEST:
        raise ValueError("原生库版本不符")
    tables = PackageTables()
    tables.fixed_timestep()
    settings = (LIB.parents[2] / "assets/bin/Data/globalgamemanagers").read_bytes()
    if hashlib.sha256(settings).hexdigest() != TIME_SETTINGS_SHA256:
        raise ValueError("Unity 全局设置版本不符")
    objects = UnityPy.load(settings).objects
    physics, = (obj.read_typetree() for obj in objects if obj.type.name == "Physics2DSettings")
    tags, = (obj.read_typetree() for obj in objects if obj.type.name == "TagManager")
    if not physics["m_AutoSyncTransforms"] or not physics["m_QueriesHitTriggers"]:
        raise ValueError("物理位置同步或查询触发器设置不符")
    key = "enemy_1353_esabr_2"
    radius = tables.enemy_circle(key)
    src = tables.source["enemy_circle_prefabs"][key]
    raw, _ = tables.verified_bundle(src["member"])
    root, = (obj for obj in bundle_environment(raw).objects if obj.path_id == src["root_path_id"])
    layer = root.read_typetree()["m_Layer"]
    if tags["layers"][layer] != "ENEMY" or radius != 0.10000000149011612:
        raise ValueError("敌人根节点层或触发圆不符")
    actor = "char_4046_ebnhlz"
    shape = tables.read("excel/character_table.json")[actor]["phases"][2]["rangeId"]
    grid = tables.read("excel/range_table.json")[shape]["grids"]
    mode = ("Modes", "Default", "Body", "Attack", "Trigger")
    params = tables._component_fields("characters", actor, ("_useBlackboardRangeId",), "geometry_range", children=mode)
    source = tables.source["geometry_range"][actor]
    raw, _ = tables.verified_bundle(source["member"])
    obj, = (o for o in bundle_environment(raw).objects if o.path_id == source["component_path_id"])
    script, = _script_classes(tables)[obj.serialized_type.old_type_hash.hex()]
    selector = tables._component_fields("characters", actor, ("_targetSide", "_ignoreHitRange"), "geometry_selector", children=mode)
    if shape != "3-14" or params["_useBlackboardRangeId"] or script["name"] != "AutoLoadBoxRange" or selector != {
            "_targetSide": 2, "_ignoreHitRange": 0}:
        raise ValueError("所选范围或主目标过滤器不符")

    windows = {0x2a18000: -0x30000, 0x2a38000: 0x10000, 0x2a78000: 0x30000, 0x2b58000: 0,
               0x2b78000: 0x30000, 0x9b38000: 0x10000, 0x9b98000: -0x30000}

    def code(addr, size):
        base = (addr & ~65535) + 0x8000
        if base <= addr and addr + size <= base + 0x4000:
            start = addr + windows[base]
            return bytes(v ^ 0x18 for v in image[start:start + size])
        return image[addr:addr + size]

    # Run _TryFindBoundingBox and real GridPosition arithmetic. Supply managed HashSet contents,
    # initialized value-type constants, and capture the four ObscuredRect constructor operands.
    vm = NativeCheck(None)
    for page in (0x4406000, 0x4122000, 0x4123000):
        vm.write(page, code(page, 4096))
    for page in (0xd365000, 0xd34f000):
        vm.write(page, b"\1" * 4096)
    for i, addr in enumerate((0xcb452a8, 0xcaf6700, 0xcacda30, 0xcbccb98)):
        slot, klass, static = 0x232000 + 8*i, 0x240000 + 4096*i, 0x250000 + 4096*i
        vm.q(addr, slot)
        vm.q(slot, klass)
        vm.q(klass + 0xe0, 1)
        vm.q(klass + 0xb8, static)
        if i == 2:
            vm.q(static + 0x10, 1 << 32)
            vm.q(static + 0x18, 1)
        if i == 3:
            vm.write(static + 8, struct.pack("<ff", 1, 1))
    all_cells = {((v["col"] & 0xffffffff) << 32) | (v["row"] & 0xffffffff) for v in grid}
    cells = {(v["col"], v["row"]) for v in grid}
    remaining = set()
    boxes = []
    for addr in (0x6dbaca4, 0x6dbaf18, 0x1de5c50):
        vm.map(addr, 4)

    def managed(cpu, pc, size, userdata):
        if pc == 0x6dbaca4:
            vm.returned(vm.get(1) in (remaining if vm.get(0) == 0x220000 else all_cells))
        elif pc == 0x6dbaf18:
            was_present = vm.get(1) in remaining
            remaining.discard(vm.get(1))
            vm.returned(was_present)
        elif pc == 0x4406490:
            values = [struct.unpack("<f", struct.pack("<I", cpu.reg_read(getattr(reg, f"UC_ARM64_REG_S{i}"))))[0]
                      for i in range(4)]
            boxes.append(values)
            vm.returned()
        elif pc == 0x1de5c50:
            vm.returned()

    vm.cpu.hook_add(UC_HOOK_CODE, managed)
    samples = []
    for order in (sorted(all_cells), sorted(all_cells, reverse=True)):
        remaining.update(all_cells)
        boxes.clear()
        for start in order:
            vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
            vm.cpu.reg_write(reg.UC_ARM64_REG_LR, 0x100000)
            for i, arg in enumerate((start, 0x220000, 0x221000, 0x222000)):
                vm.put(i, arg)
            vm.cpu.emu_start(0x44061a8, 0x100000, count=10000)
            if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != 0x100000:
                raise ValueError("矩形构造器未返回")
        covered = set()
        for left, bottom, width, height in boxes:
            if (left % 1, bottom % 1, width % 1, height % 1) != (0.5, 0.5, 0, 0) or width < 1 or height < 1:
                raise ValueError("矩形未覆盖完整方格")
            covered.update((int(left + 0.5) + col, int(bottom + 0.5) + row)
                           for col in range(int(width)) for row in range(int(height)))
        if covered != cells or remaining:
            raise ValueError("原生矩形并集与 3-14 的十格范围不一致")
        samples.append(list(boxes))

    checks = {
        0x4405aa0: "b #0x4405aa4", 0x440607c: "bl #0x44061a8", 0x44063c4: "fmov s2, #-0.50000000",
        0x440642c: "ldp s1, s3, [x8, #8]", 0x9b3b098: "fmov v0.2s, #1.00000000", 0x9b3b0b0: "str d0, [x9, #8]",
        0x4123594: "str x10, [x9, #0x10]", 0x41235a0: "str x10, [x9, #0x18]",
        0x2a15f1c: "bl #0x44067e8", 0x2a15f28: "bl #0x9b9b3a0", 0x2a15f34: "bl #0x44068f0", 0x2a15f40: "bl #0x9b9be30",
        0x2a63ed0: "bl #0x2a64e44", 0x2a63f0c: "bl #0x2a34c74", 0x2a26b3c: "bl #0x2a1b548",
        0x2a1b668: "bl #0x2a79334", 0x2a7933c: "b #0x2b7bea4", 0x2b7bf38: "ldr w20, [x8, #0x34]",
        0x2a1b94c: "bl #0x2a1bce4", 0x2a1bf0c: "bl #0x9b9b42c", 0x2a1bf28: "bl #0x9b16524",
        0x2a1bf40: "bl #0x9b9b42c", 0x2a1bf5c: "bl #0x9b16594", 0x2a1bfb4: "bl #0x9b9a3c4",
        0x9b9a488: "bl #0x9b99280", 0x9b992ec: "fmov s2, #0.50000000", 0x9b992fc: "fabd s12, s13, s12",
        0x9b99310: "fabd s3, s9, s8", 0x9b99314: "fmov s4, wzr", 0x9b99348: "bl #0x9b99160",
        0x2a1baec: "bl #0x2a750c0", 0x2a1bb08: "blr x8", 0x2a38d5c: "bl #0x2a79c74",
        0x2a79e34: "ldr x9, [x8, #0x9b0]", 0x275e8d8: "bl #0x2762ed4",
        0x2b0c4e4: "bl #0x2b5b284", 0x2b0c4f8: "bl #0x2b5b464", 0x26d7394: "bl #0x2b5b690",
        0x2b5b6ac: "bl #0x2b81184", 0x2b811dc: "bl #0x2b8112c", 0x2b81138: "mov w0, #4",
        0x2b8110c: "mov w1, wzr", 0x2b81114: "bl #0x90e0d50",
        0x2b5b6cc: "bl #0x9b4d864", 0x267e270: "bl #0x29328c0", 0x267e300: "bl #0x268f258",
        0x267e310: "bl #0x98dc608", 0x267e314: "tbnz w0, #0, #0x267e414", 0x267e338: "bl #0x9b994b8",
    }
    cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    for addr, expected in checks.items():
        line, = cs.disasm(code(addr, 4), addr)
        if line.mnemonic + " " + line.op_str != expected:
            raise ValueError(f"原生指令不符 {addr:#x}")
    scene = load_opening_scene(tables=tables, stage_id="act28side_ex07")
    route = compile_route(scene, 0, key)
    start = next(c["target"] for c in route["commands"] if c["kind"] == "APPEAR_AT_POS")
    cells = range_cells(tables.read("excel/range_table.json")[shape], dict(row=3, col=3, direction="RIGHT"),
                        len(scene.level["mapData"]["map"]), len(scene.level["mapData"]["map"][0]))
    contact = {}
    for rounded in (False, True):
        leg = _continued_move(scene, route, tables.enemy_steering(key), route["commands"][-1], start, (0, 0),
                              tables.fixed_timestep(), 1, round_position=rounded)
        first = next(s for s in leg["samples"] if circle_in_range(s["row"], s["col"], radius, cells))
        contact["four_decimal_writeback" if rounded else "float_writeback"] = first
    if len({s["active_ticks"] for s in contact.values()}) != 1:
        raise ValueError("本例首次圆盒接触的更新步受坐标舍入改变")
    return dict(native_sha256=DIGEST, player_settings_sha256=TIME_SETTINGS_SHA256,
        range_id=shape, cells=grid, native_rectangles_xywh_per_probe_order=samples, range_source=source,
        range_script=script, selector=selector, enemy_collider_source=src, enemy_layer=layer, root_circle_radius=radius,
        auto_sync_transforms=physics["m_AutoSyncTransforms"], queries_hit_triggers=physics["m_QueriesHitTriggers"],
        instructions={hex(k): v for k, v in checks.items()},
        position_writeback_probe=dict(route_index=0, exit=start, initial_velocity=[0, 0], contact=contact),
        scope="两种遍历顺序的重建都覆盖完整十格。查询封装把世界包围盒还原为零旋转矩形后查询碰撞体，"
              "继续按目标选项和回调验证。first_contact 仍指条件路线投影上的圆与方格首次相交；"
              "具体物理引擎接触边界、角色搜索时读到的敌人坐标、动态命中许可及录像帧没有由这个静态检查实测。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(), indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(data + "\n", encoding="utf-8")
    else:
        print(data)
