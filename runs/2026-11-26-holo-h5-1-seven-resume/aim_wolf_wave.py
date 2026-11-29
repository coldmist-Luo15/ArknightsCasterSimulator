"""Time the last wolf pack around its real nearest targets, not the nominal wave clock."""
from rolling import *
from experiment_rows import run_rows
from math import hypot
cache=OrderedDict()
gun='w0-f9-a1-n0'
south='w0-f11-a6-n0'
pair={'w0-f11-a9-n0','w0-f11-a10-n0'}

def build(q,p):
    second,_,_,_,_,defer,early_eyja,_,_=p
    a=[]
    for op in q['actions']:
        u,f=op['operator_id'],op['frame']
        if (u,f) in ((W,9031),(E,8708),(T,9550)):continue
        if u==W and f==6642:op=cast(second,W)
        if u==E and f==8473 and early_eyja:op=put(early_eyja,E,'C6','l')
        if u==M and f==8656 and defer:op=cast(defer,M)
        a.append(op)
    a.extend(cast(f,W) for f in range(second+9,second+190,9))
    return plan(dict(q,actions=a))

def watch(b,p):
    _,start,deadline,condition,fire,_,_,mantra,gap=p
    old=b.hostile.coroutines
    used={}
    added=[]
    def button(f,u):
        a=cast(f,u);b.actions[f].append(a);added.append(a);used[u]=f
    def tick():
        old();f=b.frame
        if f%4 or f<min(start,fire):return
        people=b.operators
        if f>=fire and E not in used and E in people and ready(people[E],f): button(f,E)
        if f>=mantra and T not in used and T in people and ready(people[T],f):button(f,T)
        a=people.get(W)
        if not a or f<start or not ready(a,f):return
        if W in used:
            if f>=used[W]+2280:button(f,W)
            return
        if f>=deadline:button(f,W);return
        middle=b.live.get(gun);southern=b.live.get(south)
        if condition=='safest':
            if middle and (T in people and M in people or middle.hp>gap*2**32):return
        elif condition=='pair':
            if not any(x.id in pair and x.col>=gap for x in b.live.values()):return
        elif condition=='finish_mid':
            if middle is None:
                if f<9030:return
            elif hypot(middle.row-a.row,middle.col-a.col)>gap:return
        elif condition=='south':
            if middle is not None and (not southern or southern.col<gap):return
        button(f,W)
    b.hostile.coroutines=tick
    return added

def sim(job):
    i,p,a,b=job;key=a,b
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,5755)
    q,cp=cache[key];r=build(q,p) if i else q;extra=[]
    if cp.playable:
        bd=cp.node(r['actions']);extra=watch(bd,p) if i else []
        d=bd.run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        v=plan(r,add=extra)
        (here/f'aim-wolf-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],moves=extra,
                mid=kills.get(gun),south=kills.get(south),pair=sum(e in kills for e in pair))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rg=random.Random(tag);opts=[()]
    for w2 in (6040,6290,6520,6642):
        for rule,gap in [('safest',13000),('pair',4.4),('finish_mid',4.5),('south',6.3)]:
            for deadline in (9160,9460):
                opts.append((w2,w2+2280,deadline,rule,8708,0,0,9470,gap))
    while len(opts)<69:
        w2=rg.choice((5840,6060,6200,6330,6470,6550,6610,6740));rule,gap=rg.choice([('safest',9500),('pair',4.6),('finish_mid',5.1),('south',6.5)])
        et=rg.choice((7910,8150,8330,0));ef=max(et+260,rg.choice((8520,8670,8750,8890)))
        opts.append((w2,w2+2270,rg.choice((9120,9210,9310,9460,9500)),rule,ef,rg.choice((0,8240,8380,8530,8710)),et,rg.choice((9410,9480,9540)),gap))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['f']>=7800]
    rg.shuffle(pool)
    seeds=list(dict.fromkeys([(1727549616,1664913877),(299196511,1672095373),(304125712,365853692),*pool[:n]]))
    run_rows(here/f'aim-wolf-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
