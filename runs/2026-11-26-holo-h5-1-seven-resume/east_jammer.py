from sponsor_window import *
records=[r for r in (json.loads(s) for s in (here/'sponsorwin-3052.jsonl').read_text().splitlines()) if r['p'][1]=='E9' and r['drop'] and r['drop']<4860]
roots={};nodes={}
def trial(job):
 i,index,j,delay,ss,sc,dr,offset=job
 # The sponsor is already dead. Reuse the exact input prefix which produced its drop.
 row=records[index];p=row['p'];f=row['drop']
 if index not in roots:
  q=source(1754);q.update(battle_random_seed=row['battle'],map_random_seed=row['map'])
  rr,q=sim((index,row['battle'],row['map'],row['clear'],tuple(p)))
  q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>f and (a['operator_id']!=M or a.get('kind')!='skill')])
  roots[index]=q
 if index not in nodes:
  if len(nodes)>=4:nodes.pop(next(iter(nodes)))
  nodes[index]=Checkpoint(roots[index],f+1)
 q=roots[index];b=nodes[index].node(q['actions'],end=7240);old=b.hostile.coroutines;added=[];placed=set();fired=set()
 def add(a):b.actions[a['frame']].append(a);added.append(a)
 def tick():
  old();t=b.frame
  if t%3:return
  for u,at,tile,d in ((J,f+delay,j,'l'),(S,ss,sc,dr),(T,6070,'F7' if sc!='F7' and j!='F7' else 'D9','l'),(B,6440,'F5' if sc!='F5' and j!='F5' else 'C6','l')):
   if u in placed or u in b.operators or t<max(at,b.ready_at[u]):continue
   price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp<price or tuple(pos(tile).values()) in b.occupied():continue
   add(put(t,u,tile,d));placed.add(u);break
  for u,at in ((S,ss+offset),(W,6490),(T,6430),(B,6730)):
   a=b.operators.get(u)
   if a and u not in fired and t>=at and ready(a,t):add(cast(t,u));fired.add(u)
 b.hostile.coroutines=tick;d=b.run();es=d['events'];k={e['target'] for e in es if e['kind']=='enemy_killed'};alive=[a.uid for a in b.operators.values()]
 rec=dict(i=i,idx=index,k=d['kills'],f=d['through_frame'],stop=d['stop'],j=j,s=sc,alive=alive,six=sum(x.startswith(('w0-f5-','w0-f6-'))for x in k),a2=sum(x.startswith('w0-f7-')for x in k),drop=f)
 return rec,plan(q,add=added)
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);rng=random.Random(tag);best={};jobs=[]
 for i in range(n):
  idx=(i//100)%min(8,len(records));j=rng.choice(('E5','E5','F7','D9','C6','F5'));s=rng.choice([t for t in ('E5','F5','F5','F7','C6','D9') if t!=j])
  jobs.append((i,idx,j,rng.choice((1,1,2,8,18,34,64,100,170)),rng.choice((5346,5350,5370,5400,5460)),s,rng.choice('rrldu'),rng.choice(range(190,500,11))))
 with ProcessPoolExecutor(w) as pool,(here/f'eastjam-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,q in pool.map(trial,jobs,chunksize=4):
   print(json.dumps(r),file=file);sig=r['idx'],r['j'],r['s'],r['six'],M in r['alive'],W in r['alive'];score=r['k'],r['f'],len(r['alive'])
   if score>best.get(sig,()):
    best[sig]=score;(here/f'eastjam-{tag}-{r["i"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
 print('完成',n,flush=True)
