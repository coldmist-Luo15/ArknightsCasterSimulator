"""Re-aim the second Aphris magazine from the southern drones to the ground mages."""
from aphris_turning_opening import opening
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def make(q,p):
    root,land,aim,when,bend,reaim,move_kind,fire,wall=p
    v=opening(q,root)
    edits=[]
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','deploy')
        if u==A and f>6300:
            if k=='deploy':a=put(land,A,'F7',aim)
            else:continue
        if u==M and f==8656:a=cast(wall,M)
        if u==E and f==8708:a=cast(fire,E)
        edits.append(a)
    # A second press while the magazine is active discards the remaining ammo.
    edits.append(cast(when,A))
    if aim=='d':
        relays=[('C7','r'),('E7','l')]
    elif aim=='l':
        relays=[('F6','d'),('D6','r')]
    else:
        relays=[('F9','d'),('E10','l')]
    if bend:
        edits.append(relay(when+bend,'c',*relays[0]))
    if reaim:
        if move_kind=='release':
            edits.append(dict(frame=reaim,operator_id=A,kind='relay_withdraw',relay='c'))
        else:
            edits.append(relay(reaim,'d',*relays[1]))
    edits.extend(cast(f,E) for f in range(fire+8,fire+130,8))
    edits.append(cast(when+2240,A))
    return plan(dict(v,actions=edits))

def sim(job):
    i,p,a,b=job;key=a,b,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':A,'skill':3,'module':'Y'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1650)
    q,cp=cache[key];v=make(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'aphris-two-lanes-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=dead.get('w0-f4-a0-n0'),mid=dead.get('w0-f9-a1-n0'),
                shots=sum(e['kind']=='beam_impact' and e['frame']>7000 for e in es), 
                actual=[(e['frame'],e['kind'],e.get('relay')) for e in es if e['kind'] in ('relay_deploy','relay_withdraw') and e['frame']>6500])

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    roots=[(3,2365,0,2670,3054,2219,'F5','r'),(3,2440,22,2520,3054,2219,'F5','r'),(3,2365,120,2635,3054,2240,'F5','r')]
    for rt in roots:
        for aim in 'drl':
            for press in (7100,7430,7700,8080):
                opts.append((rt,6530,aim,press,30,press+300,'extra',8708,8656))
    while len(opts)<69:
        press=r.choice((7180,7330,7490,7610,7750,7980,8180));land=r.choice((6530,6610,6720,6820))
        opts.append((r.choice(roots),land,r.choice('dddlr'),press,r.choice((23,35,70,140)),press+r.choice((240,340,450,540)),
                     r.choice(('extra','release')),r.choice((8630,8708,8800,8890)),r.choice((8210,8370,8530,8656))))
    a=[json.loads(l) for l in (here/'aphris-turn-271398.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    ranked=sorted((v for v in a if v['i'] and v['drop'] and v['k']>=23),key=lambda v:(-v['k'],-v['f']))
    seeds=list(dict.fromkeys([(v['battle'],v['map']) for v in ranked]))[:14]
    run_rows(here/f'aphris-two-lanes-{tag}.jsonl',sim,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
