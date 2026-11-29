from rolling import *
from overflow_open import trial as build
memo={}
def source(root):
 n=int(root);name=f'overflow-2451-{n}'
 if (here/(name+'-request.json')).exists():return load(name)
 record=next(json.loads(row) for row in (here/'overflow-2451.jsonl').read_text().splitlines() if row.startswith('{"i": '+str(n)+','))
 return build((n,0,0,record['p'],3450))[1]
def test(job):
 i,root,bs,ms,par=job
 (wd,md,ed,st,wt,mt,et,ef,wp,mp,ep,j,jtime,sp,sd,late,lr,br,ar,reflect,end)=par
 key=root,bs,ms,reflect
 if key not in memo:
  q=source(root);q=plan(q,drop=[a['frame'] for a in q['actions'] if a['operator_id']==B and a.get('kind')=='withdraw'])
  q.update(battle_random_seed=bs,map_random_seed=ms)
  if reflect:q=plan(q,runes={'tyokai_immue_3':'tyokai_fightback_3'})
  memo[key]=q,Checkpoint(q,3000)
 q,cp=memo[key]
 if not cp.playable:return None,None
 adds=[out(lr,L),out(br,B)]
 if not any(a.get('kind')=='withdraw' and a['operator_id']==T for a in q['actions']):adds.append(out(ar,T))
 v=plan(q,add=adds);b=cp.node(v['actions'],end=end);tick=b.hostile.coroutines;extra=[];placed={};used={};redeploy={}
 def append(a):b.actions[a['frame']].append(a);extra.append(a)
 def place(u,t,loc,dr,cost):
  if u in placed or u in b.operators or b.frame<t or b.frame<b.ready_at[u] or b.dp<cost:return False
  p=pos(loc)
  if (p['row'],p['col']) in b.occupied():return False
  append(put(b.frame,u,loc,dr));placed[u]=b.frame;return True
 def clock():
  tick();f=b.frame
  if f%3:return
  rows=sorted([(wd,W,wt,'l',20),(md,M,mt,'l',24),(ed,E,et,ef,19),(st,S,sp,'r' if sp!='F11' else 'd',33)],key=lambda a:a[0])
  if b.inventory.get(J,0) and f>=jtime:
   if place(J,jtime,j,'l',40):return
  for at,u,tile,dr,cost in rows:
   if place(u,at,tile,dr,cost):return
  for u,at in ((W,wp),(M,mp),(E,ep),(S,sd)):
   a=b.operators.get(u)
   if a is None or u in used or f<at or not ready(a,f):continue
   append(cast(f,u));used[u]=f
   if u==E:append(out(f+late,E))
  for u,at,tile,dr,wait in ((T,max(6010,ar+3363),'D9','l',275),(B,br+3364,'D9','l',35),(L,lr+3678,'F7','r',308)):
   if f<at or u in redeploy:continue
   if place(u,at,tile,dr,int(b.cards[u]['panel_attributes']['cost']*1.5)):
    append(cast(f+wait,u));redeploy[u]=f;return
 b.hostile.coroutines=clock;d=b.run();es=d['events'];dead={e['target']:e['frame'] for e in es if e['kind']=='enemy_killed'}
 first={e.id:round(e.hp/2**32) for e in b.live.values() if e.id.startswith(('w0-f0','w0-f1-','w0-f2-','w0-f3-'))}
 r=dict(i=i,root=root,p=par,k=d['kills'],f=d['through_frame'],stop=d['stop'],alive=list(b.operators),dp=d['dp'],early=first,kc=dead.get('w0-f0-a9-n0'),drop=dead.get('w0-f4-a0-n0'),
    sponsor=round(b.enemies['w0-f4-a0-n0'].hp/2**32),six=sum(x.startswith(('w0-f5-','w0-f6-')) for x in dead),ground=sum(x.startswith('w0-f8-') for x in dead),
    a2=sum(x.startswith('w0-f7-') for x in dead),loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),
    death=[(e['frame'],e['operator_id'].split('_')[-1]) for e in es if e['kind']=='operator_defeated' and e['frame']>=3000])
 return r,plan(v,add=extra)
if __name__=='__main__':
 n,w,bs,ms,tag,end=map(int,sys.argv[1:7]);rng=random.Random(tag);roots=sys.argv[7:] or ['1754','1203','2554','1030'];opts=[];best={}
 for i in range(n):
  wt=rng.choices(('F11','E9','C6','D9','F5'),weights=(16,2,1,1,1))[0]
  mt=rng.choices(('E9','D9','F11','C6','F5'),weights=(15,4,1,2,1))[0];et=rng.choices(('F7','F5','E5','D9','C6'),weights=(16,2,2,2,1))[0]
  if mt==wt:mt='E9' if wt!='E9' else 'D9'
  j=rng.choices(('E5','F7','D9','E9','F5'),weights=(11,3,3,2,2))[0];s=rng.choices(('F5','F7','E9','D9','F11','E5'),weights=(11,3,3,2,2,1))[0]
  if j==s:s='F5' if j!='F5' else 'F7'
  options=(rng.choice(range(3065,3385,15)),rng.choice(range(3100,3530,19)),rng.choice(range(3140,3680,21)),
    rng.choice(range(5349,5750,33)),wt,mt,et,rng.choice(('r','l','u','d')),rng.choice(range(3520,4300,29)),rng.choice(range(4100,5150,38)),rng.choice(range(3450,4100,23)),
    j,rng.choice(range(4900,5810,36)),s,rng.choice(range(5620,6250,27)),rng.choice((105,210,310,390,448,456,500,575)),rng.choice((3031,3048,3058,3060,3060,3060,3090,3200)),
    rng.choice((3140,3180,3210,3240,3255,3260,3280,3350,3430)),rng.choice((2670,2790,2880,2960,3015,3100,3200)),rng.choices([False,True],weights=(3,5))[0],end)
  opts.append((i,rng.choice(roots),bs,ms,options))
 with ProcessPoolExecutor(w) as pool,(here/f'fourmid-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as s:
  for r,v in pool.map(test,opts,chunksize=6):
   if not r:continue
   print(json.dumps(r),file=s);sig=(r['root'],r['k'],r['six'],r['ground'],bool(r['drop']),tuple(r['alive']));value=(r['f'],-sum(r['early'].values()),-r['sponsor'],r['dp'])
   if value>best.get(sig,()) or r['k']>=32 or r['stop']=='stage_victory_projected':
    best[sig]=max(value,best.get(sig,()));name=f'fourmid-{tag}-{r["i"]}';(here/(name+'-request.json')).write_text(json.dumps(v,indent=2),encoding='utf8')
    if r['k']>=35:print(name,r['k'],r['f'],flush=True)
 print('完成',n,len(best),flush=True)
