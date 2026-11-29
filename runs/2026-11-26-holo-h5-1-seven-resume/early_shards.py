"""Cover the first cannon's F9 mark with real high-ground shard stuns before the projectile is emitted."""
from rolling import *
from pinned_inputs import warm
memo={}
def trial(job):
    i,root,site,face1,tp,tf,sd=job;r=random.Random(sd)
    if root not in memo:
        q=load(root);memo[root]=q,Checkpoint(q,1640)
    q,cp=memo[root];v=deepcopy(q);actions=[];kick=r.choice((0,0,0,35,95,185,305));far=r.choice((False,False,True));btime=r.randrange(1680,2100,10);single=r.choice((None,2200,2250,2310,2365))
    for a in v['actions']:
        f,u=a['frame'],a['operator_id'];k=a.get('kind','put')
        if u==B and 1640<=f<3055:
            if k=='put':a.update(pos(site),direction=face[face1],frame=1672 if site=='E5' else 1662)
            if k=='skill':continue
        if u==T and 1800<f<3000:
            if k=='put':a.update(pos(tp),direction=face[tf])
            if k=='skill':a['frame']+=r.choice((-45,-15,0,0,18,45,90))
            if k=='withdraw':a['frame']+=kick
        if u==L and f==2743:a['frame']+=r.choice((-3,0,0,0,6,18,55))
        if u==E and k=='put' and 3000<f<3200 and far:a.update(pos(r.choice(('D9','C6','F11'))))
        actions.append(a)
    first=r.choice(range(2170,2500,5))
    if single and single+70<first:actions.extend([cast(btime,B),cast(single,B)])
    actions.append(cast(first,B));v['actions']=sorted(actions,key=lambda a:a['frame']);b=cp.node(v['actions']);d=b.run();ev=d['events']
    kills={e['target']:e['frame'] for e in ev if e['kind']=='enemy_killed'};g='w0-f0-a9-n0';lived=next((e['frame'] for e in ev if e['kind']=='operator_defeated' and e['operator_id']==L),d['through_frame'])
    mark=next(((e['frame'],e['target']) for e in ev if e['kind']=='artillery_mark' and e.get('source')==g),None);stuns=sum(e['kind']=='shard_stun' and e.get('target')==g for e in ev)
    rec=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],site=site,first=first,stuns=stuns,mark=mark,logos=lived,gun=kills.get(g),drop=kills.get('w0-f4-a0-n0'),
        h=round(sum(e.hp for e in b.live.values())/2**32)+sum(round(e['hp']) for e in ev if e['kind']=='enemy_escaped'))
    return rec,v
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);jobs=[];best={}
    for i in range(n):
        s,d=r.choices((('D9','u'),('E9','u'),('F11','l'),('E5','r'),('F5','r')),weights=(10,7,3,5,2))[0]
        t=r.choice(('F5','D9','C6','E9')) if s=='E5' else r.choice(('E5','E5','E5','F5','C6'))
        jobs.append((i,r.choice(roots),s,d,t,r.choice('llllrrud'),r.randrange(2**30)))
    with ProcessPoolExecutor(w,initializer=warm) as pool,(here/f'early-shards-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as out:
        for v,q in pool.map(trial,jobs,chunksize=3):
            print(json.dumps(v),file=out);key=v['root'],v['site'],bool(v['gun']),bool(v['drop']),v['k'];value=(v['f'],-v['h'],v['logos'])
            if value>best.get(key,()):
                best[key]=value;(here/f'early-shards-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
