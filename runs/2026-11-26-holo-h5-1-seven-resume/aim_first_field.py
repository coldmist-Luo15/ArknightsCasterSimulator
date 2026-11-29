"""Let the opening Mantra field hit the stationary cannon before it begins shelling Logos."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
mem=OrderedDict()

def variant(q,p):
    t,dr,at,retr,etime,bsite,bdr,m1,md,lead=p
    v=[]
    for a in q['actions']:
        f,u=a['frame'],a['operator_id']
        if u==T and f==1938:a=put(f,T,t,dr)
        if u==T and f==2219:a=cast(at,T)
        if u==T and f==2700:a=out(retr,T)
        if u==B and f==1662:a=put(1671 if bsite=='E5' else f,B,bsite,bdr)
        if u==E and f==2899:a=put(etime,E,'D9' if t!='D9' else 'E9','l')
        if u==M and f==3296:a=put(md,M,'E9','l')
        if u==L and f==2743:a=cast(lead,L)
        if u==M and f==4900:a=cast(m1,M)
        v.append(a)
    for f,u in ((3404,W),(at,T),(lead,L),(3988,L)):
        v.extend(cast(t0,u) for t0 in range(f+10,f+140,10))
    return plan(dict(q,actions=v))

def play(job):
    i,p,war,nav=job
    if (war,nav) not in mem:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=war,map_random_seed=nav)
        if len(mem)>=3:mem.popitem(last=False)
        mem[war,nav]=q,Checkpoint(q,1650)
    q,cp=mem[war,nav];v=variant(q,p) if i else q
    if cp.playable:b=cp.node(v['actions'],end=5200);d=b.run()
    else:b=cp.prefix;d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'};sp='w0-f4-a0-n0';g='w0-f0-a9-n0'
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],sponsor=dead.get(sp),gun=dead.get(g),
                hp=round(b.enemies[sp].hp/2**32) if sp in b.enemies else None,alive=[u for u in (L,M,W) if u in b.operators],
                damage=round(sum(e.get('damage',0) for e in es if e.get('target')==g and e.get('operator_id')==T)))

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for tile,bsite in [('E5','F5'),('E9','F5'),('D9','F5'),('C6','F5'),('F11','F5'),('F5','E5'),('E5','C6')]:
        for dr in 'lrud':
            opts.append((tile,dr,2219,2960,2899,bsite,'r',4900,3296,2743))
    while len(opts)<sets:
        t,bt=r.choice((('E5','F5'),('F5','E5'),('C6','F5'),('F11','F5'),('E9','E5'),('D9','F5')))
        opts.append((t,r.choice('lrud'),r.choice((2219,2290,2345,2440)),r.choice((2700,2830,2980,3040,3110)),r.choice((2770,2820,2899,2920)),
                     bt,r.choice('rrud'),r.choice((4500,4770,4900)),r.choice((3210,3296,3360)),r.choice((2700,2743,2790))))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'aim-first-field-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
