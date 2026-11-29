"""Keep Logos on the middle platform, or exchange the next three platforms to protect Eyja."""
from rolling import *
from pinned_inputs import warm
from itertools import permutations

mem={}
target='w0-f13-a1-n0'
def play(job):
    i,root,save,spots,sd=job;r=random.Random(sd)
    key=root,save
    if key not in mem:
        q=load(root)
        if save:
            q=deepcopy(q)
            for a in q['actions']:
                if a['operator_id']==J:a['frame']=5415
            q['actions'].sort(key=lambda a:a['frame'])
        mem[key]=q,Checkpoint(q,6190)
    q,cp=mem[key]
    loc=dict(zip((B,T,E),spots));add=[];shift={}
    for u in (B,T,E):
        shift[u]=r.choice((-45,0,0,0,35,70,120,185,275)) if u!=E else r.choice((-230,-100,-25,0,0,95,210,350))
    face={B:r.choice('llludr'),T:r.choice('llloodur'.replace('o','d')),E:r.choice('lluurdd')}
    lout=r.choice((0,6650,7180,7650,7970,8280,8400,8510,8700))
    if save and 'F7' in spots:
        ix=spots.index('F7')
        if ix==0:lout=r.choice((6191,6280,6400))
        if ix==1:lout=r.choice((6450,6700,6930,7000))
        if ix==2:lout=r.choice((7800,8150,8350,8400))
    if save and lout:add.append(out(lout,L))
    v=deepcopy(q); moves=[]
    for a in v['actions']:
        f,u,k=a['frame'],a['operator_id'],a.get('kind','put')
        if f>=6190:
            if k=='put' and u in loc:
                if (u==B and f>7500) or (u==E and f>9300):continue
                a=put(f+shift[u],u,loc[u],face[u])
            if u==E and k in ('skill','withdraw'):continue
            if u==L and save:continue
            if u==B and k=='skill' and 8600<=f<8840:
                if f>8669:continue
                a=cast(r.choice((8440,8480,8520,8540,8580,8620,8669,8669,8730)),u)
        moves.append(a)
    v=plan(dict(v,actions=moves),add=add); b=cp.node(v['actions']);old=b.hostile.coroutines;ex=[];prev={};seen={}
    early=r.choice((8560,8630,8677,8720,8820,8900));lloc=r.choice(('F7','D9','E9','E5','F5'));late=r.choice((9300,9440,9700,9940,10100,10200))
    def putin(a):ex.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u,a in tuple(b.operators.items()):
            if u not in b.cards:continue
            if u==E and f<early or u!=E and f<(8850 if u==B else 9680):continue
            if f-prev.get(u,0)<140 or not ready(a,f):continue
            if u==T and any(act['operator_id']==T and act.get('kind')=='skill' and f<=act['frame']<=f+200 for act in moves):continue
            putin(cast(f,u));prev[u]=f
            if u==B:putin(cast(f+155,u))
        if save and f>=late and L not in seen and L not in b.operators and f>=b.ready_at[L] and b.dp>=int(b.cards[L]['panel_attributes']['cost']*1.5) and tuple(pos(lloc).values()) not in b.occupied():
            putin(put(f,L,lloc,'l'));seen[L]=f
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),('',0))
    hp=lambda t:0 if t in dead else round(b.enemies[t].hp/2**32) if t in b.enemies else 54000
    air=[f'w0-f11-a{j}-n0' for j in (8,9,10)]+[f'w0-f12-a{j}-n0' for j in (0,1)]
    record=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],
                loss=loss,runner=hp(target),air=sum(t in dead for t in air),airhp=sum(map(hp,air)),save=save,spots=spots,
                fires=[e['frame'] for e in es if e['kind']=='skill_pressed' and e['operator_id']==E and e['frame']>6190],
                lasted=next((e['frame'] for e in es if e['kind']=='operator_defeated' and e['operator_id']==E and e['frame']>6190),0))
    return record,plan(v,add=ex)

if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[];best={}
    layouts=list(permutations(('C6','D9','F7')))
    for i in range(n):
        save=r.random()<.58;spots=r.choice(layouts)
        if save and r.random()<.27:spots=tuple('E5' if t=='F7' else t for t in spots)
        jobs.append((i,r.choice(roots),save,spots,r.getrandbits(30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'reseat-middle-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(play,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['spots'],v['save']
            ranks=((v['k'],-v['h']),(-v['airhp']-.15*v['h'],v['k']),(-v['runner']-.1*v['h'],v['f']),(len(v['fires']),v['k'],-v['h']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'reseat-middle-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
