"""Keep Mantra's palsy charges until the artillery shot that otherwise ends Volcano at F8929."""
from rolling import *
cache={}
gun='w0-f11-a6-n0'
def trial(job):
    i,root,timing,put_e,wait,most,chant,cast_s,early=job
    if root not in cache:
        q=load(root);cache[root]=q,Checkpoint(q,7510)
    q,cp=cache[root];v=deepcopy(q);ops=[]
    for a in v['actions']:
        f=a['frame'];u=a['operator_id']
        if u==E and 8200<f<9300:
            if 'row' in a:a['frame']=put_e
            else:continue
        if u==T and a.get('kind')=='skill' and 7500<f<8300:a['frame']=timing
        if u==M and a.get('kind')=='skill' and 8200<f<9000:a['frame']=most
        if u==B and a.get('kind')=='skill' and 8400<f<8900:a['frame']=chant
        if u==S and a.get('kind')=='skill' and f>8300:a['frame']=cast_s
        if u==B and 'row' in a and 8700<f<9000:continue
        ops.append(a)
    v['actions']=sorted(ops,key=lambda a:a['frame']);b=cp.node(v['actions']);base=b.hostile.coroutines;seen=None;done=False;fixed=[]
    def tick():
        nonlocal seen,done
        base();f=b.frame
        if done or f<put_e:return
        e=b.operators.get(E)
        if e and ready(e,f):
            if seen is None:seen=f
            if f>=seen+wait:
                a=cast(f,E);fixed.append(a);b.actions[f].append(a);done=True
    b.hostile.coroutines=tick;d=b.run()
    dead={e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
    h=lambda k:0 if k in dead else round(b.enemies[k].hp/2**32) if k in b.enemies else 96000
    half=[f'w0-f12-a{x}-n0' for x in (0,1)];lower=[f'w0-f11-a{x}-n0' for x in (8,9,10)]
    death=next((e['frame'] for e in d['events'] if e['kind']=='operator_defeated' and e['operator_id']==E and e['frame']>=put_e),None)
    r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],a2=sum(k in dead for k in half),h2=sum(h(k) for k in half),
           low=sum(k in dead for k in lower),tail=sum(h(k) for k in lower),hg=h(gun),hp=round(sum(e.hp for e in b.live.values())/2**32)+sum(round(e['hp']) for e in d['events'] if e['kind']=='enemy_escaped'),
           start=seen,fire=fixed[0]['frame'] if fixed else None,death=death,
           cancels=[e['frame'] for e in d['events'] if e['kind']=='mantra_attack_interrupted' and e['target']==gun and e['frame']>8000])
    return r,plan(v,add=fixed)
if __name__=='__main__':
    n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];r=random.Random(tag);best={};jobs=[]
    for i in range(n):
        tm=7725 if i%6==0 else r.randrange(7600,8110,5)
        et=8526 if i%3==0 else r.randrange(8170,8730,9)
        wt=r.choices((0,15,30,55,80,110,150),weights=(8,2,2,2,1,1,1))[0]
        m=r.choices((8505,8470,8520,8425,8565),weights=(8,1,1,1,1))[0]
        ch=8634 if i%3 else r.choice(range(8360,8690,8))
        s=8632 if i%5 else r.choice(range(8510,8740,10))
        jobs.append((i,r.choice(roots),tm,et,wt,m,ch,s,0))
    path=here/f'palsy-volcano-{tag}.jsonl'
    done={json.loads(line)['i'] for line in path.open(encoding='utf8')} if path.exists() else set()
    jobs=[job for job in jobs if job[0] not in done]
    with ProcessPoolExecutor(w) as pool,path.open('a',encoding='utf8',buffering=1) as log:
        for v,q in pool.map(trial,jobs,chunksize=4):
            print(json.dumps(v),file=log);key=v['root'],v['a2'],v['low'],v['k']
            ranks=((v['f'],-v['hp']),(-v['h2']-v['tail'],v['f']),(-v['hp'],v['f']),((v['death'] or v['f'])-(v['fire'] or v['f']),v['f']))
            if any(s>best.get((key,j),()) for j,s in enumerate(ranks)):
                (here/f'palsy-volcano-{tag}-{v["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
                for j,s in enumerate(ranks):best[key,j]=max(best.get((key,j),()),s)
