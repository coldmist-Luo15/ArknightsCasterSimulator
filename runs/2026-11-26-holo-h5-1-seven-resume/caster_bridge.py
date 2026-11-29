"""Compare which two fresh casters hold the central platforms before the last air group."""
from rolling import *

memo={}
def trial(job):
 i,root,cut,end,seed=job;rng=random.Random(seed)
 if (root,cut) not in memo:
  q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut])
  memo[root,cut]=q,Checkpoint(q,cut)
 q,cp=memo[root,cut]
 if not cp.playable:return None,None
 b=cp.node(q['actions'],end=end);tick=b.hostile.coroutines;extra=[];casts=Counter();last={};paid={};ret={};seen={};td={};jobs={}
 # Card order matters when the two second deployments compete for the same fee income.
 order=rng.choices(((T,B,E,L),(T,L,E,B),(B,L,E,T),(L,T,E,B),(E,L,B,T),(B,T,E,L),(L,B,E,T)),
                   weights=(8,10,13,5,3,12,12))[0]
 pref={B:[('F7','l'),('F7','d'),('F5','d'),('E5','d'),('C6','l'),('C6','u'),('E9','l'),('D9','l')],
       T:[('E9','l'),('F7','l'),('F7','d'),('C6','u'),('D9','l'),('F11','l'),('F5','l')],
       L:[('F7','l'),('F7','d'),('E9','l'),('D9','l'),('F11','d'),('C6','u'),('C6','l'),('F5','l'),('F5','d')],
       E:[('F7','l'),('F7','d'),('F11','d'),('F11','l'),('E9','l'),('D9','l'),('F5','d'),('C6','u')]}
 for n,u in enumerate(order):
  rng.shuffle(pref[u]);td[u]=max(cut,{T:6040,B:6390,L:6695,E:7350}[u])+rng.choice((0,0,25,75,160,280,410))
  if n==3 and rng.random()<.55:td[u]=rng.choice((7800,8100,8500,8950,9200,99999))
  if u==E:td[u]+=rng.choice((0,0,60,185,300,495,650))
  if n==0 and rng.random()<.8:
   jobs[u]=rng.choice((0,80,180,300))
  else:jobs[u]=rng.choice((0,150,250,500,750,1200))
 # A direction is chosen before the branch. No information from a later seed enters a fixed replay.
 watch={B:rng.choice(range(6440,8250,38)),T:rng.choice(range(6310,7570,39)),L:rng.choice(range(6870,8120,33)),
        E:rng.choice(range(7590,9260,38)),W:rng.choice(range(6180,7180,27)),M:rng.choice(range(7610,8750,32)),
        S:rng.choice(range(7630,8570,27))}
 cool={u:rng.choice((0,0,12,45,100,200)) for u in b.cards};bf=rng.choice((0,0,0,0,55,110,170,240,310,400));bb=rng.choice((0,0,0,80,170,250))
 reserve={W:rng.choice((99999,99999,99999,99999,7890,8060,8100,8250,8480)),S:rng.choice((99999,99999,99999,99999,8240,8370,8460,8530)),
          M:rng.choice((99999,99999,99999,99999,99999,8580,8750,9110)),
          T:rng.choice((99999,99999,99999,7550,7920,8090,8310,8640)),B:rng.choice((99999,99999,99999,7550,7860,8120,8320,8550)),
          L:rng.choice((99999,99999,99999,7740,8170,8400,8650)),E:99999}
 protect=rng.choice((False,False,True,True));step=rng.choice((3,6,9,12))
 def add(a):b.actions[a['frame']].append(a);extra.append(a)
 def clock():
  tick();f=b.frame
  if protect:
   for hit,src,center,atk,profile in b.hostile.shells:
    if hit-f!=2:continue
    for a in tuple(b.operators.values()):
     if a.uid not in b.cards or a.uid in ret or a.uid==S and a.handler.blessing:continue
     if (a.row-center[0])**2+(a.col-center[1])**2<=(profile['splash']+.04)**2:add(out(f,a.uid));ret[a.uid]=f
  if (f-cut)%step:return
  for u in b.cards:
   if u in b.operators and u not in ret and f>=reserve[u]:
    add(out(f,u));ret[u]=f
  for n,u in enumerate(order):
   if u in b.operators or u in paid or u in ret or f<max(td[u],b.ready_at[u]):continue
   if any(v not in paid and v not in b.operators and v not in ret and f+90>=max(b.ready_at[v],td[v]) and f<max(td[v],b.ready_at[v])+670 for v in order[:n]):continue
   cost=int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
   if b.dp<cost:continue
   for cell,dr in (pref[u][:1] if f<max(b.ready_at[u],td[u])+jobs[u] else pref[u]):
    xy=pos(cell)
    if (xy['row'],xy['col']) not in b.occupied():
     add(put(f,u,cell,dr));paid[u]=f;break
   if u in paid:break
  for u,a in tuple(b.operators.items()):
   if u not in b.cards or u in ret or f<watch[u] or f-last.get(u,-999)<100:continue
   if not ready(a,f):seen.pop(u,None);continue
   seen.setdefault(u,f)
   if casts[u] and f-seen[u]<cool[u]:continue
   add(cast(f,u));casts[u]+=1;last[u]=f;seen.pop(u,None)
   if u==B and (dt:=bf if casts[u]==1 else bb):add(cast(f+dt,B))
 b.hostile.coroutines=clock;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 late=sum(e.hp for e in b.live.values() if e.id.startswith(('w0-f9-a1-','w0-f11-','w0-f12-','w0-f13-')))/2**32
 r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],dp=b.dp,alive=[a.uid for a in b.operators.values()],
    loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
    artillery=sum(k in dead for k in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0')),
    late_a2=sum(k.startswith('w0-f12-') for k in dead),late_ground=sum(k.startswith('w0-f13-') for k in dead),late_hp=round(late))
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r,plan(q,add=[a for a in extra if (a['frame'],a['operator_id']) not in bad])

if __name__=='__main__':
 n,w,cut,end,tag=map(int,sys.argv[1:6]);roots=sys.argv[6:];rng=random.Random(tag);keep={}
 jobs=[(i,rng.choice(roots),cut,end,rng.randrange(2**31)) for i in range(n)]
 with ProcessPoolExecutor(w) as pool,(here/f'bridgecast-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(trial,jobs,chunksize=4):
   if not r:continue
   print(json.dumps(r),file=s)
   sig=(r['root'],r['k'],r['artillery'],r['late_a2'],tuple(r['alive']));val=(r['f'],-r['late_hp'],r['dp'])
   if val>keep.get(sig,()) or r['stop']=='stage_victory_projected':
    keep[sig]=val;name=f'bridgecast-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=53:print(name,r['k'],r['f'],flush=True)
 print('完成',n,len(keep),flush=True)
