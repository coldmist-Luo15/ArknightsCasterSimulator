"""Open from the east against the four starting casters with alternative cannon terms."""
from rolling import *
cache={}


def trial(job):
    i,name,seed=job
    rng=random.Random(seed)
    if name not in cache:
        q=load(name);cache[name]=q,Checkpoint(q,240)
    q,cp=cache[name];b=cp.node(q['actions'],end=3910)
    first=rng.choices((S,E,W,B),weights=(8,5,3,1))[0]
    order=[first]
    while len(order)<5:
        choices=[u for u in (S,L,B,T,E,W,M) if u not in order]
        order.append(rng.choices(choices,weights=[5 if u in (S,W,E) else 3 if u in (T,L) else 1 for u in choices])[0])
    first_tile = rng.choices(('F11','E9','D9','F7'),weights=(10,3,4,1))[0]
    route = {first:first_tile}
    for u in order[1:]:
        opts=[t for t in ('F11','D9','E9','F7','C6','F5','E5') if t not in route.values()]
        route[u]=rng.choices(opts,weights=[5 if t in ('F11','D9','E9') else 1 for t in opts])[0]
    dirs={u:rng.choice('llldru') for u in order}
    held={u:rng.choice((0,0,0,15,50,100,165)) for u in order}
    cost_slow='global_costrecovery_2' in q['recal_rune_ids']
    aims={S:rng.choice(range(615 if not cost_slow else 957,1310,13)),W:rng.choice(range(730,1380,20)),
          E:rng.choice(range(660,1390,16)),B:rng.choice(range(720,1440,20)),T:0,M:0,L:0}
    sell=rng.choice((None,None,None,first,order[1]))
    sell_at=rng.choice((1360,1475,1620,1730,1945,2150,2300))
    bstop=rng.choice((0,0,90,180,290,385))
    bought={}; pressed={}; fixed=[]; sold=False;orig=b.hostile.coroutines
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def process():
        nonlocal sold
        orig();f=b.frame
        if f%4:return
        if sell and not sold and sell in b.operators and sell in pressed and f>=sell_at:
            add(out(f,sell));sold=True
        for u in order:
            if u in bought:continue
            cost=int(b.cards[u]['panel_attributes']['cost'])
            if b.dp>=cost and f>=held[u]+240:
                add(put(f,u,route[u],dirs[u]));bought[u]=f
            break
        for u,a in tuple(b.operators.items()):
            if f<aims.get(u,0) or f-pressed.get(u,-999)<135 or not ready(a,f):continue
            add(cast(f,u));pressed[u]=f
            if u==B and bstop:add(cast(f+bstop,B))
    b.hostile.coroutines=process;d=b.run()
    es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    foot=sum(x.startswith(('w0-f1-','w0-f2-','w0-f3-')) for x in dead)
    leaders=sum(x in dead for x in (f'w0-f0-a{v}-n0' for v in (4,5,6,7)))
    r=dict(i=i,root=name,k=d['kills'],f=d['through_frame'],stop=d['stop'],scheduled=d['scheduled'],foot=foot,
           leaders=leaders,alive=list(b.operators),core={k:round(e.hp/2**32) for k,e in b.live.items() if k.startswith('w0-f0-')},
           loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),dp=b.dp,first=first,tile=first_tile)
    return r,plan(q,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]); roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'eastopen-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as save:
        for rec,q in pool.map(trial,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=6):
            key=(rec['root'],rec['first'],rec['tile'],rec['foot'],rec['leaders'],tuple(rec['alive']))
            score=(rec['f'],rec['k'],-sum(rec['core'].values()))
            if score>best.get(key,()):
                best[key]=score;(here/f'eastopen-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=save)
