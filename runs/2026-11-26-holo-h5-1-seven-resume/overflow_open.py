from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
import random
memory={}
def trial(job):
 i,bs,ms,p,end=job
 ts,tc,bd,td,first,fire,gap,interval,gap2,int2,lcast,lp,ret,bout=p
 key=bs,ms,lcast
 if key not in memory:
  q=load('marks-3086-370');q.update(battle_random_seed=bs,map_random_seed=ms)
  q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=1240],add=[cast(lcast,L)])
  memory[key]=q,Checkpoint(q,1659)
 q,cp=memory[key];ops=[put(1662,B,'F5',bd),out(1670,S),put(ts,T,'E5',td),cast(tc,T),cast(first,B),cast(fire,B),cast(lp,L)]
 if gap:
  op=fire+gap;ops.append(cast(op,B));second=op+interval
  if interval:ops.append(cast(second,B))
  if gap2:ops.extend([cast(second+gap2,B),cast(second+gap2+int2,B)])
 if ret:ops.append(out(ret,T))
 if bout:ops.append(out(bout,B))
 v=plan(q,add=ops);b=cp.node(v['actions'],end=end);d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 core={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0','w0-f1','w0-f2','w0-f3'))}
 pre15=max((dead.get(x,99999) for x in ['w0-f0-a3-n0','w0-f0-a2-n0','w0-f0-a1-n0','w0-f3-a0-n0','w0-f3-a1-n0']))
 r=dict(i=i,p=p,k=d['kills'],f=d['through_frame'],stop=d['stop'],alive=list(b.operators),dp=b.dp,early=core,pre15=pre15,kc=dead.get('w0-f0-a9-n0'),drop=dead.get('w0-f4-a0-n0'),
  ch=[e['cast_frame'] for e in es if e['kind']=='chant_start'],grants=[(e['frame'],len(e['targets'])) for e in es if e['kind']=='mantra_palsy_grant'],
  attacks=sum(e['kind']=='mantra_attack_hit' for e in es),deaths=[(e['operator_id'],e['frame']) for e in es if e['kind']=='operator_defeated'])
 return r,v
if __name__=='__main__':
 n,w,bs,ms,tag,end=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[];best={}
 for i in range(n):
  tf=rng.choice((1896,1905,1915,1925,1938,1955));tc=tf+rng.choice((271,274,281,295,310,332));first=rng.choice(range(1720,tc+1,25))
  f=tc+rng.choice((6,10,15,21,31,45,61,85,115,146));gap=rng.choice((19,32,42,54,67,90,102,120,145));span=rng.choice((15,30,45,60,85,100,135,165,192,226,260))
  opts.append((tf,tc,rng.choices(('r','d','l','u'),weights=(6,7,3,1))[0],rng.choices(('l','r','d','u'),weights=(12,2,1,2))[0],
   first,f,gap,span,rng.choice((0,38,55,73,91,125)),rng.choice((30,65,100,145,195,280)),rng.choice((1238,1242,1245,1252,1260)),rng.choice((2743,2750,2759,2770,2790)),
   rng.choice((0,0,0,0,2470,2510,2550,2620,2700,2790)),rng.choice((0,0,0,0,0,0,2590,2680,2770,2870,3010))))
 with ProcessPoolExecutor(w) as pool,(here/f'overflow-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(trial,[(i,bs,ms,p,end) for i,p in enumerate(opts)],chunksize=8):
   print(json.dumps(r),file=s);sig=(r['k'],r['p'][2],tuple(r['alive']),r['kc'] is not None);val=(-r['pre15'],-sum(r['early'].values()),r['dp'])
   if val>best.get(sig,()) or r['pre15']<=2490:
    best[sig]=max(val,best.get(sig,()));name=f'overflow-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
