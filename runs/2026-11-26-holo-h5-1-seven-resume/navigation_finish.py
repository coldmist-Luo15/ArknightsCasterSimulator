"""Resample fear paths, sharing the full 8300-frame opening among identical-prefix fixed lines."""
from rolling import *
from pinned_inputs import warm
from tools.run_caster_seeds import trial_seeds
from contextlib import nullcontext
import os

data={}
def replay(job):
    idx,bs,ms,names=job
    for name in names:
        if name not in data:data[name]=load(name)
    base=dict(data[names[0]],battle_random_seed=bs,map_random_seed=ms)
    cp=Checkpoint(base,8300);out=[]
    for index,name in enumerate(names):
        q=dict(data[name],battle_random_seed=bs,map_random_seed=ms)
        if cp.playable:
            b=cp.node(q['actions']);d=b.run()
        else:
            if index:break
            b=cp.prefix;d=cp.prefix_report
        ev=d['events'];dead={e['target'] for e in ev if e['kind']=='enemy_killed'}
        leak=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
        v=dict(i=idx*len(names)+index,root=name,battle=bs,map=ms,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],
               loss=leak,air=sum(k.startswith('w0-f12-') for k in dead),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)))
        out.append((v,q))
    return out
if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:4]);roots=tuple(sys.argv[4:]);template=load(roots[0])
    shared=lambda q:[a for a in q['actions'] if a['frame']<8300]
    assert all(shared(load(k))==shared(template) for k in roots)
    wars=(919131637,919131637,919131637,1501685710,2092199582)
    if os.environ.get('ARK_SEVEN_NAV_WARS'):
        wars=tuple(map(int,os.environ['ARK_SEVEN_NAV_WARS'].split(',')))
    jobs=[(i,wars[i%len(wars)],m,roots) for i,(_,m) in enumerate(trial_seeds(n,tag))]
    best={};path=here/f'nav-finish-{tag}.jsonl'
    def ranks(v):return ((v['k'],v['f'],-v['h']),(-v['h'],v['f']))
    old=[json.loads(line) for line in path.read_bytes().splitlines() if line.endswith(b'}')] if path.is_file() else []
    done={v['i'] for v in old}
    for v in old:
        key=v['root'],v['battle'],v['gun'],v['air'],v['gr']
        for j,s in enumerate(ranks(v)):best[key,j]=max(s,best.get((key,j),()))
    jobs=[job for job in jobs if not all(job[0]*len(roots)+j in done for j in range(len(roots)))]
    if not w:warm()
    with (ProcessPoolExecutor(w,initializer=warm) if w else nullcontext()) as pool,path.open('a',encoding='utf8',buffering=1) as log:
        results=pool.map(replay,jobs,chunksize=1) if pool else map(replay,jobs)
        for rows in results:
            for v,q in rows:
                if v['i'] in done:continue
                print(json.dumps(v),file=log)
                key=v['root'],v['battle'],v['gun'],v['air'],v['gr']
                if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks(v))):
                    (here/f'nav-finish-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                    for j,s in enumerate(ranks(v)):best[key,j]=max(s,best.get((key,j),()))
