from rolling import *
from itertools import product
memo={}

def evaluate(job):
 i,name,at,tile,direction,delay=job
 cut=7410
 key=(name,cut)
 if key not in memo:
  q=load(name)
  q['actions']=[a for a in q['actions'] if a['frame']<7200 or a['operator_id']!=E]
  memo[key]=q,Checkpoint(q,cut)
 q,cp=memo[key]
 if not cp.playable:return None,None
 b=cp.node(q['actions']);old=b.hostile.coroutines;added=[];fired=False
 xy=pos(tile)
 def add(a):b.actions[a['frame']].append(a);added.append(a)
 def tick():
  nonlocal fired
  old();f=b.frame
  if f==at:
   if b.dp<15 or f<b.ready_at[E]:return
   occ=next((a for a in b.operators.values() if a.row==xy['row'] and a.col==xy['col']),None)
   if occ and occ.uid==J:return
   if occ:add(out(f,occ.uid))
   add(put(f,E,tile,direction))
  elif f>=at+delay and not fired and E in b.operators and ready(b.operators[E],f):
   add(cast(f,E));fired=True
 b.hostile.coroutines=tick;d=b.run()
 es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 r=dict(i=i,k=d['kills'],f=d['through_frame'],stop=d['stop'],at=at,tile=tile,direction=direction,delay=delay,
  a2=sum(k.startswith('w0-f12-') for k in dead),guns=sum(k in dead for k in ('w0-f11-a6-n0','w0-f11-a7-n0')),h=sum(round(e.hp/2**32) for e in b.live.values()),
  loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))
 return r,plan(q,add=added)

if __name__=='__main__':
 name,tag,w=sys.argv[1:4];w=int(w);rng=random.Random(int(tag));best={}
 jobs=list(product(range(7420,10140,69),('C6','E5','F5','F7','D9','E9','F11'),('l','r','d','u'),(0,260,450)));rng.shuffle(jobs)
 path=here/f'volgrid-{tag}.jsonl';done=set()
 if path.exists():
  for line in path.read_text(encoding='utf8').splitlines():
   row=json.loads(line);i=row['i']
   if tuple(row[k] for k in ('at','tile','direction','delay'))!=jobs[i]:
    raise ValueError(f'已存第 {i} 个候选与本次预设不符')
   done.add(i);sig=row['tile'],row['a2'],row['guns'],row['k'];score=(row['f'],-row['h'])
   if (here/f'volgrid-{tag}-{i}-request.json').exists():best[sig]=max(best.get(sig,()),score)
 pending=[(i,name,*j) for i,j in enumerate(jobs) if i not in done]
 print('已存',len(done),'待跑',len(pending),flush=True)
 with ProcessPoolExecutor(w) as pool,path.open('a',encoding='utf8',buffering=1) as file:
  for r,v in pool.map(evaluate,pending,chunksize=8):
   if not r:continue
   sig=(r['tile'],r['a2'],r['guns'],r['k']);score=(r['f'],-r['h'])
   if score>best.get(sig,()) or r['stop']=='stage_victory_projected':
    best[sig]=score;dest=here/f'volgrid-{tag}-{r["i"]}-request.json';tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(v,indent=2),encoding='utf8');tmp.replace(dest)
   print(json.dumps(r),file=file)
 print('完成',len(jobs),flush=True)
