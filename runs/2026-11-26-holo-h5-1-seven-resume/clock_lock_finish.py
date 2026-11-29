"""Front-load Mostima's first cast to seek a third S3, or save the second cast for the ground wave."""
from rolling import *
from pinned_inputs import warm

cache={}
def check(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,3750)
    q,cp=cache[root]
    fast=r.random()<.64
    first=r.choices((3750,3840,3970,4120,4280,4490,4900),weights=(10,3,4,3,2,1,2))[0]
    second=r.choice((0,0,0,0,7060,7240,7440,7620,7880)) if fast else r.randrange(8850,9950,6)
    third=r.choice((0,0,0,9900,10000,10125,10265))
    w_first=r.choice((0,0,0,-55,22,90))
    w_second=r.choice((0,0,0,-160,-80,-35,35,100,180,290))
    s_second=r.choice((0,0,0,-50,-18,18,55))
    acts=[]
    for a in q['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if u==M and f>=3750 and k in ('skill','withdraw'):continue
        if k=='skill' and u==W and f>3800:a=dict(a,frame=f+(w_first if f<8000 else w_second))
        if k=='skill' and u==S and f>8000:a=dict(a,frame=f+s_second)
        acts.append(a)
    v=dict(q,actions=sorted(acts,key=lambda a:a['frame']))
    b=cp.node(v['actions']);old=b.hostile.coroutines;added=[];seen=[];last=False
    def observe():
        nonlocal last
        old();f=b.frame;a=b.operators.get(M)
        if a is None or len(added)>=3:return
        available=ready(a,f)
        if available and not last:seen.append(f)
        last=available
        if available and f>=(first,second,third)[len(added)] and (not added or f-added[-1]['frame']>120):
            act=cast(f,M);b.actions[f].append(act);added.append(act)
    b.hostile.coroutines=observe;d=b.run();es=d['events']
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    dmg=sum(e.get('damage',0) for e in es if e.get('target')=='w0-f13-a1-n0' and e.get('operator_id')==M)
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'],
             h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,ready=seen,uses=[a['frame'] for a in added],m_damage=round(dmg),
             air=sum(e.startswith('w0-f12-') for e in dead),guns=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)),drop='w0-f4-a0-n0' in dead)
    return rec,plan(v,add=added)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.getrandbits(32)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'clock-lock-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(check,jobs,chunksize=3):
            print(json.dumps(v),file=log)
            key=v['root'],len(v['uses']),v['guns'],v['air'],v['drop']
            ranks=((v['k'],-v['h']),(v['f'],-v['h']),(-v['h'],v['k']),(v['m_damage']-v['h']/10,v['k']))
            if v['stop']=='stage_victory_projected' or any(x>best.get((key,j),()) for j,x in enumerate(ranks)):
                (here/f'clock-lock-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(ranks):best[key,j]=max(x,best.get((key,j),()))
