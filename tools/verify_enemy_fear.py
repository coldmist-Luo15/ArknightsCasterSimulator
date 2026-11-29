"""Check CN V079 ordinary fear, independent cursors and movement priority."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from arkengine.opening_scene import PinnedTables
from tools.verify_caster_special_start import INDEX, INDEX_SHA, META, META_SHA
from tools.verify_mystic_rounding import LIB, DIGEST
from tools.v079_instructions import check_sites


SITES={
    ("Entity.get_isFeared",0x274e2f8):{0x274e36c:"mov w1, #0x21",0x274e374:"bl #0x269c6b0",
        0x274e39c:"mov w1, #0x2a",0x274e3a8:"b #0x269c6b0"},
    ("Entity.get_isBlockFree",0x274e6d0):{0x274e744:"mov w1, #3",0x274e760:"mov w1, #0x21",
        0x274e76c:"tbnz w0, #0, #0x274e78c",0x274e77c:"mov w1, #0x29",0x274e78c:"mov w0, #1"},
    ("Enemy.CheckBlockableWithoutCheckRange",0x2b03410):{0x2b034e8:"bl #0x274e6d0",0x2b034ec:"tbnz w0, #0, #0x2b03518"},
    ("Enemy.OnTick",0x2b1025c):{0x2b10324:"bl #0x2b52eac",0x2b10374:"bl #0x274e6d0",
        0x2b10380:"bl #0x2b0c91c",0x2b103dc:"bl #0x2b354fc",0x2b10444:"mov w1, wzr",
        0x2b10448:"bl #0x2b0d3c0",0x2b10460:"bl #0x2901748",0x2b10558:"mov w1, #1",
        0x2b10560:"bl #0x2b0d3c0",0x2b10578:"bl #0x2b23f90"},
    ("MoveState.OnTick",0x2b158bc):{0x2b15984:"bl #0x274f26c",0x2b159ac:"bl #0x2748e1c",
        0x2b159d4:"bl #0x274a27c",0x2b159fc:"bl #0x274a334",0x2b15a24:"bl #0x274a44c",
        0x2b15a54:"bl #0x2afd608",0x2b15a9c:"bl #0x2b114bc",0x2b15ae0:"bl #0x2b0cee4",
        0x2b15b08:"bl #0x274e2f8",0x2b15b3c:"bl #0x2b15c74",0x2b15b80:"bl #0x2b0c5d4",
        0x2b15b88:"bl #0x274e43c",0x2b15c00:"bl #0x2b0c6c0",0x2b15c5c:"blr x9"},
    ("Enemy._CursorNeedCheckReached",0x2b0d3c0):{0x2b0d440:"bl #0x274e2f8",0x2b0d448:"cmp w19, #1",
        0x2b0d460:"cmp w19, #2",0x2b0d468:"cmp w19, #0",0x2b0d474:"cset w0, eq"},
    ("DirectionCursor.OnTick",0x2901748):{0x2901824:"ldp x9, x2, [x8, #0x1d0]",0x2901828:"blr x9",
        0x290182c:"tbz w20, #0, #0x2901884",0x2901860:"ldp x9, x1, [x8, #0x1b0]",0x2901880:"b #0x28fbcb4"},
    ("FearController.UpdateFearCursor",0x2b15c74):{0x2b15d70:"bl #0x26d9df4",0x2b15dd4:"bl #0x2b24178",
        0x2b15de8:"bl #0x2b2448c",0x2b15e60:"b #0x28fb99c",0x2b15e8c:"ldr x9, [x8, #0xf50]",
        0x2b15ea4:"bl #0x28fafdc",0x2b15f38:"bl #0x28f9d10"},
    ("Enemy._MoveInFearArea",0x2b0c5d4):{0x2b0c664:"ldr x1, [x8, #0x20]",0x2b0c68c:"ldr x9, [x8, #0xf60]",
        0x2b0c6b8:"b #0x2b0bfe0"},
    ("Enemy._MoveByRoute",0x2b0bf08):{0x2b0bfb0:"ldr x9, [x8, #0xf60]",0x2b0bfdc:"b #0x2b0bfe0"},
    ("Enemy._MoveByCursor",0x2b0bfe0):{0x2b0c0b0:"bl #0x2748d74",0x2b0c13c:"bl #0x274d3b4",
        0x2b0c14c:"fmul s9, s0, s8",0x2b0c170:"ldp x9, x3, [x8, #0x1e0]",0x2b0c19c:"tbz w23, #0, #0x2b0c2b8",
        0x2b0c1ac:"bl #0x2b5b464",0x2b0c2d0:"ldr x9, [x8, #0x200]",0x2b0c318:"ldp x9, x2, [x8, #0x1a0]"},
    ("DirectionCursor.PredictReached",0x28ff1f8):{0x28ff298:"bl #0x28f9b74",0x28ff2c4:"ldp x9, x1, [x8, #0x1f0]",
        0x28ff3d4:"fcmp s9, s0",0x28ff3ec:"cset w0, ls"},
    ("DirectionCursor.GetNextDirection",0x28fa4dc):{0x28fa5f0:"bl #0x28fad74",0x28fa720:"bl #0x28fae5c",
        0x28fa770:"bl #0x28fb1e8",0x28fa984:"ldp x9, x1, [x8, #0x190]",0x28fa9bc:"tbz w0, #0, #0x28fa6f0"},
    ("MoveCheckpoint.GetNextDirection",0x28fc764):{0x28fc7d4:"bl #0x4123058",0x28fc7e0:"bl #0x28fc6c0",
        0x28fc83c:"bl #0x28fca0c",0x28fc890:"ldr x9, [x8, #0x210]",0x28fc8c0:"bl #0x4122f9c",
        0x28fc8c4:"tbz w0, #0, #0x28fc8d4",0x28fc8c8:"ldp s0, s1, [x19, #0x20]",
        0x28fc8cc:"fadd s10, s10, s0",0x28fc8d0:"fadd s11, s11, s1",0x28fc934:"fdiv s0, s9, s1"},
    ("Node.GetSafeNextPosition",0x28fca0c):{0x28fca44:"bl #0x28fc994",0x28fca4c:"ldrb w8, [x19, #0x20]",
        0x28fca58:"add x19, x19, #0x18",0x28fca80:"b #0x4122e2c"},
    ("SPFA.GenerateNextMap",0x2903c6c):{0x2903e00:"bl #0x2903fdc",0x2903e20:"bl #0x2904594"},
    ("SPFA._GenerateNextMapImpl",0x2903fdc):{0x2904250:"str wzr, [x8, #0x44]",0x2904324:"ldr x8, [x8, #0x50]",
        0x2904464:"bl #0x291a490",0x29044b8:"add w8, w8, w24",0x29044c0:"b.lt #0x29044cc",
        0x29044dc:"stp w22, w26, [x9, #-0x14]",0x2904530:"cmp x27, #4"},
    ("GridPosition..cctor",0x4123524):{0x41235a0:"str x10, [x9, #0x18]",0x412360c:"str x9, [x1, #0x20]",
        0x4123624:"str x9, [x1, #0x28]",0x412363c:"str x9, [x1, #0x30]",0x4123650:"str x8, [x1, #0x38]"},
    ("SPFA._PostprocessAndMakeNextMapSmoothly",0x2904594):{0x2904720:"bl #0x29058d0",0x2904724:"tbz w0, #0, #0x29047e4",
        0x29047a0:"bl #0x29051a0",0x29047a4:"tbz w0, #0, #0x29047e4",0x29047e8:"str w29, [x8]",0x29047ec:"str w28, [x26]"},
    ("Enemy.BeginPull",0x2b044a8):{0x2b045dc:"bl #0x274ec1c",0x2b04648:"bl #0x9b9b154",
        0x2b04670:"bl #0x2b14400",0x2b0468c:"mov w1, #9",0x2b04698:"bl #0x6e1e408"},
    ("UnbalanceState.OnTick",0x2b1bea4):{0x2b1c000:"bl #0x2b1c1ec",0x2b1c00c:"bl #0x2b1c56c",0x2b1c030:"bl #0x2b1ba18"},
}

SLOTS={"DirectionCursor":{0x1e0:"DirectionCursor.PredictReached",0x1f0:"DirectionCursor._GetNextTarget",
                          0x200:"DirectionCursor.GetNextDirection"},
       "MoveController":{0x1a0:"MoveController.CalculateMoveDelta"},
       "Enemy":{0xf50:"Enemy.get_cursor",0xf60:"Enemy.get_moveCursor"},
       "MoveCheckpoint":{0x190:"MoveCheckpoint.GetNextDirection",0x1b0:"MoveCheckpoint.CheckReached",
                         0x210:"MoveCheckpoint.get_targetGrid",0x220:"MoveCheckpoint.get_targetPos"}}


def verify():
    image,raw=LIB.read_bytes(),bytearray(META.read_bytes())
    assert (hashlib.sha256(image).hexdigest(),hashlib.sha256(raw).hexdigest(),hashlib.sha256(INDEX.read_bytes()).hexdigest())==(DIGEST,META_SHA,INDEX_SHA)
    xor=bytes(i^0x66 for i in range(256))
    raw[:4096]=raw[:4096].translate(xor)
    for i in range(4096,len(raw),65536):
        raw[i:i+16384]=raw[i:i+16384].translate(xor)
    h=struct.unpack_from("<68I",raw)
    checked=check_sites(image,{k:v for (k,_),v in SITES.items()},
        {0x2b18000:-0x30000,0x2b08000:0x10000,0x28f8000:0x30000,0x2748000:-0x40000})
    with sqlite3.connect(INDEX.as_uri()+"?mode=ro",uri=True) as db:
        symbols={uid:(t+"."+m,struct.unpack_from("<Q",image,0xccd2db8+8*((token&0xffffff)-1))[0],owner)
                 for uid,t,m,token,owner in db.execute("select m.id,t.name,m.name,m.token,t.id from methods m join types t on t.id=m.type_id join images i on i.id=t.image_id where i.name='Assembly-CSharp.dll'")}
        methods={}
        for path,addr in SITES:
            uid,=[i for i,(n,a,_) in symbols.items() if n==path and a==addr]
            methods[path]=dict(id=uid,address=hex(addr),instructions=checked[path])
        bindings={}
        for owner,slots in SLOTS.items():
            owner_id,={t for n,a,t in symbols.values() if n==next(iter(slots.values()))}
            offset,=db.execute("select source_offset from types where id=?",(owner_id,)).fetchone()
            typ=struct.unpack_from("<17I8H2I",raw,offset)
            for slot,expected in slots.items():
                index=(slot-0x140)//16
                tag,=struct.unpack_from("<I",raw,h[36]+4*(typ[14]+index))
                assert tag>>29==3 and index<typ[22]
                actual=symbols[(tag&0x1fffffff)>>1][0]
                assert actual==expected,(actual,expected)
                bindings[f"{owner}+{slot:#x}"]=actual
        generic_methods={}
        for address,expected in ((0xca8fb68,"CollectionExtensions.Last"),(0xcaf1278,"DotNetExtensionMethods.Pop"),
                (0xcb904d8,"ListDict`2.ContainsKey"),(0xca85630,"ListDict`2.Add"),(0xca8d340,"ListDict`2.get_Item"),
                (0xca64338,"List`1.AddRange"),(0xcadb5b8,"ListDict`2.Remove")):
            ptr,=struct.unpack_from("<Q",image,address-0x1000)
            tag,=struct.unpack_from("<Q",image,ptr-0x1000)
            assert tag>>29==6
            spec=(tag&0x1fffffff)>>1
            definition,=struct.unpack_from("<i",image,0xa118124+12*spec)
            name,=db.execute("select t.name||'.'||m.name from methods m join types t on t.id=m.type_id where m.id=?",
                             (definition,)).fetchone()
            assert name==expected,(address,spec,definition,name)
            generic_methods[hex(address)]=dict(method=name,spec=spec,definition=definition)
    ordering=check_sites(image,{
        "new_buff_forces_cursor_existing_instance_appends_candidates":{
            0x2b2401c:"bl #0x7072308",0x2b24028:"tbz w0, #0, #0x2b24068",0x2b24040:"bl #0x7071830",
            0x2b24064:"b #0x7517990",0x2b24080:"bl #0x7072120",0x2b24098:"b #0x2b15c74"},
        "last_valid_buff_and_current_removal":{
            0x2b15d60:"bl #0x663b73c",0x2b15d70:"bl #0x26d9df4",0x2b15d80:"bl #0x66ab9c8",
            0x2b24124:"bl #0x663b73c",0x2b24148:"bl #0x7072364",0x2b2414c:"cmp x21, x20",
            0x2b24150:"b.eq #0x2b24160",0x2b24170:"b #0x2b15c74"},
        "state_then_buff_then_direction_cursor":{
            0x275cf3c:"bl #0x45f975c",0x275cf54:"bl #0x26f3b70",
            0x26f3d88:"bl #0x26dfb60",0x26f3fe8:"bl #0x26e8ae4",0x26dfd40:"bl #0x98a6e30",
            0x26dfd64:"bl #0x98a7bd8",0x26dfd7c:"bl #0x26dd190"},
        "round_cells_to_even_and_euclidean_reach":{
            0x4123108:"tst x8, #1",0x412310c:"fcsel d10, d0, d1, eq",0x28fcc08:"bl #0x4123058",
            0x28fcc94:"fmax s12, s0, s1",0x28fccd0:"b #0x98a4dd0",0x98a4de8:"fcmp s0, s1",
            0x98a4dec:"cset w0, ls"},
        "resistable_buff_scales_each_tick_before_subtraction":{
            0x26dfe80:"bl #0x26e5ed4",0x26dfed0:"bl #0x274d730",0x26dfef0:"bl #0x98a6e30",
            0x26dff00:"bl #0x98a6ee4",0x26dff28:"bl #0x98aa008",0x98aa058:"csel x0, x20, x19, gt",
            0x26dffb8:"bl #0x98a6fa4",0x26dffbc:"str x0, [x19]"}}, {0x98a8000:-0x30000})
    assert struct.unpack_from("<f",image,0x9d7e4b0)[0]==0.0010000000474974513
    assert struct.unpack_from("<f",image,0x9d7fc80)[0]==0.05000000074505806
    t=PinnedTables()
    buff=t.read("buff_table.json")["fear"]
    template=t.read("battle/buff_template_data.json")[buff["templateKey"]]["eventToActions"]
    add,=template["ON_BUFF_START"]
    remove,=template["ON_BUFF_FINISH"]
    assert (buff["attributes"]["abnormalFlags"],buff["statusResistable"],buff["isDamageMissable"])==(["FEARED"],"YES",True)
    assert (add["_sourceType"],add["_targetType"],add["_rangeRadius"],add["_maxDegree"])==("BUFF_SOURCE","BUFF_OWNER",10,45)
    assert remove["$type"].split(",")[0].endswith("+RemoveFearTargetTiles")
    return dict(lib_sha256=DIGEST,methods=methods,virtual_bindings=bindings,standard_buff=buff,actions=template,
                controller_collections=generic_methods,update_order=ordering)


if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
