"""Keep the early casters to pay for a centre-lane jammer after assembling the team."""
from rolling import *
cache={}


def trial(job):
    i,root,ground,hold,seed=job;r=random.Random(seed)
    key=root,ground
    if key not in cache:
        q=load(root)
        if ground:q=plan(q,runes={'token_build_b':'token_build_a'})
        q['actions']=[a for a in q['actions'] if a['frame']<3060]
        cache[key]=q,Checkpoint(q,2650)
    source,cp=cache[key]
    q=dict(source,actions=[a for a in source['actions'] if not
           (a['operator_id'] in hold and a.get('kind')=='withdraw' and a['frame']>=2650)])
    b=cp.node(q['actions']);base=b.hostile.coroutines;fixed=[]
    occupied={L:'F7',T:'E5',B:'F5'};held={occupied[u] for u in hold}
    wspot=r.choice([s for s in ('F11','F11','F11','D9','E9') if s not in held])
    mspot=r.choice([s for s in ('E9','E9','D9','D9','F7','C6') if s not in (held|{wspot})])
    espot=r.choice([s for s in ('C6','D9','E9','F7','F5','F11','E5') if s not in (held|{wspot,mspot})])
    if ground:
        opts=[s for s in ('E6','D6','D7','F6','F8','E7','C5','E8','F9','G5','D5','E4') if b.scene.tile(**pos(s))['buildableType'] in ('MELEE','ALL','RANGED') and b.scene.tile(**pos(s))['playerSideMask']=='ALL']
    else:opts=['E5','F5','F7','C6','D9','E9']
    jspot=r.choice(opts)
    spots=[s for s in ('F5','F7','E5','C6','D9','E9','F11') if s not in (wspot,mspot,jspot)]
    sspot=r.choice(spots)
    ws=r.choice(range(2970,3230,12));ms=r.choice(range(2990,3330,15));et=r.choice(range(2940,3270,12))
    jf=r.choice(range(4840,5990,22));sf=r.choice(range(5346,5650,12));rotate=r.choice((False,True))
    stations={W:(ws,wspot,'l'),M:(ms,mspot,'l'),E:(et,espot,r.choice('llrrud')),
              S:(sf,sspot,r.choice('rrudl')),J:(jf,jspot,'l')}
    for u,tm in ((T,6063),(L,6730),(B,6420)):
        if u not in hold:
            stations[u]=(tm+r.choice((0,90,250,420)),r.choice(('C6','F7','E9','D9','F5')),'l')
    first={W:r.choice(range(3250,3920,17)),M:r.choice(range(3850,4930,23)),E:r.choice(range(3270,3740,13)),
           L:r.choice(range(3650,4200,17)) if L in hold else 7000,
           B:r.choice(range(3400,4580,19)) if B in hold else 6740,
           T:r.choice(range(3930,4800,19)) if T in hold else 6600,S:sf+r.choice(range(180,430,15))}
    second={W:r.choice(range(5930,6850,21)),M:r.choice(range(7600,8840,27)),T:5600,B:r.choice(range(5580,7100,26)),L:5600,S:7470,E:7000}
    eout=r.choice((0,0,0,380,445,515))
    bc=r.choice((0,0,0,90,165,255,335))
    seen={};bought={};used=Counter();sold=set();next_exit={};snap={};last={};jpriority=r.choice((True,False))
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        base();f=b.frame
        if f<3060 or f%3:return
        for u,t in next_exit.items():
            if f>=t and u in b.operators and u not in sold:add(out(f,u));sold.add(u)
        for u,(at,s,dr) in sorted(stations.items(),key=lambda x:x[1][0]):
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]) or u==J and not b.inventory.get(J):continue
            if ground and u==J and not jpriority and S not in bought:continue
            occ=next((a for a in b.operators.values() if (a.row,a.col)==tuple(pos(s).values())),None)
            if occ and (not rotate or f<at+30 or u not in (S,J) or occ.uid not in hold):continue
            cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if cost>b.dp+(occ.paid//2 if occ else 0):continue
            if occ:add(out(f,occ.uid));sold.add(occ.uid)
            add(put(f,u,s,dr));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in first or f-last.get(u,-999)<160 or f<(first[u] if not used[u] else second[u]) or not ready(a,f):continue
            add(cast(f,u));last[u]=f;used[u]+=1
            if u==B and bc:add(cast(f+bc,B))
            if u==E and eout and used[E]==1:next_exit[E]=f+eout
        if f in (4500,6000,7800,9000):snap[f]=[list(b.operators),b.dp]
    b.hostile.coroutines=tick;d=b.run();events=d['events'];dead={e['target'] for e in events if e['kind']=='enemy_killed'}
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],ground=ground,hold=hold,j=jspot,put=bought.get(J),
             drop='w0-f4-a0-n0' in dead,six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),
             a2=sum(x.startswith('w0-f12-') for x in dead),h=round(sum(e.hp for e in b.live.values())/2**32),snap=snap)
    return rec,plan(q,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]); roots=sys.argv[4:];rng=random.Random(tag);best={}
    jobs=[(i,rng.choice(roots),rng.choice((True,True,False)),rng.choice(((T,L),(B,L),(T,B),(T,B,L))),rng.randrange(2**31)) for i in range(n)]
    with ProcessPoolExecutor(w) as pool,(here/f'standing-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
        for rec,q in pool.map(trial,jobs,chunksize=4):
            key=rec['root'],rec['k'],rec['a2'],rec['drop'],rec['six'],rec['ground'],tuple(rec['hold'])
            score=rec['f'],-rec['h']
            if score>best.get(key,()) or rec['stop']=='stage_victory_projected':
                best[key]=score;(here/f'standing-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=stream)
