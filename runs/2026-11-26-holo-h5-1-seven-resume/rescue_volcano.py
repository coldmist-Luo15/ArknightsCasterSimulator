from rolling import *
cache={}
def trial(job):
 i,root,cut,end,seed=job;rng=random.Random(seed)
 if (root,cut) not in cache:
  q=load(root);cache[root,cut]=(q,Checkpoint(q,cut))
 q,cp=cache[root,cut]
 if not cp.playable:return None,None
 # Keep the verified first artillery kill unless a particular adjacent timing is being tested.
 v=deepcopy(q);drop=set();additions=[]
 for a in v['actions']:
  f,u,k=a['frame'],a['operator_id'],a.get('kind')
  if f<cut:continue
  if u==E or k=='withdraw' and u in (S,T,W,L,M) or k=='skill' and u in (M,W,S,L):drop.add((f,u));continue
 v['actions']=[a for a in v['actions'] if (a['frame'],a['operator_id']) not in drop]
 b=cp.node(v['actions'],end=end);tick=b.hostile.coroutines;fresh=[];seen={};used={};purchased={};ret={};checked={}
 et=rng.choice(('E9','E9','E9','D9','F11','F7','F5','E5','C6'));ed=rng.choice(('l','l','l','d','d','u','r'));at=rng.choice(range(7690,9000,19))
 ot={T:rng.choice((99999,7750,7880,7980,8070,8150,8240,8410,8580)),L:rng.choice((99999,99999,7990,8130,8300,8450,8620,8820,9000)),
     S:rng.choice((99999,99999,99999,99999,8030,8210,8420,8570,8670,8740)),M:rng.choice((99999,99999,99999,99999,8070,8290,8600,8800)),
     W:rng.choice((99999,99999,99999,7760,7870,8010,8150,8320,8590))}
 if rng.random()<.65:
  target=next((a.uid for a in b.operators.values() if a.row==pos(et)['row'] and a.col==pos(et)['col']),None)
  if target in ot:ot[target]=at-rng.choice((1,3,8,18,42,65))
 buttons={E:rng.choice(range(max(7850,at+55),max(8000,at+690),15)),S:rng.choice(range(7770,8660,13)),
     M:rng.choice(range(7590,9090,21)),W:rng.choice(range(8710,9500,23)),L:rng.choice(range(7690,8510,17)),T:rng.choice(range(8680,9590,23)),B:rng.choice(range(8750,9770,35))}
 if cut<7900 and rng.random()<.7:buttons[L]=rng.choice(range(7730,7840,3))
 if rng.random()<.27:buttons[S]=8360
 if rng.random()<.27:buttons[M]=8090
 if rng.random()<.3:buttons[W]=8918
 step=rng.choice((3,5,6,9));auto=rng.choice((0,0,1,1,2));flex=rng.choice((0,65,150,300,560,99999));reset=rng.choice((0,0,35,85,150))
 extra_spots={u:rng.choice(('F5','F7','D9','F11','E9','C6')) for u in b.cards}
 def add(a):b.actions[a['frame']].append(a);fresh.append(a)
 def sell(u,f):
  if u in b.operators and (u not in ret or ret[u]<b.operators[u].deployed_frame):
   add(out(f,u));ret[u]=f
 def can(u,t,f):
  xy=pos(t);price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
  return u not in b.operators and f>=b.ready_at[u] and b.dp>=price and (xy['row'],xy['col']) not in b.occupied()
 def clock():
  tick();f=b.frame
  if auto:
   for hit,src,center,atk,prof in b.hostile.shells:
    if hit-f!=2:continue
    for a in tuple(b.operators.values()):
     if a.uid not in b.cards or a.uid==S and a.handler.blessing or auto==1 and a.uid in (W,M,S):continue
     if (a.row-center[0])**2+(a.col-center[1])**2<=(prof['splash']+.04)**2:sell(a.uid,f)
  if (f-cut)%step:return
  for u,t in ot.items():
   if t<=f<t+step:sell(u,f)
  if f>=at and E not in purchased and E not in b.operators:
   opts=[et] if f-at<flex else list(dict.fromkeys([et,'E9','F7','D9','F11','F5','E5','C6']))
   t=next((t for t in opts if can(E,t,f)),None)
   if t:add(put(f,E,t,ed));purchased[E]=f
  for u in (B,S,L,T,W,M,E):
   if f<9200 or u in purchased or u in b.operators or f<b.ready_at[u] or not b.paid_count[u]:continue
   t=extra_spots[u]
   if can(u,t,f):add(put(f,u,t,'l' if t!='F5' else 'd'));purchased[u]=f;break
  for u,a in tuple(b.operators.items()):
   if u not in b.cards or f==ret.get(u) or f<buttons[u] or f-used.get(u,-999)<100:continue
   if not ready(a,f):seen.pop(u,None);continue
   seen.setdefault(u,f)
   if u in used and f-seen[u]<reset:continue
   add(cast(f,u));used[u]=f;seen.pop(u,None)
 b.hostile.coroutines=clock;d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 h2=sum(e.hp for e in b.live.values() if e.id.startswith('w0-f12-'))/2**32;firm=[u for u in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0') if u in dead]
 r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
    dp=d['dp'],alive=[a.uid for a in b.operators.values()],artillery=len(firm),late_a2=sum(k.startswith('w0-f12-') for k in dead),h2=round(h2),
    late_hp=round(sum(e.hp for e in b.live.values())/2**32),flame=len([e for e in es if e['frame']>=cut and e['kind'].startswith('volcano') and 'damage' in e]))
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r,plan(v,add=[a for a in fresh if (a['frame'],a['operator_id']) not in bad])
if __name__=='__main__':
 n,w,cut,end,tag=map(int,sys.argv[1:6]);roots=sys.argv[6:];rng=random.Random(tag);keep={}
 jobs=[(i,rng.choice(roots),cut,end,rng.randrange(2**31)) for i in range(n)]
 with ProcessPoolExecutor(w) as pool,(here/f'rescue-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(trial,jobs,chunksize=4):
   if not r:continue
   print(json.dumps(r),file=s)
   sig=(r['root'],r['k'],r['artillery'],r['late_a2'],tuple(r['alive']));val=(r['f'],-r['late_hp'],-r['h2'])
   if val>keep.get(sig,()) or r['stop']=='stage_victory_projected':
    keep[sig]=val;(here/f'rescue-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=52:print('新候选',r['i'],r['k'],r['f'],flush=True)
 print('完成',n,len(keep),flush=True)
