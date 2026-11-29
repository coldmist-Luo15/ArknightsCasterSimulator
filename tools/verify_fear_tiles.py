"""Verify V079 fear_buff's tile filter, random draws and temporary route cost."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.opening_scene import PinnedTables
from tools.verify_mystic_rounding import DIGEST,LIB
from tools.v079_instructions import check_sites


def verify():
    image=LIB.read_bytes()
    root=LIB.parents[3]
    metadata=(root/"extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    md_hash=hashlib.sha256(metadata).hexdigest()
    if hashlib.sha256(image).hexdigest()!=DIGEST or md_hash!="cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0":
        raise ValueError("V079 原生文件或元数据版本不符")
    def meta(fmt,address):
        data=bytes(metadata[p]^(0x66 if p<4096 or (p-4096)%65536<16384 else 0)
                   for p in range(address,address+struct.calcsize(fmt)))
        return struct.unpack(fmt,data)
    def ptr(address):
        return struct.unpack_from("<Q",image,address-0x1000)[0]
    header=meta("<68I",0)
    literals={}
    for address,key in ((0xcb7c988,"tile_end"),(0xcae2030,"range_radius"),(0xca8f7e0,"max_degree")):
        index=(ptr(ptr(address))>>1)&0xfffffff
        length,offset=meta("<II",header[2]+index*8)
        literal,=meta(f"<{length}s",header[4]+offset)
        assert literal.decode()==key
        literals[hex(address)]=key
    hole_index=(ptr(ptr(0xcb01870))>>1)&0xfffffff
    hole_type=ptr(ptr(ptr(0xc898c88)+8*hole_index))
    methods={}
    with sqlite3.connect((root/"native-index/symbols.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        assert db.execute("select name from types where id=?",(hole_type,)).fetchone()==("HoleTile",)
        for mid,va in {102687:0x32b6898,75393:0x2a2e334,75399:0x2a31c8c,71522:0x2907410,
                78212:0x2b23fa8,78213:0x2b240a0,78214:0x2b15c74,78215:0x2b24178,78216:0x2b2448c,
                78217:0x2b247b8,71520:0x29071d0,71504:0x2906628,71505:0x2906644,71479:0x2903fdc,
                71532:0x2906d2c,71832:0x291534c,71833:0x291a490,71125:0x28eb33c,71222:0x28f623c,
                72119:0x292acf4,22846:0x3afcb64,22841:0x3afc9d0,84094:0x2cf9ba0}.items():
            name,token,offset=db.execute("select t.name||'.'||m.name,m.token,m.source_offset from methods m "
                "join types t on t.id=m.type_id where m.id=? and t.image_id=0",(mid,)).fetchone()
            assert meta("<6I4H",offset)[5]==token and ptr(0xccd3db8+8*((token&0xffffff)-1))==va
            methods[mid]=dict(name=name,va=hex(va),token=hex(token))
    sites={
        "geometry_and_native_collection_order":{
            0x32b6b04:"tbnz w0, #0, #0x32b6e44",0x32b6b10:"bl #0x2b5b284",0x32b6b30:"bl #0x2b5b284",
            0x32b6b68:"bl #0x431f1ac",0x32b6b88:"bl #0x431f1ac",0x32b6be0:"bl #0x2a2e334",
            0x2a2e444:"mov w1, w24",0x2a2e448:"mov w2, w22",0x2a2e454:"bl #0x4122e3c",
            0x2a2e47c:"bl #0x2b5b284",0x2a2e4c8:"fsqrt s11, s0",0x2a2e4e0:"bl #0x9899888",
            0x2a2e594:"add w24, w24, #1",0x2a2e5ac:"add w22, w22, #1",
            0x9899890:"fadd s1, s1, s2",0x9899894:"fcmp s1, s0",0x9899898:"cset w0, ge",
            0x32b6cac:"fsub s9, s9, s11",0x32b6cb0:"fsub s10, s10, s12",0x32b6d40:"bl #0x2a31c8c",
            0x2a31d24:"bl #0x98a53fc",0x2a31d44:"bl #0x98a6c6c",0x2a31d64:"b #0x98a2800",
            0x98a54f4:"mov w8, #0x42b40000",0x98a5570:"fsqrt s1, s1",0x98a5594:"fdiv s0, s0, s1",
            0x98a55b8:"bl #0x1de51d0",0x98a55c8:"fmul s0, s0, s1",0x98a6c78:"fcvtzs x9, s0, #0x20"},
        "original_cursor_and_end_or_hole_filter":{
            0x32b6d74:"bl #0x28f9850",0x32b6da8:"bl #0x2907410",0x2907480:"b #0x28fc994",
            0x32b6dc8:"bl #0x2918280",0x2918308:"b #0x8f25ca8",0x32b6ca4:"ldr x28, [x28, #0x870]",
            0x32b6e38:"cmp x8, x1",0x32b6e40:"b #0x32b6dd0",0x32b6ddc:"bl #0x7519a38",
            0x32b6de0:"subs w22, w22, #1",0x32b6e60:"bl #0x2b23fa8"},
        "ordinary_map_random_is_independent":{
            0x28f656c:"bl #0x292a480",0x28f6574:"str x20, [x0, #0xb0]!",0x28eb418:"ldr w26, [x20, #0xa8]",
            0x28eb424:"tbnz w26, #0x1f, #0x28eb458",0x28eb450:"bl #0x292a660",0x28eb47c:"bl #0x292a5e8",
            0x292a644:"bl #0x98d83f8",0x98d8484:"sub w8, w19, #1",0x98d848c:"b.hi #0x98d84f8",
            0x98d8514:"bl #0x96d17f4",0x96d1800:"bl #0x913144c",0x96d1810:"b #0x96d1814",
            0x292a6d4:"bl #0x98d85fc",0x98d8728:"bl #0x96d1814",
            0x28eb5f4:"bl #0x2cf9ba0",0x2cf9bec:"cbz x0, #0x2cf9c10",0x2cf9c1c:"ret",
            0x2b24310:"bl #0x28eb100",0x2b24344:"fmov s2, #0.25000000",0x2b24350:"ldp s0, s1, [x9, #8]",
            0x2b2437c:"bl #0x292acf4",0x2b24418:"stp s0, s1, [x21, #0x20]",
            0x3afcbc0:"bl #0x3afc9d0",0x3afcbd4:"bl #0x3afc9d0",0x3afca24:"bl #0x3afc938",
            0x3afca34:"fmul s0, s1, s0",0x3afca38:"fadd s0, s0, s8"},
        "tile_draw_mutable_list_and_route_gate":{
            0x2b24254:"bl #0x28fafc0",0x2b24278:"bl #0x2b56b7c",0x2b2427c:"stur x0, [x19, #0x14]",
            0x2b2454c:"fmov s8, #5.00000000",0x2b2457c:"bl #0x266d908",0x2b245d0:"bl #0x292aa14",
            0x2b246c0:"bl #0x75173a0",0x2b246d8:"stur x0, [x20, #0x1c]",0x2b246f0:"str x0, [x8, #0x18]",
            0x2b246fc:"bl #0x2b247b8",0x2b24730:"bl #0x29071d0",0x2b24744:"bl #0x2906628",
            0x2b24748:"fcmp s0, s8",0x2b2474c:"b.ls #0x2b24790",0x2b24778:"bl #0x7519a38",
            0x2b15dfc:"bl #0x2b56b7c",0x2b15e1c:"str x0, [x8, #0x18]",0x2b15e20:"stur x0, [x20, #0x1c]",
            0x2b15e2c:"bl #0x2b247b8",0x2b15ea4:"bl #0x28fafdc",0x2b15f38:"bl #0x28f9d10"},
        "dist_to_final_uses_weighted_tiles":{
            0x2906634:"ldur x1, [x8, #0x14]",0x29066f0:"ldr s0, [x8, #0x48]",0x29066f4:"scvtf s0, s0",
            0x2904250:"str wzr, [x8, #0x44]",0x290443c:"mov w24, #1",0x2904464:"bl #0x291a490",
            0x29044b8:"add w8, w8, w24",0x29044c8:"add w8, w8, w24",0x29044d4:"stur w8, [x9, #-8]",
            0x29153a4:"ldrb w8, [x19, #0x98]",0x29153b0:"mov w8, #0x3e8",0x29153b4:"csinc w0, w8, wzr, ne",
            0x2906d84:"mov w21, wzr",0x2906dfc:"ldr w9, [x8, #0x44]",0x2906e00:"add w9, w9, w21",
            0x2906e04:"str w9, [x8, #0x48]"}}
    instructions=check_sites(image,sites,{0x9898000:-0x30000,0x98d8000:0,0x2918000:-0x30000,0x28e8000:0x50000,
                                        0x2928000:-0x30000,0x2cf8000:0x30000})
    angles={hex(a):struct.unpack_from("<f",image,a)[0] for a in (0x9d7fc84,0x9d7e49c,0x9d7e4a8)}
    assert list(angles.values())==[1.0000000036274937e-15,9.999999747378752e-06,57.295780181884766]
    buff=PinnedTables().read("battle/buff_template_data.json")["fear_buff"]["eventToActions"]
    start,=buff["ON_BUFF_START"]
    finish,=buff["ON_BUFF_FINISH"]
    assert start=={"$type":"Torappu.Battle.Action.Nodes+AddFearTargetTiles, Assembly-CSharp","_sourceType":"BUFF_SOURCE",
                   "_targetType":"BUFF_OWNER","_rangeRadius":10.0,"_maxDegree":45.0}
    assert finish["$type"].split("+")[1].split(",")[0]=="RemoveFearTargetTiles"
    return dict(library_sha256=DIGEST,metadata_sha256=md_hash,buff_actions=buff,methods=methods,
                instructions=instructions,string_literals=literals,float_constants=angles,hole_type_definition=hole_type)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    destination=parser.parse_args().output
    rendered=json.dumps(verify(),ensure_ascii=False,indent=2)+"\n"
    if destination:
        destination.write_text(rendered,encoding="utf8")
    else:
        print(rendered,end="")
