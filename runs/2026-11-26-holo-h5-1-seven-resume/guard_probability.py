"""Compare visible, fixed opening inputs across the same development seeds before full-battle testing."""
from rolling import *
from pinned_inputs import warm
from tools.run_caster_seeds import trial_seeds
mem=OrderedDict()

def variant(q,setting):
    first,full,leave,eyja,back,after=setting
    v=deepcopy(q);moves=[]
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if u==B and k=='skill' and 2250<=f<=3040:continue
        if u==T and k=='withdraw' and 2450<=f<3100:a=dict(a,frame=leave)
        if u==E and k=='put' and f<3110:a=put(eyja,E,'D9','l')
        if u==E and k=='withdraw' and f<4000:a=out(back,E)
        moves.append(a)
    moves.extend((cast(first,B),cast(full,B),cast(full+25,B)))
    if after:
        # All of these skills stay active throughout each brief retry window.
        for act in tuple(moves):
            u,f=act['operator_id'],act['frame']
            if act.get('kind')!='skill' or u not in (W,E,T,L,M,S) or f<3300:continue
            for delta in (9,24,54,96,140,215):
                moves.append(cast(f+delta,u))
    return plan(dict(v,actions=moves))

def play(job):
    i,setting,war,nav=job
    if (war,nav) not in mem:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(mem)>=5:mem.popitem(last=False)
        mem[war,nav]=q,Checkpoint(q,2000)
    q,cp=mem[war,nav];v=variant(q,setting);b=cp.node(v['actions'],end=4450);d=b.run();es=d['events']
    dead={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'};p='w0-f4-a0-n0';gun='w0-f0-a9-n0'
    s=round(b.enemies[p].hp/2**32) if p in b.enemies else 95000
    return dict(i=i,params=setting,battle=war,map=nav,k=d['kills'],stop=d['stop'],sponsor=dead.get(p),hp=s,
                gun=dead.get(gun),logos=L in b.operators,wolf=W in b.operators,most=M in b.operators,
                f=d['through_frame'],core=sum(k.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-')) for k in dead),
                shots=[(x['frame'],x['target']) for x in es if x['kind']=='artillery_mark' and x['source']==gun])

if __name__=='__main__':
    w,tag,num,sets=map(int,sys.argv[1:5]);r=random.Random(tag)
    options=[(2365,2455,2700,2899,2953,False),(2365,2455,2700,2899,2953,True),(2365,2455,2700,2830,2953,True)]
    while len(options)<sets:
        first=r.choice((2208,2220,2250,2275,2300,2320,2340,2365))
        x=(first,first+r.choice((65,80,90,105,115,130)),r.choice((2700,2800,2860,2905,2960,3070)),r.choice((2760,2790,2820,2840,2853,2875,2899)),r.choice((2925,2953,2975,2994,3045)),True)
        if x not in options:options.append(x)
    seeds=list(trial_seeds(num,tag))+[(988016593,882973966),(551317787,2086239378)]
    jobs=[(i,s,war,nav) for war,nav in seeds for i,s in enumerate(options)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'guard-probability-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v in pool.map(play,jobs,chunksize=3):print(json.dumps(v),file=log)
