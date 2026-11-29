from checkpoint import *
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import random

cache={}
COLD='w0-f0-a3-n0'
lines={
 'C6': [('l',[('C5','u'),('F5','r'),('F8','r')]),('l',[('C5','u'),('D5','r'),('D7','u')]),('l',[('C5','u'),('E5','r'),('E7','u')]),('l',[])],
 'E5': [('d',[('C5','r'),('C7','u'),('F7','r')]),('u',[('F5','r'),('F8','r')]),('d',[('C5','r'),('C6','r')])],
 'F5': [('d',[('C5','r'),('C7','u')]),('d',[('D5','r'),('D7','u'),('F7','r')]),('r',[('F8','r')])],
 'D9': [('u',[('F9','l'),('F5','d'),('C5','r')]),('u',[('F9','l'),('F7','d'),('D7','l')])],
 'F7': [('l',[('F5','d'),('C5','r'),('C7','u')]),('d',[('D7','l'),('D5','d')])],
}
turns={'C6':[[('C5','u'),('D5','r'),('D7','u')],[('C5','u'),('E5','r'),('E7','u')],[('C5','u'),('F5','r'),('F8','r')]],
       'E5':[[('C5','r'),('C7','u'),('F7','r')],[('D5','r'),('D7','u'),('F7','r')]],'F5':[[('D5','r'),('D7','u'),('F7','r')],[('C5','r'),('C7','u')]],
       'D9':[[('F9','l'),('F7','d'),('D7','l')]],'F7':[[('F5','d'),('D5','r'),('D7','r')]]}

def play(job):
 i,tag,bs,ms,v=job; host,idx,at,slot,press,trim,handoff,swidx,stage,mcell,mface,woff,team,ret=v
 key=bs,ms,slot,team
 if key not in cache:
    q=load('first-clear-wing');q.update(battle_random_seed=bs,map_random_seed=ms)
    q=plan(q,squad={A:dict(operator_id=A,skill=slot,module='Y')},runes={'tyokai_immue_3':'tyokai_fightback_3'} if team else None)
    cache[key]=q,Checkpoint(q,1050)
 q,cp=cache[key];dr,first=lines[host][idx];nextrel=turns[host][swidx]
 old=[4465,4680,4690,4700,4710,3400,4060,6180]
 ops=[put(at,A,host,dr),cast(press,A),put(3400,M,mcell,mface),cast(4060,M),cast(6180+woff,W)]
 for n,(t,d) in enumerate(first):ops.append(relay(at+45+n*55,'abc'[n],t,d))
 if trim:ops.append(cast(trim,A))
 if ret:
    ops.append(out(ret,A));back=max(4465,ret+3677);step=max(4680,back+(124 if slot==2 else 212))
    ops.extend([put(back,A,'D9','u'),cast(step,A),relay(step+4,'x','F9','l'),relay(step+9,'y','F7','d'),relay(step+14,'z','D7','l')])
 else:
    for n,p in enumerate(first):
      if p not in nextrel:ops.append(dict(frame=handoff+n,operator_id=A,kind='relay_withdraw',relay='abc'[n]))
    for n,p in enumerate(nextrel):
      if p not in first:ops.append(relay(handoff+15+n*15,'xyz'[n],*p))
    for f in stage:ops.append(cast(f,A))
 if host=='D9' and not ret:
    old.append(3035);ops.append(put(3035,E,'E9','l'))
 if host=='F7' and at<2030:
    old.append(721);ops.append(put(721,S,'E5','r'))
    key=key+('snow',)
    if key not in cache: 
       v0=plan(q,drop=(721,),add=(put(721,S,'E5','r'),));cache[key]=v0,Checkpoint(v0,1050)
    q,cp=cache[key]
 if not ret and host=='E5' and mcell=='E5':return None,None
 full=plan(q,drop=old,add=ops);b=cp.node(full['actions']);d=b.run();events=d['events'];dead={e['target']:e['frame'] for e in events if e['kind']=='enemy_killed'}
 hp=round(b.enemies[COLD].hp/2**32)
 r=dict(i=i,params=v,k=d['kills'],f=d['through_frame'],stop=d['stop'],frost=hp,kf=dead.get(COLD),drop=dead.get('w0-f4-a0-n0'),six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),
  cannon=round(b.enemies['w0-f0-a9-n0'].hp/2**32),loss=next(((e['target'],round(e['hp'])) for e in events if e['kind']=='enemy_escaped'),None),
  adead=[e['frame'] for e in events if e['kind']=='operator_defeated' and e['operator_id']==A])
 return r,full

if __name__=='__main__':
 n,w,bs,ms,tag=map(int,sys.argv[1:]);rng=random.Random(tag);opts=[];best={}
 for i in range(n):
    host=rng.choices(tuple(lines),weights=[6,3,4,1,2])[0];idx=rng.randrange(len(lines[host]));at=rng.choice((1085,1090,1115,1130,1150,1200,1290,1450,1700,2040,2140));slot=rng.choices((2,3),weights=(1,4))[0];press=at+rng.choice((135,180,220,247,310,395)) if slot==2 else at+rng.choice((213,224,255,310,370))
    ret=rng.choice((0,0,0,0,0,0,1590,1640,1700,1730));ret=ret if ret>press+65 else 0
    trim=rng.choice((0,press+220,press+350,press+500,press+675)) if slot==3 else 0
    stage=(rng.choice((3070,3210,3480,3750,4050,4310,4610,4680)),rng.choice((4680,4990,5240,5450,5590,5910))) if slot==3 else tuple(range(press+810,6390,rng.choice((818,872,918,970))))
    opts.append((host,idx,at,slot,press,trim,rng.choice((2640,3010,3560,3930,4200,4520,4700)),rng.randrange(len(turns[host])),stage,rng.choice([x for x in ('C6','E5','F5','F7','D9') if x!=host]),rng.choice(('u','l','r','d')),rng.choice((-110,-60,0,40)),rng.random()<.08,ret))
 with ProcessPoolExecutor(w) as pool,(here/f'early-laser-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(play,[(i,tag,bs,ms,p) for i,p in enumerate(opts)],chunksize=4):
   if not r:continue
   print(json.dumps(r),file=s);sig=(r['params'][0],r['params'][3],bool(r['drop']),r['six'])
   val=(r['k'],r['f'],-r['frost'])
   if val>best.get(sig,()) or r['kf'] and r['six']>=3:
    best[sig]=max(val,best.get(sig,()));name=f'early-laser-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=36:print(name,r['k'],r['f'],r['frost'],flush=True)
 print('完成',n,flush=True)
