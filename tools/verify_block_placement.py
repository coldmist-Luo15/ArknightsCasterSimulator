"""Compare occupied block positions with V079 CalculateBlockOffset using fixture object reads."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM64, UC_HOOK_CODE, UC_MODE_ARM
from unicorn import arm64_const as R

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine import blocking
from arkengine.baked_mount import single
from tools.verify_mystic_rounding import DIGEST, LIB
from tools.v079_instructions import check_sites


def _field_defaults(root):
    metadata=bytearray((root/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes())
    assert hashlib.sha256(metadata).hexdigest()=="cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"
    trans=bytes(i^0x66 for i in range(256))
    metadata[:4096]=metadata[:4096].translate(trans)
    for start in range(4096,len(metadata),65536):
        metadata[start:start+16384]=metadata[start:start+16384].translate(trans)
    h=struct.unpack_from("<68I",metadata)
    with sqlite3.connect(root/"native-index/symbols.sqlite") as db:
        fields=dict(db.execute("select f.id,f.name from fields f join types t on t.id=f.type_id "
                              "where t.name='BlockBalancer' and t.namespace='Torappu.Battle'"))
    values={fields[i]:struct.unpack_from("<f",metadata,h[18]+offset)[0]
            for i,_,offset in struct.iter_unpack("<iii",metadata[h[16]:h[16]+h[17]]) if i in fields}
    assert values==dict(MIN_DIST_BTW_BLOCKEES_SQR=blocking.MIN_BLOCK_SEPARATION_SQUARED,
                        CLOSE_DIST_BTW_BLOCKEERS=blocking.CLOSE_DISTANCE,
                        CLOSE_DIST_BTW_BLOCKEES_SQR=blocking.CLOSE_DISTANCE_SQUARED,
                        MERGE_FACTOR_OF_SEPARATION=blocking.MERGE_FACTOR)
    return values


def _emulate(image,constants,cases):
    cpu=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    for base,size in [(0x100000,0x20000),(0x2b7f000,0x2000),(0x2b5b000,0x1000),(0x2adf000,0x1000),
                      (0x2aff000,0x1000),(0x9d7e000,0x9000),(0xca94000,0x4000),(0xcab5000,0x1000),
                      (0xcb8c000,0x1000),(0xcb9c000,0x1000),(0xcb10000,0x1000),
                      (0xcbcc000,0x1000),(0xcae0000,0x1000),(0xd34f000,0x4000)]:
        cpu.mem_map(base,size)
        if 0x2000000<=base<0xa000000:
            cpu.mem_write(base,image[base:base+size])
    for address in (0xca95678,0xcb8c7b0,0xcab5828,0xcb9ca88,0xcb10d68,0xcbccb98,0xcae0240):
        cpu.mem_write(address,struct.pack("<Q",0x101000))
    cpu.mem_write(0x101000,struct.pack("<Q",0x102000))
    cpu.mem_write(0x1020b8,struct.pack("<Q",0x103000))
    cpu.mem_write(0x1020e0,struct.pack("<I",1))
    cpu.mem_write(0x10211c,struct.pack("<I",0x5e))  # dispatch Character minBlockDist
    for address in (0x104000,0x104100):
        cpu.mem_write(address,struct.pack("<Q",0x102000))
    for address in (0xd352c9b,0xd34f4b1,0xd34f2b5):
        cpu.mem_write(address,bytes([1]))
    # This protected float literal is also present in the same build's typed field defaults.
    cpu.mem_write(0x9d81c88,struct.pack("<f",constants["CLOSE_DIST_BTW_BLOCKEERS"]))
    read,write=cpu.reg_read,cpu.reg_write
    bits=lambda n:struct.unpack("<I",struct.pack("<f",n))[0]
    def world_io(_,pc,size,data):
        if pc in (0x2b5b284,0x2aff220):
            row,col=positions[read(R.UC_ARM64_REG_X0)]
            write(R.UC_ARM64_REG_S0,bits(col))
            write(R.UC_ARM64_REG_S1,bits(row))
            write(R.UC_ARM64_REG_PC,read(R.UC_ARM64_REG_LR))
        elif pc==0x2adf0b8:
            write(R.UC_ARM64_REG_S0,bits(.5))
            write(R.UC_ARM64_REG_PC,read(R.UC_ARM64_REG_LR))
        elif pc in (0x2b7f978,0x2b7fafc):
            write(R.UC_ARM64_REG_X0,len(peers))
            write(R.UC_ARM64_REG_PC,0x2b7f9e4 if pc==0x2b7f978 else 0x2b7fb68)
        else:
            index=read(R.UC_ARM64_REG_W21 if pc==0x2b7f9ec else R.UC_ARM64_REG_W23)
            write(R.UC_ARM64_REG_X0,0x108000+8*index)
            write(R.UC_ARM64_REG_PC,{0x2b7f9ec:0x2b7fa5c,0x2b7fb70:0x2b7fbe0,0x2b7fc08:0x2b7fd14}[pc])
    for pc in (0x2b5b284,0x2aff220,0x2adf0b8,0x2b7f978,0x2b7fafc,0x2b7f9ec,0x2b7fb70,0x2b7fc08):
        cpu.hook_add(UC_HOOK_CODE,world_io,begin=pc,end=pc)
    rows=[]
    for blocker,enemy,peers in cases:
        positions={0x104000:enemy,0x104100:blocker,**{0x108000+8*i:p for i,p in enumerate(peers)}}
        for reg,value in [(R.UC_ARM64_REG_X0,0x105000),(R.UC_ARM64_REG_X1,0x104000),
                          (R.UC_ARM64_REG_X2,0x104100),(R.UC_ARM64_REG_SP,0x11f000),
                          (R.UC_ARM64_REG_LR,0x110000)]:
            write(reg,value)
        cpu.emu_start(0x2b7f6fc,0x110000,count=100000)
        assert read(R.UC_ARM64_REG_PC)==0x110000
        offsets=[struct.unpack("<f",struct.pack("<I",read(reg)))[0] for reg in (R.UC_ARM64_REG_S1,R.UC_ARM64_REG_S0)]
        position=tuple(single(single(x)+y) for x,y in zip(blocker,offsets))
        assert position==blocking.character_block_destination(blocker,enemy,peers),(blocker,enemy,peers,position)
        rows.append(dict(blocker=blocker,enemy=enemy,already_blocked=peers,settled=position))
    return rows


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    fields=_field_defaults(LIB.parents[3])
    instructions=check_sites(image,{
        "choose_and_register":{0x2adf124:"fmov s0, #0.50000000",0x2b34b74:"bl #0x2b7f6fc",
            0x2b7f8a8:"bl #0x2b8012c",0x2b7fa64:"bl #0x2aff220",0x2b7fa7c:"fcmp s0, s12",
            0x2b7fc60:"fcmp s8, s0",0x2b7fae8:"ldr s0, [x8, #0xc88]",0x2b7faec:"mov w8, #0x42480000",
            0x2b7fe84:"fneg s1, s8",0x2b7ff74:"fmul v8.2s, v0.2s, v1.2s",0x2b7ffb0:"fadd v4.2s, v0.2s, v8.2s",
            0x2b03aec:"fadd s0, s9, s0",0x2aff348:"ldr s0, [x19, #0x408]"},
        "interpolate_before_objects":{0x2b03cf8:"bl #0x266a444",0x2b03d64:"ldr s0, [x8, #0x6b4]",
            0x2b03da8:"bl #0x2688d98",0x3a11960:"str x0, [x19, #0x38]",0x3a11cf4:"bl #0x3a11da0",
            0x3a11f38:"bl #0x98a7bcc",0x98a7bd0:"cset w0, ge",0x3a12218:"ldr x1, [x0, #0x28]",
            0x3a12000:"bl #0x98a6fa4",0x3a12454:"fsub v3.2s, v9.2s, v8.2s",
            0x3a12468:"fmul v0.2s, v3.2s, v0.s[0]",0x3a1246c:"fadd v0.2s, v8.2s, v0.2s",
            0x2b1236c:"b #0x2b5b464",0x267e150:"bl #0x3a11c5c",0x267e270:"bl #0x29328c0"}
    },{})
    assert int(struct.unpack_from("<f",image,0x9d7e6b4)[0]*blocking.ONE)==blocking.BLOCK_TWEEN_DURATION
    cases=[((0,0),(.25,0),[]),((2,3),(2,3),[]),((0,0),(.6,0),[(0,.5)]),
           ((0,0),(0,.45),[(0,.5)]),((2.,3.),(2.2,3.1),[(2.45,3.22),(2.3,3.44),(1.5,3.)]),
           ((2.,3.),(1.88,2.93),[(1.56,2.76),(1.66,2.68)])]
    return dict(binary_sha256=DIGEST,metadata_constants=fields,instructions=instructions,
                native_comparisons=_emulate(image,fields,cases))


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
