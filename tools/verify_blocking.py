"""Recheck V079 ordinary block admission, distance weights, registration, and release."""
import hashlib
import json
from pathlib import Path
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn import arm64_const as regs

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.blocking import DEFAULT_RADIUS_SQUARED, block_distance_squared
from tools.verify_mystic_rounding import LIB, DIGEST
from tools.v079_instructions import check_sites


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    walk,fly=struct.unpack_from("<ff",image,0x9d84d60)
    assert DEFAULT_RADIUS_SQUARED=={"WALK":walk,"FLY":fly}
    groups=check_sites(image,{
        "character_radius":{0x2adedbc:"bl #0x2b35650",0x2adedd8:"fmul s0, s8, s0",0x2adede8:"cmp w0, #1",
            0x2adedf4:"add x9, x9, #0xd60",0x2adedf8:"ldr s0, [x9, w8, uxtw #2]",
            0x2b334c0:"b.ne #0x2b33504",0x2b33530:"mov w1, #0x25",0x2b33858:"fmul s8, s0, s1"},
        "measure_centres":{0x2b03348:"bl #0x2aea0ac",0x2aea148:"bl #0x2b5b284",0x2aea15c:"bl #0x2b5b284",
            0x2aea168:"fsub s0, s9, s0",0x2aea16c:"fsub s1, s10, s1",0x2aea170:"fmul s0, s0, s0",
            0x2aea178:"fmul s1, s1, s1",0x2aea17c:"fadd s9, s0, s1",0x2aea194:"ldr x9, [x8, #0xf30]",
            0x2aea1a4:"fcmp s9, s0",0x2aea1b8:"cset w0, ls"},
        "eligibility":{0x2b034a8:"ldr x9, [x8, #0x3c0]",0x2b034d0:"ldr x9, [x8, #0xa90]",
            0x2b034e8:"bl #0x274e6d0",0x2b034f8:"bl #0x2b0352c",0x2b03514:"b #0x2b03768",
            0x2b03664:"cmp w20, w0",0x2b03874:"b #0x2b24f10",0x2b25260:"mov w25, #1",
            0x2b35400:"cbz w8, #0x2b35448",0x2b35458:"bl #0x2adeb14",0x2adeb80:"mov w0, #2",
            0x2b35460:"bics wzr, w8, w0",0x2b34ee0:"bl #0x2afe6d8",
            0x2b34ee4:"add w8, w0, w20",0x2b34ef0:"cset w0, le"},
        "poll_and_rank":{0x2b35868:"mov w1, #3",0x2b3586c:"mov w2, wzr",0x2b3416c:"bl #0x3e38188",
            0x2b34180:"bl #0x3e38224",0x2b34654:"bl #0x2b996dc",0x2b34688:"bl #0x2a554ac",
            0x2b353b0:"bl #0x98a6c6c",0x2a556e8:"bl #0x7eeec84",0x2a557d8:"b.gt #0x2a55884",
            0x7eeed5c:"bl #0x84c1d0c",0x7eeed64:"b.le #0x7eeedf4",0x84c25b8:"str x20, [x8]",
            0x2a60868:"ldr x9, [x9, #0x68]",0x2a6086c:"str x9, [x8, #0x10]",
            0x98a9d20:"mov x1, #0x3e800000000",0x98a9d34:"bl #0x98a6fa4",0x98a9d44:"str x0, [x9, #0x68]",
            0x84c23a8:"bl #0x98a6fa4",0x84c23cc:"bl #0x98aa510",0x98aa554:"and x0, x19, #0xffffffff00000000",
            0x84c24f0:"bl #0x98a7454",0x84c2510:"blr x8",0x275e708:"ldr w1, [x19, #0x18]",
            0x275e714:"bl #0x9101520",0x9101528:"b.hs #0x9101534"},
        "register_and_release":{0x2b346fc:"bl #0x2b34a04",0x2b34b74:"bl #0x2b7f6fc",
            0x2b34c10:"bl #0x2b038f8",0x2b039a4:"bl #0x2b03240",0x2b03a40:"bl #0x2759280",
            0x2b03a58:"bl #0x2706cb0",0x2b03af8:"bl #0x2b03b88",0x2b34c4c:"bl #0x2b33b08",
            0x2b05bcc:"bl #0x2b0c91c"}
    },{0x2ae8000:0x50000,0x98a8000:-0x30000})
    # Run the actual FP32 distance and inclusive compare instructions on boundary inputs.
    cpu=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    page=0x2aea000
    cpu.mem_map(page,4096)
    cpu.mem_write(page,bytes(b^0x18 for b in image[page+0x50000:page+0x51000]))
    bits=lambda x:struct.unpack("<I",struct.pack("<f",x))[0]
    cases=[]
    for xy,radius in [((.707099974155426,0),walk),((.5,.5),walk),((.25,.25),walk),
                      ((.8944000005722046,0),fly)]:
        for reg,value in [(regs.UC_ARM64_REG_S0,0),(regs.UC_ARM64_REG_S1,0),
                          (regs.UC_ARM64_REG_S9,xy[0]),(regs.UC_ARM64_REG_S10,xy[1])]:
            cpu.reg_write(reg,bits(value))
        cpu.emu_start(0x2aea168,0x2aea174)
        cpu.emu_start(0x2aea178,0x2aea180)
        expected=block_distance_squared((0,0),xy)
        assert cpu.reg_read(regs.UC_ARM64_REG_S9)==bits(expected)
        cpu.reg_write(regs.UC_ARM64_REG_S0,bits(radius))
        cpu.emu_start(0x2aea1a4,0x2aea1a8)
        cpu.emu_start(0x2aea1b8,0x2aea1bc)
        passed=bool(cpu.reg_read(regs.UC_ARM64_REG_W0))
        assert passed==(expected<=radius)
        cases.append(dict(position=xy,radius_squared=radius,distance_squared=expected,in_range=passed))
    return dict(binary_sha256=DIGEST,default_radius_squared=DEFAULT_RADIUS_SQUARED,cases=cases,instructions=groups)


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
