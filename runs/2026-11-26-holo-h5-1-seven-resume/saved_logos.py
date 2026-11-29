from rolling import *
from pinned_inputs import warm
cache={}
def trial(job):
    i,root,j,ret,land,tile,head,early=job
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,5250)
    q,cp=cache[root]
    moves=[]
    for a in q['actions']:
        f,u=a['frame'],a['operator_id']
        if u==J and 5200<f<5500:a=dict(a,frame=j)
        if u==L and f>=9000:continue
        if u==E and 8340<f<8550 and early:a=dict(a,frame=f+early)
        moves.append(a)
    v=plan(dict(q,actions=moves),add=[out(ret,L)])
    b=cp.node(v['actions']);old=b.hostile.coroutines;extra=[];lsite=None;lcast=None
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def tick():
        nonlocal lsite,lcast
        old();f=b.frame
        if f<land or f%2:return
        a=b.operators.get(L)
        if not a and lsite is None and f>=b.ready_at[L] and tuple(pos(tile).values()) not in b.occupied() and b.dp>=int(b.cards[L]['panel_attributes']['cost']*1.5):
            add(put(f,L,tile,head));lsite=f
        elif a and lsite and not lcast and ready(a,f):
            add(cast(f,L));lcast=f
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    leak=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0));u='w0-f13-a1-n0'
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],life=d['remaining_life'],unresolved=d['combat_unresolved'],h=round(sum(e.hp for e in b.live.values())/2**32)+leak[1],loss=leak,
             runner=0 if u in dead else round(b.enemies[u].hp/2**32) if u in b.enemies else 18000,j=j,ret=ret,land=lsite,cast=lcast,refund=any(e['kind']=='withdraw' and e['frame']==ret and e.get('operator_id')==L for e in es))
    return rec,plan(v,add=extra)
if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={};jobs=[]
    for i in range(n):
        jobs.append((i,r.choice(roots),r.choice((5295,5300,5330,5370,5415,5418)),r.randrange(5450,6430,8),r.randrange(9190,10210,5),r.choices(tiles,weights=(2,3,4,7,4,4,2))[0],r.choice('lrud'),r.choice((0,0,0,-55,-25,12,24,65))))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'saved-logos-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['k'],v['refund'],bool(v['cast'])
            ranks=((-v['h'],v['f']),(-v['runner'],v['f']),(v['f'],-v['h']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'saved-logos-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
