"""Withdraw Logos after the sponsor and buy a second lock before the final airborne group."""
from rolling import *
from experiment_rows import run_rows
cache=OrderedDict()

def adjust(q,p):
    withdraw,land,tile,heading,skill,bt,bdir,et,etime,ef,mt,go_again=p
    base=[]
    for a in q['actions']:
        a=a.copy();f=a['frame'];u=a['operator_id'];k=a.get('kind','put')
        if u==L and k=='withdraw' and f>5000:a['frame']=withdraw
        if f==9576 or (f==9876 and u==L):continue
        if u==B and k=='put' and f>=6000:a.update(pos(bt),direction=face[bdir])
        if u==E and f==8473:
            if et=='none':continue
            a.update(pos(et),direction=face[ef],frame=etime)
        if u==E and k=='skill' and f>=8500 and et=='none':continue
        if u==M and f==8656:a['frame']=mt
        base.append(a)
    if tile=='E9':base.append(out(land,M))
    if tile=='D9':base.append(out(land,T))
    if tile=='F5':base.append(out(land,S))
    base.append(put(land,L,tile,heading))
    # Wait for the skill icon if SP differs between runs, and cast the next cycle when it lights up.
    base.extend(cast(f,L) for f in range(skill,skill+300,12))
    if go_again:base.extend(cast(f,L) for f in range(skill+1150,11580,12))
    return plan(dict(q,actions=base))

def play(job):
    i,p,war,nav=job
    if (war,nav) not in cache:
        q=load('nov27-bait-clear-tail')
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache)>=4:cache.popitem(last=False)
        cache[war,nav]=q,Checkpoint(q,4210)
    q,cp=cache[war,nav];v=adjust(q,p) if i else q
    if cp.playable:
        b=cp.node(v['actions']);d=b.run()
    else:d=cp.prefix_report
    es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],stop=d['stop'],
                gun=dead.get('w0-f9-a1-n0'),south=dead.get('w0-f11-a6-n0'),
                skipped=[(e['frame'],e['operator_id'],e['reason']) for e in es if e['kind']=='deploy_rejected' and e['frame']>5410],
                locks=[e['frame'] for e in es if e['kind']=='skill_pressed' and e.get('operator_id')==L and e['frame']>7800])

if __name__=='__main__':
    w,tag,n,sets=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[()]
    for tile in ('C6','E9','D9','F7','F5'):
        for face0 in ('l','d','u','r'):
            bt='C6' if tile=='F7' else 'F7'
            et='none' if 'C6' in (bt,tile) else 'C6'
            opts.append((4305,8000,tile,face0,8270,bt,'l',et,8720,'l',8656,True))
    while len(opts)<sets:
        tile=rng.choice(('C6','C6','F7','E9','D9','F5'))
        bt='C6' if tile=='F7' else 'F7'
        et='none' if 'C6' in (bt,tile) else 'C6'
        w0=rng.choice((4275,4370,4530,4750,5100))
        land=w0+rng.choice((3680,3730,3780,3860,3970,4150))
        opts.append((w0,land,tile,rng.choice('lludr'),land+rng.choice((270,350,510,660,810)),bt,rng.choice(('l','l','d')),et,max(8473,land+540),rng.choice('ld'),rng.choice((8370,8550,8656)),True))
    data=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in data if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    rng.shuffle(valid)
    seeds=list(dict.fromkeys([(304125712,365853692),(58213563,1221901548),(551317787,2086239378),*valid[:n]]))
    run_rows(here/f'early-logos-{tag}.jsonl',play,[(i,p,a,b) for a,b in seeds for i,p in enumerate(opts)],w)
