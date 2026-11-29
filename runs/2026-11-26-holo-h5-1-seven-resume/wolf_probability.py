"""Shift the two wolf releases together to cover the dangerous gap before the E9 handoff."""
from rolling import *
from pinned_inputs import warm
from experiment_rows import run_rows
cache=OrderedDict()
def build(q,p):
    wolf2,wolf3,m2,ms,ey,tf,bs,early=p;v=deepcopy(q);ops=[]
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if u==W and k=='skill' and 5700<f<8000:a=cast(wolf2,u)
        if u==W and k=='skill' and f>=8500:a=cast(wolf3,u)
        if u==M and k=='skill' and f>=8000:a=cast(m2,u)
        if u==S and k=='skill' and f>=8000:a=cast(ms,u)
        if u==E and k=='skill' and f>=8000:a=cast(ey,u)
        if u==T and k=='skill' and 7300<f<8050:a=cast(tf,u)
        if u==B and k=='skill' and 8450<=f<8850:
            if f>8669:continue
            a=cast(bs,u)
        ops.append(a)
        if early and u==W and k=='skill' and f>5700:
            ops.extend(cast(a['frame']+d,W) for d in range(12,361,12))
    if early:
        ops.extend(cast(t,W) for t in range(wolf3+2250,11780,30))
    return plan(dict(v,actions=ops))
def sim(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,5750)
    q,cp=cache[war,nav];v=build(q,p)
    if cp.playable:b=cp.node(v['actions']);d=b.run()
    else:b=cp.prefix;d=cp.prefix_report
    es=d['events'];dead={a['target']:a['frame'] for a in es if a['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0));g='w0-f9-a1-n0'
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,
                h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],gun=dead.get(g),
                release=[e['frame'] for e in es if e['kind']=='skill_pressed' and e['operator_id']==W],
                east=sum(e['kind']=='operator_defeated' and 6500<e['frame']<9500 and e['operator_id'] in (W,T,M) for e in es),
                wing=sum(k.startswith(('w0-f11-','w0-f12-')) for k in dead))
if __name__=='__main__':
    w,tag,num,sets=map(int,sys.argv[1:5]);r=random.Random(tag)
    a=[json.loads(s) for s in (here/'pairs-271330.jsonl').read_bytes().splitlines() if s.endswith(b'}')]
    valid=[v for v in a if v['route']=='nov27-bait-clear-tail' and v['k']>=36];r.shuffle(valid)
    seeds=[(v['battle'],v['map']) for v in valid[:num]]
    for pair in [(551317787,2086239378),(988016593,882973966)]:
        if pair not in seeds:seeds.append(pair)
    opts=[(6642,9031,8656,8637,8708,7480,8669,False)]
    for second in (5840,5970,6090,6200,6300,6390,6470,6550,6600,6650,6710,6780,6880):
        opts.append((second,second+2380,8656,8637,8708,7480,8669,True))
    while len(opts)<sets:
        s=r.randrange(5810,6870,7)
        p=(s,s+r.choice((2290,2355,2380,2420,2480,2560)),r.choice((8130,8340,8530,8656)),r.choice((8350,8500,8637)),r.choice((8650,8708,8750)),r.choice((7440,7480,7530)),r.choice((8470,8540,8610,8669)),True)
        if p not in opts:opts.append(p)
    jobs=[(i,p,war,nav) for war,nav in seeds for i,p in enumerate(opts)]
    run_rows(here/f'wolf-probability-{tag}.jsonl',sim,jobs,w)
