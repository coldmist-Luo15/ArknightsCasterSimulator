"""Let an earlier Volcano and Marcille cover the mid wave while Mantra faces the east exit."""
from rolling import *
from pinned_inputs import warm
mem={}
def trial(job):
    i,root,sd=job;r=random.Random(sd)
    if root not in mem:
        q=load(root);mem[root]=q,Checkpoint(q,6450)
    q,cp=mem[root];v=deepcopy(q)
    tsite=r.choices(('D9','E9','F7','C6'),weights=(8,1,1,3))[0];tside=r.choices('url',weights=(8,1,2))[0]
    # For C6 Mantra, C6 becomes vacant only if Eyja takes D9.
    etile='D9' if tsite=='C6' else 'C6'; eland=r.randrange(7310,7770,9)
    ew=r.choice((0,0,30,65,110,160,230))
    wf=r.choice((6590,6642,6750,6840,6970,7090,7190))
    blast=r.randrange(7230,7560,6); full=r.random()<.70; new=[]
    for a in v['actions']:
        u,f,k=a['operator_id'],a['frame'],a.get('kind','put')
        if f>6450:
            if u==T and k=='put':a=put(f,T,tsite,tside)
            if u==T and k=='skill' and 7100<=f<8000:a=cast(r.randrange(7370,7750,5),u)
            if u==W and k=='skill' and f<8000:a=cast(wf,W)
            if u==E and k in ('put','skill','withdraw'):continue
            if u==B and k=='skill' and 7200<=f<=7490:continue
            if u==B and k=='skill' and 7900<=f<8100:
                a=cast(max(f,blast+(640 if full else 330)),B)
        new.append(a)
    extras=[cast(blast,B),put(eland,E,etile,'u' if etile=='C6' else 'l')]
    if not full:extras.append(cast(blast+r.randrange(152,350,5),B))
    v=plan(dict(v,actions=new),add=extras);b=cp.node(v['actions']);old=b.hostile.coroutines;extra=[];last={};seen={}
    def add(a):extra.append(a);b.actions[a['frame']].append(a)
    def tick():
        old();f=b.frame
        if f%3:return
        for u in (E,W,T,B):
            a=b.operators.get(u)
            if not a or f-last.get(u,0)<150 or not ready(a,f):continue
            if u==E:
                seen.setdefault(u,f)
                if f<seen[u]+ew:continue
            elif u==W and f<max(9000,wf+2240) or u==B and f<9250 or u==T and f<9520:continue
            add(cast(f,u));last[u]=f;seen.pop(u,None)
            if u==B:add(cast(f+153,B))
    b.hostile.coroutines=tick;d=b.run();es=d['events'];dead={x['target'] for x in es if x['kind']=='enemy_killed'}
    target='w0-f13-a1-n0';loss=next(((x['target'],round(x['hp'])) for x in es if x['kind']=='enemy_escaped'),('',0))
    targethp=0 if target in dead else round(b.enemies[target].hp/2**32) if target in b.enemies else 18000
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],h=round(sum(e.hp for e in b.live.values())/2**32)+loss[1],
             loss=loss,runner=targethp,plats=[tsite,tside,etile],alive=next((x['frame'] for x in es if x['kind']=='operator_defeated' and x['operator_id']==T and x['frame']>6450),d['through_frame']),
             hits=[x['frame'] for x in es if x['kind']=='mantra_palsy_grant' and target in x['targets']],
             fire=[x['frame'] for x in es if x['kind']=='volcano_mode' and x['frame']>6450],
             mid=sum(x.startswith('w0-f9-') for x in dead))
    return rec,plan(v,add=extra)
if __name__=='__main__':
    w,tag,n=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={}
    jobs=[(i,r.choice(roots),r.getrandbits(30)) for i in range(n)]
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'turn-mantra-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],tuple(v['plats']),v['mid']
            ranks=((v['k'],-v['h']),(len(v['hits']),v['k'],-v['h']),(-v['runner']-.09*v['h'],v['f']),(v['alive'],v['k']))
            if v['stop']=='stage_victory_projected' or any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'turn-mantra-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(s,best.get((key,j),()))
