"""Start the beam at C6 so it reaches the laser pair before either can cast."""
from aphris_keep_south import *

def south_axis(q,p):
    root,deploy,fire,early_bend,change,ef,m2,align,t1,turn = p
    early=opening(q,root)
    moves=[]
    for a in early['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','deploy')
        if u==A and f>6300:
            if k=='deploy':a=put(deploy,A,'C6','r')
            else:continue
        if u==E and k=='deploy' and f==8473:a=put(align,E,'F7','l')
        if u==E and k=='skill' and f>=8708:continue
        if u==M and f==8656:a=cast(m2,M)
        if u==T and f==7480:a=cast(t1,T)
        moves.append(a)
    moves.append(cast(fire,A))
    if early_bend:moves.append(relay(early_bend,'c','C10','u'))
    if change:
        moves.append(relay(change,'d','C7',turn))
    moves.extend(cast(f,E) for f in range(ef,ef+170,10))
    return plan(dict(early,actions=moves))

def solve(job):
    i,p,a,b=job;key=a,b,bool(i)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':A,'skill':3,'module':'Y'}})
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1650)
    q,cp=cache[key];v=south_axis(q,p) if i else q
    if cp.playable:d=cp.node(v['actions']).run()
    else:d=cp.prefix_report
    if i and d['stop']=='stage_victory_projected':
        (here/f'aphris-straight-{i}-{a}-{b}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=dead.get('w0-f4-a0-n0'),
                middle=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                area=sum(e['kind']=='beam_impact' and e['frame']>=7200 for e in es),
                air=sum(e in dead for e in ('w0-f11-a9-n0','w0-f11-a10-n0')))

if __name__=='__main__':
    w,tag=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for z in (root0,root1):
        for fire in (7200,7450,7700,7930,8140,8370,8540):
            for mv in (0,8970,9270):
                opts.append((z,6540,fire,fire+32,mv,8700,8656,8250,7480,'u'))
    while len(opts)<82:
        z=r.choice((root0,root1));e=r.choice((7590,7750,7890,8120,8270,8473));f=r.choice((7320,7580,7790,8000,8200,8390))
        opts.append((z,r.choice((6530,6610,6740)),f,r.choice((0,7610,8010,8310,8710,8930)),
                     r.choice((0,0,8870,9110,9340,9510)),e+r.choice((230,310,420,490)),r.choice((8250,8370,8540,8656,8780,8890)),
                     e,r.choice((7340,7410,7480,7570)),r.choice('uud')))
    rows=[json.loads(l) for l in (here/'aphris-turn-271398.jsonl').read_bytes().splitlines() if l.endswith(b'}')]
    base=[(z['battle'],z['map']) for z in rows if z['i'] in (13,21) and z['drop']]
    seeds=list(dict.fromkeys(base))
    run_rows(here/f'aphris-straight-{tag}.jsonl',solve,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
