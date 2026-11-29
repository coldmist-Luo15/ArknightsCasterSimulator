"""Conditional fixed-point calculation for the frozen no-source crossbow branch.

Static input only. Do not infer an indirect edge from the formula it would produce.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import struct
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from verify_crossbow_hit import Native, RUN, decode, need, read_code, sha, signed

Q = 1 << 32
# Read from same frozen ELF; all ranges half-open. The arithmetic and its entry
# are reviewed separately so a match on the former cannot validate the latter.
SPANS = [
    (78248,0x2a79ab4,0x2a79acc),(78248,0x2a79b48,0x2a79bf4),
    (64942,0x25d13cc,0x25d13dc),(64942,0x25d13f4,0x25d1420),
    (64923,0x25d0784,0x25d0798),(64923,0x25d080c,0x25d08d8),(64923,0x25d0914,0x25d0930),
    (64924,0x25d0958,0x25d0964),(64924,0x25d0a00,0x25d0ab4),
    (64944,0x25d11c8,0x25d12bc),(64925,0x25d0d04,0x25d0d14),
    (64925,0x25d0db0,0x25d0df4),(64925,0x25d0df4,0x25d0ecc),
    (64925,0x25d1110,0x25d1138),(64925,0x25d1138,0x25d1174),
    (66464,0x266e9d8,0x266e9fc),(64940,0x25d20d0,0x25d20f0),
    (220550,0x9513024,0x951305c),(220521,0x950ffe8,0x9510010),
    (220494,0x9510260,0x9510284),(220490,0x95101ac,0x95101b4),
    (220487,0x9510114,0x951011c),(220552,0x95133d0,0x95133e8),
    (71007,0x283f32c,0x283f348),(71007,0x283f3d0,0x283f3f0),
    (71006,0x283f274,0x283f298),(71005,0x283f078,0x283f0bc),
    (70986,0x283dfdc,0x283dff0),(70985,0x283cf94,0x283cfa8)]


def word(v,pc): return struct.unpack('<I',read_code(v,pc,4)[0])[0]


def adrp(v,pc):
    w=word(v,pc);need(w & 0x9f000000 == 0x90000000,'expected ADRP')
    return (pc & ~4095)+(signed(((w>>5 & 0x7ffff)<<2)|(w>>29 & 3),21)<<12)


def audit(v):
    meta=v.meta
    def contents(addr,n):
        off=v.offset(addr,n);return v.data[off:off+n]
    for got,tid in [(0xc6587e8,38270),(0xc5e6718,10072)]:
        need(v.ptr(v.ptr(got))==0x20000001+2*meta.types[tid]['type_index'],'static class binding')
    t=meta.types[9853];f,=[f for f in meta.fields[t['field_start']:t['field_start']+t['field_count']] if f['name']=='PHYSICAL'];enum=meta.defaults[f['id']]['offset']
    need(meta.data[enum]==2,'PHYSICAL is not compressed signed 1')
    # ADRP + ADD; ADR relative to the address of the ADR itself. The table
    # load is unsigned byte and the switch adds 4*byte to the ADR anchor.
    pc=0x25d0ddc;w=word(v,pc);need(w==0x10fffdaa and word(v,0x25d0dd0)==0x911b2529,'switch address form')
    anchor=pc+signed(((w>>5&0x7ffff)<<2)|(w>>29&3),21)
    table=adrp(v,0x25d0dc8)+(word(v,0x25d0dd0)>>10&4095)
    entries=contents(table,5);candidate=0x25d0df4;seen=anchor+4*entries[0]
    need((anchor,table,entries.hex(),seen,(candidate-anchor)//4)==(0x25d0d90,0x99dd6c9,'ee6eb5e615',0x25d1148,0x19),'dispatch data changed')
    need(not any(table-7<=x<table+5 for x in v.rel),'relative relocation overlapping table')
    # The file byte leads into the middle of the exception-construction path,
    # not a standalone damage branch. 0x19 is REQUIRED, not observed.
    lit=adrp(v,0x25d20d0)+4*(word(v,0x25d20d4)>>10&4095)
    need(word(v,0x25d20d4)==0xbd49a100 and lit==0x99dc9a0,'factor literal binding')
    b=contents(lit,4);factor=struct.unpack('<f',b)[0];factor_raw=int(Fraction.from_float(factor)*Q)
    need(b.hex()=='cdcc4c3d' and factor_raw==214748368,'factor mismatch')
    zero=adrp(v,0x9513038)+16*(word(v,0x9513040)>>10&4095)+8
    need(zero==0x9c49988 and contents(zero,8)==bytes(8),'FP static +0x38 is not zero')
    h=hashlib.sha256();rows=[]
    for mid,lo,hi in SPANS:
        a,e,n=v.span(mid);need(a<=lo<hi<=e,'range outside method')
        block,spans=read_code(v,lo,hi-lo);h.update(struct.pack('<III',mid,lo,hi)+block)
        edges=[]
        for i,(w,) in enumerate(struct.iter_unpack('<I',block)):
            at=lo+i*4; s=decode(w,at,v.symbols).strip()
            if s.startswith(('b ','bl ','br ','tbz ','tbnz ','b.hi ','cbz ')): edges.append(f'{at:#x} {s}')
        rows.append(dict(id=mid,method=n,start=hex(lo),end=hex(hi),sha256=sha(block),source_spans=spans,edges=edges))
    return factor_raw,dict(physical_enum_offset=enum,anchor=hex(anchor),table=hex(table),file_bytes=entries.hex(),physical_file_byte=hex(entries[0]),file_destination=hex(seen),def_block=hex(candidate),required_but_unverified='0x19',
        factor_literal_va=hex(lit),factor_literal_hex=b.hex(),factor_float_exact=str(Fraction.from_float(factor)),factor_raw=factor_raw,zero_literal_va=hex(zero),windows_sha256=h.hexdigest(),windows=rows)


def def_block(atk,defense,factor):
    """Pure arithmetic fixture only: Q32 inputs, scale=1, cache nonnegative,
    no penetration / target-side change. Not a damageType=PHYSICAL predictor
    until the switch is independently bound.
    """
    need(0<=atk<1<<60 and -(1<<60)<defense<1<<60,'fixture outside bounded input domain')
    minimum=(atk*factor)>>32
    remainder=atk-max(0,defense)
    return minimum,remainder,max(minimum,remainder)


def fixtures(k):
    a=20*Q;floor20=4294967360;edge=a-floor20
    cases=[('ordinary difference',200*Q,170*Q,30*Q),('literal matters at nominal 5%',a,19*Q,floor20),
           ('one raw unit inside subtraction region',a,edge-1,floor20+1),('equality',a,edge,floor20),('one raw unit inside minimum region',a,edge+1,floor20),
           ('fractional damage survives',5*Q//2,99*Q,536870920),('no minimum one HP',1,Q,0),('zero cached attack',0,100*Q,0),('negative defense clips to zero',6*Q,-2*Q,6*Q)]
    rows=[]
    for name,atk,defense,expected in cases:
        minimum,remainder,result=def_block(atk,defense,k);need(result==expected,'incorrect boundary case '+name)
        rows.append(dict(case=name,atk_raw=atk,def_raw=defense,minimum_raw=minimum,after_def_raw=remainder,value_raw=result,value_exact=str(Fraction(result,Q))))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument('--out',type=Path);g.add_argument('--compare',type=Path);args=p.parse_args()
    v=Native();k,proof=audit(v);rows=fixtures(k)
    need(proof['windows_sha256']=='7104375bc3f4912532571a303d9974c042da2f7a098a35f8e4856c072d7c00b8','reviewed windows changed')
    parent_evidence='crossbow-cache-hp/evidence.json'; prior_hash=sha((RUN/parent_evidence).read_bytes())
    need(prior_hash=='911f868fbb89c8f721055d228e644e5ef21b060e45260781d0fd2f6a82cfcc9c','previous no-source evidence changed')
    report=dict(status='DEF arithmetic block verified; PHYSICAL dispatch NOT closed',
        scope='CN 78.0 projectile_crossbow 普通 ApplyDamage，已决定走无来源回退；只讨论同一冻结基线、无热更/额外减伤、普通倍率。没有读取关卡、录像或调用游戏代码。',
        inputs='由调用方给定有效 cachedAtk>=0、atkScale=1、目标的命中时 DEF。CalculateDamageByAtkNoSource 传 target, null, triggerTargetEvent=true, triggerSourceEvent=false；所以仍须假定 OnBeingCalculateDamage 不改 AttackInfo，不能把“无来源”理解为无目标回调。',
        pre_dispatch='无来源跳过 CalculatePenetrateRatio/Fixed，二者取 FP 静态+0x38 的零。AttackInfo 构造把 atk/scale 放 +0x10/+0x18、加值 +0x20=0；GetFinalAtk 将乘积加加值再与零取大，此条件等于给定 ATK。',
        first_gap='PHYSICAL=1 的索引是 0。CalculateDamageInternal 在 0x25d0de0 从 0x99dd6c9 读无符号字节，乘 4 加基址 0x25d0d90 后跳转。文件首字节 ee 会落到 0x25d1148（异常构造块中段），并非读 DEF 的块。要进入唯一直接读取 Entity.get_def 的块 0x25d0df4，需要表项 19；它不是从冻结文件核实出的明文。未把猜测字节写回，更不能用“预期是物理公式”反证表项。给定 ATK/DEF 仍不能无条件报普通物理实伤。',
        def_block_only='若进入 0x25d0df4，先乘 BattleFormula 静态因子求 floorTerm（不是向整数取整）；再读 Entity.get_def，算 max(0,DEF-固定穿透)*(1-比例穿透)，以最终 ATK 减之；返回两个候选的较大者。此处无来源/倍率1故化为 max(mulQ32(ATK,k), ATK-max(0,DEF))。',
        precision='k 来自 float32 0x3d4ccccd，经 FCVTZS #32 转为 Q32 raw 214748368，不是数学上精确的 1/20。乘法舍去低32位；正常范围内加减/取大不另做整数 HP 取整。新建 modifier 的 set_value 在 0x10000 共享标记未置时原样 STR 该 FP 到 +0x20，get_value 从同址读回。这里只判 modifier.value，不判 UI 显示。',
        reproducible='项目根：python -I -S -B tools/crossbow_formula_physical.py --compare runs/2026-11-18-projectiles/crossbow_formula_physical.json（--out 仅创建新文件）',
        prior_evidence={parent_evidence:prior_hash},lib_sha256=sha(v.data),metadata_sha256=v.meta.sha256,proof=proof,def_block_conditional_tests=rows)
    b=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
    if args.out:
        with args.out.open('xb') as f:f.write(b)
    if args.compare:need(args.compare.read_bytes()==b,'proof output differs')
    print('PASS:',len(SPANS),'static windows;',len(rows),'conditional values; UNRESOLVED physical selector;',proof['windows_sha256'])


if __name__=='__main__':main()
