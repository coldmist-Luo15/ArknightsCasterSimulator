"""Frozen crossbow hit path: stdlib and project-owned readers only; no game execution."""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from index_metadata import MetadataIndex
from native_code_view import read_code

RUN = HERE.parent / 'runs/2026-11-18-projectiles'
NAT = RUN.parent / '2026-11-17-H9-6-independent/apk-native'
OLD = RUN.parent / '2026-10-30-H9-6'
sha = lambda b: hashlib.sha256(b).hexdigest()


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


class Native:
    def __init__(self):
        self.data = (NAT/'extracted/lib/arm64-v8a/libil2cpp.so').read_bytes()
        self.meta = MetadataIndex((NAT/'extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat').read_bytes())
        d = self.data
        need(sha(d) == '53c12224664f6fd4265905d12f5aaf74e315bc76584a5399d68c68defee14d2b', 'lib hash')
        ph, sh = struct.unpack_from('<QQ', d, 32)
        ps, pn, ss, sn, st = struct.unpack_from('<5H', d, 54)
        self.loads = [struct.unpack_from('<II6Q', d, ph+i*ps) for i in range(pn)]
        sections = [struct.unpack_from('<II4QII2Q', d, sh+i*ss) for i in range(sn)]
        labels = sections[st][4]
        r, = [s for s in sections if d.startswith(b'.rela.dyn\0', labels+s[0])]
        self.rel = {o: a for o, info, a in struct.iter_unpack('<QQq', memoryview(d)[r[4]:r[4]+r[5]]) if info & 0xffffffff == 1027}
        self.symbols = {}; self.rows = {}
        ref = json.loads((RUN/'hit-actions/manifest.json').read_bytes())
        mods = {r['image']: r for r in ref['modules']}
        # The UnityEngine module's ELF name survives in plaintext. The game module
        # uses the frozen manifest's candidate mapping, not a runtime symbol map.
        core = 'UnityEngine.CoreModule.dll'; addr = 0xc5c0b08
        off = self.offset(self.ptr(addr), len(core)+1)
        need(d[off:off+len(core)+1] == core.encode()+b'\0', 'Unity module name')
        mods[core] = dict(address=addr, methods_pointer=0xce678c0, count=4043)
        for im in struct.iter_unpack('<10I', self.meta.section(42)):
            name = self.meta.name(im[0]); module = mods.get(name)
            if not module: continue
            table = self.ptr(module['address']+16)
            need(table == module['methods_pointer'] and self.ptr(module['address']+8) == module['count'], 'method table')
            for m in self.meta.methods:
                if not im[2] <= m['type_id'] < im[2]+im[3]: continue
                addr = self.ptr(table+8*((m['token'] & 0xffffff)-1))
                if not addr: continue
                typ = self.meta.types[m['type_id']]
                label = typ['name']+'.'+m['name']; self.symbols.setdefault(addr, []).append(label)
                self.rows[m['id']] = (addr, label)
        self.boundaries = sorted(self.symbols)

    def offset(self, va, size):
        for t, _, f, v, _, n, _, _ in self.loads:
            if t == 1 and v <= va and va+size <= v+n: return f+va-v
        raise ValueError('outside file-backed segment')

    def ptr(self, va):
        if va in self.rel: return self.rel[va]
        return struct.unpack_from('<Q', self.data, self.offset(va, 8))[0]

    def fields(self, typ):
        # Only this particular field-offset block is plaintext; not a general decoder.
        need(typ == 14077 and self.ptr(0xc40bb30)==0xc748760, 'field table')
        meta = self.meta; t = meta.types[typ]; block = self.ptr(self.ptr(0xc40bb30)+8*typ)
        return {f['name']: struct.unpack_from('<i', self.data, self.offset(block+4*i, 4))[0] for i, f in enumerate(meta.fields[t['field_start']:t['field_start']+t['field_count']])}

    def span(self, mid):
        a, name = self.rows[mid]; end = self.boundaries[bisect.bisect_right(self.boundaries, a)]
        return a, end, name


def lzblock(b, size, mode):
    """Decode literals/back-references only. Kind 4 reverses token nibbles and distance endian."""
    if mode == 0:
        need(len(b) == size, 'plain block size'); return b
    need(mode in (2, 3, 4) and size <= 2**22, 'unexpected compression/size')
    pos = 0; out = bytearray()
    def length(n):
        nonlocal pos
        if n == 15:
            while True:
                ext = b[pos]; pos += 1; n += ext
                if ext != 255: break
        return n
    while pos < len(b):
        token = b[pos]; pos += 1; high, low = divmod(token, 16)
        lit, match = (low, high) if mode == 4 else (high, low)
        lit = length(lit); need(pos+lit <= len(b) and len(out)+lit <= size, 'literal run')
        out.extend(b[pos:pos+lit]); pos += lit
        if pos == len(b): break
        dist = int.from_bytes(b[pos:pos+2], 'big' if mode == 4 else 'little'); pos += 2
        count = length(match)+4
        need(0 < dist <= len(out) and len(out)+count <= size, 'match range')
        base = out[-dist:] if count > dist else out[len(out)-dist:len(out)-dist+count]
        out.extend((base*((count+dist-1)//dist))[:count])
    need(len(out) == size, 'unpacked length'); return out


def cab_bytes(b):
    need(b.startswith(b'UnityFS\0\0\0\0\x085.x.x\0'), 'UnityFS v8')
    at = b.index(0, b.index(0, 12)+1)+1
    size, packed, plain, flags = struct.unpack_from('>QIII', b, at)
    need(size == len(b) and flags == 0x243, 'unexpected bundle header')
    at = (at+20+15)&~15; info = lzblock(b[at:at+packed], plain, flags&63); at = (at+packed+15)&~15
    n, = struct.unpack_from('>I', info, 16); end = 20+10*n; blocks = []
    for plain, packed, kind in struct.iter_unpack('>IIH', info[20:end]):
        blocks.append(lzblock(b[at:at+packed], plain, kind&63)); at += packed
    need(at == len(b), 'block directory extent'); data = b''.join(blocks)
    nfiles, start, size, _ = struct.unpack_from('>IQQI', info, end)
    need(start+size <= len(data) and nfiles >= 1 and info[end+24:].startswith(b'CAB-'), 'CAB directory')
    return data[start:start+size]


def cab_object(cab, pid):
    meta, total, base = struct.unpack_from('>IQQ', cab, 20)
    need(total == len(cab) and struct.unpack_from('>I', cab, 8)[0] == 22, 'CAB v22')
    needle = struct.pack('<q', pid); at = cab.find(needle, 48, 48+meta)
    need(at != -1 and cab.find(needle, at+8, 48+meta) == -1, 'object table id')
    off, n, typ = struct.unpack_from('<QIi', cab, at+8)
    need(typ >= 0 and base+off+n <= len(cab), 'object extent')
    return base+off, cab[base+off:base+off+n]


def signed(x, n): return (x ^ (1 << (n-1))) - (1 << (n-1))


def decode(w, a, symbols):
    # Narrow static operand view; unknown words are left as hex. Never execute opcodes.
    d, n, m = w&31, (w>>5)&31, (w>>16)&31
    reg = 'x' if w>>31 else 'w'
    def target(delta):
        t = a+delta*4; return hex(t)+' '+','.join(symbols.get(t, []))
    if w&0x7c000000 == 0x14000000: return ('bl ' if w>>31 else 'b ')+target(signed(w&0x3ffffff,26))
    if w&0xff000010 == 0x54000000: return 'b.'+('eq ne cs cc mi pl vs vc hi ls ge lt gt le al nv'.split()[w&15])+' '+target(signed((w>>5)&0x7ffff,19))
    if w&0x7e000000 == 0x34000000: return ('cbnz' if w&0x1000000 else 'cbz')+f' {reg}{d} '+target(signed((w>>5)&0x7ffff,19))
    if w&0x7e000000 == 0x36000000: return ('tbnz' if w&0x1000000 else 'tbz')+f' {reg}{d} #{((w>>19)&31)+32*(w>>31)} '+target(signed((w>>5)&0x3fff,14))
    if w&0xfffffc1f in (0xd63f0000,0xd61f0000):return ('blr' if w & 0x200000 else 'br')+f' x{n}'
    if w == 0xd65f03c0:return 'ret'
    if w&0x3f000000 == 0x39000000 and (w>>22)&3 in (0,1):
        sz=w>>30; return ('ldr' if w&0x400000 else 'str')+('b','h','','')[sz]+f' {"x" if sz==3 else "w"}{d}, [x{n}, #{((w>>10)&4095)<<sz:#x}]'
    if w&0x3fc00000 in (0x29400000,0x29000000) and w>>30 in (0,2):
        s=8 if w>>31 else 4; r='x' if s==8 else 'w'; op='ldp' if w&0x400000 else 'stp'
        return f'{op} {r}{d}, {r}{(w>>10)&31}, [x{n}, #{s*signed((w>>15)&127,7):#x}]'
    if w&0x7f800000 == 0x12800000:return f'movn {reg}{d}, #{(w>>5)&65535:#x}'
    if w&0xffe0fc1f == 0x6a20001f:return f'bics wzr, w{n}, w{m}'
    if w&0x7fe0ffff == 0x6b00001f:return f'cmp {reg}0, {reg}{m}'
    if w == 0x1a9f17e0: return 'cset w0, eq'
    if w&0x7fe0ffe0 == 0x2a0003e0:return f'mov {reg}{d}, {reg}{m}'
    if w&0x7f800000 == 0x52800000:return f'movz {reg}{d}, #{((w>>5)&0xffff)<<(16*((w>>21)&3)):#x}'
    if w&0x1f000000 == 0x11000000:return ('add','adds','sub','subs')[(w>>29)&3]+f' {reg}{d}, {reg}{n}, #{((w>>10)&4095)<<(12*((w>>22)&1)):#x}'
    if w&0x9f000000==0x90000000:return f'adrp x{d}, {hex((a&~4095)+(signed(((w>>29)&3)|(((w>>5)&0x7ffff)<<2),21)<<12))}'
    return '.'


def config(meta):
    enemy = 'assets/AB/Android/battle/enm_pfb_base_0.ab'
    shot = 'assets/AB/Android/battle/prefabs/[uc]projectiles.ab'
    src = ((OLD/'apk-config', enemy, '002-enm_pfb_base_0.ab.jsonl', '90c7e1177db9f01f0a46936e8f735993383f27ad399ee65f6ea9b10b9489cc59'),
           (RUN/'base-apk', shot, '006-[uc]projectiles.ab.jsonl', 'e015515f6e2e20fa10947c28ebb25b2561bf6a607cb8739be7c07cbcc23c2788'))
    exports = OLD/'unity-config'; provenance = json.loads((exports/'manifest.json').read_bytes())['files']
    baseline = json.loads((NAT/'manifest.json').read_bytes()); keys = ('resolved_url','etag','package_bytes','entry_count')
    info = {'apk':{k:baseline[k] for k in keys}, 'entries':{}, 'prefabs':{}}
    for folder, name, exp, digest in src:
        manifest = json.loads((folder/'manifest.json').read_bytes()); need(all(manifest[k]==baseline[k] for k in keys),'APK identity')
        row, = [r for r in manifest['extracted'] if r['path']==name]
        b = (folder/'extracted'/name).read_bytes(); raw = (exports/exp).read_bytes()
        exported, = [r for r in provenance if r['export']==exp]
        need(row['crc32_verified'] and len(b)==row['bytes'] and sha(b)==row['sha256']==exported['sha256'] and not exported['errors'] and sha(raw)==digest,'bundle/export hash')
        cab = cab_bytes(b); info['entries'][name] = {'sha256':sha(b),'existing_jsonl':exp,'jsonl_sha256':digest,'cab_sha256':sha(cab)}
        records = [json.loads(l) for l in raw.splitlines()]; trees = {d['path_id']:d['tree'] for d in records}
        def pid(ptr):
            need(ptr['m_FileID']==0 and ptr['m_PathID'] in trees,'external/missing pointer');return ptr['m_PathID']
        containers, = [d['tree']['m_Container'] for d in records if d['type']=='AssetBundle']
        paths = ['enemies/enemy_1003_ncbow'] if name==enemy else ['[uc]projectiles/projectile_crossbow'+s for s in ('','_logic')]
        for rel in paths:
            path = 'dyn/battle/prefabs/'+rel+'.prefab'; root, = [pid(e['asset']) for k,e in containers if k==path]
            ids = [pid(o['component']) for o in trees[root]['m_Component']]
            if name==enemy:
                ctrl, = [i for i in ids if '_modes' in trees[i]]; mode, = map(pid,trees[ctrl]['_modes']); component = pid(trees[mode]['_attack'])
                need(trees[pid(trees[mode]['m_GameObject'])]['m_Name']=='Default' and component==1607977390229740109,'default attack')
                info['prefabs'][path] = dict(root=root, controller=ctrl, mode=mode)
                fields = {'_damageType':(288,1),'_extraDamageType':(316,0),'_useCachedAtkOnly':(328,0),'_transferSource':(332,0),'_elementDamageType':(232,0),'_attackType':(228,1),'_useDynamicAttackType':(240,0)}
            else:
                component, = [i for i in ids if '_actionController' in trees[i]]; info['prefabs'][path] = dict(root=root)
                shift = 24 if rel.endswith('_logic') else 0
                fields = {k:(i-shift,v) for k,i,v in [('_projectileType',156,0),('_stopWhenSourceInvalid',204,0),('_alwaysHitTraceTargetInTheEnd',208,1)]}
            t = trees[component]; addr,obj = cab_object(cab,component)
            fileid,go = struct.unpack_from('<iq',obj); en = obj[12]; ext,script=struct.unpack_from('<iq',obj,16)
            need(fileid==0 and go==pid(t['m_GameObject']) and en==t['m_Enabled']==1 and t['m_Script']=={'m_FileID':ext,'m_PathID':script}, 'raw object header')
            need(component in [pid(o['component']) for o in trees[go]['m_Component']], 'component ownership')
            values = {k:{'serialized_offset':off,'value':t[k]} for k,(off,value) in fields.items()}
            for k,(off,value) in fields.items(): need(struct.unpack_from('<I',obj,off)[0]==value==t[k],k)
            if name==enemy:
                for tid in (13077,13118):
                    typ=meta.types[tid]; declared=meta.fields[typ['field_start']:typ['field_start']+typ['field_count']]
                    wanted=[f['name'] for f in declared if f['name'].startswith('_') and not f['name'].startswith(('__','_c__'))]; idx=list(t).index(wanted[0]); need(list(t)[idx:idx+len(wanted)]==wanted, 'serialized type signature')
                    info['prefabs'][path].setdefault('matched_field_signatures',{})[typ['name']]=wanted
                key=t['_projectileKey'].encode(); need(key==b'projectile_crossbow' and struct.unpack_from('<I',obj,248)[0]==len(key) and obj[252:252+len(key)]==key,'projectile key'); values['_projectileKey']={'serialized_offset':248,'value':key.decode()}
            else:
                need(go==root and not any(t['_actionController'].values()),'unexpected projectile action settings');values['_actionController']=t['_actionController']
            info['prefabs'][path].update(component=component,owner=go,script=t['m_Script'],cab_object_offset=addr,object_bytes=len(obj),object_sha256=sha(obj),fields=values)
    return info


# Half-open, reviewed spans. Only list selection, hit-time execution and the first
# target-side rejection are in scope. No cast timing or position/tick decoding.
WINDOWS = [
 (90314,0x2e3da24,0x2e3da90),(90314,0x2e3dc04,0x2e3dca8),(90314,0x2e3dcd4,0x2e3dcec),
 (90809,0x2e56a28,0x2e56a38),(90810,0x2e56a90,0x2e56aa0),(90811,0x2e56af8,0x2e56b08),
 (91796,0x2ea7898,0x2ea78d8),(90829,0x2e57200,0x2e57208),(90829,0x2e572c8,0x2e57308),(91797,0x2ea7a0c,0x2ea7a50),
 (96830,0x30088f4,0x300892c),(71441,0x285392c,0x2853950),(71441,0x2853984,0x28539c0),
 (71443,0x2855c80,0x2855ce4),(71443,0x2855d54,0x2855dac),(90822,0x2e519f8,0x2e51a50),
 (63106,0x2552a48,0x2552aa0),(63106,0x2552abc,0x2552ad4),(63106,0x2552bdc,0x2552c20),(96835,0x3008d5c,0x3008dc4),
 (71446,0x28498a0,0x28498f4),(71454,0x285bdf4,0x285bec8),(71298,0x28480b4,0x28480d0),(71301,0x284ba1c,0x284ba38),
 (None,0x7af635c,0x7af637c),(None,0x7af5d80,0x7af5db4),(None,0x7af5f2c,0x7af5f48),
 (65679,0x263f404,0x263f40c),(65680,0x263f40c,0x263f414),(65689,0x263f4f4,0x263f540),
 (100614,0x316a9c4,0x316aa08),(100613,0x316a6f0,0x316a6f8),(100613,0x316a7f4,0x316a854),
 (100612,0x316a584,0x316a5c0),(95120,0x2f647b0,0x2f647c0),(96822,0x30081b8,0x30081c8),
 (96828,0x3008408,0x3008418),(96828,0x3008490,0x3008584),(96828,0x3008608,0x300863c),
 (96831,0x30089ac,0x30089b8),(96831,0x3008a24,0x3008b18),(272979,0x97a4554,0x97a456c),(272980,0x97a0524,0x97a0548),(78247,0x2a79924,0x2a799d4),(78248,0x2a79b48,0x2a79b9c),
 (66670,0x267bae8,0x267bb28),(66670,0x267bb74,0x267bba0),(66670,0x267be0c,0x267be28)]


def native(v):
    m=v.meta; enums={}; slots={}; spans=[]
    listing=['; Candidate static view; columns: virtual address, little-endian uint32 word, selected operands.\n; Register 31 denotes SP or ZR per encoding. .word = not decoded here. No instructions executed.']
    fingerprint=hashlib.sha256()
    for tid,name,want in ((10763,'ON_HIT_OBJECT',0),(13551,'FROM_PROJECTILE',4),(13551,'ALL',63),(9853,'PHYSICAL',1)):
        t=m.types[tid]; f,=[f for f in m.fields[t['field_start']:t['field_start']+t['field_count']] if f['name']==name];off=m.defaults[f['id']]['offset']; byte=m.data[off]
        need(byte==want*2 and byte<128, 'single-byte compressed enum');enums[name]=dict(type_id=tid,field_id=f['id'],offset=off,byte=byte,value=want)
    for typ, pairs in [(13118,{46:90822,66:63106,106:91796,107:90829,112:90809,113:90810}),(14077,{4:96822,5:95120,6:96828,8:96835,9:96831}),(10202,{40:66354}),(11347,{40:75827})]:
        r=struct.unpack_from('<17I8H2I',m.data,m.types[typ]['offset']);target={}
        for slot,mid in pairs.items():
            off=m.header[36]+4*(r[14]+slot); w=struct.unpack_from('<I',m.data,off)[0]
            need(slot<r[22] and w==0x60000001+2*mid and struct.unpack_from('<H',m.data,m.methods[mid]['offset']+28)[0]==slot,'concrete vtable entry');target[str(slot)]=dict(id=mid,method=v.rows[mid][1],entry=hex(v.rows[mid][0]),encoded_at=off,encoded=hex(w))
        slots[m.types[typ]['name']]=target
    reg=v.fields(14077);need(reg['m_cachedAtk']==0x28,'cache field');need(v.rows[272979]==(0x97a4508,'Object.op_Equality') and v.rows[272980]==(0x97a04d8,'Object.op_Inequality'),'Unity comparisons')
    # The fast path tests the class word against 0xa0b; independent corroboration
    # from the concrete class's metadata word (+64) and its virtual method slot 8.
    need(m.types[14077]['unknown_word_64']==0xa0b and v.data[v.offset(0x99dbc01,1)]==0,'preprocess table[0] -> 0x2552c0c')
    for mid,start,end in WINDOWS:
        if mid is not None:
            a,b,label=v.span(mid);need(a<=start<end<=b, f'span outside {mid}')
        else:label='shared handle helper (address only)'
        raw,source=read_code(v,start,end-start);fingerprint.update(struct.pack('<II',start,end)+raw)
        spans.append(dict(method_id=mid,method=label,start=hex(start),end=hex(end),sha256=sha(raw),source=source))
        listing.append(f'\n; {label} ({mid}); [{start:#x},{end:#x})')
        for i,(w,) in enumerate(struct.iter_unpack('<I',raw)):
            at=start+i*4; text=decode(w,at,v.symbols).strip();listing.append(f'{at:08x} {w:08x}  {text if text!="." else ".word"}')
    digest=fingerprint.hexdigest()
    need(digest=='e09592b64d12bd3611bbf94fc8b99f202270ad090802a9fc63569d037bba6c8d','reviewed hit windows changed')
    return dict(enums=enums,concrete_vtables=slots,lib_sha256=sha(v.data),metadata_sha256=m.sha256,cache_field_offset=reg['m_cachedAtk'],jump_table={'address':'0x99dbc01','entry_0':0,'destination':'0x2552c0c','corroborating_type_word':2571},unity_null_comparisons={'UnityEngine.Object.op_Equality':'0x97a4508','UnityEngine.Object.op_Inequality':'0x97a04d8'},windows_sha256=digest,windows=spans), '\n'.join(listing).lstrip()+'\n'


def local_case(hit,trace,source,cached,alive):
    # These are supplied reference-comparison results and a symbolic route, not
    # a game emulator or a model of the damage formula. Zero passes '< 0'.
    target=hit if hit is not None else trace
    if target is None: return target,'none','no modifier: null target'
    if not source and cached<0: return target,'none','no modifier: missing source and cache'
    return target,('source-at-hit' if source else 'cached-atk-no-source'),('alive gate passed; outcome open' if alive else 'modifier rejected: target not alive')


CASES=[
 (('A','B',True,-1,True),('A','source-at-hit','alive gate passed; outcome open')),
 ((None,'B',True,120,True),('B','source-at-hit','alive gate passed; outcome open')),
 ((None,None,True,120,True),(None,'none','no modifier: null target')),
 (('A',None,False,-1,True),('A','none','no modifier: missing source and cache')),
 (('A',None,False,0,True),('A','cached-atk-no-source','alive gate passed; outcome open')),
 (('A',None,False,120,True),('A','cached-atk-no-source','alive gate passed; outcome open')),
 (('A','B',False,120,False),('A','cached-atk-no-source','modifier rejected: target not alive')),
 (('A','B',True,120,False),('A','source-at-hit','modifier rejected: target not alive'))]


def main():
    ap=argparse.ArgumentParser(description=__doc__); group=ap.add_mutually_exclusive_group();group.add_argument('--out',type=Path);group.add_argument('--compare',type=Path);args=ap.parse_args()
    view=Native(); c=config(view.meta); n,asm=native(view);cases=[]
    for inputs,want in CASES:
        actual=local_case(*inputs);need(actual==want,'fixture changed');cases.append(dict(inputs=dict(zip(('hit_target','trace_target','source_nonnull','cached_atk','target_alive'),inputs)),effective_target=actual[0],calculation=actual[1],result=actual[2]))
    report=dict(scope='CN 78.0 普通弩手；冻结基线、无热更覆盖、无外部节点替换。静态选择与条件结果，不是实机帧、伤害量或扣血记录。',
        method='原始 AB 的 stdlib 解包与对象字节 + 已有同 SHA 导出的 JSONL 容器/PPtr/字段名；未执行第三方代码。原生候选映射：冻结 ELF RELA、元数据 token 和具体类型虚表；部分指令为项目既有静态切片重建。',
        selection='默认攻击的 _damageType=1 (PHYSICAL)、_extraDamageType=0、_elementDamageType=0。DoSetData 清列表，跳过额外动作，创建并追加普通伤害节点，再跳过元素分支。CreateDamageNode 槽 107 -> RangedAttack.NewDamageNode；_useCachedAtkOnly=0 走基类工厂 -> ApplyDamage 构造，不是 ApplyCacheAtkDamageFromProjectile。',
        registration='ActionController.Init 循环 ev=0..6，按槽 46 取动作并注册到同一索引。GetProjectileActions 仅 ev=0 返回列表，先经槽 66 预处理。存在 owner 时 ApplyDamage 预处理可从 Entity.get_atk 写 m_cachedAtk；构造初值和预处理无可用来源的写值均为 FP(-1)。缓存非负不是 _useCachedAtkOnly=1 的同义词；不假设每一发缓存值。',
        dispatch='OnHitTarget -> _RunActions(0,hit)。上下文 source=get_source；hit 与 Unity null 相等时才用 traceTarget 作为 target；mainTarget 单独取 traceTarget，ability 单独设置。ActionUtil 取快照、传 FROM_PROJECTILE=4；节点允许 ALL=63，初始前序结果 true 且默认执行条件为 1。实际 Execute 槽为 6。',
        first_target_selection='0x285be3c 是最早可改变收件目标的显式选择：例如 hit=A,trace=B 取 A；hit=null,trace=B 取 B。它本身不取消伤害，且不在 A 仍为非空但 alive=false 时回退。',
        first_damage_rejection='对已选并执行的弩手节点：0x3008498 取 snapshot.target，0x30084b8 调 UnityEngine.Object.op_Equality(target,null)。0x30084bc 检查结果；相等走 0x30084c0 返回 false，绕开所有伤害构造和 Entity.ApplyModifier。之前的来源类型/节点执行条件在默认列表上均满足。',
        source_and_target='target 非 Unity-null 后才看 snapshot.source：存在就走 CalculateDamageBySource，内含 Entity.get_atk；来源为空且 cache<0 返回 false；来源为空且 cache>=0（含零）走 CalculateDamageByAtkNoSource(max(cache,0),...)。来源存在不等于来源 alive，本节点不检来源 alive。Projectile.get_source / get_traceTarget 的共享取引用路径可能返回 null，不是裸指针。两条成功构造路径均仅尝试在目标上 ApplyModifier；其 0x267bafc 对目标虚槽 40 get_alive=false 明确拒绝，随后尚有 isCancelled 等门。',
        first_gap='从静态切到某一发实际结果的首个缺输入是命中时 get_source 和 hit/traceTarget 的引用解析及快照值；未绑定哪次死亡、退场或复用何时改变实例 UID、Unity-null、缓存或 alive，不能把“来源死亡”直接替换成 source=null。即使给定这些输入并过 alive，未闭合的结算边界是具体 modifier 取消/前置处理（0x267bb20、0x267bb7c、0x267bb98）及其后的 HP 写回。本证据止于可证的分叉，不主张正伤害、精确数值或绝对帧。',
        limits='AB 组件类型按字段签名绑定，未解析外部 MonoScript 名；没有整包哈希。缓存是命中时动作节点上的字段，并无“每发私有、永不改写”的证明。共享引用读取有 IsDestroyedOrNull 分支和实例标识比较，并非在 Execute 里查询源的 HP。只验证来源路径、目标选择及否决，不将通过门槛当成掉血。',
        reproduce='从项目根：python -I -S -B tools/verify_crossbow_hit.py --compare runs/2026-11-18-projectiles/crossbow-hit-independent （Git Bash 可用 .venv/Scripts/python.exe）；--out 只能写入新目录。',
        assets=c,native=n,conditional_fixtures=cases)
    output={'evidence.json':(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode(), 'branches.txt':asm.encode()}
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        for name,b in output.items(): (args.out/name).write_bytes(b)
    if args.compare:
        for name,b in output.items():need((args.compare/name).read_bytes()==b,'output mismatch: '+name)
    print('PASS:',len(n['windows']),'static spans;',len(cases),'conditional fixtures;',n['windows_sha256'])


if __name__=='__main__': main()
