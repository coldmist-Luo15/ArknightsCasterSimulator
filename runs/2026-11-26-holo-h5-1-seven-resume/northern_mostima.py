"""Point Mostima across the central lane from F7 and move Marcille out of the east-side blast."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
cache=OrderedDict()

def build(q,p):
    lout,mput,mdir,m1,m2,bt,bdir,tf,ef,swap,hold = p
    moves=[]
    for a in q['actions']:
        uid,f,k=a['operator_id'],a['frame'],a.get('kind','deploy')
        if uid==L and f==5754:a=out(lout,L)
        if uid==M and f==3296:a=put(mput,M,'F7',mdir)
        if uid==M and f==4900:a=cast(m1,M)
        if uid==M and f==8656:a=cast(m2,M)
        if uid==M and f==9576:
            if hold:continue
            a=out(swap,M)
        if uid==B and f==6426:a=put(f,B,bt,bdir)
        if uid==T and f==7480:a=cast(tf,T)
        if uid==E and f==8473:a=put(f,E,'C6' if bt!='C6' else 'E9','l')
        if uid==E and f==8708:a=cast(ef,E)
        if uid==L and f==9576:a=put(swap,L,'E9' if bt!='E9' else 'F7','u')
        if uid==L and f==9876:a=cast(swap+300,L)
        moves.append(a)
    for t,u in ((3404,W),(m1,M),(m2,M),(ef,E),(9031,W),(9550,T),(swap+300,L)):
        moves.extend(cast(f,u) for f in range(t+12,t+215,12))
    return plan(dict(q,actions=moves))

def play(job):
    i,p,a,b=job;key=(a,b)
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if len(cache)>=3:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,3270)
    q,cp=cache[key];r=build(q,p) if i else q
    if cp.playable:d=cp.node(r['actions']).run()
    else:d=cp.prefix_report
    es=d['events'];dead={x['target']:x['frame'] for x in es if x['kind']=='enemy_killed'}
    if i and d['stop']=='stage_victory_projected':
        (here/f'northern-mostima-{i}-{a}-{b}-request.json').write_text(json.dumps(r,indent=2),encoding='utf8')
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                drop=dead.get('w0-f4-a0-n0'),middle=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'))

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for b0,bdir in [('E9','l'),('E9','d'),('C6','r'),('C6','l')]:
        for m1 in (4950,5100,5280,5420):
            opts.append((4290,4320,'d',m1,m1+3100,b0,bdir,7480,8708,9576,b0!='E9'))
    while len(opts)<45:
        ret=rng.choice((4230,4270,4310,4360,4390))
        m1=rng.choice((4920,5020,5140,5270,5400))
        bt=rng.choice(('E9','E9','C6'))
        opts.append((ret,ret+10,rng.choice('ddddrl'),m1,m1+rng.choice((3030,3110,3260,3390,3550)),bt,rng.choice('lldru'),
                     rng.choice((7290,7420,7480,7550,7610)),rng.choice((8680,8708,8790)),rng.choice((9576,9600,9710,9840)),bt!='E9'))
    rows=[json.loads(l) for l in (here/'pairs-271354.jsonl').read_bytes().splitlines()]
    pool=[(x['battle'],x['map']) for x in rows if x['route']=='nov27-bait-clear-tail' and x['k']>35]
    rng.shuffle(pool)
    seeds=list(dict.fromkeys([(304125712,365853692),(299196511,1672095373),(551317787,2086239378),*pool[:n]]))
    run_rows(here/f'northern-mostima-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
