from rolling import *
memo={}
def play(job):
 i,bs,ms,par=job;variant,roleloc,lp,lr,firstc,tail,lock=par;extraid={0:T,1:A,2:N}[variant]
 key=(bs,ms,variant,lock)
 if key not in memo:
  q=load('burstfirst-3701-1481');q.update(battle_random_seed=bs,map_random_seed=ms)
  picks={W:dict(operator_id=W,skill=lock,module='X')}
  if extraid!=T:picks[T]=dict(operator_id=extraid,skill=2 if extraid==N else 3,module='X' if extraid==N else 'Y')
  q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>1143],squad=picks)
  memo[key]=q,Checkpoint(q,1144)
 q,cp=memo[key];ops=[cast(lp,L)]
 if lr:ops.append(out(lr,L))
 v=plan(q,add=ops);b=cp.node(v['actions'],end=tail);tick=b.hostile.coroutines;add=[];placed={};lasts={};firstready={};mode=False
 def submit(a):b.actions[a['frame']].append(a);add.append(a)
 def timing():
  tick();f=b.frame
  if f%5:return
  for k,(name,site,dr,at,wait,cut,ret) in enumerate(roleloc):
   u=actors[name];key=k
   if key not in placed:
    if f<at:continue
    if k>=1 and k-1 not in placed and f<at+200:continue
    loc=pos(site)
    if u in b.operators or b.ready_at[u]>f or b.dp<int(b.cards[u]['panel_attributes']['cost']*(1+.5*min(2,b.paid_count[u]))) or (loc['row'],loc['col']) in b.occupied():continue
    submit(put(f,u,site,dr));placed[key]=f
    if ret:submit(out(f+ret,u))
    if u==A:
     if site=='D9' and dr=='u':submit(relay(f+66,'a','F9','l'));submit(relay(f+128,'b','F7','d'))
     elif site=='F5' and dr=='r':submit(relay(f+128,'a','F8','d'))
    break
   a=b.operators.get(u)
   if not a or a.deployed_frame!=placed[key] or f<max(placed[key]+wait,lasts.get(key,-1200)+100) or not ready(a,f):continue
   if u==N and not b.targets(a,a.handler.cells[0]):continue
   if u==W and a.card['skill']==1 and key in lasts:continue
   submit(cast(f,u));lasts[key]=f
   if u==B and cut:submit(cast(f+cut,B))
 b.hostile.coroutines=timing;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 core={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0','w0-f1','w0-f2','w0-f3'))}
 r=dict(i=i,p=par,k=d['kills'],f=d['through_frame'],stop=d['stop'],early=core,alive=list(b.operators),dp=d['dp'],kc=dead.get('w0-f0-a9-n0'),kf=dead.get('w0-f0-a3-n0'),
  drop=dead.get('w0-f4-a0-n0'),sp=round(b.enemies['w0-f4-a0-n0'].hp/2**32) if 'w0-f4-a0-n0' in b.enemies else None,six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),
  loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))
 return r,plan(v,add=add)
if __name__=='__main__':
 n,w,bs,ms,tag,stop=map(int,sys.argv[1:]);rng=random.Random(tag);options=[];best={}
 for i in range(n):
  variant=rng.randrange(3);aux=(T,A,N)[variant];pool=[S,W,B,M,aux]
  first=rng.choices(pool,weights=(7,4,5,2,2))[0];pool.remove(first);rng.shuffle(pool);seq=[first]+pool+[E]
  planrows=[]
  for j,u in enumerate(seq):
   at=(rng.choice(range(1150,1830,50)),rng.choice(range(1750,2450,65)),rng.choice(range(2360,3260,70)),rng.choice(range(2850,3610,65)),rng.choice(range(3310,4300,85)),rng.choice(range(4780,5400,65)))[j]
   if u==S:sites=('E5','F5','F7','F7','D9','E9','F11');dr=rng.choice(('r','u','d','l'));wait=rng.choice((0,90,247,358,465,565,700))
   elif u==B:sites=('F5','F5','F7','E5','E9','D9');dr=rng.choices(('r','l','u','d'),weights=(6,3,1,2))[0];wait=rng.choice((32,38,74,125,220,345,440,525))
   elif u==W:sites=('E5','F5','F7','F11','F11','D9','E9');dr=rng.choice(('l','l','r','u','d'));wait=rng.choice((0,330,365,412,551,640,773))
   elif u==A:sites=('D9','D9','F5','E5','F7');dr=rng.choice(('u','u','r','d'));wait=215
   else:sites=('F5','E5','F7','D9','F11','E9','C6');dr=rng.choice(('d','l','r','u'));wait=rng.choice((0,90,230,330,570,660))
   site=rng.choice(sites);ret=rng.choice((0,0,0,0,0,0,670,840,1050,1320)) if j<4 else 0
   planrows.append((u.split('_')[-1],site,dr,at,wait,rng.choices((0,105,210,330),weights=(8,1,1,1))[0] if u==B else 0,ret))
  options.append((variant,planrows,rng.choice((2646,2660,2710,2790,2860,2940,3080,3230)),rng.choice((0,0,0,0,2960,3110,3300,3510,3710)),0,stop,rng.choice((1,3,3,3))))
 with ProcessPoolExecutor(w) as pool,(here/f'firecamp-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(play,[(i,bs,ms,p) for i,p in enumerate(options)],chunksize=5):
   print(json.dumps(r),file=s);sig=(r['p'][0],r['k'],r['six'],bool(r['drop']),bool(r['kc']),tuple(r['alive']));value=(r['f'],-sum(r['early'].values()),-(r['sp'] or 0),r['dp'])
   if (r['f']>=3900 or r['k']>=14) and value>best.get(sig,()):
    best[sig]=value;name=f'firecamp-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
