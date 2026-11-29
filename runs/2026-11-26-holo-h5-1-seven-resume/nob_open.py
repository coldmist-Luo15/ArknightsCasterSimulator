"""Use Nymph in Marcille's early roster slot and retain Volcano for the sponsor."""
from rolling import *
from arkengine.caster_catalog import caster_loadout_options,pick_caster
cache={};catalog=None


def test(job):
    global catalog
    i,root,slot,branch,seed=job;r=random.Random(seed)
    if catalog is None:catalog=caster_loadout_options(tables)
    key=root,slot,branch
    if key not in cache:
        q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=1400],squad={B:pick_caster(catalog,N,slot,branch=branch)})
        cache[key]=q,Checkpoint(q,1400)
    q,cp=cache[key];b=cp.node(q['actions'],end=6750);old=b.hostile.coroutines
    np=r.choices(('F5','D9','E9','C6','F11','E5'),weights=(9,12,4,5,2,3))[0]
    ndr=r.choice(('r','d','r','l','u')) if np!='D9' else r.choice(('u','u','r','l'))
    ts=r.choice([t for t in ('E5','E5','E5','F5','C6') if t!=np])
    wt='F11' if np!='F11' else 'D9';mt=r.choice([t for t in ('E9','D9','E9','F7') if t not in (wt,np)])
    et=r.choice([t for t in ('F7','F7','E9','F5','D9','C6') if t not in (wt,mt,np)])
    rf=r.choice((1560,1610,1657,1670,1670,1705));rt=r.choice((2590,2660,2700,2750,2820,2930))
    nl=r.choice((0,0,0,2710,2930,3100,3300))
    lf=r.choice(range(2670,2960,14));lr=r.choice((0,0,3030,3090,3140,3300))
    places={N:(r.choice(range(1480,1740,13)),np,ndr),T:(r.choice(range(1800,2040,9)),ts,'l'),
            W:(r.choice(range(2740,3190,17)),wt,'l'),M:(r.choice(range(3060,3380,17)),mt,'l'),
            E:(r.choice(range(2810,3210,17)),et,r.choice('lludr'))}
    base=[out(rf,S),cast(lf,L),out(rt,T)]
    if lr:base.append(out(lr,L))
    if nl:base.append(out(nl,N))
    aim={N:r.choice(range(1580,2340,18)),T:r.choice(range(2100,2370,12)),W:r.choice(range(3120,3770,17)),
         M:r.choice(range(4000,4950,22)),E:r.choice(range(3210,3620,13)),S:5600}
    trigger=r.choice(('any','any','large','fresh'))
    allacts=[];bought={};last={};used=Counter();fixed=q['actions']+base
    for a in base:b.actions[a['frame']].append(a)
    ss=r.choice(('F5','E5','F7'));js=r.choice([t for t in ('E5','E5','F5','F7','C6') if t!=ss])
    def add(a):allacts.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u,(at,t,dr) in sorted({**places,S:(rf+3677,ss,'r'),J:(4880,js,'l')}.items(),key=lambda x:x[1][0]):
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]) or u==J and not b.inventory.get(J,0):continue
            if tuple(pos(t).values()) in b.occupied():continue
            price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if b.dp>=price:add(put(f,u,t,dr));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in aim or f<aim[u] or f-last.get(u,-999)<42:continue
            if u==N:
                h=a.handler
                if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
                if slot==2:
                    arr=b.targets(a,h.cells[0])
                    if not arr:continue
                    if trigger=='large' and f<3400 and arr[0].id not in ('w0-f0-a9-n0','w0-f0-a2-n0','w0-f0-a3-n0'):continue
                    if trigger=='fresh' and getattr(arr[0].cursor,'fear',None):continue
            elif not ready(a,f):continue
            add(cast(f,u));last[u]=f;used[u]+=1
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    early={k:round(e.hp/2**32) for k,e in b.live.items() if k.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-'))}
    rec=dict(i=i,root=root,slot=slot,branch=branch,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop='w0-f4-a0-n0' in dead,
             front=sum(k.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-')) for k in dead),early=early,
             gun='w0-f0-a9-n0' in dead,six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),alive=list(b.operators),np=np)
    return rec,plan(q,add=base+allacts)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
    jobs=[(i,rng.choice(roots),rng.choice((2,2,3,3)),rng.choice(('PRI-X','PRI-Y')),rng.randrange(2**31)) for i in range(n)]
    with ProcessPoolExecutor(w) as pool,(here/f'nobopen-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for r,v in pool.map(test,jobs,chunksize=4):
            key=(r['root'],r['slot'],r['np'],r['front'],r['gun'],r['drop'],r['six'])
            score=r['f'],r['k'],-sum(r['early'].values())
            if score>best.get(key,()):
                best[key]=score;(here/f'nobopen-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
            print(json.dumps(r),file=log)
