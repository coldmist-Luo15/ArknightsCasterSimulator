"""Bring Eyja to C6 while the middle gun is still passing, or change when her burst is spent."""
from late_probability import *
cache=OrderedDict()
def build(q,s):
    land,head,fire,tf,bf,second,loop=s
    v=variant(q,(tf,bf,second,fire,9031,9576,False))
    ops=[]
    for a in v['actions']:
        if a['operator_id']==E and a.get('kind','put')=='put' and a['frame']>6000:a=put(land,E,'C6',head)
        ops.append(a)
        if a.get('kind')=='skill' and a['operator_id'] in (E,W,T,M,L) and a['frame']>=7450 and loop:
            ops.extend(cast(a['frame']+d,a['operator_id']) for d in (20,60,130,210))
    if fire<8350:
        ops.extend(cast(f,E) for f in range(fire+2010,fire+3140,48))
    return plan(dict(v,actions=ops))
def play2(job):
    i,s,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,7190)
    q,cp=cache[war,nav];v=build(q,s);b=cp.node(v['actions']);d=b.run();es=d['events']
    dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'};loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    g='w0-f9-a1-n0'
    rec=dict(i=i,params=s,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],loss=loss,
         hits=sum(e.get('damage',0) for e in es if e.get('operator_id')==E and e.get('target')==g and e['frame']<8400),
         gun=dead.get(g),east=sum(e['kind']=='operator_defeated' and e['operator_id'] in (M,T,W) and e['frame']<9100 for e in es),
         volcano=[e['frame'] for e in es if e['kind']=='volcano_mode' and e['frame']>7190])
    return rec
if __name__=='__main__':
    workers,tag,num,sets=map(int,sys.argv[1:5]);r=random.Random(tag)
    rows=[json.loads(t) for t in (here/'pairs-271330.jsonl').read_bytes().splitlines() if t.endswith(b'}')]
    valid=[v for v in rows if v['route']=='nov27-bait-clear-tail' and v['k']>=36];r.shuffle(valid)
    seeds=[(v['battle'],v['map']) for v in valid[:num]]
    for z in [(551317787,2086239378),(988016593,882973966)]:
        if z not in seeds:seeds.append(z)
    opts=[(8473,'l',8708,7480,7461,8271,False)]
    while len(opts)<sets:
        land=r.choice((7592,7610,7690,7770,7830,7890,7950,8020,8120,8230,8330))
        fire=r.choice((land+190,land+290,land+460,8470,8610,8677,8708))
        s=(land,r.choices('ldur',weights=(6,8,2,4))[0],fire,r.choice((7440,7460,7480)),r.choice((7461,7484)),r.choice((8090,8170,8250,8271)),True)
        if s not in opts:opts.append(s)
    jobs=[(i,s,war,nav) for war,nav in seeds for i,s in enumerate(opts)]
    from experiment_rows import run_rows
    run_rows(here/f'central-gun-{tag}.jsonl',play2,jobs,workers)
