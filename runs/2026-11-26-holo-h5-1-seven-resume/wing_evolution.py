"""Evolve complete late inputs, retaining distinct progress against each final air group."""
from rolling import *
cache={}
uidmap={u.split('_')[-1]:u for u in (S,M,B,E,L,T,W,J)}
slots=('E5','F5','F7','C6','E9','D9','F11')
dirs={'F5':'lllddr','E5':'llluurr','F7':'llldddr','C6':'uuulrr','E9':'lllludd','D9':'lllluud','F11':'lllddd'}
def encode(a):
 return (a['frame'],a['operator_id'],a.get('kind','put'),(chr(65+a['row'])+str(a['col']+1) if 'row' in a else ''),a.get('direction','')[:1].lower())
def decode(a):
 f,u,k,t,d=a
 return put(f,u,t,d) if k=='put' else (out(f,u) if k=='withdraw' else cast(f,u))
def input_order(a):
 return a[0],{'withdraw':0,'put':1,'skill':2}[a[2]],a[1]
def assess(job):
 root,cut,end,g=job
 if (root,cut) not in cache:
  q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut]);cache[root,cut]=q,Checkpoint(q,cut)
 q,cp=cache[root,cut];v=plan(q,add=[decode(a) for a in g]);b=cp.node(v['actions'],end=end)
 snapshots=[];orig=b.hostile.coroutines
 def observe():
  orig()
  if b.frame in (7800,8200,8600,9000,9400,9800,10300,10900):
   snapshots.append((b.frame,tuple((a.uid,round(a.hp/2**32)) for a in b.operators.values()),b.dp))
 b.hostile.coroutines=observe;d=b.run();dead={e['target'] for e in d['events'] if e['kind']=='enemy_killed'}
 leak=next(((e['target'],round(e['hp'])) for e in d['events'] if e['kind']=='enemy_escaped'),('',0))
 def remaining(ids,default):
  return sum(round(b.enemies[u].hp/2**32) if u in b.enemies else default for u in ids if u not in dead)
 wing=['w0-f11-a'+str(j)+'-n0' for j in (0,1,2,3,4,5,8,9,10)]
 large=['w0-f12-a'+str(j)+'-n0' for j in (0,1)]
 guns=['w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0']
 h1=remaining(wing,24300);h2=remaining(large,54000);hg=remaining(guns,96000)
 reached={f:(sum(1 for u,h in a if u!=J),int(any(u==J for u,h in a)),dp) for f,a,dp in snapshots}
 shield=sum((n+.9*j)*(.75 if f<8500 else 1.35 if f>=9000 else 1) for f,(n,j,dp) in reached.items())
 r=dict(k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=leak,dp=d['dp'],wing=9-len(set(wing)-dead),a2=2-len(set(large)-dead),
   gun=3-len(set(guns)-dead),h1=h1,h2=h2,hg=hg,total=sum(round(e.hp/2**32) for e in b.live.values()),shield=round(shield,2),
   snap={str(f):v for f,v in reached.items()},alive=[a.uid for a in b.operators.values()],
   bad=sum(e['kind'].endswith('_rejected') for e in d['events'] if e['frame']>=cut))
 return r
def mutate(g,rng,cut):
 v=list(g)
 if not v:return g
 op=rng.choices(('move','dir','pos','swap','cut','skill','pair','sell','retime','whole','replace'),weights=(18,7,12,4,4,10,7,6,8,6,4))[0]
 ix=rng.randrange(len(v));f,u,k,t,d=v[ix];push=rng.choice((-1,1))*rng.choice((3,9,18,33,55,85,120,180,260,380,520))
 if op=='move':v[ix]=(max(cut,f+push),u,k,t,d)
 elif op in ('dir','pos','swap','retime','whole','replace'):
  ix=rng.choice([i for i,a in enumerate(v) if a[2]=='put'] or [ix]);f,u,k,t,d=v[ix]
  if k!='put':return g
  if op=='dir':v[ix]=(f,u,k,t,rng.choice(dirs[t]))
  elif op=='pos':
   tt=rng.choice(slots);v[ix]=(f,u,k,tt,rng.choice(dirs[tt]))
  elif op=='swap':
   indices=[i for i,a in enumerate(v) if a[2]=='put' and a[1]!=u]
   if not indices:return g
   j=rng.choice(indices);ff,uu,kk,tt,dd=v[j];v[ix]=(f,u,k,tt,rng.choice(dirs[tt]));v[j]=(ff,uu,kk,t,rng.choice(dirs[t]))
  else:
   eject=next((a[0] for a in v[ix+1:] if a[1]==u and a[2]=='put'),30000)
   if op=='replace':
    dest=rng.choice((L,T,E,B))
    if dest==u:return g
    v=[(ff,dest if uu==u and f<=ff<eject else uu,kk,tt,dd) for ff,uu,kk,tt,dd in v]
   else:
    if op=='whole':push*=2
    v=[(max(cut,ff+push),uu,kk,tt,dd) if uu==u and f<=ff<eject else (ff,uu,kk,tt,dd) for ff,uu,kk,tt,dd in v]
 elif op=='cut':v.pop(ix)
 elif op=='skill':
  u=rng.choice((B,B,S,M,W,L,T,E));f=rng.randrange(cut,10480,5);v.append((f,u,'skill','',''))
 elif op=='sell':
  u=rng.choice((B,S,M,W,L,T,E));f=rng.randrange(max(cut,6600),9950,4);v.append((f,u,'withdraw','',''))
 else:
  u=rng.choice((L,T,E,B,S));f=rng.randrange(max(cut,6300),10900,5);t=rng.choice(slots)
  v.append((f,u,'put',t,rng.choice(dirs[t])));v.append((f+rng.randint(10,190) if u==B else f+rng.randint(200,580),u,'skill','',''))
 return tuple(sorted(set(a for a in v if a[0]<=12000),key=input_order))
def rank(r,mode):
 f=r['f'];k=r['k'];h1=r['h1'];h2=r['h2'];hg=r['hg'];leakhp=r['loss'][1]
 victory=r['stop']=='stage_victory_projected';band=min(f,11300)//80
 if mode==0:raw=(k,f,-r['total'])
 if mode==1:raw=(band,k,-leakhp,-h1)
 if mode==2:raw=(f>=8750,-h1,k,f)
 if mode==3:raw=(f>=8750,-h2,-h1,k)
 if mode==4:raw=(f>=8750,-hg,-h1,k)
 if mode==5:raw=(f>=8750,r['shield'],k,-r['total'])
 if mode==6:raw=(f>=9100,-r['total'],k,f)
 if mode==7:raw=(f>=8400,k*.8+max(0,f-7950)/115+(350000-h1-h2)/11500+(288000-hg)/19500+r['shield']*.16,f)
 return (victory,*raw,-r['bad'])
def main():
 tag,cut,gens,size,w=map(int,sys.argv[1:6]);root,*start_names=sys.argv[6:];seed=random.Random(tag)
 q=load(root);prefix=lambda z:[a for a in z['actions'] if a['frame']<cut];base_prefix=prefix(q);initial=[]
 for n in [root,*start_names]:
  v=load(n)
  if prefix(v)!=base_prefix or v['battle_random_seed']!=q['battle_random_seed']:continue
  initial.append(tuple(sorted((encode(a) for a in v['actions'] if a['frame']>=cut),key=input_order)))
 if not initial:raise ValueError(root)
 visited={};elite=list(dict.fromkeys(initial));pending=list(elite);idx=0
 with ProcessPoolExecutor(w) as pool,(here/f'wingevo-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as record:
  for gen in range(gens):
   uniq=set(pending)
   while len(pending)<size:
    child=seed.choice(elite)
    if len(elite)>1 and seed.random()<.1:
     other=seed.choice(elite);split=seed.randrange(cut+300,9500)
     child=tuple(a for a in child if a[0]<split)+tuple(a for a in other if a[0]>=split)
    for _ in range(seed.choices((1,2,3,5),weights=(5,5,3,2))[0]):child=mutate(child,seed,cut)
    if child in visited or child in uniq:continue
    uniq.add(child);pending.append(child)
   batch=list(pool.map(assess,[(root,cut,12550,g) for g in pending],chunksize=3))
   for g,r in zip(pending,batch,strict=True):
    r.update(i=idx,gen=gen);visited[g]=r;idx+=1;print(json.dumps(r),file=record)
   choices=set()
   for mode in range(8):
    reps=set()
    for g in sorted(visited,key=lambda g:rank(visited[g],mode),reverse=True):
     r=visited[g];shape=(r['k'],r['f']//18,r['h1']//1200,r['h2']//1600,r['hg']//1800,round(r['shield']))
     if shape in reps:continue
     choices.add(g);reps.add(shape)
     if len(reps)>=5:break
   elite=sorted(choices);pending=[]
   for g in elite:
    i=visited[g]['i'];dest=here/f'wingevo-{tag}-{i}-request.json'
    if not dest.exists():
     v=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut],add=[decode(a) for a in g])
     dest.write_text(json.dumps(v,indent=2),encoding='utf8')
   best=max(visited.values(),key=lambda r:rank(r,0));far=max(visited.values(),key=lambda r:r['f'])
   print(gen+1,'kills',best['k'],best['i'],'frame',far['f'],far['i'],'last A2',max(r['a2'] for r in batch),flush=True)
   if best['stop']=='stage_victory_projected':break
if __name__=='__main__':main()
