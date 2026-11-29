"""Sweep the final S3 delay one legal frame at a time with all other buttons held fixed."""
from rolling import *
from pinned_inputs import warm
cache={}
def play(job):
    name,gap=job
    if name not in cache:
        q=load(name);cache[name]=q,Checkpoint(q,8850)
    q,cp=cache[name];v=deepcopy(q)
    v['actions']=[a for a in v['actions'] if not(a['operator_id']==W and a.get('kind')=='skill' and a['frame']>=8850)]
    b=cp.node(v['actions']);clock=b.hostile.coroutines;extra=[];first=None;actual=None
    def tick():
        nonlocal first,actual
        clock();f=b.frame;a=b.operators.get(W)
        if actual is not None or not a or not ready(a,f):return
        if first is None:first=f
        if f-first>=gap:
            ac=cast(f,W);extra.append(ac);b.actions[f].append(ac);actual=f
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={x['target'] for x in es if x['kind']=='enemy_killed'}
    loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),('',0))
    v0=dict(root=name,gap=gap,cast=actual,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(x.hp for x in b.live.values())/2**32)+loss[1],loss=loss,
          air=sum(k.startswith('w0-f12-') for k in dead),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),gr=sum(f'w0-f13-a{n}-n0' in dead for n in range(5)))
    return v0,plan(v,add=extra)
if __name__=='__main__':
    w,tag,maxgap=map(int,sys.argv[1:4]);roots=sys.argv[4:];best={}
    # Interleave each residue class to test the entire feasible span in the first quarter.
    gaps=[n for residue in (0,3,1,4,2,5) for n in range(residue,maxgap+1,6)]
    jobs=[(root,g) for g in gaps for root in roots]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'wolf-grid-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for idx,(v,q) in enumerate(pool.map(play,jobs,chunksize=3)):
            v['i']=idx;print(json.dumps(v),file=log);key=v['root'],v['k'],v['gr'],v['gun'],v['air']
            ranks=((v['f'],-v['h']),(-v['h'],v['f']))
            if any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'wolf-grid-{tag}-{idx}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
