"""Use the F7 downward lock and rotate F5 from Pramanix to Marcille as in the reference."""
from rolling import *
cache={}


def test(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);q=dict(q,actions=[a for a in q['actions'] if a['frame']<6030])
        cache[root]=q,Checkpoint(q,6030)
    q,cp=cache[root];b=cp.node(q['actions']);old=b.hostile.coroutines
    lf=r.choice(range(6690,6970,9));bt=r.choice(range(6450,7080,11))
    if i%4!=0 and bt<lf:bt=lf+r.choice((3,20,60,120,200))
    bf=r.choices(('l','u','d','r'),weights=(11,3,4,1))[0];ld=r.choices(('d','l','r'),weights=(13,3,1))[0]
    w1=r.choice((6260,6410,6490,6550,6600,6673,6673,6730));w2=r.choice(range(8750,9380,23))
    lskill=r.choice(range(6980,7750,17));bskill=r.choice(range(7010,8240,19));ms=r.choice(range(7920,8790,17))
    bstop=r.choice((0,0,0,85,160,235,320,385))
    tsite=r.choices(('E9','D9','C6','F5'),weights=(8,5,5,1))[0];etime=r.choice(range(7540,9300,33))
    esite=r.choices(('F5','E9','C6','D9','F11','F7'),weights=(6,6,5,3,1,1))[0];td=r.choice('lluld')
    tf=r.choice(range(6950,7850,15));ss=r.choice(('F5','F7','E9','D9','F11','C6'))
    release_b=r.choice((0,0,0,150,310,475,630))
    third_first=r.choice((False,True));fixed=[];placed={};used=Counter();last={};sell_b=None;sr=None
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def deploy(f,u,t,dr,permit):
        if f<b.ready_at[u] or u in b.operators:return False
        spot=tuple(pos(t).values())
        oc=next((a for a in b.operators.values() if (a.row,a.col)==spot),None)
        if oc and oc.uid not in permit:return False
        cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
        if b.dp+(oc.paid//2 if oc else 0)<cost:return False
        if oc:add(out(f,oc.uid))
        add(put(f,u,t,dr));placed[u]=f;return True
    def tick():
        nonlocal sell_b,sr
        old();f=b.frame
        if f%3:return
        if sell_b and f>=sell_b and B in b.operators:add(out(f,B));sell_b=None
        for u,at,t,dr,permit in sorted(((L,lf,'F7',ld,()),(B,bt,'F5',bf,(S,)),(T,tf,tsite,td,()),(E,etime,esite,'l',(T,B))),key=lambda row:row[1]):
            if u not in placed and f>=at and deploy(f,u,t,dr,permit):
                if u==B:sr=f
                break
        if sr and f>=sr+3675 and S not in placed and S not in b.operators:
            for t in (ss,'F7','F5','E9','F11','D9','C6'):
                if deploy(f,S,t,'l' if t in ('E9','D9','F11') else 'r',(T,) if third_first else ()):break
        for u,a in tuple(b.operators.items()):
            if u not in b.cards or f-last.get(u,-999)<140 or not ready(a,f):continue
            at={W:w1 if not used[u] else w2,M:ms,L:lskill,B:bskill,T:tf+268,E:etime,S:99999 if u not in placed else placed[u]+165}[u]
            if f<at:continue
            add(cast(f,u));last[u]=f;used[u]+=1
            if u==B and bstop:add(cast(f+bstop,B))
            if u==B and release_b and used[u]==1:sell_b=f+release_b
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],mid=sum(x.startswith('w0-f7-') for x in dead),
             a2=sum(x.startswith('w0-f12-') for x in dead),guns=sum(x in dead for x in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0')),
             third=placed.get(S),h=round(sum(e.hp for e in b.live.values())/2**32),ld=ld,bf=bf,
             lock=placed.get(L),blast=placed.get(B),wings=sum(x.startswith('w0-f11-') for x in dead))
    return rec,plan(q,add=fixed)


if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'lowerlogos-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for rec,q in pool.map(test,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=4):
            key=rec['root'],rec['k'],rec['a2'],rec['guns'],rec['mid'],bool(rec['third'])
            val=rec['f'],-rec['h']
            if val>best.get(key,()) or rec['stop']=='stage_victory_projected':
                best[key]=val;(here/f'lowerlogos-{tag}-{rec["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
            print(json.dumps(rec),file=log)
