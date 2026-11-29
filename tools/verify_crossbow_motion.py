"""CN 78.0 normal crossbow: static resources, static ARM64 reads and Python fixtures only.
Run with the project's venv, -I -B. No game/native method execution or network I/O.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

if not sys.flags.isolated:
    raise SystemExit('Run with python -I -B')
sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))  # trusted project scripts only, never an input directory
from disassemble_battle import Elf, LIB_SHA256, capstone, read_code
from index_metadata import MetadataIndex, SNAPSHOT_SHA256, TYPE, METHOD, require
from extract_operator_timing import small_enum
from export_unity import UnityPy, CompressionHelper, CompressionFlags, decompress_lz4ak

ROOT = TOOLS.parent
RUN = ROOT / 'runs/2026-11-18-projectiles'
BASE = RUN / 'base-apk'
CONFIG = ROOT / 'runs/2026-10-30-H9-6/apk-config'
NATIVE = ROOT / 'runs/2026-11-17-H9-6-independent/apk-native'
BUNDLE = 'assets/AB/Android/battle/prefabs/[uc]projectiles.ab'
ENEMIES = 'assets/AB/Android/battle/enm_pfb_base_0.ab'
TIME = 'assets/bin/Data/globalgamemanagers'
META = 'assets/bin/Data/Managed/Metadata/global-metadata.dat'
SO = 'lib/arm64-v8a/libil2cpp.so'
PINS = {BUNDLE:'73bb1de46e23fd391460f644d776de8a366110950e607f0322284b147b61a45c',
        ENEMIES:'91ed145302bc579e3b8f04cd6878a3ca6fc0d5be2ae59fc9a1bbf5988cf5127f',
        TIME:'6d1ffcec028d346f6c1de06c4a6764d848fb6f272e59a189d9597dbda162220f',
        META:SNAPSHOT_SHA256, SO:LIB_SHA256}

def sha(data): return hashlib.sha256(data).hexdigest()

def load_inputs():
    payload, identity = {}, None
    for folder, keys in [(BASE,(BUNDLE,)), (CONFIG,(ENEMIES,TIME)), (NATIVE,(META,SO))]:
        manifest = json.loads((folder/'manifest.json').read_bytes())
        ident = {k:manifest[k] for k in ('resolved_url','etag','package_bytes','entry_count')}
        require(identity is None or ident == identity, 'Not the same frozen APK')
        identity = ident
        for k in keys:
            entry = next(e for e in manifest['extracted'] if e['path'] == k)
            blob = (folder/'extracted'/k).read_bytes()
            require(entry['crc32_verified'] and len(blob)==entry['bytes'] and sha(blob)==entry['sha256']==PINS[k], k)
            payload[k] = blob
    return payload, identity

def objects(env): return {x.path_id:x for x in env.objects}

def local(ref):
    require(ref['m_FileID']==0, 'Unexpected external object in prefab hierarchy')
    return ref['m_PathID']

def components(ref, objs):
    return [objs[local(x['component'])] for x in ref.read_typetree()['m_Component']]

def get_assets(data):
    CompressionHelper.DECOMPRESSION_MAP[CompressionFlags.LZHAM] = decompress_lz4ak
    env = UnityPy.load(data[ENEMIES]); objs = objects(env)
    key = 'dyn/battle/prefabs/enemies/enemy_1003_ncbow.prefab'
    root = env.container[key]; current = root; chain = [root.path_id]
    for name in ('Default','Body','Attack'):
        tr, = (c for c in components(current,objs) if c.type.name=='Transform')
        children = [objs[local(objs[local(ref)].read_typetree()['m_GameObject'])] for ref in tr.read_typetree()['m_Children']]
        current, = (c for c in children if c.read_typetree()['m_Name']==name)
        chain.append(current.path_id)
    attack, = (o for o in components(current,objs) if o.read_typetree().get('_projectileKey')=='projectile_crossbow')
    require(attack.read_typetree()['m_Enabled']==1,'Attack disabled')
    enemy = dict(container=key, path_ids=chain, attack_component=attack.path_id, projectile_key='projectile_crossbow')
    env = UnityPy.load(data[BUNDLE]); objs = objects(env); refs={}; profile=None
    for suffix in ('','_logic'):
        key='dyn/battle/prefabs/[uc]projectiles/projectile_crossbow'+suffix+'.prefab'; root=env.container[key]
        mv, = (o for o in components(root,objs) if '_fixProjectileHasReached' in o.read_typetree())
        t=mv.read_typetree(); require(local(t['m_GameObject'])==root.path_id and t['m_Enabled']==1,'Movement not attached/enabled')
        current={k:v for k,v in t.items() if k.startswith('_')}
        require(profile is None or current==profile, 'Different logic movement profile'); profile=current
        pobj, = (o for o in components(root,objs) if '_bodyTransform' in o.read_typetree())
        pt=pobj.read_typetree(); require(pt['m_Enabled']==1 and local(pt['m_GameObject'])==root.path_id,'Projectile component detached')
        fingerprint=sha('\n'.join(k for k in pt if k.startswith('_')).encode())
        refs[key]=dict(root=root.path_id, projectile=pobj.path_id, projectile_script=pt['m_Script'], projectile_field_signature=fingerprint,
                       movement=mv.path_id, script=t['m_Script'], script_id=mv.serialized_type.script_id.hex(),
                       external=mv.assets_file.externals[t['m_Script']['m_FileID']-1].path)
    require(profile['_moveType']==1 and profile['_speed']==10 and not any(profile[k] for k in
            ('_onlyReachedInTime','_addInertia','_useDynamicSpeed','_delayToStart','_flyToPredefinedLocation','_comeBack')), 'Wrong movement branch')
    time, = (o.read_typetree() for o in UnityPy.load(data[TIME]).objects if o.type.name=='TimeManager')
    return dict(enemy=enemy, projectiles=refs, profile=profile, time_manager=time)

# Selected intervals [start,end) ONLY for motion/position/reach; never execute them.
# Grouping by metadata id checks method entry binding independently of displaying labels.
WINDOWS = {
 86738: [(0x2cf41d4,0x2cf4210)], 86746: [(0x2cf5c28,0x2cf5ca4)],
 86739: [(0x2cf45c8,0x2cf45e4),(0x2cf460c,0x2cf4664),(0x2cf4874,0x2cf493c),
         (0x2cf4ad0,0x2cf4aec),(0x2cf4b64,0x2cf4b98),(0x2cf4c80,0x2cf4ca4),
         (0x2cf4cd8,0x2cf4d30),(0x2cf4efc,0x2cf4f08),(0x2cf47d8,0x2cf47e0),
         (0x2cf4868,0x2cf4874),(0x2cf4e60,0x2cf4ed0)],
 86751: [(0x2cf4f80,0x2cf500c)], 86731:[(0x2cf3b84,0x2cf3b94)], 86749:[(0x2cf5264,0x2cf5278)],
 71228: [(0x284eb30,0x284eb98)], 71045:[(0x28410c0,0x2841118)],
 71207:[(0x284c118,0x284c134)], 71210:[(0x284c22c,0x284c23c)], 71208:[(0x284c18c,0x284c1d0)],
 71209:[(0x284c2bc,0x284c32c)], 77872:[(0x2a5bfd4,0x2a5bff0)], 77886:[(0x2a5c240,0x2a5c26c)],
 65049:[(0x25d8fd8,0x25d8ff0)], 77890:[(0x2a5c3c0,0x2a5c400)], 78286:[(0x2a7df98,0x2a7dfc4)],
 78285:[(0x2a7defc,0x2a7df54)], 78288:[(0x2a7dec0,0x2a7defc)],
 240696:[(0x8d53344,0x8d533a4),(0x8d533ec,0x8d53464)], 240720:[(0x8d536f4,0x8d53714),(0x8d53744,0x8d5378c)],
 86740:[(0x2cf5610,0x2cf5620)], 71226:[(0x284e85c,0x284e8ac)],
 86747:[(0x2cf6340,0x2cf6360),(0x2cf63b0,0x2cf6440)], 220445:[(0x950f220,0x950f250)],
 71225:[(0x284e4e0,0x284e508)], 220528:[(0x950fe5c,0x950fe78)],
 71349:[(0x284b5cc,0x284b5fc),(0x284b610,0x284b620),(0x284b650,0x284b664)],
 71219:[(0x284e034,0x284e044)], 86718:[(0x2cf3520,0x2cf3530)], 86720:[(0x2cf3604,0x2cf3614)],
}

def static_evidence(elf, m, assets):
    profile=assets['profile']
    root_fields=[]
    for tid,n in [(10774,16),(10775,15)]:
        start=m.types[tid]['field_start']; root_fields.extend(row['name'] for row in m.fields[start:start+n])
    sig=sha('\n'.join(root_fields).encode())
    require(all(x['projectile_field_signature']==sig for x in assets['projectiles'].values()), 'Projectile + SimpleProjectile field signature')
    enum=small_enum(m,12610)['TRACE_TARGET_WITH_SPEED']; require(enum['value']==profile['_moveType'],'MoveType enum mismatch')
    typ=m.types[12612]; typ_row=TYPE.unpack_from(m.data,typ['offset'])
    require(typ_row[4]==m.types[10758]['type_index'] and TYPE.unpack_from(m.data,m.types[12610]['offset'])[3]==typ['type_index'], 'Type hierarchy')
    table=elf.pointer(0xc40bb30); require(elf.pointer(0xc40bb28)==len(m.types) and table==0xc748760,'Field-offset table')
    fields={}; ordered=[]
    for tid, first, count in [(10758,'_rotateToTarget',26),(12612,'_moveType',22)]:
        t=m.types[tid]; rows=m.fields[t['field_start']:t['field_start']+t['field_count']]; p=elf.pointer(table+8*tid)
        offsets=struct.unpack_from(f"<{len(rows)}i",elf.data,elf.offset(p,4*len(rows)))
        require(rows[0]['name']==first,'Field list start'); ordered += [f['name'] for f in rows[:count]]
        fields.update({f['name']:v for f,v in zip(rows,offsets) if 'Hotfix' not in f['name']})
    require(ordered==list(profile),'Serialized field signature differs from BasicMovement + AdvancedMovement')
    for k,v in {'_moveType':0xac,'m_speed':0x15c,'_speed':0xb8,'m_targetMountPoint':0x70,'m_targetPos':0x5c,'m_hasTarget':0xf8,'m_reachedTarget':0x68,'_onlyReachedInTime':0x4c}.items(): require(fields[k]==v,k)
    slots={}; encoded=m.section(36)
    for tid,targets in [(12612,{5:86739,14:71219,20:86740,22:71225,23:86747,24:71228}),(10775,{5:77872,13:65049})]:
        t=m.types[tid]; tr=TYPE.unpack_from(m.data,t['offset']); resolved={}
        for slot,mid in targets.items():
            word=struct.unpack_from('<I',encoded,4*(tr[14]+slot))[0]
            require(word==0x60000001+2*mid and METHOD.unpack_from(m.data,m.methods[mid]['offset'])[8]==slot,'vtable target')
            resolved[slot]=dict(method_id=mid,name=m.methods[mid]['name'],word=hex(word),native_offset=hex(0x140+16*slot))
        slots[t['name']]=resolved
    symbols={}; mods={}; addresses=[]
    for im in struct.iter_unpack('<10I',m.section(42)):
        name=m.name(im[0]);
        if name not in ('Assembly-CSharp.dll','Torappu.Common.dll','mscorlib.dll','UnityEngine.CoreModule.dll'): continue
        rows=[v for v in m.methods if im[2]<=v['type_id']<im[2]+im[3]]; n=max(v['token']&0xffffff for v in rows)
        candidates=elf.module_candidates(n); exact=[c for c in candidates if elf.data.startswith(name.encode()+b'\0',elf.offset(c['name_pointer']))]
        cand,=exact or [c for c in candidates if elf.executable(elf.pointer(c['methods_pointer']+8))]; base=cand['methods_pointer']
        if name=='Assembly-CSharp.dll':
            src=elf.offset(0x9c6f804); require(cand['name_pointer']==0x9c7f804 and bytes(v^0xad for v in elf.data[src:src+len(name)+1])==name.encode()+b'\0','Assembly binding')
        mods[name]=dict(count=n, table=hex(base), binding='plain name' if exact else 'method count / executable table candidate')
        for row in rows:
            p=elf.pointer(base+8*((row['token']&0xffffff)-1));
            if not p: continue
            require(elf.executable(p),'non-code entry in candidate table'); addresses.append(p)
            if row['id'] in WINDOWS: symbols[row['id']]=(p,row,name)
    require(len(symbols)==len(WINDOWS),'Missing native entries')
    instructions={}; lines=[]; recs=[]; cs=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM); addresses=sorted(set(addresses))
    from bisect import bisect_right
    for mid, windows in WINDOWS.items():
        p,row,image=symbols[mid]; name=m.types[row['type_id']]['name']+'.'+row['name'];lines.append(f'\n; {name} metadata={mid} entry={p:#x}')
        for a,b in windows:
            require(p<=a<b<=addresses[bisect_right(addresses,p)],f'Window outside {name}')
            data,spans=read_code(elf,a,b-a); ins=list(cs.disasm(data,a));require(4*len(ins)==len(data),'Undecoded instruction')
            recs.append(dict(method=name,metadata_id=mid,image=image,entry=hex(p),start=hex(a),end_exclusive=hex(b),sha256=sha(data),source_spans=spans))
            lines.append('; ---')
            for i in ins:
                op=(i.mnemonic+' '+i.op_str).strip();instructions[i.address]=op;lines.append(f'{i.address:08x}  {i.bytes.hex()}  {op}')
    for a,op in {0x2cf4648:'ldrb w11, [x9, x8]',0x2cf4894:'ldr x9, [x8, #0x2c0]',0x2cf48b4:'stp s0, s1, [x19, #0x5c]',
                 0x2cf4ce0:'b.ls #0x2cf4efc',0x2cf4f04:'b #0x2cf47d8',0x2cf486c:'bl #0x284c23c',0x2cf4ec4:'ldr x9, [x8, #0x280]',
                 0x284e89c:'ldr x2, [x8, #0x2b0]',0x2cf6400:'bl #0x950f220',0x2cf6428:'ldr x9, [x8, #0x2a0]',
                 0x950f248:'cset w0, ls',0x284e500:'strb w8, [x19, #0x68]',0x2a7dfa0:'tbz w0, #0, #0x2a7dfb8',0x2a7dee4:'bl #0x8d532d8'}.items():
        require(instructions.get(a)==op,f'Unexpected instruction at {a:#x}: {instructions.get(a)}')
    def raw(p,n):return elf.data[elf.offset(p,n):elf.offset(p,n)+n]
    dispatch={}
    for addr,origin,want in [(0x99e35be,0x2cf4664,0x2cf4874),(0x99e35c7,0x2cf5c68,0x2cf5c68)]:
        entry=raw(addr+enum['value']-1,1)[0];require(origin+entry*4==want,'Wrong movement jump target');dispatch[hex(addr)]=dict(byte=entry,target=hex(want))
    radius,=struct.unpack('<f',raw(0x99db49c,4)); eps,=struct.unpack('<f',raw(0x99db27c,4))
    require(raw(0x99db49c,4)==struct.pack('<f',0.1) and raw(0x99db27c,4)==struct.pack('<f',1e-5),'Distance constants')
    # Round..cctor -> InitializeArray source FieldRef -> frozen double powers of ten, not a guessed quantizer.
    word=elf.pointer(elf.pointer(0xc705cb8));require(word==0x8000035b,'Math initializer fieldref')
    ti,fi=struct.unpack_from('<II',m.section(46),8*((word&0x1fffffff)>>1)); owner,=(t for t in m.types if t['type_index']==ti)
    fid=owner['field_start']+fi; offset=m.defaults[fid]['offset'];powers=struct.unpack_from('<16d',m.data,offset)
    require(powers==tuple(10.**i for i in range(16)),'Round digit table')
    return dict(move_type=enum,field_offsets=fields,vslots=slots,modules=mods,windows=recs,dispatch=dispatch,
                radius=radius,normalization_epsilon=eps,round4=dict(field_id=fid,metadata_offset=offset,index=4,factor=powers[4])), '\n'.join(lines)+'\n'

def f(x): return struct.unpack('<f',struct.pack('<f',x))[0]

def squared(v): return f(f(v[2]*v[2])+f(f(v[0]*v[0])+f(v[1]*v[1])))

def cases(assets,ev):
    dt=assets['time_manager']['Fixed Timestep']; raw=int(dt*2**32); dt=f(f(raw)*2**-32)
    speed=assets['profile']['_speed']; radius=ev['radius']; threshold=f(radius*radius); scale=ev['round4']['factor']; step=f(dt*speed)
    def reached(delta):return squared(delta)<=threshold
    rows=[]
    for name,targets,expected in [
        ('inside_before_snap',[(1.08,0,0)],(3,3)),('outside_then_snap',[(1.11,0,0)],(4,4)),
        ('position_write_boundary',[(1.09995,0,0)],(3,4)),('height_only',[(0,0,1.08)],(3,3)),
        ('moving_mount',[(1.08,0,0),(1.5,0,0)],(5,5)),
        ('turning_mount',[(1.08,0,0),(0,1.08,0)],(5,5))]:
        for quantize in (False,True):
            p=(0.,0.,0.); ticks=[]
            for n in range(1,12):
                t=tuple(map(f,targets[min(n,len(targets))-1])); d=tuple(f(x-y) for x,y in zip(t,p)); dist=f(math.sqrt(squared(d)))
                snap=dist<=step
                if snap: proposal=t
                else:
                    require(dist>ev['normalization_epsilon'],'Fixture outside normalized-direction path')
                    proposal=tuple(f(y+f(speed*f(dt*f(x/dist)))) for x,y in zip(d,p))
                p=tuple(f(round(x*scale)/scale) for x in proposal) if quantize else proposal
                delta=tuple(f(x-y) for x,y in zip(t,p)); hit=reached(delta)
                ticks.append(dict(tick=n,target=t,proposal=proposal,position_at_check=p,snap=snap,residual_squared=squared(delta),reached=hit))
                if hit: break
            require(hit and n==expected[int(quantize)],f'Fixture mismatch: {name}/{quantize}')
            if name in ('inside_before_snap','height_only'): require(not snap,'Expected radius-only reach')
            if name in ('outside_then_snap','moving_mount','turning_mount'): require(snap,'Expected snapped reach')
            if name=='turning_mount':
                x,y,_=ticks[1]['position_at_check'];require(0<x<ticks[0]['position_at_check'][0] and y>0,'Second tick did not turn toward new sample')
            rows.append(dict(case=name,deterministic=quantize,first_reached_tick=n,ticks=ticks))
    radius_bits=struct.unpack('<I',struct.pack('<f',radius))[0];checks=[]
    for b,want in [(radius_bits-1,True),(radius_bits,True),(radius_bits+1,False)]:
        dz=struct.unpack('<f',struct.pack('<I',b))[0]; ok=reached((0.,0.,dz));require(ok==want,'Radius ULP boundary');checks.append(dict(dz=dz,float_bits=hex(b),reached=ok))
    return dict(input_dt_raw=raw,delta_seconds=dt,step=step,post_write_radius_z_probes=checks,fixtures=rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group();group.add_argument('--out',type=Path);group.add_argument('--compare',type=Path);args=parser.parse_args()
    inputs,identity=load_inputs(); assets=get_assets(inputs); m=MetadataIndex(inputs[META]); e=Elf(inputs[SO]); static,asm=static_evidence(e,m,assets); fixtures=cases(assets,static)
    report=dict(scope='frozen baseline; static reads + Python component fixtures; no native execution',runtime_verified=False,apk=identity,entry_sha256=PINS,
                tools={p:sha((TOOLS/p).read_bytes()) for p in ('verify_crossbow_motion.py','disassemble_battle.py','native_code_view.py','index_metadata.py','extract_operator_timing.py','export_unity.py','vendor/lz4ak.py')},
                packages=dict(UnityPy=UnityPy.__version__,capstone=capstone.__version__),assets=assets,static=static,python=fixtures,
                limits=['script class structurally bound by ordered serialized fields; external MonoScript not read',
                        'candidate native symbol bindings; no runtime or hotfix validation',
                        'fixture mount positions and effective dt supplied; no inference of level coordinates, birth tick, timeout or downstream effects',
                        'positions are sampled for the reach predicate, before DealReached handling'])
    output={'evidence.json':(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode(),'branches.asm':asm.encode()}
    if args.out:
        out=args.out.resolve();require(out.parent==RUN and out.name.startswith('motion'),'Use a NEW motion* directory under projectiles')
        out.mkdir(exist_ok=False)
        for name,v in output.items():(out/name).write_bytes(v)
    if args.compare:
        for name,v in output.items(): require((args.compare/name).read_bytes()==v,'Reproduction differs: '+name)
    print(json.dumps(dict(status='PASS',windows=len(static['windows']),profile_fields=len(assets['profile']),fixtures=len(fixtures['fixtures']),radius_probes=3,
                          reached_ticks=[(x['case'],x['deterministic'],x['first_reached_tick']) for x in fixtures['fixtures']],compared=bool(args.compare))))

if __name__=='__main__':main()
