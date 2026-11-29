"""Keep the full nine-hit Marcille chant and insert a Volcano with measured affordable deployment and SP."""
from rolling import *
cache={}
def trial(job):
    i,root,tile,floor,delay,direction,most,bait,replace=job
    cut=7450
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,cut)
    q,cp=cache[root];v=dict(q,actions=[a for a in q['actions'] if a['frame']<cut or a['operator_id']!=E])
    b=cp.node(v['actions']);base=b.hostile.coroutines;seen=None;bought=None;activated=None;fixed=[]
    def add(a):b.actions[a['frame']].append(a);fixed.append(a)
    if most:add(cast(most,M))
    def tick():
        nonlocal seen,bought,activated
        base();f=b.frame
        if f%2:return
        if not bought and f>=floor and f>=b.ready_at[E] and E not in b.operators:
            who=next((a for a in b.operators.values() if (a.row,a.col)==tuple(pos(tile).values())),None)
            if who and (not replace or who.uid not in (L,T,W) or who.uid==W and f<8150):return
            cost=int(b.cards[E]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[E])))
            if cost<=b.dp+(min(who.paid//2,int(who.card['panel_attributes']['cost'])) if who else 0):
                if who:add(out(f,who.uid))
                add(put(f,E,tile,direction));bought=f
        elif bought and not activated and E in b.operators and ready(b.operators[E],f):
            if seen is None:seen=f
            if f-seen>=delay:add(cast(f,E));activated=f
        if bait and f>=8820 and L not in b.operators and f>=b.ready_at[L] and b.dp>=int(b.cards[L]['panel_attributes']['cost']*1.5) and not any(a.get('operator_id')==L and 'row' in a for a in fixed):
            xy=pos(bait)
            if (xy['row'],xy['col']) not in b.occupied():add(put(f,L,bait,'l'))
        if f>=9000 and L in b.operators and ready(b.operators[L],f) and not any(a.get('operator_id')==L and a.get('kind')=='skill' for a in fixed):
            add(cast(f,L))
    b.hostile.coroutines=tick;d=b.run();dead={e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
    h=lambda ids:sum(round(b.enemies[k].hp/2**32) for k in ids if k in b.enemies and k not in dead)
    a2=[f'w0-f12-a{x}-n0' for x in (0,1)];wa=[f'w0-f11-a{x}-n0' for x in (8,9,10)]
    r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],a2=sum(u in dead for u in a2),h2=h(a2),tail=h(wa),hp=round(sum(e.hp for e in b.live.values())/2**32),deployed=bought,volcano=activated,site=tile,
           loss=next(((e['target'],round(e['hp'])) for e in d['events'] if e['kind']=='enemy_escaped'),None))
    return r,plan(v,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);best={}
    jobs=[]
    for i in range(n):
        tile=rng.choices(('C6','D9','E9','F11','E5','F5','F7'),(13,6,2,3,3,1,1))[0]
        job=(i,rng.choice(roots),tile,rng.randrange(7460,9440,15),rng.choice((0,0,0,25,50,90,145,240,320)),rng.choice(('d','u','l','r')),
             rng.choice([0,0,0,0,*range(8380,8650,25)]),rng.choice(('', '', '', 'D9','F11','C6','E9','E5')),rng.choice((True,True,False)))
        jobs.append(job)
    with ProcessPoolExecutor(w) as pool,(here/f'east-volcano-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for r,q in pool.map(trial,jobs,chunksize=5):
            print(json.dumps(r),file=log)
            key=r['root'],r['site'],r['a2'],r['k']
            vals=((r['f'],-r['hp']),(-r['h2'],-r['hp']),(-r['hp'],r['f']))
            if any(v>best.get((key,j),()) for j,v in enumerate(vals)):
                (here/f'east-volcano-{tag}-{r["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,v in enumerate(vals):best[key,j]=max(v,best.get((key,j),()))
