"""Check if Logos can lock the last ground caster from the edge of its spell range."""
from rolling import *
from pinned_inputs import warm
cache={}
runner='w0-f13-a1-n0'
def trial(job):
    i,root,site,di,land,policy,swap=job
    if root not in cache:
        q=load(root);q['actions']=[a for a in q['actions'] if a['frame']<9000 or a['operator_id']!=L]
        cache[root]=q,Checkpoint(q,9190)
    q,cp=cache[root];b=cp.node(q['actions']);old=b.hostile.coroutines;ops=[];bought=None;opened=None;first=None
    def add(a):ops.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal bought,opened,first
        old();f=b.frame
        if f<land or f%3:return
        a=b.operators.get(L)
        if not bought:
            if a or f<b.ready_at[L] or b.dp<int(b.cards[L]['panel_attributes']['cost']*1.5):return
            xy=tuple(pos(site).values());who=next((p for p in b.operators.values() if (p.row,p.col)==xy),None)
            if who:
                if not swap or who.uid not in (T,M,B,S):return
                add(out(f,who.uid))
            add(put(f,L,site,di));bought=f
        elif a and opened is None and ready(a,f):
            if first is None:first=f
            rows=b.targets(a,a.handler.skill_cells)
            if policy=='target' and (not rows or rows[0].id!=runner):return
            if policy=='visible' and not any(t.id==runner for t in rows):return
            if isinstance(policy,int) and f<first+policy:return
            add(cast(f,L));opened=f
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={x['target'] for x in es if x['kind']=='enemy_killed'}
    loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),('',0))
    hp=0 if runner in dead else round(b.enemies[runner].hp/2**32) if runner in b.enemies else 18000
    reach=[x for x in es if x['frame']>9190 and x.get('operator_id')==L and x.get('target')==runner and 'damage' in x]
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],runner=hp,loss=loss,
             site=site,di=di,at=bought,skill=opened,policy=policy,damage=round(sum(x['damage'] for x in reach)),
             air=all(f'w0-f11-a{j}-n0' in dead for j in (*range(6),*range(8,11))) and all(f'w0-f12-a{j}-n0' in dead for j in (0,1)),gun=sum(f'w0-f11-a{j}-n0' in dead for j in (6,7)))
    return rec,plan(q,add=ops)

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[];best={}
    directions={'F5':'rrrruu','E5':'rrrruuu','C6':'uuurr','F7':'rrrrddduu','D9':'llddddu','E9':'lllddduu'}
    cases=set()
    for name in roots:
        for place,dirs in directions.items():
            for di in set(dirs):
                for f in (9460,9640,9810,9940,10005,10110,10220):cases.add((name,place,di,f,0,False))
    while len(cases)<n:
        place=r.choices(list(directions),weights=(7,5,4,8,4,5))[0]
        cases.add((r.choice(roots),place,r.choice(directions[place]),r.randrange(9200,10480,4),r.choice((0,0,0,20,70,150,240,'target','visible')),r.random()<.52))
    cases=sorted(cases,key=str);r.shuffle(cases);jobs=[(i,*args) for i,args in enumerate(cases)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'lock-at-exit-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,jobs,chunksize=5):
            print(json.dumps(v),file=log);key=v['root'],v['site'],v['di'],v['air'],v['gun']
            ranks=((v['k'],-v['h']),(-v['runner']-.12*v['h'],v['k']),(v['damage'],v['k'],-v['h']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'lock-at-exit-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
