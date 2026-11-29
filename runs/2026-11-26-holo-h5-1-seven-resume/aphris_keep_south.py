"""Keep the southern beam through the laser wave, then switch it toward the escaping mages."""
from aphris_turning_opening import opening
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()
root0=(3,2365,0,2670,3054,2219,'F5','r')
root1=(3,2440,22,2520,3054,2219,'F5','r')

def build(q,p):
    root,land,c7,fire,corner,redirect,side,ey,ef,m2,t0=p
    v=opening(q,root);base=[]
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','deploy')
        if u==A and f>=6300:
            if k=='deploy':a=put(land,A,'F7','d')
            else:continue
        if u==E and k=='deploy' and f==8473:a=put(ey,E,'C6','l')
        if u==E and k=='skill' and f>=8708:continue
        if u==M and f==8656:a=cast(m2,M)
        if u==T and f==7480:a=cast(t0,T)
        base.append(a)
    base+= [cast(fire,A),relay(c7,'c','C7','r')]
    if corner:base.append(relay(corner,'d','C10','u'))
    if redirect:base.append(relay(redirect,'e',side,'l'))
    base.extend(cast(f,E) for f in range(ef,ef+170,10))
    base.extend(cast(f,T) for f in range(9555,9721,11))
    return plan(dict(v,actions=base))

def sim(job):
    i,p,a,b=job;key=a,b,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':A,'skill':3,'module':'Y'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1650)
    q,cp=cache[key];v=build(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'aphris-keep-south-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];kills={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=kills.get('w0-f4-a0-n0'),
                mid=kills.get('w0-f9-a1-n0'),outcome=sum(x in kills for x in ('w0-f11-a9-n0','w0-f11-a10-n0')),
                shots=sum(e['kind']=='beam_impact' and e['frame']>6500 for e in es), 
                relay=[(e['frame'],e['kind'],e.get('relay')) for e in es if e['kind'] in ('relay_deploy','relay_withdraw') and e['frame']>6500])

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for root in (root0,root1):
        for fire in (7300,7580,7880,8140,8410):
            for corner in (0,8410,8820):
                opts.append((root,6530,6890,fire,corner,0,'E7',8200,8570,8656,7480))
    while len(opts)<71:
        fire=r.choice((7300,7500,7670,7890,8020,8220,8430));e=r.choice((7730,7870,8030,8190,8330,8473))
        opts.append((r.choice((root0,root1)),r.choice((6530,6570,6640)),r.choice((6860,7000,7350,7770)),fire,r.choice((0,8290,8540,8810,9000)),
                     r.choice((0,0,8890,9160,9380,9540)),r.choice(('E7','D7')),e,e+r.choice((250,300,360,420)),
                     r.choice((8220,8370,8510,8656,8820,9130)),r.choice((7360,7420,7480,7570,7650))))
    rows=[json.loads(l) for l in (here/'aphris-turn-271398.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    a=[(x['battle'],x['map']) for x in rows if x['i'] in (13,21) and x['drop']]
    seeds=list(dict.fromkeys(a))[:14]
    run_rows(here/f'aphris-keep-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
