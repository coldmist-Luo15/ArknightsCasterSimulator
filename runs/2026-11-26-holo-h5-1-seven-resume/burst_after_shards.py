"""Move a charged caster onto the F5 approach during a planned north-lane stun."""
from rolling import *

cache={}
north='w0-f11-a7-n0'


def test(job):
    i,root,seed=job
    rng=random.Random(seed)
    if root not in cache:
        q=load(root)
        cache[root]=q,Checkpoint(q,7420)
    q,cp=cache[root]
    bait=rng.choices((L,E,None),weights=(6,4,1))[0]
    hitter=E if bait in (L,None) else L
    start=rng.choice(range(8030,8825,10))
    site=rng.choices(('F5','C6','F7','E9','D9','E5','F11'),weights=(14,10,3,1,2,1,1))[0]
    direction=rng.choice('dldru' if site=='F5' else 'lurd')
    prefund=rng.choice((0,0,0,1))
    targettime=rng.choice(range(8375,8540,3))
    bstart=targettime-467
    mtime=rng.choice((8210,8325,8427,8500,8550,8605,8605,8680,8775))
    wtime=rng.choice((8880,8930,8990,9066,9066,9140,9210))
    keep_snow=rng.choice((0,1,1,1))
    sb=rng.choice((7782,7782,7782,7820,7900,8005,8100))
    base=[a for a in q['actions'] if a['frame']<7420]
    # Keep the E9 caster's existing skill button; the C6 unit is deliberately rotated.
    trunk=[a for a in q['actions'] if a['operator_id']==T and 7420<=a['frame']<7800]
    if bait:
        trunk.append(put(rng.choice((7558,7560,7562,7564,7566,7568)),bait,'C6','r'))
        if rng.random()<.79:trunk.append(out(rng.choice((7579,7581,7590,7630,7655,7663)),bait))
    trunk.extend([cast(sb,S),cast(bstart,B),cast(mtime,M),cast(wtime,W)])
    if not keep_snow:trunk.append(out(8674,S))
    if rng.random()<.63:trunk.append(cast(rng.choice(range(8525,8930,7)),B))
    v=dict(q,actions=sorted(base+trunk,key=lambda a:a['frame']))
    b=cp.node(v['actions'])
    orig=b.hostile.coroutines
    placed=None;last=-999;fixed=[];sold=set()
    spare=rng.choice((0,0,0,7,15))
    wait=rng.choice((0,0,0,24,60,120,180))
    has_sp=None
    north_entered=False
    uses=0
    reinforcements=rng.choice((False,True,True))
    reserve_tile=rng.choice(('F7','C6','E5','E9','D9','F11'))

    def add(a):
        fixed.append(a)
        b.actions[a['frame']].append(a)

    def buy(f,u,t,dr,displace):
        if u in b.operators or f<b.ready_at[u]:return False
        cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
        cell=tuple(pos(t).values())
        current=next((a for a in b.operators.values() if (a.row,a.col)==cell),None)
        if current and (not displace or current.uid==J):return False
        if b.dp+(current.paid//2 if current else 0)<cost:return False
        if current:add(out(f,current.uid));sold.add(current.uid)
        add(put(f,u,t,dr))
        return True

    def step():
        nonlocal placed,has_sp,last,north_entered,uses
        orig();f=b.frame
        if f%3:return
        if prefund and 7970<=f<8400 and T in b.operators and T not in sold and b.dp<26:
            add(out(f,T));sold.add(T)
        if placed is None and f>=start and buy(f,hitter,site,direction,True):placed=f
        if f>=9050 and reinforcements:
            for u in (S,E,L,B,T,M,W):
                if u==hitter or u in sold or not b.paid_count[u] or b.dp<40+spare:continue
                if buy(f,u,reserve_tile,'l',False):
                    sold.add(u);break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards:continue
            if u==hitter and placed is not None and f-last>100 and ready(a,f):
                if has_sp is None:has_sp=f
                if f-has_sp>=wait:
                    add(cast(f,u));uses+=1;last=f;has_sp=None
            if f>=9225 and f%15==0 and u!=hitter and ready(a,f):
                add(cast(f,u))
    b.hostile.coroutines=step
    d=b.run(); es=d['events']; dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    livehp=lambda uid:0 if uid in dead else round(b.enemies[uid].hp/2**32) if uid in b.enemies else 99999
    jr=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==J),None)
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],jloss=jr,
             guns=sum(x in dead for x in (north,'w0-f11-a6-n0','w0-f9-a1-n0')),hs=livehp(north),
             h2=livehp('w0-f12-a0-n0')+livehp('w0-f12-a1-n0'),hp=round(sum(e.hp for e in b.live.values())/2**32),
             bait=bait,hitter=hitter,site=site,at=placed,opened=uses,
             a2=sum(x.startswith('w0-f12-') for x in dead))
    return rec,plan(v,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'shardburst-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for r,v in pool.map(test,[(i,rng.choice(roots),rng.randrange(2**31)) for i in range(n)],chunksize=3):
            key=r['root'],r['a2'],r['guns'],r['k'],r['site'],bool(r['opened'])
            score=r['f'],-r['hp'],-r['h2']
            if score>best.get(key,()) or r['stop']=='stage_victory_projected':
                best[key]=score
                (here/f'shardburst-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
            print(json.dumps(r),file=log)
