from rolling import *
memo={}
def tryline(job):
 i,bs,ms,tag,params,*config=job
 cut,first,loc,dr,sl,deploy_t,first_cast,sub,leave,second,x2,d2,t2,c2,r2,third,x3,d3,t3,c3,lor,wv,hold= params
 speed,eymod,end=config if config else ('b','X',3700)
 u=actors[first];v=actors[second];z=actors[third];key=(bs,ms,cut,lor,wv,speed,eymod)
 if key not in memo:
  q=load('marks-3086-370');q.update(battle_random_seed=bs,map_random_seed=ms)
  replacements={cut:'global_costrecovery_2'} if cut and cut!='leader' else {'emppnt_more_2':'lunmag_strong_2'} if cut=='leader' else {}
  if speed=='a':replacements['enemy_speed_b']='enemy_speed_a'
  q=plan(q,drop=[a['frame'] for a in q['actions']],runes=replacements,squad={L:dict(operator_id=L,skill=lor,module='D'),W:dict(operator_id=W,skill=wv,module='X'),E:dict(operator_id=E,skill=3,module=eymod)})
  memo[key]=q,Checkpoint(q,269)
 q,cp=memo[key];b=cp.node([],end=end);ops=[];placed={};used={};cancel=set();tick=b.hostile.coroutines
 def add(a):b.actions[a['frame']].append(a);ops.append(a)
 def scan():
  tick();f=b.frame
  if f%3:return
  for j,(uid,cell,face,at,delay,ret) in enumerate(((u,loc,dr,deploy_t,first_cast,leave),(v,x2,d2,t2,c2,r2),(z,x3,d3,t3,c3,0))):
   if j==1 and u not in placed or j==2 and v not in placed or f<at:continue
   if uid not in placed:
    p=pos(cell)
    if b.dp<int(b.cards[uid]['panel_attributes']['cost']) or (p['row'],p['col']) in b.occupied():continue
    add(put(f,uid,cell,face));placed[uid]=f
    if ret:add(out(ret if ret>f else f+ret,uid))
    return
   a=b.operators.get(uid)
   if not a or uid==W and wv==1 and uid in used or f<placed[uid]+delay or f-used.get(uid,-10000)<340+hold:continue
   if not ready(a,f):continue
   add(cast(f,uid));used[uid]=f
   if uid==B and sub and B not in cancel:add(cast(f+sub,B));cancel.add(B)
 b.hostile.coroutines=scan;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 firsts={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0','w0-f1','w0-f2','w0-f3'))}
 r=dict(i=i,p=params,k=d['kills'],f=d['through_frame'],stop=d['stop'],early=firsts,alive=list(b.operators),dp=d['dp'],ops=len(ops),
  kc=dead.get('w0-f0-a9-n0'),kf=dead.get('w0-f0-a3-n0'),drop=dead.get('w0-f4-a0-n0'),earlyk=sum(x.startswith(('w0-f0','w0-f1','w0-f2','w0-f3')) for x in dead),
  loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None))
 return r,plan(q,add=ops)
if __name__=='__main__':
 n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[];best={}
 for i in range(n):
  u=rng.choices((B,E),weights=(7,3))[0];v=rng.choices((S,L,W,M,T),weights=(8,4,2,1,1))[0];z=rng.choice([s for s in (S,L,E,W,M,B,T) if s not in (u,v)])
  cut=rng.choices((None,'emppnt_more_2','emppnt_level_up_2','char_respawntime_2','airforce_lazerd_2','enemy_attri_atk_2','leader'),weights=(15,3,2,1,1,1,2))[0]
  factor=2 if cut not in (None,'leader') else 1;t0=rng.choice((0,0,0,15,55,100,165))+(422 if u==B else 272)*factor
  x=rng.choice(('E5','E5','F5','F5','F7','C6','D9','F11','E9'));xx=rng.choice(tiles);xxx=rng.choice(tiles)
  dr=rng.choice(('l','u','d','r'));d2=rng.choice(('l','u','d','r'));d3=rng.choice(('l','u','d','r'))
  fc=rng.choice((32,39,60,95,160,236,307,367,420)) if u==B else rng.choice((0,320,431,545,633,780))
  leave=rng.choice((0,0,0,0,1040,1130,1220,1310,1400,1510,1640,1750,1920)) if u==B else rng.choice((0,0,0,0,1100,1250,1380,1590,1810,2000))
  opts.append((cut,u.split('_')[-1],x,dr,3,t0,fc,rng.choices((0,60,120,230,320),weights=(12,1,1,1,1))[0],leave,v.split('_')[-1],xx,d2,
    rng.choice((650,825,945,1000,1075,1140,1280,1390)),rng.choice((0,0,0,45,125,240,330,440,520)),rng.choice((0,0,0,0,1810,2030,2350,2630,2850)),z.split('_')[-1],xxx,d3,
    rng.choice(range(1430,2920,95)),rng.choice((0,0,0,130,250,410,570)),rng.choice((2,2,3)),rng.choice((1,3,3,3)),rng.choice((30,120,270))))
 with ProcessPoolExecutor(w) as pool,(here/f'burstfirst-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as stream:
  for r,v in pool.map(tryline,[(i,bs,ms,tag,p) for i,p in enumerate(opts)],chunksize=6):
   print(json.dumps(r),file=stream)
   if r['stop']!='requested_frame':continue
   sig=(r['p'][0],r['p'][1],r['p'][9],r['p'][0] and r['p'][1],tuple(r['alive']),bool(r['kf']),r['p'][20]);value=(r['earlyk'],-sum(r['early'].values()),r['dp'])
   if value>best.get(sig,()) or r['kf'] and r['earlyk']>=14:
    best[sig]=max(value,best.get(sig,()));name=f'burstfirst-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,len(best),flush=True)
