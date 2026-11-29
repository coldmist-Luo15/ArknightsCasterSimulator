"""Keep Eyja out of the first lethal A1 volley and deploy her from the safe side of the crossing."""
from math import hypot
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()
wing={'w0-f11-a9-n0','w0-f11-a10-n0','w0-f12-a0-n0','w0-f12-a1-n0'}

def apply(b,p):
    t,latest,first_tiles,min_cost,skill,wait,t1,retreat, w3 = p
    old=b.hostile.coroutines;outcomes=[];land=False;ignite=False
    for f,u in ((8473,E),(8708,E),(7480,T),(9031,W),(9550,T)):
        b.actions[f]=[a for a in b.actions[f] if a['operator_id']!=u]
    for a in (cast(t1,T),cast(w3,W)):
        b.actions[a['frame']].append(a);outcomes.append(a)
    for f in (w3+18,w3+40,w3+72,w3+110):
        b.actions[f].append(cast(f,W));outcomes.append(cast(f,W))
    used=set()
    def add(a):
        b.actions[a['frame']].append(a);outcomes.append(a)
    def batch():
        nonlocal land,ignite
        old();f=b.frame
        if f<t or f%4:return
        if not land and E not in b.operators and b.ready_at[E]<=f and b.dp>=min_cost:
            for place in first_tiles.split(','):
                rc=pos(place);coord=(rc['row'],rc['col'])
                occupant=next((o for o in b.operators.values() if (o.row,o.col)==coord),None)
                if occupant is not None and (occupant.uid!=B or not retreat or f<retreat):continue
                close=any(e.id in wing and hypot(e.row-coord[0],e.col-coord[1])<2.25 for e in b.live.values())
                if close and f<latest:continue
                if occupant:add(out(f,B))
                add(put(f,E,place,'l'));land=True;break
        if not ignite and land and E in b.operators and f>=skill and ready(b.operators[E],f):
            h=b.operators[E].handler
            if wait and f<10000 and not [x for x in b.targets(b.operators[E],h.range_skill) if x.id in wing]:
                return
            add(cast(f,E));ignite=True
        if f>=9380 and T in b.operators and T not in used and ready(b.operators[T],f):
            add(cast(f,T));used.add(T)
    b.hostile.coroutines=batch
    return outcomes

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,7450)
    q,cp=cache[key];changes=[]
    if cp.playable:
        state=cp.node(q['actions'])
        if i:changes=apply(state,p)
        d=state.run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        taken={(8473,E),(8708,E),(7480,T),(9031,W),(9550,T)}
        rq=plan(dict(q,actions=[x for x in q['actions'] if (x['frame'],x['operator_id']) not in taken]),add=changes)
        (here/f'reserve-volcano-{i}-{a}-{b}-request.json').write_text(json.dumps(rq,indent=2),encoding='utf8')
    es=d['events'];kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],moves=changes,
                south=kills.get('w0-f11-a6-n0'),pair=sum(e in kills for e in wing))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rg=random.Random(tag);opts=[()]
    for at in (8920,9055,9150,9220,9280):
        for tile in ('E5,F7,C6','F7,E5,C6','F7','C6'):
            opts.append((at,9580,tile,28,at+160,False,7480,9230,9031))
    while len(opts)<52:
        at=rg.choice((8780,8920,9080,9150,9200,9290,9350))
        opts.append((at,rg.choice((9430,9530,9620)),rg.choice(('E5,F7','F7,E5','E5','F7','C6,F7')),28,at+rg.choice((160,200,300)),
                     False,rg.choice((7450,7475,7480,7490)),rg.choice((0,9020,9140,9260)),rg.choice((8990,9031,9090,9170))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=9100]
    rg.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(299196511,1672095373),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'reserve-volcano-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
