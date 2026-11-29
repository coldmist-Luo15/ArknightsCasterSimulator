"""Change the remaining casters' approach to F11 by releasing Mostima's global slow late."""
from rolling import *
from pinned_inputs import warm
cache={}
runner='w0-f13-a1-n0'
def play(job):
    i,name,m,t=job
    if name not in cache:
        q=load(name)
        q['actions']=[a for a in q['actions'] if not(a['frame']>=9575 and a['operator_id'] in (M,T) and a.get('kind')=='withdraw')]
        cache[name]=q,Checkpoint(q,9575)
    q,cp=cache[name];v=plan(q,add=[out(f,u) for u,f in ((M,m),(T,t)) if f]);b=cp.node(v['actions']);old=b.hostile.coroutines;fixed=[];used={}
    def tick():
        old();f=b.frame
        if f%6:return
        for u in (W,T,M):
            a=b.operators.get(u)
            if a and f-used.get(u,-1000)>180 and ready(a,f):
                op=cast(f,u);fixed.append(op);b.actions[f].append(op);used[u]=f
    b.hostile.coroutines=tick;d=b.run();es=d['events']
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    def hp(n):
        key=f'w0-f13-a{n}-n0'
        return 0 if key in dead else round(b.enemies[key].hp/2**32) if key in b.enemies else 18000
    rec=dict(i=i,root=name,m=m,t=t,k=d['kills'],f=d['through_frame'],stop=d['stop'],unresolved=d['combat_unresolved'],life=d['remaining_life'],
             h=round(sum(u.hp for u in b.live.values())/2**32)+loss[1],loss=loss,ground=[hp(1),hp(4)],
             fear=any(e['kind']=='fear_checkpoint' and e['target']==runner for e in es),
             wolf_down=next((e['frame'] for e in es if e.get('operator_id')==W and e['kind']=='operator_defeated'),None))
    return rec,plan(v,add=fixed)
if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];r=random.Random(tag);best={}
    options=[(name,m,t) for name in roots for m in (*range(9580,10301,5),0) for t in (0,)]
    options.extend((name,r.choice((0,r.randrange(9720,10281))),r.randrange(9760,10480)) for name in roots for _ in range(300))
    r.shuffle(options);jobs=[(i,*x) for i,x in enumerate(options)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'exit-speed-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['k'],v['fear'],v['ground'][0]==0,v['ground'][1]==0
            ranks=((-v['h'],v['f']),(-v['ground'][0],-v['h']),(v['f'],-v['h']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'exit-speed-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
