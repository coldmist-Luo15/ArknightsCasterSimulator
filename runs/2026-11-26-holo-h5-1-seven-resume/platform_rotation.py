"""Rotate Pramanix, Marcille and Eyjafjalla through the same firing position."""
from rolling import *
memo={}

def branch(job):
 i,root,cut,end,seed,style=job;rng=random.Random(seed)
 if (root,cut) not in memo:
  q=load(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=cut]);memo[root,cut]=q,Checkpoint(q,cut)
 q,cp=memo[root,cut]
 if not cp.playable:return None,None
 b=cp.node(q['actions'],end=end);tick=b.hostile.coroutines;extra=[];active={};fire=Counter();last={};sold=set();cold={}
 placements={};start={}
 stock={a.uid for a in b.operators.values()};j=rng.choice(('E5','E5','E5','E5','F7','F5','E9','D9'))
 snow=rng.choice(('F5','F5','F5','F5','E5','F7'));snow=snow if snow!=j else ('F5' if j!='F5' else 'E5')
 if cut>=6000:
  sn=b.operators.get(S)
  if sn:snow=f'{chr(65+sn.row)}{sn.col+1}'
  jg=next((a for a in b.operators.values() if a.uid==J),None)
  if jg:j=f'{chr(65+jg.row)}{jg.col+1}'
 ss=rng.choice(range(5680,6090,18));departs=rng.choice(range(6690,7280,19))
 placeb=rng.choice((0,0,0,8,20,55,110,180));readyb=departs+placeb
 bbutton=rng.choice(range(7210,7735,11));brelease=rng.choice(range(7905,8310,14))
 if style==1:
  bbutton=rng.choice(range(6670,7720,15));brelease=rng.choice(range(7890,8570,21))
 bj=rng.choice(('l','l','l','d','d','r'));eb=rng.choice(('l','l','d','r','u'))
 le=rng.choice(('F7','F7','F7','F7','E9','D9','C6','F11'));ld=rng.choice(('d','d','d','l','l','r'))
 if le==snow:le='F7' if snow!='F7' else 'E9'
 if le==j:le='D9' if j!='D9' else 'F7'
 lat=rng.choice(range(6650,6950,15));lc=rng.choice(range(7060,7630,15));lbye=rng.choice(range(7950,8540,25))
 wt=rng.choice(range(6180,7010,17));secondmost=rng.choice(range(7610,9650,48));mt=rng.choice(range(4580,5100,26))
 if M in b.operators:
  mh=b.operators[M].handler
  if mh.mode is not None or any(a['operator_id']==M and a.get('kind')=='skill' and 3000<a['frame']<cut for a in q['actions']):mt=secondmost
 et=rng.choice(range(7950,8610,15));emax=rng.choice((0,0,0,25,75,125,205,310,390))
 twhere=rng.choice(('F7','F7','D9','E9','F11'))
 if twhere in (snow,j):twhere=le
 ttime=rng.choice(range(7270,8380,27));tskill=ttime+rng.choice(range(220,610,22))
 if style==0 and i%3!=0:twhere=le;ttime=lbye+2;tskill=ttime+rng.choice((250,290,345,435))
 late_b_t=rng.choice(('F7','F5','D9','F11','E9','E5'));late_s_t=rng.choice(('F7','F5','E9','F11','E5','D9'))
 earliest_j=rng.choice(range(4800,5450,25));sf=rng.choice((5338,5347,5352,5360,5400))
 btiles=(snow,bj);etiles=(snow,eb)
 if style==1 and rng.random()<.55:etiles=(rng.choice(('F7','E9','D9','F11','F5','C6')),eb)
 earlyb=rng.choice((0,0,0,0,0,110,195,270));bsecond=rng.choice((0,0,0,90,150,240));step=rng.choice((3,6,9))
 autododge=rng.choice((0,0,0,1,2));must={u:rng.choice((0,0,0,60,150,260)) for u in (S,W,L,M,T,E)}
 def add(a):b.actions[a['frame']].append(a);extra.append(a)
 def can(u,t):
  cell=pos(t);price=40 if u==J else int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u])))
  return b.dp>=price and (cell['row'],cell['col']) not in b.occupied()
 def sell(f,u,label):
  if label not in sold and u in b.operators:
   add(out(f,u));sold.add(label);cold[u]=f;return True
  return False
 def plant(f,key,at,u,t,dr):
  if key in placements or u in b.operators or f<max(at,b.ready_at[u]) or not can(u,t):return False
  add(put(f,u,t,dr));placements[key]=f;return True
 def clock():
  tick();f=b.frame
  if autododge:
   for hit,src,center,atk,prof in b.hostile.shells:
    if hit-f!=2:continue
    for a in tuple(b.operators.values()):
     if a.uid not in (B,L,E,T,M,W) or autododge==1 and a.uid not in (B,L,E):continue
     if (a.row-center[0])**2+(a.col-center[1])**2<=(prof['splash']+.06)**2:sell(f,a.uid,('shell',a.uid,a.deployed_frame))
  if (f-cut)%step:return
  for u,at in ((S,departs),(L,lbye),(B,brelease)):
   if f>=at and (u in stock or u in placements) and u not in sold:sell(f,u,u)
  if f>=earliest_j and b.inventory.get(J,0) and J not in placements:
   if plant(f,J,earliest_j,J,j,'l'):return
  todo=[(S,sf,S,snow,'r'),(L,lat,L,le,ld),(B,readyb,B,*btiles),(E,et,E,*etiles),(T,ttime,T,twhere,rngdirs[T])]
  for key,at,u,t,dr in sorted(todo,key=lambda x:x[1]):
   if u in stock or u in sold or key in placements:continue
   if plant(f,key,at,u,t,dr):break
  else:
   for u,t in ((S,late_s_t),(B,late_b_t),(L,le),(W,'F11'),(M,'E9'),(E,snow),(T,twhere)):
    if f<9300 or u not in sold and u not in stock and u not in placements:continue
    if b.paid_count[u]<2 and u not in (W,M):continue
    if plant(f,('late',u),max(9300,b.ready_at[u]),u,t,rngdirs[u]):break
  for u,a in tuple(b.operators.items()):
   if u not in b.cards or cold.get(u)==f or f-last.get(u,-999)<115:continue
   if u==S:at=ss if a.deployed_frame<8500 else a.deployed_frame+210
   elif u==W:at=wt if not fire[u] else last[u]+2000
   elif u==M:at=mt if not fire[u] else secondmost
   elif u==B:at=bbutton if a.deployed_frame<9200 else a.deployed_frame+32
   elif u==L:at=lc
   elif u==T:at=tskill
   else:at=max(et,a.deployed_frame)+emax
   if f<at or not ready(a,f):active.pop(u,None);continue
   active.setdefault(u,f)
   if fire[u] and f-active[u]<must.get(u,0):continue
   add(cast(f,u));last[u]=f;fire[u]+=1;active.pop(u,None)
   if u==B and (dt:=earlyb if fire[u]==1 else bsecond):add(cast(f+dt,B))
 rngdirs={u:rng.choice(('l','l','d','r','u')) for u in b.cards};rngdirs[S]='r';rngdirs[M]='l';rngdirs[W]='l'
 b.hostile.coroutines=clock;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 r=dict(i=i,root=root,k=d['kills'],f=d['through_frame'],stop=d['stop'],dp=b.dp,alive=[a.uid for a in b.operators.values()],
   loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
   artillery=sum(k in dead for k in ('w0-f9-a1-n0','w0-f11-a6-n0','w0-f11-a7-n0')),a2=sum(k.startswith('w0-f7-') for k in dead),
   late_a2=sum(k.startswith('w0-f12-') for k in dead),late_hp=round(sum(e.hp for e in b.live.values())/2**32))
 bad={(e['frame'],e.get('operator_id')) for e in es if e['kind'].endswith('_rejected')}
 return r,plan(q,add=[a for a in extra if (a['frame'],a['operator_id']) not in bad])

if __name__=='__main__':
 n,w,cut,end,tag=map(int,sys.argv[1:6]);roots=sys.argv[6:];rng=random.Random(tag);keep={}
 jobs=[(i,rng.choice(roots),cut,end,rng.randrange(2**31),rng.randrange(3)==0) for i in range(n)]
 with ProcessPoolExecutor(w) as pool,(here/f'platform-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(branch,jobs,chunksize=4):
   if not r:continue
   print(json.dumps(r),file=s);sig=(r['root'],r['k'],r['artillery'],r['late_a2'],tuple(r['alive']));val=(r['f'],-r['late_hp'],r['dp'])
   if val>keep.get(sig,()) or r['stop']=='stage_victory_projected':
    keep[sig]=val;name=f'platform-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=51:print(name,r['k'],r['f'],flush=True)
 print('完成',n,len(keep),flush=True)
