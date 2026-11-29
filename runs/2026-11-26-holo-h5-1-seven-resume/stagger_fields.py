"""Use Mostima's earlier second S3 to hold the middle cannon so that Mantra covers wave eleven."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def axes(q,p):
    m1,m2,t1,t2,w2,w3,eyja,b_rel,snow,lswap=p
    nums={(M,4900):m1,(M,8656):m2,(T,7480):t1,(T,9550):t2,(W,6642):w2,(W,9031):w3,
          (E,8473):eyja,(E,8708):eyja+205,(B,8271):b_rel,(S,8637):snow,
          (M,9576):lswap,(L,9576):lswap,(L,9876):lswap+300}
    ops=[dict(a,frame=nums.get((a['operator_id'],a['frame']),a['frame'])) for a in q['actions']]
    for at,uid in [(m1,M),(m2,M),(t2,T),(w2,W),(w3,W),(eyja+205,E),(lswap+300,L)]:
        ops.extend(cast(f,uid) for f in range(at+8,at+250,8))
    return plan(dict(q,actions=ops))

def play(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,3930)
    q,cp=cache[key];v=axes(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'stagger-fields-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];killed={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                middle=killed.get('w0-f9-a1-n0'),south=killed.get('w0-f11-a6-n0'),
                most=[e['frame'] for e in es if e['kind']=='skill_pressed' and e.get('operator_id')==M],
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for first in (3950,4080,4240,4400,4560):
        for man in (7730,7950,8170):
            opts.append((first,first+3180,man,man+2070,6642,9031,7870,8271,8637,9576))
    while len(opts)<73:
        first=r.choice((3950,4050,4180,4280,4410,4520,4660))
        t=r.choice((7670,7790,7910,8030,8170,8290,8390));wolf=r.choice((6380,6510,6560,6642,6720,6840))
        opts.append((first,first+r.choice((3150,3230,3360,3490)),t,t+r.choice((2020,2070,2140)),wolf,wolf+r.choice((2350,2390,2470)),
                     r.choice((7730,7850,7980,8120,8290,8473)),r.choice((8110,8190,8271,8370)),r.choice((8637,8750,8850)),
                     r.choice((9576,9600,9720,9880))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=8400]
    r.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(299196511,1672095373),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'stagger-fields-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
