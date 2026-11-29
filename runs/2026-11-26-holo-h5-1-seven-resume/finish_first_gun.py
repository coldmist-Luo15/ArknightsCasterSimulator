"""Start east-side fire during the 15/16 opening and leave a squad for the sponsor."""
from rolling import *
cache={}


def test(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);q=dict(q,actions=[a for a in q['actions'] if a['frame']<2451])
        cache[root]=q,Checkpoint(q,2451)
    q,cp=cache[root];b=cp.node(q['actions'],end=7000);old=b.hostile.coroutines
    gun='w0-f0-a9-n0';sp='w0-f4-a0-n0'
    et=r.choices(('D9','C6','F11','E9','E5','F7'),weights=(12,9,3,7,4,2))[0]
    wt=r.choice([s for s in ('F11','F11','E9','D9','F7','C6') if s!=et])
    mt=r.choice([s for s in ('E9','E9','D9','F7','C6','F5') if s not in (wt,et)])
    efirst=r.choice((True,True,False));ret=r.choice((2460,2490,2520,2590,2670))
    q1=plan(q,add=[out(ret,T)])
    fixed=[];b.actions[ret].append(out(ret,T));bought={};last={};seen={};used=Counter()
    lp=r.choice(range(2708,2830,5));prefer=r.choice(('any','any','gun','gun','fresh'))
    places={E:(r.choice(range(2452,2720,13) if efirst else range(2670,3130,15)),et,r.choice('rulld')),
            W:(r.choice(range(2590,3200,17) if efirst else range(2452,2750,13)),wt,'l'),
            M:(r.choice(range(2910,3580,19)),mt,'l')}
    eas=r.choice((0,0,0,15,36,70,105));ewait=r.choice((0,0,0,150,350))
    aims={W:r.choice(range(2800,3640,17)),M:r.choice(range(3650,4950,21)),L:lp,N:r.choice((2451,2510,2610,2720)),E:0,S:5530,T:6500}
    sspot=r.choice(('E5','F5','F7','C6'));jspot=r.choice([t for t in ('E5','E5','F7','F5','D9','C6') if t!=sspot])
    places[S]=(r.choice(range(5240,5440,15)),sspot,'r');places[J]=(r.choice(range(4550,5470,25)),jspot,'l')
    places[T]=(r.choice(range(6170,6610,25)),r.choice(('F7','D9','E9','C6')),'l')
    release=r.choice((0,0,0,40,120,240));after_gun=r.choice((0,0,45,120,500))
    refunded=set();died_at=None;delay_free=r.choice((False,True));eout=None
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal died_at,eout
        old();f=b.frame
        if f%3:return
        gg=b.enemies.get(gun)
        if gg and not gg.alive and died_at is None:died_at=f
        if died_at and f>=died_at+after_gun and L in b.operators and L not in refunded and delay_free:
            add(out(f,L));refunded.add(L)
        if eout and f>=eout and E in b.operators and E not in refunded:add(out(f,E));refunded.add(E)
        for u,(at,t,dr) in sorted(places.items(),key=lambda x:x[1][0]):
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]) or u==J and not b.inventory.get(J):continue
            if tuple(pos(t).values()) in b.occupied():continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp>=cost:add(put(f,u,t,dr));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in aims or f<aims[u] or f-last.get(u,-999)<48:continue
            if u==N:
                h=a.handler
                if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
                arr=b.targets(a,h.cells[0])
                if not arr:continue
                if prefer=='gun' and gg and gg.alive and arr[0].id!=gun and f<3350:continue
                if prefer=='fresh' and getattr(arr[0].cursor,'fear',None):continue
            elif not ready(a,f):continue
            if u==E:
                if f<bought.get(u,0)+ewait:continue
                seen.setdefault(u,f)
                if f-seen[u]<eas:continue
                if release:eout=f+450+release
            add(cast(f,u));last[u]=f;used[u]+=1
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],gun=dead.get(gun),drop=dead.get(sp),
             hgun=round(b.enemies[gun].hp/2**32),sponsor=round(b.enemies[sp].hp/2**32) if sp in b.enemies else 95000,
             six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),alive=list(b.operators),dp=b.dp,et=et,wt=wt,mt=mt)
    return rec,plan(q1,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);keep={}
    with ProcessPoolExecutor(w) as pool,(here/f'finishgun-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for rec,q in pool.map(test,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=4):
            key=rec['root'],rec['k'],rec['six'],tuple(rec['alive']),bool(rec['gun']),bool(rec['drop'])
            score=(rec['f'],-rec['sponsor'],-(rec['gun'] or 20000))
            if score>keep.get(key,()):
                keep[key]=score;(here/f'finishgun-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=log)
