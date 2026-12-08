"""Probe V079's Unity OverlapBox polygon against a stationary enemy root circle."""
import argparse
import hashlib
import json
import struct
from struct import pack
from threading import Lock
import sys
from pathlib import Path
from zipfile import ZipFile

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from unicorn import UC_HOOK_CODE, arm64_const as reg

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from arkengine.attack_range import BOX_QUERY_RADIUS, circle_in_range
from arkengine.lin_output_aura import trigger_contact
from arkengine.opening_scene import PackageTables, TIME_SETTINGS_SHA256, bundle_environment, load_unity_data
from arkengine.skill_assets import _script_classes
from arkengine.unity_box_contact import UNITY_SHA256, box_touches_circle
from tools.verify_mystic_rounding import LIB
from tools.verify_wang_queues import NativeCheck


class V079BoxOverlap:
    def __init__(self,image):
        from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,arm64_const as reg

        self.cpu=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
        self.reg=reg
        self.lock=Lock()
        self.shapes={}
        self.cpu.mem_map(0x200000,0x100000)
        self.cpu.mem_map(0x100000,0x1000)
        self.cpu.mem_map(0x139e000,0x1000)
        for start,size,offset,mask in (
            (0x568000,0x1000,0x30000,0x18),(0x56b000,0x1000,0x30000,0x18),
            (0x588000,0x4000,-0x30000,0x18),(0x58c000,0x2000,0,0),
            (0xfd7000,0x1000,0x30000,0x18),(0xf24000,0x1000,0,0),(0xf6c000,0x1000,0,0),
            (0x1300000,0x2000,-0x1000,0),(0x1309000,0x1000,-0x1000,0),(0x12d4000,0x1000,-0x1000,0),
        ):
            source=image[start+offset:start+offset+size]
            self.cpu.mem_map(start,size)
            self.cpu.mem_write(start,bytes(n^mask for n in source) if mask else source)
        self.cpu.mem_map(0xb6000,0x1000)
        self.cpu.hook_add(UC_HOOK_CODE,self._axis_sincos,begin=0xb6770,end=0xb6770)

    def _axis_sincos(self,cpu,_pc,_size,_context):
        reg=self.reg
        if cpu.reg_read(reg.UC_ARM64_REG_S0):
            raise ValueError("范围盒构造器要求标准轴向")
        cpu.mem_write(cpu.reg_read(reg.UC_ARM64_REG_X0),pack("<f",0))
        cpu.mem_write(cpu.reg_read(reg.UC_ARM64_REG_X1),pack("<f",1))
        cpu.reg_write(reg.UC_ARM64_REG_PC,cpu.reg_read(reg.UC_ARM64_REG_LR))

    def _call(self,address,*args):
        cpu,reg=self.cpu,self.reg
        cpu.reg_write(reg.UC_ARM64_REG_SP,0x2ff000)
        cpu.reg_write(reg.UC_ARM64_REG_LR,0x100000)
        for index,value in enumerate(args):
            cpu.reg_write(getattr(reg,f"UC_ARM64_REG_X{index}"),value)
        cpu.emu_start(address,0x100000,count=30000)
        if cpu.reg_read(reg.UC_ARM64_REG_PC)!=0x100000:
            raise ValueError("V079 碰撞例程未正常返回")
        return cpu.reg_read(reg.UC_ARM64_REG_X0)

    def touches(self,pos,radius,rect):
        row,col,height,width=rect
        with self.lock:
            shape=self.shapes.get((height,width))
            if shape is None:
                shape=0x210000+len(self.shapes)*0x200
                self.cpu.mem_write(0x221000,pack("<2f",0,0))
                self.cpu.mem_write(0x222000,pack("<2f",width,height))
                self.cpu.reg_write(self.reg.UC_ARM64_REG_S0,0)
                self._call(0x568074,shape,0,0x221000,0x222000)
                self._call(0x56bad8,shape,0x225000)
                self.shapes[height,width]=shape
            self.cpu.mem_write(0x223000,pack("<4f",col,row,0,1))
            self.cpu.mem_write(0x224000,pack("<4f",pos[1],pos[0],0,1))
            self.cpu.mem_write(0x220008,pack("<If2f",0,radius,0,0))
            return bool(self._call(0x588c88,shape+0x70,0,0x220000,0,0x223000,0x224000))


def verify():
    package = ROOT / "runs/2026-11-18-core-cn2791/client.apk"
    with ZipFile(package) as archive:
        image = archive.read("lib/arm64-v8a/libunity.so")
    digest = hashlib.sha256(image).hexdigest()
    if digest != "67a42a4222dd35284d77e3b0986e6153a8e893dbc0413d96432b1bca0d80aa30":
        raise ValueError("未识别的 Unity 播放器版本")
    settings = (LIB.parents[2] / "assets/bin/Data/globalgamemanagers").read_bytes()
    if hashlib.sha256(settings).hexdigest() != TIME_SETTINGS_SHA256:
        raise ValueError("全局设置版本不符")
    physics, = (o.read_typetree() for o in load_unity_data(settings).objects if o.type.name == "Physics2DSettings")
    tables = PackageTables()
    radius = tables.enemy_circle("enemy_1353_esabr_2")
    raw, source = tables.verified_bundle("battle/prefabs/[uc]skills.ab")
    vent = bundle_environment(raw).container["dyn/battle/prefabs/[uc]skills/sktok_eradio.prefab"].deref()
    objects = vent.assets_file.objects
    components = [objects[p["component"]["m_PathID"]].read_typetree() for p in vent.read_typetree()["m_Component"]]
    pulse, = (c for c in components if "_triggerDelta" in c)
    selector = objects[pulse["_selector"]["m_PathID"]].read_typetree()
    siblings = objects[selector["m_GameObject"]["m_PathID"]].read_typetree()["m_Component"]
    classes = _script_classes(tables)
    scripts = [cls["name"] for p in siblings
               for cls in classes.get(objects[p["component"]["m_PathID"]].serialized_type.old_type_hash.hex(), ())]
    if selector["_ignoreHitRange"] or sorted(scripts) != ["AdvancedSelector", "AutoLoadBoxRange"]:
        raise ValueError("废热喷口的逐跳选择器已改变")

    vm = NativeCheck(None)
    # Mapped ARM64/constant windows of this pinned ELF. The writable PT_LOAD's
    # file offset is its virtual address minus 0x1000.
    for start, size, file_delta, mask in (
        (0x568000, 0x1000, 0x30000, 0x18), (0x56b000, 0x1000, 0x30000, 0x18),
        (0x58c000, 0x2000, 0, 0), (0x588000, 0x4000, -0x30000, 0x18),
        (0xfd7000, 0x1000, 0x30000, 0x18), (0xf24000, 0x1000, 0, 0), (0xf6c000, 0x1000, 0, 0),
        (0x1300000, 0x2000, -0x1000, 0), (0x1309000, 0x1000, -0x1000, 0),
        (0x12d4000, 0x1000, -0x1000, 0),
    ):
        data = image[start + file_delta:start + file_delta + size]
        vm.write(start, bytes(v ^ mask for v in data) if mask else data)
    # These are branch targets from the managed OverlapBoxArray binding, the
    # collider.bounds binding, and the virtual callbacks for the box query.
    cs = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    calls = {0x16ed68: "bl #0x568188", 0x568254: "bl #0x5680dc", 0x568160: "bl #0x567ed4",
             0x568168: "bl #0x567a3c", 0x1705bc: "bl #0x572324", 0x5723c8: "mov w4, wzr",
             0x572408: "mov w4, wzr", 0x56bb24: "bl #0x58c530", 0x56bb48: "bl #0x58d024",
             0x56bbd8: "bl #0x588c88", 0x588d00: "bl #0x588dc0", 0x588d08: "mov w8, #0x35a00000",
             0x57c42c: "str wzr, [x19, #0x130]", 0x57c5b8: "ldr s0, [x19, #0x130]",
             0x57c5bc: "ldr x8, [x8, #0xc08]", 0x5680b0: "ldr x9, [x9, #0xc08]",
             0x57c5d8: "fadd s10, s0, s1", 0x57c660: "str s10, [x22, #0xc]",
             0x5932cc: "b.eq #0x5932e8", 0x5932d8: "bl #0x588c88", 0x59c3f8: "bl #0x588c88",
             0x593448: "blr x8", 0x59346c: "blr x8"}
    for address, expected in calls.items():
        code = (bytes(vm.cpu.mem_read(address, 4)) if address & ~4095 in vm.pages else image[address:address+4])
        instruction, = cs.disasm(code, address)
        if instruction.mnemonic + " " + instruction.op_str != expected:
            raise ValueError(f"原生调用不符 {address:#x}")

    box, enemy, center, dimensions, identity, bounds = (0x210000, 0x220000, 0x221000,
                                                       0x222000, 0x223000, 0x224000)
    vm.write(center, struct.pack("<2f", 0, 0))
    vm.write(dimensions, struct.pack("<2f", 1, 1))
    vm.write(identity, struct.pack("<4f", 0, 0, 0, 1))
    vm.map(0x139e000, 4096)  # Native distance-call statistics in BSS.
    vm.map(0xb6770, 4)

    def sincos(cpu, pc, size, userdata):
        if cpu.reg_read(reg.UC_ARM64_REG_S0) != 0:
            raise ValueError("探针只覆盖零旋转盒")
        vm.write(vm.get(0), struct.pack("<f", 0))
        vm.write(vm.get(1), struct.pack("<f", 1))
        vm.returned()

    vm.cpu.hook_add(UC_HOOK_CODE, sincos, begin=0xb6770, end=0xb6770)

    def call(address, *args):
        vm.cpu.reg_write(reg.UC_ARM64_REG_SP, 0x2ff000)
        vm.cpu.reg_write(reg.UC_ARM64_REG_LR, 0x100000)
        for i, arg in enumerate(args):
            vm.put(i, arg)
        vm.cpu.emu_start(address, 0x100000, count=30000)
        if vm.cpu.reg_read(reg.UC_ARM64_REG_PC) != 0x100000:
            raise ValueError(f"原生函数未返回 {address:#x}")
        return vm.get(0)

    vm.cpu.reg_write(reg.UC_ARM64_REG_S0, 0)
    call(0x568074, box, 0, center, dimensions)  # Query constructor after ContactFilter2D setup.
    skin, = struct.unpack("<f", vm.cpu.mem_read(box + 0x7c, 4))
    call(0x56bad8, box, bounds)
    broadphase = struct.unpack("<4f", vm.cpu.mem_read(bounds, 16))
    call(0x58d024, box + 0x70, bounds, identity, 0, 0)  # The bounds getter passes includeRadius=false.
    exact = struct.unpack("<4f", vm.cpu.mem_read(bounds, 16))
    if (skin != physics["m_DefaultContactOffset"] or skin != BOX_QUERY_RADIUS or exact != (-0.5, -0.5, 0.5, 0.5)
            or any(abs(abs(edge) - (0.5 + skin)) > 1e-7 for edge in broadphase)):
        raise ValueError("原生接触余量或包围盒不符")
    probes = []
    production=V079BoxOverlap(image)
    for x, y in [(0.605, 0), (0.61, 0), (0.610001, 0), (0.610005, 0), (0.615, 0),
                 (0.575, 0.575), (0.58, 0.58)]:
        vm.write(enemy + 8, struct.pack("<If2f", 0, radius, x, y))  # b2CircleShape geometry.
        hit = bool(call(0x588c88, box + 0x70, 0, enemy, 0, identity, identity))
        if hit != circle_in_range(y, x, radius, [(0, 0)], box_query=True):
            raise ValueError(f"圆盒查询与 V079 不符 {(x, y)}")
        sensor=trigger_contact((y,x),radius,[(0,0)],verified_box_sensor=True)
        if sensor is not None and hit!=sensor:
            raise ValueError(f"圆盒触发器与 V079 不符 {(x, y)}")
        if production.touches((y,x),radius,(0,0,1,1))!=hit or box_touches_circle((y,x),radius,(0,0,1,1))!=hit:
            raise ValueError(f"正式擦边判定与原生单位盒对照不符 {(x, y)}")
        probes.append(dict(x=x,y=y,hit=hit,sensor_contact=sensor))
    return dict(player_sha256=digest, settings_sha256=TIME_SETTINGS_SHA256, enemy_prefab_radius=radius,
                box_query_polygon_radius=skin, collider_bounds=exact, query_broadphase_bounds=broadphase,
                native_narrowphase=probes, vent_selector_scripts=scripts, vent_source=source,
                instruction_checks={hex(a): v for a, v in calls.items()},
                scope="V079 零旋转单位查询盒和静止敌方根圆。直接执行内建形状初始化、包围盒和距离精测；"
                      "未运行场景的动态树、阵营筛选或整局客户端。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(), indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.write_text(result, encoding="utf-8")
    else:
        print(result, end="")
