"""Check V079 normal battle stream creation and compare the complete native seeded state and draws."""
import hashlib
import json
from pathlib import Path
import sqlite3
import struct
import sys

from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE
from unicorn import arm64_const as R

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.battle_random import BattleRandom
from tools.verify_mystic_rounding import LIB,DIGEST
from tools.v079_instructions import check_sites


def native_target_shuffle(cpu,image,owner):
    """Run the V079 generic shuffle and Range. Supply only the managed list's three accessors."""
    for page in (0x67ed000,0x3afc000):
        cpu.mem_map(page,4096)
        cpu.mem_write(page,image[page:page+4096])
    cpu.mem_map(0xcba2000,4096)
    method,context=0x104000,0x104100
    sequence,klass,interfaces=0x104200,0x104400,0x104700
    collection,indexed=0x104800,0x104a00
    stubs=0x107000
    def pointer(address,value):
        cpu.mem_write(address,struct.pack("<Q",value))
    pointer(method+0x38,context)
    pointer(context,collection)
    pointer(context+16,indexed)
    for interface in (collection,indexed):
        cpu.mem_write(interface+0x136,b"\x01")
    pointer(sequence,klass)
    pointer(klass+0xb0,interfaces)
    cpu.mem_write(klass+0x12e,struct.pack("<H",2))
    cpu.mem_write(interfaces,struct.pack("<QIIQII",collection,0,0,indexed,1,0))
    for index in range(3):
        pointer(klass+0x140+16*index,stubs+4*index)
    cpu.mem_write(stubs,struct.pack("<III",*(0xd65f03c0,)*3))
    pointer(0xcba29f0,0x104c00)
    pointer(0x104c00,klass)
    cpu.mem_write(klass+0xe0,struct.pack("<I",1))
    pointer(0x1031a0,0x96d1be0)
    items=[]
    def list_dispatch(machine,address,size,data):
        if address==stubs:
            machine.reg_write(R.UC_ARM64_REG_X0,len(items))
        elif address==stubs+4:
            machine.reg_write(R.UC_ARM64_REG_X0,items[machine.reg_read(R.UC_ARM64_REG_W1)])
        else:
            items[machine.reg_read(R.UC_ARM64_REG_W1)]=machine.reg_read(R.UC_ARM64_REG_X2)
    cpu.hook_add(UC_HOOK_CODE,list_dispatch,begin=stubs,end=stubs+8)
    def run(candidates,limit):
        items[:]=candidates
        for reg,value in ((R.UC_ARM64_REG_X0,owner),(R.UC_ARM64_REG_X1,sequence),(R.UC_ARM64_REG_W2,limit),
                          (R.UC_ARM64_REG_X3,method),(R.UC_ARM64_REG_SP,0x10f000),(R.UC_ARM64_REG_LR,0x100000)):
            cpu.reg_write(reg,value)
        cpu.emu_start(0x67ed140,0x100000,count=30000)
        assert cpu.reg_read(R.UC_ARM64_REG_PC)==0x100000
        return items[:limit]
    return run


def native_dice(cpu,image,owner):
    """Run the float Dice overload with initialized IL2CPP types and the seeded LegacyRandom instance."""
    for page in (0x98a3000,0x9d7e000):
        cpu.mem_map(page,4096)
        cpu.mem_write(page,image[page:page+4096])
    page=0x9899000
    cpu.mem_map(page,4096)
    cpu.mem_write(page,bytes(n^0x18 for n in image[page-0x30000:page-0x30000+4096]))
    cpu.mem_map(0xd35d000,4096)
    cpu.mem_write(0xd35dc40,b"\x01")
    cpu.mem_write(0xd35dc46,b"\x01")
    cpu.mem_map(0xcad4000,4096)
    cpu.mem_write(0xcad4290,struct.pack("<Q",0x104c00))
    cpu.mem_write(0x1031c0,struct.pack("<Q",0x96d1d90))

    def run(probability):
        cpu.reg_write(R.UC_ARM64_REG_S0,struct.unpack("<I",struct.pack("<f",probability))[0])
        cpu.reg_write(R.UC_ARM64_REG_X0,owner)
        cpu.reg_write(R.UC_ARM64_REG_SP,0x10f000)
        cpu.reg_write(R.UC_ARM64_REG_LR,0x100000)
        cpu.emu_start(0x3afce5c,0x100000,count=300)
        assert cpu.reg_read(R.UC_ARM64_REG_PC)==0x100000
        return bool(cpu.reg_read(R.UC_ARM64_REG_W0))
    return run


def verify():
    image=LIB.read_bytes()
    assert hashlib.sha256(image).hexdigest()==DIGEST
    with sqlite3.connect(LIB.parents[3]/"native-index/symbols.sqlite") as db:
        members=list(db.execute("select m.name,m.token from methods m join types t on m.type_id=t.id "
            "join images i on t.image_id=i.id where i.name='ThirdPartyAssembly.dll' and "
            "t.namespace='Torappu' and t.name='LegacyRandom' order by m.token"))
    for (name,token),expected in zip(members,[0x96d17f4,0x96d1814,0x96d1a40,0x96d1ad0,0x96d1b2c,0x96d1be0,0x96d1ca0,0x96d1d90],strict=True):
        assert struct.unpack_from("<Q",image,0xd2eda58+8*(token-members[0][1]))[0]==expected
    groups=check_sites(image,{
        "spawn_group_uses_combat_float_range":{
            0x29cb364:"bl #0x266d908",0x29cb408:"mov x1, x21",0x29cb40c:"blr x8",
            0x6618e84:"b #0x67efb5c",0x67eff18:"fadd s8, s8, s0",0x67eff4c:"bl #0x3afc9d0",
            0x3afca24:"bl #0x3afc938",0x67f02d0:"bl #0x9899888",0x67f0590:"fsub s8, s8, s0"},
        "ordinary_wrapper_seed":{0x292a5a8:"bl #0x292a660",0x292a6cc:"mov w1, wzr",0x292a6d4:"bl #0x98d85fc",
            0x98d8694:"b.hi #0x98d8708",0x98d8728:"bl #0x96d1814",0x96d187c:"mov w1, #0x38",
            0x96d191c:"sub w2, w2, w1",0x96d1a14:"cmp w11, #5",0x96d1a24:"str d0, [x19, #0x20]"},
        "random_setter_then_sp":{0x32090c0:"bl #0x266d908",0x32090f8:"bl #0x292ac3c",0x292acf0:"b #0x3afcaa0",
            0x3afc968:"blr x9",0x3afc96c:"fcvt s0, d0",0x3afcb30:"bl #0x3afc938",0x3afcb38:"bl #0x98a6c6c",
            0x3afcb48:"bl #0x98a6ee4",0x3afcb60:"b #0x98a6d98",0x32091cc:"cbz w8, #0x320920c",
            0x32091f0:"bl #0x98a6b6c",0x3209218:"bl #0x431dcfc",0x431dda4:"bl #0x98a6a98",
            0x3158404:"bl #0x431f3b0",0x431f434:"bl #0x431ee54",0x431ef20:"fcvtms w8, s8"},
        "lin_dice":{0x320812c:"bl #0x431f254",0x320814c:"bl #0x266d908",0x320818c:"b #0x292b098",
            0x292b140:"b #0x3afcf34",0x3afcf9c:"bl #0x98a6a98",0x3afcfbc:"bl #0x3afce5c",
            0x3afcec0:"bl #0x98a366c",0x98a367c:"cset w0, mi",0x3afceec:"bl #0x3afc9d0",
            0x3afca24:"bl #0x3afc938",0x3afcf1c:"b #0x9899888",0x9899890:"fadd s1, s1, s2",
            0x9899898:"cset w0, ge"},
        "selector_partial_shuffle":{0x2a6bdd4:"csel w21, w2, w8, lt",0x2a6bdec:"bl #0x266d908",
            0x2a6beb8:"mov w2, w21",0x2a6bebc:"blr x8",0x2a6becc:"bl #0x663f02c",
            0x67ed220:"csel w29, w0, w22, lt",0x67ed22c:"mov w22, wzr",0x67ed2d8:"mov w1, w22",
            0x67ed2dc:"mov w2, w23",0x67ed2e4:"bl #0x3afc97c",0x67ed488:"mov w1, w22",
            0x67ed518:"mov w1, w23",0x67ed52c:"b.lt #0x67ed230",0x3afc9bc:"ldp x4, x3, [x8, #0x1a0]",
            0x96d1bf4:"cmp w21, #2",0x96d1bf8:"b.lo #0x96d1c44",0x96d1c24:"blr x9"},
        "legacy_random_sample":{0x96d1a68:"stp w10, w9, [x0, #0x20]",0x96d1aa4:"sub w8, w10, w8",
            0x96d1ab0:"csel w8, w8, w10, ge",0x96d1ab8:"fmul d0, d1, d0",0x96d1abc:"str w8, [x9]",
            0x96d1b74:"fmul d0, d0, d1",0x96d1b7c:"fcvtzs w8, d0",0x96d1dc0:"br x2"}
    },{0x2928000:-0x30000,0x3208000:0x10000,0x3158000:0,0x98d8000:0,0x9898000:-0x30000,
       0x2a68000:0x50000,0x29c8000:-0x40000,0x6618000:-0x30000})
    cpu=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    cpu.mem_map(0x100000,0x10000)
    cpu.mem_map(0x96d1000,4096)
    cpu.mem_write(0x96d1000,image[0x96d1000:0x96d2000])
    cpu.mem_map(0x9ff1000,0x3000)
    literals={}
    for addr,fmt,expected in [(0x9ff3a38,"<ii",(0,31)),(0x9ff1d18,"<d",(1./2147483647,))]:
        start=addr+65536
        raw=bytes(n^24 for n in image[start:start+8])
        assert struct.unpack(fmt,raw)==expected
        literals[hex(addr)]=dict(source=hex(start),xor=24,value=expected)
        cpu.mem_write(addr,raw)
    owner,buffer=0x101000,0x102000
    cpu.mem_map(0xcb10000,4096)
    cpu.mem_write(0xcb10d68,struct.pack("<Q",0x100400))
    cpu.mem_write(owner,struct.pack("<Q",0x103000))
    cpu.mem_write(0x103180,struct.pack("<Q",0x96d1a40))
    cpu.mem_write(owner+0x28,struct.pack("<Q",buffer))
    cpu.mem_write(buffer+0x18,struct.pack("<Q",56))
    shuffle=native_target_shuffle(cpu,image,owner)
    dice=native_dice(cpu,image,owner)
    check=[]
    for seed in (0,1,-1,74,75,161803398,1000000000,-2000000000,0x7fffffff,-0x80000000):
        cpu.mem_write(buffer+32,bytes(56*4))
        cpu.reg_write(R.UC_ARM64_REG_X19,owner)
        cpu.reg_write(R.UC_ARM64_REG_W20,seed)
        cpu.reg_write(R.UC_ARM64_REG_X21,owner+0x28)
        cpu.emu_start(0x96d18c4,0x96d1a28,count=20000)
        stream=BattleRandom(seed)
        assert list(struct.unpack("<56i",cpu.mem_read(buffer+32,224)))==stream.values
        assert struct.unpack("<ii",cpu.mem_read(owner+32,8))==(stream.first,stream.second)
        first=[]
        for i in range(128):
            cpu.reg_write(R.UC_ARM64_REG_X0,owner)
            cpu.reg_write(R.UC_ARM64_REG_SP,0x10f000)
            cpu.reg_write(R.UC_ARM64_REG_LR,0x100000)
            cpu.emu_start(0x96d1a40,0x100000,count=100)
            actual=struct.unpack("<d",struct.pack("<Q",cpu.reg_read(R.UC_ARM64_REG_D0)))[0]
            assert stream.next_double()==actual,(seed,i)
            if i<3:
                first.append(actual)
        ranges=[]
        for low,high in [(8,8),(8,9),(8,10),(0,17),(3,9),(1,2),(-2,8)]:
            cpu.reg_write(R.UC_ARM64_REG_X0,owner)
            cpu.reg_write(R.UC_ARM64_REG_W1,low & 0xffffffff)
            cpu.reg_write(R.UC_ARM64_REG_W2,high & 0xffffffff)
            cpu.reg_write(R.UC_ARM64_REG_SP,0x10f000)
            cpu.reg_write(R.UC_ARM64_REG_LR,0x100000)
            cpu.emu_start(0x96d1be0,0x100000,count=200)
            actual=struct.unpack("<i",struct.pack("<I",cpu.reg_read(R.UC_ARM64_REG_W0)))[0]
            before=stream.draws
            assert stream.range_int(low,high)==actual
            assert struct.unpack("<ii",cpu.mem_read(owner+32,8))==(stream.first,stream.second)
            ranges.append(dict(bounds=[low,high],value=actual,samples=stream.draws-before))
        selections=0
        for size in (0,1,2,5,6,7,12,32):
            for limit in (6,1,1,1,1,1,1,1,1,1):
                candidates=list(range(100,100+size))
                assert shuffle(candidates,limit)==stream.select_targets(candidates,limit),(seed,size,limit)
                assert list(struct.unpack("<56i",cpu.mem_read(buffer+32,224)))==stream.values
                assert struct.unpack("<ii",cpu.mem_read(owner+32,8))==(stream.first,stream.second)
                selections+=1
        probabilities=(-.1,0,1e-5,.000010001,.1,.2,.5,.75,1)
        for probability in probabilities:
            assert dice(probability)==stream.dice(probability),(seed,probability)
            assert struct.unpack("<ii",cpu.mem_read(owner+32,8))==(stream.first,stream.second)
            assert list(struct.unpack("<56i",cpu.mem_read(buffer+32,224)))==stream.values
        check.append(dict(seed=seed,verified_draws=128,first_three=first,integer_ranges=ranges,
                          native_shuffle_comparisons=selections,native_dice_comparisons=len(probabilities)))
    return dict(binary_sha256=DIGEST,native_type="Torappu.LegacyRandom",literals=literals,
                methods=groups,comparisons=check)


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
