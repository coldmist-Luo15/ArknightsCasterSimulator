"""Search fixed continuations of sponsor kills, including natural second skill cycles."""
from rolling import *

cache={}

def branch(job):
 i,root,cut,end,seed=job
 rng=random.Random(seed)
 if (root,cut) not in cache:
  q=load(root); q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut])
  cache[root,cut]=q,Checkpoint(q,cut)
 q,cp=cache[root,cut]
 if not cp.playable:return None,None
 b=cp.node(q['actions'],end=end);tick=b.hostile.coroutines
 fixed={uid:any(a.get('kind')=='skill' and a['operator_id']==uid and 3000<a['frame']<cut for a in q['actions']) for uid in (M,W)}
 initial=tuple(b.operators);reserved={};extra=[];spent={};casted={};uses=Counter();placed={};retreated=set()
 device=rng.choices(('E5','F5','F7','E9','D9','C6','F11'),weights=(15,8,14,6,4,2,2))[0]
 ground='token_build_a' in q['recal_rune_ids']
 if ground and rng.random()<.45:device=rng.choice(('F8','E8','F9','E10','E7','D7','D8'))
 # Each time is a floor for an input, also subject to natural cost and card availability.
 jf= rng.choice((cut,cut,4485,4610,4750,4880,5010,5160,5290,5390,5500,5650))
 sf= rng.choice((5338,5345,5348,5355,5370,5390,5420,5470,5520,5600))
 tw=rng.choice((0,0,30,70,130,225,365,500))
 watch={M:rng.choice(range(3960,5060,26)) if not fixed[M] else cut,
        W:rng.choice(range(5740,6990,45)) if fixed[W] else cut,
        S:sf+rng.choice(range(160,640,19)),T:6000+rng.choice(range(210,1250,40)),
        B:6300+rng.choice(range(30,1020,39)),L:6670+rng.choice(range(180,950,37)),E:7040+rng.choice(range(350,1240,48))}
 holds={u:rng.choice((0,0,0,30,70,130,210,350)) for u in b.cards}
 policy=rng.choice((0,0,0,0,1,2))
 jlate=rng.random()<.85
 positions={
   S:['F5','F5','F7','E5','E9','D9','F11','C6'],
   T:['F7','F7','D9','F11','E9','F5','C6'],
   L:['F7','F7','E9','D9','F5','F11','C6'],
   B:['F7','F7','E9','F5','D9','F11','C6','E5'],
   E:['F7','F11','E9','D9','F5','C6'],
   M:['E9','D9','F7','F5'],W:['F11','E9','D9','F7']}
 directions={'F5':'rrrudl','F7':'llrrud','E9':'llllud','E5':'rrul','D9':'llluu','F11':'lllddd','C6':'uuurrl'}
 for u in positions:
  seq=positions[u]; seq=[rng.choice(seq),rng.choice(seq),*rng.sample(list(dict.fromkeys(seq)),len(set(seq)))]
  positions[u]=[(t,rng.choice(directions[t])) for t in dict.fromkeys(seq)]
  if u==S and i%5==0:positions[u].insert(0,('F5','r'))
  reserved[u]=rng.random()<.5
 tdelay={S:sf,T:6060+tw,B:max(6380,cut)+rng.choice((0,0,24,67,125,240,410)),L:6660+rng.choice((0,30,90,175,270)),E:cut,W:cut,M:cut}
 bskip=rng.choice((0,0,0,0,60,115,170,260,333,414))
 skiplate=rng.choice((0,0,0,55,105,185,270))
 sources={u:rng.randint(0,200) for u in b.cards};porder=sorted(b.cards,key=lambda u:tdelay[u]+sources[u])
 defend=rng.choice((0,0,1,2))
 step=rng.choice((3,6,9,12));seen={}
 def add(a):b.actions[a['frame']].append(a);extra.append(a)
 def can(u,cell):
  loc=pos(cell)
  if (loc['row'],loc['col']) in b.occupied():return False
  cost=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
  return b.dp>=cost
 def clock():
  tick();f=b.frame
  if defend:
   for hit,src,center,atk,profile in b.hostile.shells:
    if hit-f!=2:continue
    for a in tuple(b.operators.values()):
     if a.uid not in b.cards or a.uid in retreated or a.uid==S and getattr(a.handler,'blessing',False): continue
     if defend==1 and a.uid in (S,W,M):continue
     if (a.row-center[0])**2+(a.col-center[1])**2<=(profile['splash']+.08)**2:
      add(out(f,a.uid));retreated.add(a.uid)
  if (f-cut)%step:return
  done=False
  if f>=jf and b.inventory.get(J,0) and J not in placed and can(J,device):
   add(put(f,J,device,'l'));placed[J]=f;done=True
  if not done:
   for u in porder:
    if u in b.operators or u in placed or u in retreated or f<max(tdelay[u],b.ready_at[u]):continue
    if u in initial and f<start_again(u,b):continue
    if len([a for a in b.operators.values() if a.uid!=J])>=b.scene.level['options']['characterLimit']:continue
    choices=positions[u];first=choices[:1] if reserved[u] and f-max(tdelay[u],b.ready_at[u])<200 else choices
    tile=next(((t,d) for t,d in first if (t!=device or not jlate or J in placed) and can(u,t)),None)
    if tile:
     add(put(f,u,*tile));placed[u]=f;break
  for u,a in tuple(b.operators.items()):
   if u not in b.cards or u in retreated or f<watch[u] or f-casted.get(u,-1000)<110:continue
   if not ready(a,f):seen.pop(u,None);continue
   seen.setdefault(u,f)
   if f-seen[u]<holds[u] and uses[u]:continue
   if u==B and not b.targets(a,getattr(a.handler,'base',[]) or getattr(a.handler,'cells',[])) and policy==2 and f<watch[B]+170:continue
   add(cast(f,u));uses[u]+=1;casted[u]=f;seen.pop(u,None)
   if u==B:
    wait=bskip if uses[u]==1 else skiplate
    if wait:add(cast(f+wait,B))
 b.hostile.coroutines=clock
 d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None)
 alive={a.uid:round(a.hp/2**32) for a in b.operators.values()}
 live={u:round(e.hp/2**32) for u,e in b.live.items()}
 r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],loss=loss,drop=dead.get('w0-f4-a0-n0'),jam=J in alive,
  alive=list(alive),hp=alive,dp=b.dp,six=sum(k.startswith(('w0-f5-','w0-f6-')) for k in dead),a2=sum(k.startswith('w0-f7-') for k in dead),
  ground=sum(k.startswith('w0-f8-') for k in dead),wing=sum(k.startswith('w0-f9-') for k in dead),live=sum(live.values()),
  deaths=[(e['frame'],e['operator_id'].split('_')[-1]) for e in es if e['frame']>=cut and e['kind']=='operator_defeated'])
 reject={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r,plan(q,add=[a for a in extra if (a['frame'],a['operator_id']) not in reject])

def start_again(u,b): return b.ready_at[u]

if __name__=='__main__':
 n,w,cut,end,tag=map(int,sys.argv[1:6]);roots=sys.argv[6:];rng=random.Random(tag);best={}
 jobs=[(i,rng.choice(roots),cut,end,rng.randrange(2**31)) for i in range(n)]
 with ProcessPoolExecutor(w) as pool,(here/f'lattice-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(branch,jobs,chunksize=5):
   if not r:continue
   print(json.dumps(r),file=s);sig=(r['root'],r['k'],r['a2'],r['jam'],tuple(r['alive']));val=(r['f'],r['six'],r['wing'],-r['live'],r['dp'])
   if val>best.get(sig,()) or r['stop']=='stage_victory_projected':
    best[sig]=val;name=f'lattice-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=43:print(name,r['k'],r['f'],flush=True)
 print('完成',n,len(best),flush=True)
