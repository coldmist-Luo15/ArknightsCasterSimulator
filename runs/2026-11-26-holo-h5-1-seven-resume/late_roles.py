"""Permute the C6 decoy, east damage dealer and final reserve among three ready cards."""
from rolling import *
from itertools import permutations
cache={}
roles=list(permutations((L,T,E)))


def test(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root)
        cache[root]=q,Checkpoint(q,7010)
    q,cp=cache[root];east,bait,reserve=roles[i%6]
    a0=r.choices(('E9','D9','F7'),weights=(16,1,1))[0]
    middle=r.choice((7150,7187,7200,7290,7360,7430))
    bf=r.choice((7550,7558,7561,7564,7566,7570))
    wait=r.choice((None,None,None,7579,7582,7630,7663))
    rf=r.choice(range(8340,10041,17));tile=r.choice(('F5','F7','E9','D9','C6','F11','E5'))
    orient=r.choice('llrrud')
    shard=r.choice((7954,7960,8106,8110,8160,8190,8190,8190))
    mp=r.choice((8330,8480,8550,8605,8605,8700,8870))
    wp=r.choice((8890,8970,9066,9066,9095,9220))
    snow=r.choice((0,0,0,8424,8518,8650,8674))
    ep_delay=r.choice((0,0,20,100,200));rhold=r.choice((0,0,0,30,80,140))
    # Keep all actions before the first east deployment, including the second wolf skill.
    v=dict(q,actions=[a for a in q['actions'] if a['frame']<7010])
    core=[cast(7782,S),cast(shard,B),cast(mp,M),cast(wp,W)]
    if snow:core.append(out(snow,S))
    if wait:core.append(out(wait,bait))
    v=plan(v,add=core);b=cp.node(v['actions']);old=b.hostile.coroutines
    placed={};casts={};seen={};fixed=[];rfee=r.choice((0,0,0,30,75));spare=r.choice((False,True))
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def attempt(f,u,t,d,swap):
        if u in placed or u in b.operators or f<b.ready_at[u]:return False
        cell=tuple(pos(t).values());occ=next((x for x in b.operators.values() if (x.row,x.col)==cell),None)
        if occ and (not swap or occ.uid==J):return False
        fee=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
        if fee>b.dp+(occ.paid//2 if occ else 0):return False
        if occ:add(out(f,occ.uid))
        add(put(f,u,t,d));placed[u]=f;return True
    def tick():
        old();f=b.frame
        if middle<=f<bf-1:attempt(f,east,a0,'l',False)
        if bf<=f<bf+15:attempt(f,bait,'C6','r',False)
        if f<8200 and f%3:return
        if f>=rf and f%3==0:
            if not attempt(f,reserve,tile,orient,True) and spare and f>rf+rfee+270:
                for opt in ('F7','E9','D9','F5','C6','F11'):
                    if attempt(f,reserve,opt,orient,False):break
        for u in (east,bait,reserve):
            a=b.operators.get(u)
            if not a or u not in placed or f-casts.get(u,-999)<150 or not ready(a,f):continue
            seen.setdefault(u,f)
            if f-seen[u]<(rhold if u==reserve else ep_delay if u==east else 0):continue
            add(cast(f,u));casts[u]=f;seen.pop(u,None)
        if f>=9300 and f%12==0:
            a=b.operators.get(B)
            if a and ready(a,f) and f-casts.get(B,-999)>150:add(cast(f,B));casts[B]=f
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],roles=[east,bait,reserve],pl=placed,ct=casts,
             wing=sum(k.startswith('w0-f11-') and k.split('-')[2] not in ('a6','a7') for k in dead),
             a2=sum(k.startswith('w0-f12-') for k in dead),h=round(sum(e.hp for e in b.live.values())/2**32),
             gun=sum(k in dead for k in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0')))
    return rec,plan(v,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'lateroles-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for rec,v in pool.map(test,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=4):
            key=rec['root'],rec['k'],rec['wing'],rec['a2'],rec['gun'],tuple(rec['roles'])
            score=rec['f'],-rec['h']
            if score>best.get(key,()) or rec['stop']=='stage_victory_projected':
                best[key]=score;(here/f'lateroles-{tag}-{rec["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
            print(json.dumps(rec),file=log)
