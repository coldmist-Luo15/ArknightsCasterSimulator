"""Change only Eyja's first appearance around the cannon that otherwise kills Logos."""
from rolling import *
from pinned_inputs import warm

base_name='nov27-two-ground-62'
cannon='w0-f0-a9-n0'
cache={}
def solve(job):
    i,war,nav,entry,site,policy=job
    if (war,nav) not in cache:
        q=load(base_name)
        q.update(battle_random_seed=war,map_random_seed=nav)
        q['actions']=[a for a in q['actions'] if not (a['operator_id']==E and 2750<a['frame']<4700)]
        cache[war,nav]=q,Checkpoint(q,2748)
    q,cp=cache[war,nav]
    v=plan(q,add=[put(entry,E,site,'l')])
    b=cp.node(v['actions']);old=b.hostile.coroutines;fixed=[];ret=None;locked=None
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal ret,locked
        old();f=b.frame
        if 2770<=f<=3250 and E in b.operators:
            gun=b.hostile.states.get(cannon)
            if gun and gun.release and f<=gun.release and any(getattr(a,'uid',None)==E for a in gun.targets):
                if locked is None:locked=gun.release
            if ret is None:
                prescribed=locked+policy if locked is not None else 3170
                if f>=prescribed:
                    add(out(f,E));ret=f
        if f in (3410,3420,3430,3440,3460,3490):
            a=b.operators.get(W)
            if a and ready(a,f):add(cast(f,W))
    b.hostile.coroutines=tick;d=b.run();es=d['events']
    kills={a['target']:a['frame'] for a in es if a['kind']=='enemy_killed'}
    down=next((a['frame'] for a in es if a['kind']=='operator_defeated' and a['operator_id']==L),None)
    v0=dict(i=i,battle=war,map=nav,entry=entry,tile=site,policy=policy,locked=locked,ret=ret,logos=down,
            gun=kills.get(cannon),sponsor=kills.get('w0-f4-a0-n0'),k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'])
    return v0,plan(v,add=fixed)

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);rng=random.Random(tag)
    seeds=((1365620240,816772019),(1934435244,1986089436),(919131637,53250712),(1180794373,34662656))
    settings=[(f,t,n) for f in (2790,2830,2860,2880,2890,2896,2899,2902,2920) for t in ('F11','E9','D9','C6') for n in (-1,2,42)]
    rng.shuffle(settings)
    jobs=[(i*len(seeds)+j,*seed,*choice) for i,choice in enumerate(settings) for j,seed in enumerate(seeds)]
    best={}
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'early-volcano-bait-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(solve,jobs,chunksize=2):
            print(json.dumps(v),file=log)
            key=v['battle'],bool(v['sponsor']),v['tile'],v['logos'] is None or v['logos']>3900
            score=v['k'],v['f']
            if v['stop']=='stage_victory_projected' or score>best.get(key,()):
                (here/f'early-volcano-bait-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                best[key]=score
