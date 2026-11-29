"""Spend the saved DP on the first redeployments in the Nymph opening and keep the F11 wolf caster alive."""
from rolling import *
cache={}
sp='w0-f4-a0-n0'
def trial(job):
    i,root,seed=job;r=random.Random(seed)
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,5260)
    q,cp=cache[root];b=cp.node([]);base=b.hostile.coroutines;fixed=[]
    core={a.uid:chr(65+a.row)+str(a.col+1) for a in b.operators.values()}
    free=[t for t in tiles if t not in core.values()];s0=r.choice([s for s in ('D9','D9','F5','F7','E5','C6','E9') if s in free])
    tf=r.choice((5750,5890,5940,5960,6000,6060,6110,6150,6190,6250));ts=r.choice([x for x in ('F7','D9','C6','F5','E5','E9') if x!=s0 and x in free])
    ls=r.choice(('F7','D9','C6','F5','E5','E9'));ns=r.choice(('D9','D9','F7','C6','E9','F5','E5'));es=r.choice(('D9','F7','C6','F5','E5','E9'))
    opts={S:(r.choice(range(5260,5510,9)),s0,r.choice('lluurr')),T:(tf,ts,r.choice('lllurdu')),
          L:(r.choice(range(6540,7000,19)),ls,r.choice('llurd')),N:(r.choice(range(6830,7570,19)),ns,r.choice('lluud')),
          E:(r.choice(range(7240,8020,22)),es,r.choice('lluudr')),M:(r.choice(range(8850,10100,40)),'E9','l')}
    jf=r.choice(range(5900,7500,22));js=r.choice(('E5','E5','F5','F7','C6','D9'));opts[J]=(jf,js,'l')
    fire={S:r.choice(range(5500,5860,9)),T:r.choice(range(6120,6650,12)),W:r.choice(range(6030,6480,9)),M:r.choice(range(7750,9200,30)),
          N:6800,L:r.choice(range(6830,7350,14)),E:r.choice(range(7350,8250,15))}
    passes={N:r.choice((50,75,150,225)),E:450,L:600,S:950,W:1300,M:920,T:650}
    alts={u:r.sample(list(tiles),len(tiles)) for u in opts};fallback=r.choice((0,120,280,600))
    pressure=r.choice((0,0,360,500,650));target=r.choice(('any','any','sp','mage'))
    if W in b.operators:original_w=b.operators[W].deployed_frame
    else:original_w=-1
    bought={};last={};seen={};sold=set()
    def add(a):fixed.append(a);b.actions[a['frame']].append(a)
    def tick():
        base();f=b.frame
        if f%3:return
        for u,(at,t,dr) in sorted(opts.items(),key=lambda z:z[1][0]):
            if u in bought or u in b.operators or f<max(at,b.ready_at[u]) or u==J and not b.inventory.get(J):continue
            price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
            if price>b.dp:continue
            selection=[t]+(alts[u] if f>=max(at,b.ready_at[u])+fallback else [])
            dest=next((t for t in selection if tuple(pos(t).values()) not in b.occupied()),None)
            if dest:add(put(f,u,dest,dr));bought[u]=f;break
        for u,a in tuple(b.operators.items()):
            if u not in fire or f<fire[u] or f-last.get(u,-9999)<passes[u]:continue
            if u==N:
                h=a.handler
                if h.mode is not None or h.gauge.state.points<h.gauge.state.cost:continue
                arr=b.targets(a,h.cells[0])
                if not arr:continue
                if target=='sp' and sp in b.live and f<9000 and arr[0].id!=sp:continue
                if target=='mage' and f<9000 and 'lazerd' not in arr[0].key:continue
            elif not ready(a,f):continue
            if u in (L,E) and pressure and not (a.handler.b.targets(a,a.handler.base_cells) if u==L else b.targets(a,a.handler.skill_cells)) and f<bought.get(u,0)+pressure:continue
            add(cast(f,u));last[u]=f
    b.hostile.coroutines=tick;d=b.run();dead={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
    v=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],gun=dead.get('w0-f0-a9-n0'),drop=dead.get(sp),hs=round(b.enemies[sp].hp/2**32),six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),
           mid=sum(k.startswith('w0-f7-') for k in dead),a2=sum(k.startswith('w0-f12-') for k in dead),h=round(sum(e.hp for e in b.live.values())/2**32),alive=list(b.operators),j=bought.get(J),dp=b.dp,
           loss=next(((e['target'],round(e['hp'])) for e in d['events'] if e['kind']=='enemy_escaped'),None))
    return v,plan(dict(q,actions=[a for a in q['actions'] if a['frame']<5260]),add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    with ProcessPoolExecutor(w) as pool,(here/f'nymph-follow-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,[(i,r.choice(roots),r.randrange(2**31)) for i in range(n)],chunksize=5):
            print(json.dumps(v),file=log);key=v['root'],bool(v['drop']),v['six'],v['mid'],v['a2']
            ranks=((v['k'],v['f']),(-v['hs'],len(v['alive']),v['f']),(v['f'],v['k']),(len(v['alive']),v['k']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'nymph-follow-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
