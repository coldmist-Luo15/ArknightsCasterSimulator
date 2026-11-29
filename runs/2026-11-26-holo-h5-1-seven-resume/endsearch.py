"""Branch at the sponsor pickup to compare affordable jammer/caster positions and casts."""
import itertools, random
from concurrent.futures import ProcessPoolExecutor
from checkpoint import *

configs=[
    ('volcano_lower_lane',0,0,6895),
    ('volcano_lower_lane',273174896,1637310439,6763),
    ('preserve_wolves_6200',1672907776,501740777,6745),
]
cache={}
high={'F5','F7','F11','D9','E9','E5','C6'}

def sample(cfg,opt):
    name,bs,ms,drop=configs[cfg]
    j,s,e,j_delay,s_delay,e_frame,s_delay_cast,e_cast,keep=opt
    key=cfg,j in high
    if key not in cache:
        q=load(name)
        q.update(battle_random_seed=bs,map_random_seed=ms)
        if j in high:
            q=plan(q,runes={'token_build_a':'token_build_b'})
        q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>6500])
        start=drop-150
        cache[key]=q,Checkpoint(q,start)
    q,cp=cache[key]
    jf=drop+j_delay
    sf=drop+s_delay
    wf=min([t for t,tile in [(sf,s),(e_frame,e),(jf,j)] if tile=='F11'] or [jf+2])
    actions=[]
    if not keep or 'F11' in (j,s,e):
        # If a new unit needs the wolves' platform, release it in the preceding frame.
        actions.append(out(wf-1 if 'F11' in (j,s,e) else wf,W))
    actions+= [put(jf,J,j,'l'),put(sf,S,s,'l'),put(e_frame,E,e,'d'),cast(sf+s_delay_cast,S),cast(e_cast,E)]
    if e=='F11' and jf+1<e_frame:
        actions[0]=out(jf+1,W)
    v=plan(q,add=actions)
    b=cp.node(v['actions'])
    d=b.run()
    leaks=[(x['target'],round(x['hp'])) for x in d['events'] if x['kind']=='enemy_escaped']
    rejects=[(x['frame'],x['kind'],x.get('reason')) for x in d['events'] if x['frame']>=cp.start and
             (x['kind'].endswith('_rejected') or x['kind']=='skill_button' and x.get('outcome')=='owner_unavailable')]
    return dict(opt=opt,cfg=cfg,f=d['through_frame'],k=d['kills'],l=leaks,fail=rejects,stop=d['stop']),v

def solve(job):
    return sample(*job)

if __name__=='__main__':
    cfg,limit,workers,batch=map(int,sys.argv[1:])
    rng=random.Random(batch)
    name,bs,ms,drop=configs[cfg]
    opts=[]
    late_slots=[('F7','F11'),('F11','F7'),('E9','F11'),('F7','E9'),('F11','E9'),
                ('F7','D9'),('D9','F11'),('D9','F7'),('F7','F5'),('F5','F11'),('E5','F11'),('E9','F7')]
    devices=['F9','F9','F10','F8','E8','E10','F7','E9','F11','D9']
    while len(opts)<limit:
        s,e=rng.choice(late_slots)
        j=rng.choice(devices)
        if j in (s,e):
            continue
        jdelay=rng.choice([1,3,12,45,90])
        sdelay=rng.choice([-130,-80,-40,-15,3,7,18,45,90,180])
        ef=rng.choice([6939,7010,7060,7100,7140,7180,7220,7270])
        cd=rng.choice([241,275,315,365,420,485,550])
        efire=rng.choice([7160,7220,7280,7330,7380,7420,7460,7500,7540])
        if efire<ef+125:
            continue
        keep=rng.choice([False,True]) if 'F11' not in (j,e,s) else False
        op=(j,s,e,jdelay,sdelay,ef,cd,efire,keep)
        if op not in opts:
            opts.append(op)
    jobs=[(cfg,o) for o in opts]
    history=here/f'endsearch-{cfg}-{batch}.jsonl'
    with ProcessPoolExecutor(workers) as pool, history.open('w',encoding='utf8',buffering=1) as stream:
        for i,(r,q) in enumerate(pool.map(solve,jobs,chunksize=4)):
            print(json.dumps(r,ensure_ascii=False),file=stream)
            if r['f']>7960 or r['k']>35 or r['stop']=='stage_victory_projected':
                n=f'end-{cfg}-{batch}-{i}'
                (here/(n+'-request.json')).write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf8')
                print(n,r['k'],r['f'],r['l'],flush=True)
    print('完成',len(opts),flush=True)
