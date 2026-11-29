"""Save the second Mostima press to overfill the stacks on both late A1 attackers."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def axes(q,p):
    ey,fire,m2,t2,hand,b3,w3,snow=p
    shift={(E,8473):ey,(E,8708):fire,(M,8656):m2,(T,9550):t2,(M,9576):hand,(L,9576):hand,(L,9876):hand+300,
           (W,9031):w3,(S,8637):snow}
    base=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==B and b3 and f in (8669,8698):continue
        base.append(dict(a,frame=shift.get((u,f),f)))
    if b3:base.extend((cast(b3,B),cast(b3+156,B),cast(b3+258,B)))
    for u,at in [(E,fire),(M,m2),(L,hand+300),(T,t2),(W,w3)]:
        base.extend(cast(t,u) for t in range(at+7,at+170,7))
    return plan(dict(q,actions=base))

def sim(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,7770)
    q,cp=cache[key];v=axes(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'late-overflow-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                south=kills.get('w0-f11-a6-n0'),mid=kills.get('w0-f9-a1-n0'),
                trigger=[(e['frame'],e['source'],e['targets']) for e in es if e['kind']=='mantra_palsy_grant' and e['frame']>=9300])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for e in (7940,8140,8250,8330):
        for m in (9566,9605,9670):
            for b in (0,8390):
                opts.append((e,8640,m,9550,9760,b,9031,8637))
    while len(opts)<64:
        e=r.choice((7830,7970,8090,8220,8330));t=r.choice((9530,9550,9580,9610))
        opts.append((e,r.choice((8540,8600,8640,8670)),t+r.choice((16,35,65,100)),t,r.choice((9720,9760,9800,9830)),
                     r.choice((0,8380,8420)),r.choice((9000,9031,9080,9120)),r.choice((8637,8765,8875))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=8650]
    r.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'late-overflow-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
