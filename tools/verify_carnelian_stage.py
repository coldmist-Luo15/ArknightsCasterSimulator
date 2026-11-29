"""Recheck the V079 root movement gate and Carnelian S3's remaining-time interpolation."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import LIB,DIGEST


def verify():
    image=LIB.read_bytes()
    if hashlib.sha256(image).hexdigest()!=DIGEST:
        raise ValueError("卡涅利安指令核验使用固定 V079 ARM64 库")
    groups={
        "root_prevents_delta_preserves_velocity":{
            0x274a800:"mov w1, #0xd",0x274a808:"bl #0x269c6b0",0x274a814:"mov w0, #1",
            0x274a754:"bl #0x274a78c",0x274a758:"tbnz w0, #0, #0x274a768",0x274a768:"mov w8, wzr",
            0x29303a8:"bl #0x274a6dc",0x29303ac:"tbz w0, #0, #0x2930488",0x2930460:"stp s11, s10, [x19, #0x38]",
            0x29304bc:"ldp s0, s1, [x8]"},
        "precise_buff_polls_before_lifetime_subtraction":{
            0x26da15c:"bl #0x3e38bc8",0x26dab58:"ldrb w2, [x8, #0xa0]",0x26dab64:"bl #0x3e385a4",
            0x3e3855c:"tbz w20, #0, #0x3e38568",0x3e38580:"mov w0, wzr",0x3e38590:"str x0, [x19, #0x18]",
            0x3e38c88:"bl #0x98a6e30",0x3e38c8c:"str x0, [x19, #0x18]",0x3e38d44:"bl #0x98a6d98",
            0x26dfca4:"ldp x9, x2, [x8, #0x190]",0x26dfcd0:"ldp x9, x1, [x8, #0x1b0]",0x26dfcdc:"bl #0x26dccd8",
            0x26dfd40:"bl #0x98a6e30",0x26dfd48:"str x0, [x19, #0x88]",0x26dfd64:"bl #0x98a7bd8"},
        "remaining_ratio_and_reversed_fixed_lerp":{
            0x31403ac:"bl #0x26d8be8",0x31403e4:"bl #0x98a6e30",0x314042c:"bl #0x26d8c60",
            0x3140464:"bl #0x98a6e30",0x3140470:"bl #0x98a6fa4",0x3140494:"bl #0x98a33c0",
            0x31404e0:"cbz w8, #0x3140528",0x314051c:"mov x0, x22",0x3140520:"mov x1, x23",
            0x3140570:"bl #0x98aaa04",0x98aaa54:"sub x8, x21, x20",0x98aaa7c:"add x0, x8, x9, lsr #32"}}
    return dict(native_sha256=DIGEST,sites=check_sites(image,groups,
                {0x2748000:-0x40000,0x26d8000:0,0x3e38000:0x10000,0x98a8000:-0x30000}))


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
