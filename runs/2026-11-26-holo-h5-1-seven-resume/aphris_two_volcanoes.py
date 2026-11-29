"""Use F7 for two Volcano cycles and reserve the second Aphris deployment for the south lasers."""
from aphris_straight_south import *

def prepare(q,p):
    root,ey,first,second,ap,ap_cast,most,man,late,target=p
    v=opening(q,root);moves=[]
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','deploy')
        if u==A and f>6300:
            if k=='deploy':a=put(ap,A,target,'r' if target=='C6' else 'd')
            else:continue
        if u==E and k=='deploy' and f==8473:a=put(ey,E,'F7','l')
        if u==E and k=='skill' and f>=8708:continue
        if u==M and f==8656:a=cast(most,M)
        if u==T and f==7480:a=cast(man,T)
        if u==W and f==9031:a=cast(late,W)
        moves.append(a)
    moves.append(cast(ap_cast,A))
    if target=='C6':
        moves.append(relay(ap_cast+30,'c','C10','u'))
    for u,f in [(E,first),(E,second),(W,late)]:
        moves.extend(cast(t,u) for t in range(f,f+160,8))
    return plan(dict(v,actions=moves))

def play(job):
    i,p,a,b=job;key=a,b,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':A,'skill':3,'module':'Y'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1650)
    q,cp=cache[key];v=prepare(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'aphris-two-volcanoes-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];kill={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=kill.get('w0-f4-a0-n0'),
                mid=kill.get('w0-f9-a1-n0'),south=kill.get('w0-f11-a6-n0'),
                volcanoes=[e['frame'] for e in es if e['kind']=='volcano_mode' and e['frame']>6500])

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for rt in (root0,root1):
        for early in (7040,7220,7370,7480):
            for ap in (8140,8340,8500):
                opts.append((rt,6650,early,early+2140,ap,ap+210,8656,7480,9031,'C6'))
    while len(opts)<64:
        use=r.choice((6950,7100,7210,7330,7450));a=r.choice((8110,8230,8350,8470,8560))
        opts.append((r.choice((root0,root1)),r.choice((6630,6710,6880,6970)),use,use+r.choice((2050,2130,2230,2340)),a,
                     a+r.choice((170,210,250,310)),r.choice((8200,8370,8530,8656,8890)),r.choice((7350,7410,7480,7550)),
                     r.choice((8990,9031,9110,9280)),r.choice(('C6','C6','C6','E5'))))
    a=[json.loads(l) for l in (here/'aphris-turn-271398.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    seeds=list(dict.fromkeys([(x['battle'],x['map']) for x in a if x['i'] in (13,21) and x['drop']]))
    run_rows(here/f'aphris-two-volcanoes-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
