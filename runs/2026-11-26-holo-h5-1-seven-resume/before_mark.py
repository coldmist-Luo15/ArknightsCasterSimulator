from rolling import *

memo={}
def trial(job):
 i,bs,ms,params=job
 (bo,tside,tout,wp,loc,side,delay,earliest,second,loc2,sd2,at2,use2,lpress,firstb,bsecond,nextb,wout,holdl,zd)=params
 key=(bs,ms,tside)
 if key not in memo:
  q=load('marks-3086-370');q.update(battle_random_seed=bs,map_random_seed=ms)
  q=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=1900])
  q=plan(q,add=[put(1940,T,'E5',tside),cast(2248,T)])
  memo[key]=q,Checkpoint(q,1800)
 q,cp=memo[key];u=actors[wp];v=actors[second];ops=[cast(firstb,B),out(bo,B),out(tout,T),cast(lpress,L)]
 if bsecond:ops.extend([cast(firstb+bsecond,B),cast(firstb+bsecond+42,B)])
 if nextb:ops.append(cast(nextb,B))
 if holdl:ops.append(out(holdl,L))
 ext=plan(q,add=ops);b=cp.node(ext['actions'],end=4545);extra=[];tick=b.hostile.coroutines;deployed=set();done=set()
 def submit(a):b.actions[a['frame']].append(a);extra.append(a)
 def clock():
  tick();f=b.frame
  if f%3:return
  for tier,(uid,t,cell,dr,at,wait) in enumerate(((u,'a',loc,side,earliest,delay),(v,'b',loc2,sd2,at2,use2))):
   if f<at or t in done or tier==1 and 'a' not in deployed:continue
   if t not in deployed:
    p=pos(cell)
    if b.dp<int(b.cards[uid]['panel_attributes']['cost']) or (p['row'],p['col']) in b.occupied() or uid in b.operators:continue
    submit(put(f,uid,cell,dr));deployed.add(t)
    if t=='a' and wout:submit(out(f+wout,uid))
    continue
   a=b.operators.get(uid)
   if a is not None and ready(a,f) and f>=a.deployed_frame+wait:
    submit(cast(f,uid));done.add(t)
  if f>=3460 and zd and 'c' not in deployed and b.dp>=19:
   uid=next(z for z in (E,M,W) if z not in (u,v))
   p=pos(zd)
   if (p['row'],p['col']) not in b.occupied() and uid not in b.operators and b.dp>=b.cards[uid]['panel_attributes']['cost']:
    submit(put(f,uid,zd,'l' if zd in ('F11','F7','E9','D9') else 'r'));deployed.add('c')
  if zd and 'c' in deployed and 'c' not in done:
   uid=next(z for z in (E,M,W) if z not in (u,v))
   a=b.operators.get(uid)
   if a and ready(a,f):submit(cast(f,uid));done.add('c')
 b.hostile.coroutines=clock;d=b.run();dead={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
 uid='w0-f0-a9-n0';can=round(b.enemies[uid].hp/2**32);sp=round(b.enemies['w0-f4-a0-n0'].hp/2**32)
 r=dict(i=i,p=params,k=d['kills'],f=d['through_frame'],stop=d['stop'],cannon=can,kc=dead.get(uid),drop=dead.get('w0-f4-a0-n0'),
   sp=sp,dp=d['dp'],early=[(e.id,round(e.hp/2**32)) for e in b.live.values() if e.id.startswith(('w0-f0-','w0-f1-','w0-f2-','w0-f3-'))],
   alive=list(b.operators),deaths=[(e['frame'],e['operator_id']) for e in d['events'] if e['kind']=='operator_defeated'])
 return r,plan(ext,add=extra)
if __name__=='__main__':
 n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);options=[];best={}
 for i in range(n):
  uid=rng.choices([E,W,M],weights=[7,3,1])[0];v=rng.choice([x for x in (M,W,E) if x!=uid])
  loc=rng.choice(('F5','F5','E5','C6','F11','E9','D9'));loc2=rng.choice(('F11','C6','E9','D9','E5','F5'));side=rng.choice(('r','r','u','d','l'));d2=rng.choice(('r','l','d','u'))
  firstb=rng.choices((1850,1910,1945,1975,2010,2040),weights=(1,1,1,2,7,2))[0]
  bo=rng.choice((2290,2350,2410,2470,2505,2540,2580,2610,2650,2730,2810,2960));tout=rng.choice((2265,2320,2390,2470,2550,2610,2700,2776,2830,3000,3370))
  options.append((bo,rng.choices(('l','r','u','d'),weights=(8,2,1,1))[0],tout,uid.split('_')[-1],loc,side,
     rng.choice((0,0,0,280,345,420,520,570,650,720,780)),rng.choice((2240,2300,2350,2410,2470,2525,2580,2630,2675,2730)),
     v.split('_')[-1],loc2,d2,rng.choice((2700,2770,2830,2900,2948,3010,3080,3110,3190,3275,3360)),
     rng.choice((0,0,0,340,420,500,610)),rng.choice(range(2705,2865,10)),firstb,rng.choices((0,90,165,220,315),weights=(12,1,1,1,1))[0],
     rng.choice((0,0,0,0,2550,2610)),rng.choice((0,0,0,0,0,0,400,510,640)),rng.choice((0,0,0,0,0,0,0,3450,3530,3700)),rng.choice((None,None,'F11','F5','E5','C6','E9','D9'))))
 with ProcessPoolExecutor(w) as pool,(here/f'beforemark-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(trial,[(i,bs,ms,p) for i,p in enumerate(options)],chunksize=6):
   print(json.dumps(r),file=s);sig=(r['k'],tuple(r['alive']),bool(r['kc']),bool(r['drop']));value=(r['f'],-sum(x[1] for x in r['early']),-r['sp'],r['dp'])
   if value>best.get(sig,()) or r['drop'] and not r['early']:
    best[sig]=max(best.get(sig,()),value);name=f'beforemark-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
