from rolling import *
from pinned_inputs import warm
cache={}
def play(job):
    i,n,f,sell=job
    if n not in cache:
        q=load(n);q['actions']=[a for a in q['actions'] if not(a['operator_id']==T and a['frame']>=9370 and a.get('kind') in ('skill','withdraw'))]
        cache[n]=q,Checkpoint(q,9370)
    q,cp=cache[n];v=plan(q,add=[cast(f,T)]+([out(sell,M)] if sell else []));b=cp.node(v['actions']);d=b.run();es=d['events']
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    u='w0-f13-a1-n0';hits=[e for e in es if e['kind']=='mantra_palsy_grant' and e['frame']>9380 and u in e['targets']]
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    r=dict(i=i,root=n,k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'],press=f,sell=sell,
           h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,hits=len(hits),runner=0 if u in dead else round(b.enemies[u].hp/2**32))
    return r,v
if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];r=random.Random(tag);best={}
    xs=[(n,f,0) for n in roots for f in range(9510,10491,3)]
    xs.extend((n,r.randrange(9540,10420),r.randrange(9750,10170)) for n in roots for _ in range(90))
    r.shuffle(xs)
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'final-palsy-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for v,q in pool.map(play,[(i,*x) for i,x in enumerate(xs)],chunksize=4):
            print(json.dumps(v),file=out);key=v['root'],v['k'],v['hits']
            values=((-v['h'],v['f']),(-v['runner'],v['f']))
            if v['stop']=='stage_victory_projected' or any(t>best.get((key,j),()) for j,t in enumerate(values)):
                (here/f'final-palsy-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,t in enumerate(values):best[key,j]=max(t,best.get((key,j),()))
