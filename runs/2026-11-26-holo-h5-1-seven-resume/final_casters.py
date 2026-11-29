"""Aim Mantra's second deployment at the caster that defeats the three eastern operators."""
from rolling import *
from pinned_inputs import warm
from contextlib import nullcontext

cache={}
threat='w0-f13-a1-n0'
last='w0-f13-a4-n0'
def simulate(job):
    index,root,seed=job;rng=random.Random(seed)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,6980)
    q,cp=cache[root]
    place=rng.choices((6984,7000,7020,7032,7070,7150),weights=(1,1,12,1,1,1))[0]
    turn=rng.choices('lurd',weights=(5,10,4,2))[0]
    skill1=rng.choice((7370,7400,7430,7460,7480,7480,7490,7500,7520))
    skill2=rng.choice((9470,9500,9525,9540,9550,9550,9565,9590,9620,9650,9690,9760))
    lframe=rng.choices((rng.randrange(9258,9359),9282,rng.randrange(9370,9660,2)),weights=(7,5,3))[0]
    lsite=rng.choices(('F7','C6','E5','F5','D9'),weights=(8,2,2,1,1))[0]
    ldir=rng.choice('llrrud')
    wolf_shift=rng.choices((0,-24,-10,-4,4,10,22,46,80),weights=(16,1,1,1,1,1,1,1,1))[0]
    shifts={S:rng.choice((0,0,0,-16,8,22)),M:rng.choice((0,0,0,-16,12,32))}
    a0=[]
    for a in q['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if u==T and f>=6980:
            if k!='put':continue
            a=dict(a,frame=place,direction=face[turn])
        if u==L and f>8900:continue
        if k=='skill' and f>8520:
            a=dict(a,frame=f+(wolf_shift if u==W else shifts.get(u,0)))
        a0.append(a)
    v=plan(dict(q,actions=a0),add=[cast(skill1,T),cast(skill2,T),put(lframe,L,lsite,ldir)])
    b=cp.node(v['actions']);tick=b.hostile.coroutines;extra=[];tcasts=[];lc=False
    def clock():
        nonlocal lc
        tick();f=b.frame
        if f%2:return
        t=b.operators.get(T);l=b.operators.get(L)
        if t and ready(t,f) and skill2+2<=f<skill2+135 and (not tcasts or f-tcasts[-1]>180):
            op=cast(f,T);extra.append(op);b.actions[f].append(op);tcasts.append(f)
        if l and f>lframe and not lc and ready(l,f):
            op=cast(f,L);extra.append(op);b.actions[f].append(op);lc=True
    b.hostile.coroutines=clock;d=b.run();es=d['events']
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    def health(u):return 0 if u in dead else round(b.enemies[u].hp/2**32) if u in b.enemies else 18000
    dh=sum(e.get('damage',0) for e in es if e['kind']=='mantra_attack_hit' and e.get('target')==threat)
    rec=dict(i=index,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'],
             h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,ground=[health(threat),health(last)],damage=round(dh),
             gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),air=sum(e.startswith('w0-f12-') for e in dead),turn=turn,l=lframe)
    return rec,plan(v,add=extra)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
    jobs=[(i,rng.choice(roots),rng.getrandbits(30)) for i in range(n)]
    if not w:warm()
    with (ProcessPoolExecutor(w,initializer=warm) if w else nullcontext()) as pool,(here/f'final-casters-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as logfile:
        results=pool.map(simulate,jobs,chunksize=3) if pool else map(simulate,jobs)
        for v,q in results:
            print(json.dumps(v),file=logfile)
            key=v['root'],v['k'],v['gun'],v['air'],v['turn']
            ranks=((-v['h'],v['f']),(v['f'],-v['h']),(v['damage']-v['h']/3,v['f']))
            if v['stop']=='stage_victory_projected' or any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'final-casters-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
