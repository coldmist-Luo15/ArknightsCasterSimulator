"""Trade late operator slots and refunds while both new artillery drones approach."""
from rolling import *

memo={}

def simulate(job):
 i,root,cut,end,seed=job;rng=random.Random(seed)
 key=(root,cut)
 if key not in memo:
  q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut]);memo[key]=q,Checkpoint(q,cut)
 q,cp=memo[key]
 if not cp.playable:return None,None
 b=cp.node(q['actions'],end=end);initial=set(b.operators)
 rng.random();tick=b.hostile.coroutines;extra=[];placements={};casted={};seen={};released={};refund={}
 # Let one of the veteran positions become the second Volcano or S2 firing position.
 nf=20000
 for u,values in [(W,(nf,nf,nf,7860,8010,8040,8073,8110,8180,8270,8460,8650)),
                  (T,(nf,nf,nf,7680,7850,7980,8080,8110,8160,8320,8530,8950)),
                  (B,(nf,nf,nf,7710,7990,8120,8175,8220,8340,8540,8700)),
                  (S,(nf,nf,nf,8100,8230,8340,8400,8450,8500,8600)),
                  (M,(nf,nf,nf,nf,8010,8310,8530,8580,8790,9060))]:
  refund[u]=rng.choice(values)+rng.randrange(-16,17)
 aim={u:cut for u in b.cards}
 aim.update({M:rng.choice(range(7600,8760,28)),S:rng.choice(range(7650,8580,22)),B:rng.choice(range(7450,8540,29)),
             W:rng.choice(range(9160,9920,43)),T:rng.choice(range(8630,9730,31)),L:rng.choice(range(7600,9000,61)),
             E:rng.choice(range(7780,9460,35))})
 where={E:rng.choice(('F7','F7','F11','F11','E9','D9','F5','C6','E5')),
        L:rng.choice(('F7','C6','D9','E9','F11','E5','F5'))}
 pref={u:rng.random()<.84 for u in (E,L)}
 delay={E:rng.choice(range(7430,8800,36)),L:rng.choice((*range(7440,9100,71),nf,nf,nf))}
 face={'F5':'rrrdlu','F7':'rrllud','F11':'lllddd','D9':'llluru','E9':'llluud','C6':'rrruul','E5':'rrrull'}
 dirs={u:{k:rng.choice(v) for k,v in face.items()} for u in (E,L)}
 order=[E,L] if rng.random()<.72 else [L,E]
 delay2={u:rng.choice((0,0,25,65,120,210)) for u in b.cards}
 cuts=[rng.choice((0,0,0,0,0,65,125,200,270,335,412)),rng.choice((0,0,0,0,85,155,245,350))]
 ncast=Counter(); shell_policy=rng.choice((0,0,0,1,1,2));missile_policy=rng.choice((0,0,0,1,1,2))
 step=rng.choice((3,6,10)); spare=rng.choice((0,0,0,7,14))
 def add(a):b.actions[a['frame']].append(a);extra.append(a)
 def release(f,u):
  if u in b.operators and (u not in released or f-released[u]>1000):
   add(out(f,u));released[u]=f
 def clock():
  tick();f=b.frame
  for hit,src,center,atk,prof in b.hostile.shells:
   if shell_policy and hit-f==2:
    for a in tuple(b.operators.values()):
     if a.uid not in b.cards or a.uid==S and a.handler.blessing:continue
     if shell_policy==1 and a.uid in (S,M,W):continue
     if (a.row-center[0])**2+(a.col-center[1])**2<=(prof['splash']+.04)**2:release(f,a.uid)
  if missile_policy:
   for born,src,a,atk,point,prof in b.hostile.flights:
    if a.uid in (E,L,T,B) and f-born==2 and (missile_policy==2 or a.uid in (L,E)):
     if a.uid==L and a.handler.end is not None and f<a.handler.end:continue
     if atk/2**32>2*a.hp/2**32:release(f,a.uid)
  if (f-cut)%step:return
  for u in (W,T,B,S,M):
   if u in initial and f>=refund[u] and u not in released:release(f,u)
  for u in order:
   if u in b.operators or u in placements or f<max(b.ready_at[u],delay[u]):continue
   price=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if price+(spare if u!=order[0] else 0)>b.dp:continue
   now=b.occupied();desired=where[u]
   candidates=[desired] if pref[u] and f<delay[u]+650 else list(dict.fromkeys([desired,'F7','F11','E9','D9','F5','C6','E5']))
   for tile in candidates:
    loc=pos(tile)
    if (loc['row'],loc['col']) not in now:
     add(put(f,u,tile,dirs[u][tile]));placements[u]=f;break
   if u in placements:break
  for u,a in tuple(b.operators.items()):
   if u not in b.cards or f==released.get(u) or f<aim[u] or f-casted.get(u,-1000)<120:continue
   if not ready(a,f):seen.pop(u,None);continue
   seen.setdefault(u,f)
   if f-seen[u]<delay2[u] and (ncast[u] or u==E):continue
   add(cast(f,u));casted[u]=f;seen.pop(u,None);ncast[u]+=1
   if u==B:
    dt=cuts[min(ncast[u]-1,1)]
    if dt:add(cast(f+dt,B))
 b.hostile.coroutines=clock
 d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 lost=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None)
 alive=[a.uid for a in b.operators.values()]
 late={u:round(e.hp/2**32) for u,e in b.live.items() if u.startswith(('w0-f9-a1-','w0-f11-','w0-f12-','w0-f13-'))}
 r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=lost,alive=alive,dp=b.dp,late_hp=sum(late.values()),
   late_a2=sum(k.startswith('w0-f12-') for k in dead),artillery=sum(k in dead for k in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0')),
   late_ground=sum(k.startswith('w0-f13-') for k in dead),deaths=[(e['frame'],e['operator_id'].split('_')[-1]) for e in es if e['frame']>=cut and e['kind']=='operator_defeated'])
 reject={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r,plan(q,add=[a for a in extra if (a['frame'],a['operator_id']) not in reject])

if __name__=='__main__':
 n,w,cut,end,tag=map(int,sys.argv[1:6]);roots=sys.argv[6:];rng=random.Random(tag);best={}
 jobs=[(i,rng.choice(roots),cut,end,rng.randrange(2**31)) for i in range(n)]
 with ProcessPoolExecutor(w) as pool,(here/f'salvo-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(simulate,jobs,chunksize=4):
   if not r:continue
   print(json.dumps(r),file=s)
   sig=(r['root'],r['k'],r['artillery'],r['late_a2'],tuple(r['alive']));val=(r['f'],-r['late_hp'],r['dp'])
   if val>best.get(sig,()) or r['stop']=='stage_victory_projected':
    best[sig]=val;name=f'salvo-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=53:print(name,r['k'],r['f'],flush=True)
 print('完成',n,len(best),flush=True)
