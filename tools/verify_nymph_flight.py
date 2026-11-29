"""Verify V079 stopped-projectile fixed-time callback and stationary-target Nymph S2 impact."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import sqlite3
import struct

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.v079_instructions import check_sites
from tools.verify_mystic_rounding import DIGEST, LIB


def verify():
    raw = LIB.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError("V079程序摘要不符")
    with sqlite3.connect(str(LIB.parents[3]/"native-index/symbols.sqlite")) as db:
        token, = db.execute("select m.token from methods m join types t on t.id=m.type_id join images i on i.id=t.image_id "
            "where i.name='UnityEngine.CoreModule.dll' and t.name='Object' and m.name='op_Inequality'").fetchone()
    assert struct.unpack_from("<Q",raw,0xd32a670-4096+8*((token&0xffffff)-1))[0]==0x9b4115c
    sites = {
        "ranged_cast_end_with_wait_disabled_keeps_flying_projectile": {
            0x2fb6078:"bl #0x2fa3380",0x2fb607c:"ldrb w8, [x19, #0x22c]",
            0x2fb6080:"cbz w8, #0x2fb60b8",0x2fb60c8:"b #0x2fbe3dc"},
        "freeze_at_primary_root_xy_before_fear": {0x2e5c014:"ldr x9, [x8, #0x2a0]",0x2e5c01c:"blr x9",
            0x293b908:"strb w8, [x19, #0x68]",0x293b910:"ldrb w8, [x19, #0x46]",0x293b914:"cbz w8, #0x293b974",
            0x293b984:"bl #0x294834c",0x293b9ac:"bl #0x9b4115c",0x293b9b0:"tbz w0, #0, #0x293b9d8",
            0x293ba48:"bl #0x2b5b284",0x293ba64:"bl #0x2b5b284",0x293ba68:"b #0x293b94c",
            0x293b958:"bl #0x29396c4",0x293b970:"b #0x2948e64",0x2e5ad6c:"ldrb w8, [x19, #0x68]",
            0x2e5ad70:"cbz w8, #0x2e5ad88",0x2e5ad74:"mov w0, wzr",0x2936564:"tbz w20, #0, #0x293659c",
            0x293657c:"stp x0, x1, [x19, #0x120]"},
        "reach_once_and_schedule": {0x2e5b34c:"bl #0x293ba70",0x2e5b350:"tbz w0, #0, #0x2e5b40c",
            0x2e5b3e8:"bl #0x29364a4",0x2e5b3f8:"cbnz w8, #0x2e5b40c",0x2e5b400:"bl #0x2e5b440",
            0x2e5b498:"ldr x1, [x19, #0x110]",0x2e5b4a8:"b #0x2e5b4ac",0x2e5b554:"bl #0x2e5a188",
            0x2e5b5a8:"bl #0x98a6a98",0x2e5b5b8:"bl #0x6609e94"},
        "invoke_fixed_seconds_generic": {0x6609ee4:"bl #0x660a1a0",0x6609f20:"b #0x2688634",
            0x660a210:"bl #0x77555a8",0x660a218:"str x19, [x0, #0x28]!",0x660a224:"str s8, [x21, #0x20]",
            0x77555d8:"ldr w8, [x0, #0x10]",0x77555ec:"ldr s0, [x19, #0x20]",0x77555fc:"bl #0x2695428",
            0x7755608:"str x1, [x0, #0x18]!",0x775561c:"ldr x8, [x19, #0x28]",0x7755638:"blr x9",
            0x2695c00:"fdiv s9, s9, s8",0x2695c54:"cmp w8, w9",0x2695c5c:"b.lt #0x2695cc8"},
        "stop_casts_hit_query": {0x2e5cd7c:"b #0x2948dec",0x2e149d8:"ldrb w8, [x19, #0x92]",
            0x2e149dc:"cbz w8, #0x2e14cac",0x2e14a8c:"bl #0x2a1b548"}}
    return dict(build="CN V079",sha256=DIGEST,prts="https://prts.wiki/index.php?oldid=446578",
                instructions=check_sites(raw,sites,{0x2e58000:0,0x6608000:0x10000,0x2938000:0x10000}),
                timing="first fixed waiter already queued from OBJECTS before COROUTINES")


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output",type=Path)
    args = ap.parse_args()
    data = json.dumps(verify(),indent=2,ensure_ascii=False)+"\n"
    if args.output:
        args.output.write_text(data,encoding="utf-8")
    else:
        print(data)
