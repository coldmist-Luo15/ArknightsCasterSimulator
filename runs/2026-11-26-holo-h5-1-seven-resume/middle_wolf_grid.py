"""Sweep the second S3 across the ground caster's arrival and preserve the third cast when ready."""
from rolling import *
from pinned_inputs import warm
cache={}
target='w0-f13-a1-n0'
def simulate(job):
    i,root,second,hold=job
    if root not in cache:
        q=load(root);third=min(a['frame'] for a in q['actions'] if a['operator_id']==W and a.get('kind')=='skill' and a['frame']>8000)
        v=dict(q,actions=[a for a in q['actions'] if not(a['operator_id']==W and a.get('kind')=='skill' and a['frame']>=6400)])
        cache[root]=v,Checkpoint(v,6400),third
    q,cp,third=cache[root];v=plan(q,add=[cast(second,W)])
    b=cp.node(v['actions']);clock=b.hostile.coroutines;added=[];seen=None
    def tick():
        nonlocal seen
        clock();f=b.frame;a=b.operators.get(W)
        if f<second+1400 or not a or not ready(a,f) or added and f-added[-1]['frame']<1400:return
        if seen is None:seen=f
        when=max(third,seen)+hold if not added else seen
        if f>=when:
            act=cast(f,W);added.append(act);b.actions[f].append(act);seen=None
    b.hostile.coroutines=tick;d=b.run();es=d['events']
    dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    damage=sum(e.get('damage',0) for e in es if e.get('target')==target and e['frame']<9000)
    health=0 if target in dead else round(b.enemies[target].hp/2**32) if target in b.enemies else 18000
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],unresolved=d['combat_unresolved'],life=d['remaining_life'],second=second,
             h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,runner=health,early_damage=round(damage),wolf=[a['frame'] for a in added],
             air=sum(e.startswith('w0-f12-') for e in dead),gun=sum(f'w0-f11-a{n}-n0' in dead for n in (6,7)))
    return rec,plan(v,add=added)
if __name__=='__main__':
    w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];r=random.Random(tag);best={}
    options=[(root,f,delay) for f in range(6490,6861) for root in roots for delay in (0,)]
    options.extend((root,f,delay) for f in range(6560,6800,9) for root in roots for delay in (12,35,70))
    r.shuffle(options);jobs=[(i,*x) for i,x in enumerate(options)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'middle-wolf-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(simulate,jobs,chunksize=3):
            print(json.dumps(v),file=log);key=v['root'],v['gun'],v['air'],v['k']
            ranks=((-v['h'],v['f']),(v['early_damage'],v['k'],v['f']),(-v['runner'],v['f']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'middle-wolf-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
