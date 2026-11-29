"""Deploy Mostima in the first wave to recharge Logos before the first artillery mark."""
from rolling import *
from pinned_inputs import warm

cache={}
def play(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,1660)
    q,cp=cache[root];v=deepcopy(q);fixed=[];extra=[]
    oldB=[a['frame'] for a in v['actions'] if a['operator_id']==B and a.get('kind')=='skill' and 1650<a['frame']<3100]
    earlyB=r.choice((oldB,[r.randrange(2140,2410,7)],[2020,2280,r.randrange(2365,2500,6)]))
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if u==M or u==L and k=='skill' and 2200<=f<5500 or u==T and 1850<=f<3100 or u==B and f in oldB:continue
        if u==E and 2980<f<4000 or u==W and 2980<f<3800:continue
        if u==J and k=='put':continue
        fixed.append(a)
    fixed.extend(cast(f,B) for f in earlyB);v['actions']=sorted(fixed,key=lambda a:a['frame'])
    b=cp.node(v['actions']);tick=b.hostile.coroutines
    ms=r.choices(('E5','F11','D9','E9','C6'),weights=(5,2,2,4,2))[0];md=r.choice(('l','l','u','r','d'))
    es=r.choice(('C6','E5','E9','F11','D9'));ws=r.choice(('F11','F11','E9','C6','D9'))
    tsite=r.choice(('E5','E9','F11','F5','D9','C6'));tface=r.choice(('l','l','r','u','d'))
    reserveT=r.choice((True,False,False));st=r.choice((2680,2770,2860,2990,3100))
    placements=[(r.randrange(1935,2160,6),M,ms,md),
                (r.choice((2680,2820,3040,3056,3170,3230)),E,es,r.choice('rruld')),
                (r.choice((2770,3000,3120,3152,3230)),W,ws,'l')]
    if reserveT:placements.append((st,T,tsite,tface))
    placements.sort()
    draws={};last={};steps=Counter();goals={L:(r.randrange(2360,2720,8),r.randrange(3610,4100,8)), 
        M:(r.choice((2460,2570,2720,2910,3180,3540,4060,4640,4900)),r.choice((0,350,750))), 
        E:(r.choice((3000,3150,3350,3428,3550,3730,3880)),0),W:(r.choice((3180,3320,3404,3470,3590,3720)),0)}
    ttl=r.choice((45,100,210));tileprefs=r.sample(list(tiles),len(tiles));gone=set()
    def add(a):
        extra.append(a);b.actions[a['frame']].append(a)
    def loop():
        tick();f=b.frame
        if f%3:return
        for at,u,t,d in placements:
            if f<at or u in draws or u in b.operators or f<b.ready_at[u]:continue
            if b.dp<b.cards[u]['panel_attributes']['cost']:break
            if tuple(pos(t).values()) in b.occupied():
                if f<at+ttl:continue
                t=next((t for t in tileprefs if tuple(pos(t).values()) not in b.occupied()),None)
            if t:add(put(f,u,t,d));draws[u]=f;break
        if J not in draws and b.inventory.get(J) and b.dp>=40 and f>=5350:
            tile=next((t for t in ('E5','F7','E9','D9','F5','C6','F11') if tuple(pos(t).values()) not in b.occupied()),None)
            if tile:add(put(f,J,tile,'l'));draws[J]=f
        for u in (L,M,E,W,T):
            op=b.operators.get(u)
            if not op or f-last.get(u,-999)<120 or not ready(op,f):continue
            if u!=M and f>5500 and f<9730:continue
            n=steps[u]
            if u==L and f<2000:continue
            if u in goals and n<2 and f<goals[u][n]:continue
            if u==M and n==1 and f<last[u]+2600+goals[M][1]:continue
            add(cast(f,u));last[u]=f;steps[u]+=1
        if 3790<=f<4200 and E in b.operators and E not in gone and f>last.get(E,3900)+400:
            add(out(f,E));gone.add(E)
        if T in draws and T in b.operators and T not in gone and f>max(draws[T]+560,3210) and f<5300:
            add(out(f,T));gone.add(T)
    b.hostile.coroutines=loop;d=b.run();ev=d['events'];killed={e['target']:e['frame'] for e in ev if e['kind']=='enemy_killed'}
    enemy='w0-f0-a9-n0';sponsor='w0-f4-a0-n0'
    def health(k):return round(b.enemies[k].hp/2**32) if k in b.enemies and k not in killed else 0 if k in killed else 95000
    loss=next(((e['target'],round(e['hp'])) for e in ev if e['kind']=='enemy_escaped'),('',0))
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],site=ms,gun=killed.get(enemy),drop=killed.get(sponsor),gh=health(enemy),sh=health(sponsor),loss=loss,
             logos=next((e['frame'] for e in ev if e['kind']=='operator_defeated' and e['operator_id']==L),d['through_frame']),
             lc=[e['frame'] for e in ev if e['kind']=='skill_pressed' and e.get('operator_id')==L and e['frame']<5200])
    return rec,plan(v,add=extra)

if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.getrandbits(30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'opening-aura-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as sink:
        for v,q in pool.map(play,jobs,chunksize=3):
            print(json.dumps(v),file=sink);key=v['root'],v['site'],bool(v['gun']),bool(v['drop']),len(v['lc'])
            scores=((v['k'],v['f']),(-v['sh']-v['gh'],v['k']),(v['logos'],v['k']))
            if any(x>best.get((key,j),()) for j,x in enumerate(scores)):
                (here/f'opening-aura-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,x in enumerate(scores):best[key,j]=max(best.get((key,j),()),x)
