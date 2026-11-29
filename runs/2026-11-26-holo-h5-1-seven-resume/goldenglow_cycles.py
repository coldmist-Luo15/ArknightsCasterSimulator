"""Use Goldenglow's two early global cycles in Marcille's place and return her for the last wave."""
from rolling import *
from experiment_rows import run_rows
from tools.run_caster_seeds import trial_seeds
G='char_377_gdglow'
cache=OrderedDict()

def arrange(q,p):
    g0,where,face0,start,second,out0,man,tleave,ey,ret,e2,mod = p
    moves=[]
    for a in q['actions']:
        u,f=a['operator_id'],a['frame']
        if u==B:continue
        if u==T and f==2219:a=cast(man,T)
        if u==T and f==2700:a=out(tleave,T)
        if u==E and f==2899:a=put(ey,E,'D9','l')
        if u==E and f==2953:a=out(ret,E)
        if u==E and f==8473:a=put(e2,E,'C6','l')
        if u==E and f==8708:a=cast(e2+250,E)
        moves.append(a)
    moves+=[put(g0,G,where,face0),cast(start,G),cast(second,G)]
    if out0:
        moves.extend([out(out0,G),put(out0+3680,G,'F7','r')])
        for t in range(out0+3950,out0+4310,15):moves.append(cast(t,G))
    else:
        for t in range(second+1640,11500,40):moves.append(cast(t,G))
    for f,u in ((3404,W),(3988,L),(start,G),(second,G),(e2+250,E),(5736,S)):
        moves.extend(cast(t,u) for t in range(f+10,f+190,10))
    if not out0 and where=='F5':
        for a in moves:
            if a['operator_id']==S and a['frame']==5448:a.update(pos('F7'))
            if a['operator_id']==L and a['frame']==5754:a['frame']=5443
    return plan(dict(q,actions=moves))

def play(job):
    i,p,a,b=job;key=a,b,p[-1] if i else ''
    if key not in cache:
        q=load('nov27-bait-clear-tail');q.update(battle_random_seed=a,map_random_seed=b)
        if i:q=plan(q,squad={B:{'operator_id':G,'skill':3,'module':p[-1]}})
        if len(cache)>=4:cache.popitem(last=False)
        cache[key]=q,Checkpoint(q,1460)
    q,cp=cache[key];v=arrange(q,p) if i else q
    if cp.playable:d=cp.node(v['actions'],end=8400).run()
    else:d=cp.prefix_report
    es=d['events'];dead={z['target']:z['frame'] for z in es if z['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=a,map=b,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                gun=dead.get('w0-f0-a9-n0'),drop=dead.get('w0-f4-a0-n0'),
                loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
                casts=[e['frame'] for e in es if e.get('operator_id')==G and e['kind']=='skill_pressed'])

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:]);r=random.Random(tag);opts=[()]
    for at in (1510,1590,1662):
        for fst in (2210,2270,2340,2400):
            for mod in 'XY':
                opts.append((at,'F5','r',fst,fst+1750,4720,2190,2700,2899,2953,8250,mod))
    while len(opts)<69:
        st=r.choice((2140,2190,2240,2290,2340,2420))
        opts.append((r.choice((1515,1560,1610,1650,1740)),r.choice(('F5','F5','C6','C6')),r.choice('rrdlu'),st,st+r.choice((1620,1710,1800,1930)),
                     r.choice((0,4430,4570,4720,4860)),r.choice((2170,2190,2219,2270)),r.choice((2650,2700,2760,2850)),
                     r.choice((2820,2870,2899,2940)),r.choice((2953,2980,3020)),r.choice((7930,8200,8390,8473)),r.choice('XY')))
    seeds=list(trial_seeds(n,tag))
    run_rows(here/f'goldenglow-cycles-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
