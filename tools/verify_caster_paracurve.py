"""Bind the live mount and horizontal reach check to the V079 ParacurveMovement vtable."""
import hashlib
from pathlib import Path
import sqlite3
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify():
    image = LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest() == DIGEST
    base = LIB.parents[3]
    meta = (base/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    assert hashlib.sha256(meta).hexdigest() == "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    def row(fmt, at):
        view = bytes(meta[i] ^ (0x66 if i<4096 or (i-4096)%65536<16384 else 0)
                     for i in range(at,at+struct.calcsize(fmt)))
        return struct.unpack(fmt,view)
    header = row("<68I",0)
    with sqlite3.connect((base/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        offset, = db.execute("select source_offset from types where name='ParacurveMovement'").fetchone()
        typ = row("<17I8H2I",offset)
        for slot,cls,method,address in ((24,"BasicMovement","GetTraceTargetMapPosition",0x293bccc),
                                       (30,"ParacurveMovement","DoCheckReached",0x2e793d8)):
            entry, = row("<I",header[36]+4*(typ[14]+slot))
            assert entry>>29==3 and entry&1
            owner,name,token = db.execute("select t.name,m.name,m.token from types t join methods m "
                                          "on m.type_id=t.id where m.id=?",((entry&0x1fffffff)>>1,)).fetchone()
            assert (owner,name)==(cls,method)
            assert struct.unpack_from("<Q",image,0xccd2db8+8*((token&0xffffff)-1))[0]==address
    assert struct.unpack_from("<f",image,0x9d7e6cc)[0]==struct.unpack("<f",struct.pack("<f",.1))[0]
    return check_sites(image,{
        "volcano_opposite_view_fallback_and_held_horizontal_sign":{
            0x264466c:"blr x9",0x2644670:"cbnz x0, #0x264477c",
            0x2644738:"bl #0x274f774",0x2644748:"bl #0x274f5e8",
            0x2644774:"blr x9",0x26447a8:"b #0x265647c",
            0x2643f70:"ldr w8, [x19, #0x1c]",0x2643f90:"stp w9, w8, [x19, #0x20]",
            0x2644450:"cmp w8, #3",0x2644480:"bl #0x98a36e4",
            0x26444b8:"csinc w0, w19, wzr, eq",
            0x2642f7c:"ldr w8, [x0, #0x24]",0x2642f84:"csinv w0, w8, wzr, eq"},
        "on_tick":{0x2e79348:"bl #0x2e78d10",0x2e79354:"bl #0x29396c4",0x2e79390:"bl #0x293b43c",
                   0x2e793b4:"ldr x9, [x8, #0x320]"},
        "refresh_mount_each_step":{0x2e78de0:"ldr x9, [x8, #0x2c0]",0x2e78de8:"blr x9",
            0x2e78df4:"stp s0, s1, [x19, #0x5c]",0x293bd60:"bl #0x292f790",0x293bd70:"bl #0x292f8b8"},
        "advance_xy":{0x2e78e8c:"fsqrt s13, s0",0x2e78e90:"fmul s0, s1, s8",
            0x2e78e9c:"b.ls #0x2e78ee4",0x2e78ee4:"ldp s9, s10, [x19, #0x5c]",
            0x2e78f24:"fmul s0, s0, s8",0x2e78f30:"fmul s0, s0, s2",0x2e78f38:"fadd s9, s9, s0"},
        "attach_to_target":{0x2e612c8:"bl #0x2939ac4",0x2e61428:"bl #0x29396c4",
            0x2e60a4c:"bl #0x2e60e08",0x2e60a50:"tbz w0, #0, #0x2e60df0",
            0x2e60a98:"ldrb w8, [x19, #0xb4]",0x2e60aa8:"bl #0x293ba70",
            0x2e617cc:"ldrb w8, [x19, #0xc4]",0x2e617fc:"blr x9",0x2e61820:"b #0x293bb2c",
            0x293bc34:"bl #0x29395b8",0x293bc78:"bl #0x98a4ea4"},
        "rotation_post_reach_and_height":{0x293c274:"ldrb w8, [x19, #0x24]",
            0x293c4a4:"ldrb w19, [x19, #0x42]",0x293b5c8:"ldrb w8, [x19, #0x25]",
            0x293b6fc:"ldrb w8, [x19, #0x48]",0x2e5b350:"tbz w0, #0, #0x2e5b40c",
            0x2e5b3dc:"ldrb w2, [x19, #0xe0]",0x2e5b3e8:"bl #0x29364a4",0x2e5b3ec:"ldrb w8, [x19, #0xe1]",
            0x2e77c48:"ldr s9, [x19, #0xb0]",0x2e77da4:"ldr s1, [x19, #0xf0]",
            0x2e77dfc:"stp s2, s0, [x19, #0xdc]"},
        "readback_and_reach":{0x2e79458:"bl #0x293ba70",0x2e79b5c:"ldp s8, s9, [x19, #0x5c]",
            0x2e79b6c:"bl #0x29395b8",0x2e79ba4:"bl #0x98a4dd0",0x98a4de8:"fcmp s0, s1",
            0x98a4dec:"cset w0, ls"}}, {0x2938000:0x10000,0x2e78000:0x30000,0x2e58000:0})


if __name__=="__main__":
    import json
    print(json.dumps(verify(),indent=2))
