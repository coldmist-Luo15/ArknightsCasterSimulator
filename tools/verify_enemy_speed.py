"""Verify the exact V079 moveSpeed annotation, its native range and the movement getter."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.enemy_speed import MIN_MOVE_Q32, move_attribute, movement_cap
from arkengine.fixed import ONE
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def verify():
    root = LIB.parents[3]
    image = LIB.read_bytes()
    meta = (root/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    assert hashlib.sha256(meta).hexdigest()=="cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"

    def read(offset,size):
        return bytes(n^(0x66 if i<4096 or (i-4096)%65536<16384 else 0)
                     for i,n in enumerate(meta[offset:offset+size],offset))

    h = struct.unpack("<68I",read(0,272))
    with sqlite3.connect(root/"native-index/symbols.sqlite") as db:
        field_token,image_id = db.execute(
            "select f.token,t.image_id from fields f join types t on t.id=f.type_id "
            "where t.namespace='Torappu' and t.name='AttributesData' and f.name='moveSpeed'").fetchone()
        im = struct.unpack("<10I",read(h[42]+40*image_id,40))
        ranges = list(struct.iter_unpack("<II",read(h[52]+8*im[8],8*im[9])))
        index = next(i for i,(token,_) in enumerate(ranges) if token==field_token)
        at = h[50]+ranges[index][1]
        blob = read(at,ranges[index+1][1]-ranges[index][1])
        count,ctor = struct.unpack_from("<BI",blob)
        # Two fixed ctor args: enum MoveSpeed (signed compressed 6) and R4 min.
        assert count==1 and blob[5:-4]==bytes.fromhex("02 00 00 55 c0 01 3e 0e 0c 0c")
        min_speed, = struct.unpack("<f",blob[-4:])
        cls,name,token = db.execute("select t.name,m.name,m.token from methods m join types t on m.type_id=t.id "
                                   "where m.id=?",(ctor,)).fetchone()
        assert (cls,name)==("AttributeMetaAttribute",".ctor")
        assert struct.unpack_from("<Q",image,0xccd2db8+8*((token&0xffffff)-1))[0]==0x431a0fc
    assert int(min_speed*ONE)==MIN_MOVE_Q32
    instructions = check_sites(image,{
        "attribute_declaration_and_reset":{0x431a130:"str s8, [x20, #0x18]",0x431a134:"strb w8, [x20, #0x20]",
            0x431a1f0:"ldr s8, [x19, #0x18]",0x431a208:"bl #0x98a6c6c",0x98a6c78:"fcvtzs x9, s0, #0x20",
            0x26986d4:"bl #0x431a1a8",0x26986d8:"ldr x8, [x19, #0x60]",0x26986fc:"stp x0, x1, [x8, #0x20]"},
        "modifiers_then_clamp":{0x269c3e8:"bl #0x98aa008",0x269c3f8:"bl #0x98a6ee4",0x269c404:"bl #0x98a6d98",
            0x269c410:"bl #0x98a6ee4",0x269c420:"bl #0x269d5dc",0x269c430:"bl #0x269d6b0",0x269c444:"bl #0x98aa15c",
            0x269d63c:"ldr x8, [x19, #0x70]",0x269d660:"cbz w10, #0x269d67c",0x269d67c:"ldr x8, [x19, #0x60]",
            0x98aa1ac:"csel x20, x20, x21, gt",0x98aa1d4:"csel x0, x19, x20, lt"},
        "read_attribute_then_multiply":{0x292fc00:"b #0x274d3b4",0x274d460:"mov w1, #6",0x274d468:"bl #0x2698f08",
            0x2698f84:"b #0x269c078",0x274d4a8:"bl #0x97d3094",0x274d4c8:"bl #0x98a6c6c",0x274d4d8:"bl #0x98a6ee4",
            0x274d4e8:"bl #0x98a6a98",0x98a6ae0:"scvtf s0, x19"}
    },{0x4318000:-0x30000,0x2698000:-0x30000,0x98a8000:-0x30000})
    cases=[]
    for base,delta,level in ((1.,-.95,1.),(.8,-1.,.5),(.1,0,2.),(2.,-.75,1.)):
        attr=move_attribute(base,ratio_delta=delta)
        cases.append(dict(base=base,ratio_delta=delta,level_multiplier=level,attribute_q32=attr,
                          movement_cap=movement_cap(attr,level)))
    assert [r["attribute_q32"] for r in cases]==[MIN_MOVE_Q32]*3+[ONE//2]
    return dict(binary_sha256=DIGEST,field_token=hex(field_token),attribute_blob_offset=at,attribute_blob=blob.hex(),
                min_attribute_float32=min_speed,min_q32=MIN_MOVE_Q32,instructions=instructions,cases=cases)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
