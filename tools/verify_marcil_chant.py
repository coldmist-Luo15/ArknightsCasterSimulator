"""Verify the V079 chant call graph, virtual dispatch and ARM64 timer's actual last tick."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from unicorn import arm64_const as reg
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from tools.v079_instructions import check_sites
from tools.verify_caster_special_start import INDEX, META, INDEX_SHA, META_SHA
from tools.verify_mystic_rounding import LIB, DIGEST
from tools.verify_wang_queues import NativeCheck


SITES = {
    "deck_companion_count_then_grant": {
        0x29fc134:"bl #0x271cfe8", 0x29fc164:"bl #0x271cfe8", 0x29fc18c:"bl #0x2738714",
        0x29fc198:"add w21, w21, w8", 0x29fc1ac:"cmp w21, w8", 0x29fc1b0:"cset w8, ge",
        0x29fc1b4:"strb w8, [x19, #0x38]", 0x29fc208:"csel x8, x10, x8, eq",
        0x29fc230:"cbz w8, #0x29fc270", 0x29fc240:"bl #0x2738714", 0x29fc244:"tbz w0, #0, #0x29fc270",
        0x273884c:"bl #0x2b7bf94", 0x273887c:"bl #0x2b6fd44"},
    "born_gate_and_auto_order": {0x2af2d1c:"b #0x2ae0408",0x2ae052c:"ldrb w8, [x19, #0x2d3]",
        0x2ae0544:"fcsel s8, s0, s1, eq",0x2ae0598:"str x0, [x21]",0x2af2e90:"bl #0x98a6e30",
        0x2af2eb4:"bl #0x98a7bd8",0x2af2ed0:"b #0x2af2eec",0x2af3000:"b #0x82b2558",
        0x2aeaf90:"bl #0x2b52eac",0x2b52f34:"bl #0x275ce70",0x275cf3c:"bl #0x45f975c",
        0x2aeb208:"b #0x29d7cf4",0x29e5888:"bl #0x29d3ca4",0x29e58e4:"cmp w8, #2",
        0x29e5930:"ldr x9, [x8, #0x440]",0x29e5974:"ldr x3, [x8, #0x4a0]",
        0x29e5498:"ldrb w8, [x19, #0x12a]",0x29e549c:"cbnz w8, #0x29e54c4",0x29e54b4:"bl #0x2ae0e54",
        0x29e54bc:"mov w0, wzr",0x29e54d8:"bl #0x2ae2788"},
    "enter_or_stop_extra": {0x29e541c:"bl #0x29d5580",0x29e542c:"bl #0x29d7904",0x29e543c:"bl #0x29d8ff0",
        0x2af7278:"b #0x29d92bc",0x29d94b4:"bl #0x29d76c4",0x29d94ec:"ldr x9, [x8, #0x290]",
        0x29d94f4:"blr x9",0x29d9548:"bl #0x2688634"},
    "blackboard_and_two_timers": {0x2db7794:"bl #0x431f1ac",0x2db7798:"str s0, [x19, #0x7c]",
        0x2db77b0:"bl #0x431f1ac",0x2db77b8:"fadd s1, s0, s1",0x2db77bc:"stp s0, s1, [x19, #0x80]",
        0x2db92ac:"bl #0x3e38450",0x2db92b4:"str x20, [x0, #0x88]!",0x2db92dc:"bl #0x3e38450",
        0x2db92e4:"str x20, [x0, #0x90]!",0x2db94c8:"bl #0x2db8750",0x2db94ec:"bl #0x98a6c6c",
        0x2db9504:"bl #0x3e385a4",0x2db9530:"bl #0x3e38810"},
    "phases_and_control": {0x2db7628:"b #0x29d4304",0x2db7694:"bl #0x3e38244",0x2db769c:"ldrb w8, [x19, #0x38]",
        0x2db76b0:"bl #0x3e38244",0x2db76b8:"ldrb w8, [x19, #0x39]",0x2db7910:"bl #0x2db75b4",
        0x2db7958:"ldp x9, x2, [x8, #0x190]",0x2db7968:"bl #0x2db7aa0",0x2db7980:"bl #0x3e38810",
        0x2db79bc:"bl #0x3e385a4",0x2db7a10:"b #0x2ae2888",0x2db7a54:"ldp x9, x2, [x8, #0x190]",
        0x2db7a6c:"bl #0x3e38810",0x2db7a84:"b #0x2db7e38",0x2af7598:"bl #0x29d8e80",
        0x29d8f8c:"bl #0x29d5580",0x29d8fc4:"ldr x2, [x8, #0x2e0]",0x2db8d6c:"bl #0x2db8c88",
        0x2db8d74:"bl #0x2db81b0",0x2db8d84:"b #0x2db8b28"},
    "animation_and_commit": {0x2db9560:"bl #0x2db77d4",0x2db95dc:"ldr x9, [x8, #0x7d0]",
        0x2db97e0:"fadd s2, s9, s0",0x2db97e4:"fcmp s1, s2",0x2db97fc:"fsub s1, s1, s9",
        0x2db9800:"fsub s8, s1, s0",0x2db9834:"ldr x9, [x8, #0x2c0]",0x2db9894:"ldr x9, [x8, #0x2c0]",
        0x2db9688:"ldr x9, [x8, #0x2c0]",0x2db99e0:"bl #0x2db8674",0x2db9a98:"bl #0x2695428",
        0x2695bd0:"bl #0x26746b8",0x2695c00:"fdiv s9, s9, s8",0x2695c84:"tst x8, #1",
        0x2695c88:"fcsel d0, d0, d1, eq",0x2695cc0:"csinc w8, w8, wzr, gt",
        0x2db96d8:"bl #0x2db7aa0",0x2db96f4:"bl #0x2db7e38",0x2db9720:"bl #0x2db8c88",
        0x2db9738:"bl #0x29d8ff0",0x29d905c:"blr x9",0x2af7848:"bl #0x2af75f8",0x2af7780:"bl #0x29d0088",
        0x2db5d2c:"bl #0x29dba7c",0x2db5df0:"bl #0x2750930"},
    "regular_timer_cutoff": {0x3e38940:"bl #0x98a6e30",0x3e38964:"bl #0x98a7bd8",
        0x98a7bd8:"cmp x0, x1",0x98a7bdc:"cset w0, le",0x3e38990:"str x0, [x19, #0x18]"},
    "ordinary_splash_resamples_input_point": {
        0x26347e4:"ldr x9, [x8, #0x700]",0x2634848:"ldr x9, [x8, #0x700]",
        0x26321a0:"tbz w21, #0, #0x26321fc",0x26321bc:"bl #0x2b5b284",
        0x26321f4:"str q0, [x23]",0x2632208:"ldp s9, s8, [x19, #0xe0]",
        0x2632528:"bl #0x2a63784"},
    "ability_finish_then_recovery_modifier_refresh": {
        0x327f620:"ldrb w9, [x19, #0x21]",0x327f640:"ldr x9, [x8, #0x3f0]",
        0x262cebc:"bl #0x2629774",0x26297f0:"ldr x2, [x8, #0x3a0]",
        0x327fa54:"bl #0x2ff38f0",0x2ff398c:"str s0, [x19, #0x178]",
        0x2ff6b58:"ldr x21, [x19, #0x120]",0x2ff6b78:"ldr x1, [x19, #0x130]",
        0x2ff6b90:"bl #0x98a6e30",0x275cf54:"bl #0x26f3b70",0x275cfac:"bl #0x275d094",
        0x2aeb208:"b #0x29d7cf4",0x29d3d5c:"ldr x9, [x8, #0x620]",0x29d3d64:"blr x9",
        0x29d9c6c:"ldr x9, [x8, #0x2e0]",0x29d9c88:"b #0x29d704c",
        0x29d7118:"b #0x269adbc"},
    "owner_finish_writes_back_before_finishing_chant_buffs": {
        0x2ae2cdc:"ldr x9, [x8, #0x890]", 0x2ae6f60:"b #0x27577a4",
        0x2757854:"bl #0x45f9750", 0x2757888:"blr x9", 0x2aec744:"blr x9",
        0x2aec754:"bl #0x2b51ae0", 0x2b51b6c:"bl #0x2759578",
        0x27597d8:"bl #0x26f7454", 0x26f7650:"bl #0x26e06c8", 0x26f76ec:"bl #0x26e8ae4",
        0x27597f0:"bl #0x26f4304", 0x26f4ad4:"bl #0x26dfa20",
        0x2db8278:"bl #0x2750e9c", 0x2750f34:"b #0x26e9c0c", 0x26e9da8:"bl #0x26e9b40",
        0x26e9be8:"bl #0x26dce74", 0x26dcf0c:"strb w8, [x19, #0x1fa]",
        0x3274618:"ldr x2, [x8, #0x3c0]", 0x2747d68:"bl #0x45f9108",
    },
}
SLICES = {0x29d8000:0, 0x2db8000:0x10000, 0x3e38000:0x10000, 0x2ae8000:0x50000, 0x2738000:0x10000,
          0x2628000:-0x30000, 0x2758000:0, 0x26e8000:0x50000}


def verify():
    image, meta = LIB.read_bytes(), META.read_bytes()
    if any(hashlib.sha256(blob).hexdigest()!=digest for blob,digest in
           ((image,DIGEST),(meta,META_SHA),(INDEX.read_bytes(),INDEX_SHA))):
        raise ValueError("原生代码或索引未通过国服 V079 哈希核对")
    def metarow(fmt, offset):
        return struct.unpack(fmt,bytes(meta[n]^(0x66 if n<4096 or (n-4096)%65536<16384 else 0)
                                       for n in range(offset,offset+struct.calcsize(fmt))))
    header = metarow("<68I",0)
    slots = {}
    with sqlite3.connect(INDEX.as_uri()+"?mode=ro",uri=True) as db:
        for tid,expect in {1447:{0x190:0x3e388e4}, 11065:{0x2e0:0x29cfa00,0x620:0x29d9bd0},
                           13293:{0x3a0:0x26291d8,0x3f0:0x262ce58},
                           12527:{0x290:0x2db82a0,0x2c0:0x2db843c,0x2e0:0x2db8d10}}.items():
            typ, off = db.execute("select name,source_offset from types where id=?",(tid,)).fetchone()
            layout = metarow("<17I8H2I",off)
            for slot, address in expect.items():
                index = (slot-0x140)//16
                word, = metarow("<I",header[36]+4*(layout[14]+index))
                mid = (word & 0x1fffffff)>>1
                method, token = db.execute("select name,token from methods where id=?",(mid,)).fetchone()
                ptr, = struct.unpack_from("<Q",image,0xccd2db8+8*((token&0xffffff)-1))
                if word != 0x60000001+mid*2 or index>=layout[22] or ptr!=address:
                    raise ValueError(f"{typ} 虚表方法不符 {slot:#x}")
                slots[f"{typ}.{method}"] = dict(slot=hex(slot),address=hex(ptr),token=hex(token))
    instructions = check_sites(image,SITES,SLICES)
    vm = NativeCheck(None)
    vm.write(0x3e38000,bytes(v^0x18 for v in image[0x3e48000:0x3e49000]))
    for page in (0x98a6000,0x98a7000):
        vm.write(page,image[page:page+4096])
    vm.write(0xd360000,bytes([1])*4096)
    vm.q(0xcaf1350,0x220000)
    vm.q(0x220000,0x221000)
    vm.q(0x2210e0,1)
    vm.q(0x2210b8,0x221400)
    step = int(PinnedTables().fixed_timestep()*ONE)
    timer, stop = 0x230000, 0x100000
    result = {}
    for duration in (1.5,5,10,11):
        remaining = int(duration*ONE)
        vm.q(timer+0x18,remaining)
        ticks = 0
        while remaining>0:
            vm.cpu.reg_write(reg.UC_ARM64_REG_SP,0x2ff000)
            vm.cpu.reg_write(reg.UC_ARM64_REG_LR,stop)
            vm.put(0,timer)
            vm.put(1,step)
            vm.cpu.emu_start(0x3e388e4,stop,count=250)
            remaining=max(0,remaining-step)
            ticks+=1
            raw, = struct.unpack("<q",vm.cpu.mem_read(timer+0x18,8))
            if vm.cpu.reg_read(reg.UC_ARM64_REG_PC)!=stop or bool(vm.get(0))!=(remaining==0) or raw!=remaining:
                raise ValueError("客户端普通阶段计时器与模型不同")
        result[str(duration)] = ticks
    return dict(build="CN V079 2.7.91",binary_sha256=DIGEST,virtual=slots,sites=instructions,
                step_q32=step,arm64_periodic_timer_expiry_ticks=result)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    report = json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if args.output:
        args.output.write_text(report,encoding="utf8")
    else:
        print(report,end="")
