"""Use Mostima's higher SP aura to reopen both the wolf pack and Mantra before the follow-up shots."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()

def edits(q,p):
    m1,m2,w1,w2,w3,j0,s1,s2,t0,t1,t2,e0,e1,bc=p
    repl={(M,4900):m1,(M,8656):m2,(W,3404):w1,(W,6642):w2,(W,9031):w3,(J,5415):j0,
          (S,5736):s1,(S,8637):s2,(T,7020):t0,(T,7480):t1,(T,9550):t2,(E,8473):e0,(E,8708):e1,(B,8271):bc}
    acts=[dict(a,frame=repl.get((a['operator_id'],a['frame']),a['frame'])) for a in q['actions']]
    for uid,t in ((M,m1),(M,m2),(W,w1),(W,w2),(W,w3),(W,w3+2150),(S,s1),(S,s2),(T,t1),(T,t2),(E,e1),(L,3988)):
        acts.extend(cast(f,uid) for f in range(t+9,t+181,9))
    return plan(dict(q,actions=acts))

def run(job):
    i,p,a,b=job;key=a,b,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={M:{'operator_id':M,'skill':3,'module':'X'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,3270)
    q,cp=cache[key];v=edits(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'mostima-sp-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2))
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get('w0-f4-a0-n0'),
                casts=[(e['frame'],e['operator_id']) for e in es if e['kind']=='skill_pressed' and e.get('operator_id') in (T,M,W)])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for m in (4040,4260,4520,4760):
        for w2 in (5675,5900,6150,6420):
            opts.append((m,m+2790,3370,w2,w2+2240,5220,5660,8400,7020,7420,9350,7890,8440,8170))
    while len(opts)<72:
        m=r.choice((4010,4180,4340,4520,4700,4850));t=r.choice((7290,7350,7410,7480));w2=r.choice((5650,5840,6030,6210,6400,6590))
        opts.append((m,m+r.choice((2740,2810,2990,3230,3430)),r.choice((3360,3390,3420)),w2,w2+r.choice((2190,2270,2340,2420)),
                     r.choice((4980,5150,5310,5420)),r.choice((5630,5700,5760)),r.choice((8240,8380,8490,8650)),
                     r.choice((6970,7020,7090)),t,t+r.choice((1920,1960,2000)),r.choice((7560,7750,7910,8150)),
                     r.choice((8190,8340,8430,8550,8690)),r.choice((8080,8170,8250))))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['drop']]
    r.shuffle(pool);seeds=list(dict.fromkeys([(1727549616,1664913877),(1361227615,1311128542),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'mostima-sp-{tag}.jsonl',run,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
