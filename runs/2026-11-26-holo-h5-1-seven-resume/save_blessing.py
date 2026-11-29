from rolling import *
from contextlib import nullcontext
memo={}
def test(job):
 i,root,jt,st,press,adjust=job
 if root not in memo:
  q=load(root);memo[root]=q,Checkpoint(q,4980)
 q,cp=memo[root]
 v=deepcopy(q)
 for a in v['actions']:
  f,u=a['frame'],a['operator_id']
  if u==J and 'row' in a:a['frame']=jt
  if u==S and 5000<f<6500:a['frame']=st if 'row' in a else press
  if u==S and 7200<f<8000:a['frame']+=adjust
 v['actions'].sort(key=lambda a:a['frame'])
 b=cp.node(v['actions'],end=7390);d=b.run();actor=b.operators.get(S)
 good=actor and actor.handler.blessing and d['stop']=='requested_frame'
 if good:
  b=cp.node(v['actions']);d=b.run()
 es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 r=dict(i=i,root=root,jt=jt,st=st,press=press,adjust=adjust,blessed=bool(good),k=d['kills'],f=d['through_frame'],stop=d['stop'],mid=sum(k.startswith('w0-f7-') for k in dead),
  a2=sum(k.startswith('w0-f12-') for k in dead),gun=sum(k in dead for k in ('w0-f11-a6-n0','w0-f11-a7-n0')),hp=round(sum(e.hp for e in b.live.values())/2**32),
  loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),blessing=[e['frame'] for e in es if e['kind']=='blessing_consumed' and e['frame']>4800])
 return r,v

if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);jobs=[];keep={}
 for i in range(n):
  st=rng.choice(range(5346,5877,9));jt=rng.choice((5292,5292,5292,rng.choice(range(5001,5600,17))));press=max(rng.choice(range(5634,6144,8)),st+rng.choice((200,215,243,265,280,300)))
  jobs.append((i,rng.choice(roots),jt,st,press,rng.choice((0,0,65,125,220,340))))
 with (ProcessPoolExecutor(w) if w>1 else nullcontext()) as pool,(here/f'blessing-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,v in (pool.map(test,jobs,chunksize=4) if pool else map(test,jobs)):
   print(json.dumps(r),file=file)
   if not r['blessed']:continue
   sig=r['root'],r['k'],r['a2'],r['gun'];score=r['f'],-r['hp']
   if score>keep.get(sig,()) or r['stop']=='stage_victory_projected':
    keep[sig]=score;(here/f'blessing-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(keep),flush=True)
