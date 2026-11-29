"""Let the south cannon enter the joint field before slowing it on the late caster wave."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def axes(q,p):
    m2,b2,fire,eyja,w3,snow,t1,t2,logo=p
    repl={(M,8656):m2,(S,8637):snow,(B,8271):b2,(E,8708):fire,(E,8473):eyja,(W,9031):w3,
          (T,7480):t1,(T,9550):t2,(M,9576):logo,(L,9576):logo,(L,9876):logo+300}
    a=[dict(x,frame=repl.get((x['operator_id'],x['frame']),x['frame'])) for x in q['actions']]
    for u,at in [(T,t2),(E,fire),(W,w3),(M,m2),(L,logo+300)]:
        a.extend(cast(f,u) for f in range(at+12,at+157,12))
    return plan(dict(q,actions=a))

def sim(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,7200)
    q,cp=cache[key];new=axes(q,p) if i else q
    if cp.playable:d=cp.node(new['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'hold-mostima-{i}-{a}-{b}-request.json').write_text(json.dumps(new,indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],south=dead.get('w0-f11-a6-n0'),
                mid=dead.get('w0-f9-a1-n0'),m=[e['frame'] for e in es if e['kind']=='skill_pressed' and e.get('operator_id')==M])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for late in (8780,8930,9090,9230,9360,9450):
        for e in (8000,8250,8473):
            for fire in (8450,8640):
                opts.append((late,8271,fire,e,9031,8637,7480,9550,9576))
    while len(opts)<57:
        t=r.choice((7290,7360,7430,7480));e=r.choice((7820,8010,8210,8350))
        opts.append((r.choice((8810,8960,9110,9250,9370,9460)),r.choice((8230,8271,8360,8400)),e+r.choice((255,315,420,480)),e,
                     r.choice((8980,9031,9090,9220)),r.choice((8637,8710,8800)),t,t+r.choice((2040,2070,2110)),r.choice((9576,9610,9660,9770))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=8500]
    r.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'hold-mostima-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
