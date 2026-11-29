from rolling import *
cache={}
def trial(job):
 i,name,ret,first,second,jt,button,mskill=job
 if name not in cache:
  q=load(name);cache[name]=q,Checkpoint(q,598)
 q,cp=cache[name];v=deepcopy(q)
 for a in v['actions']:
  f,u=a['frame'],a['operator_id'];kind=a.get('kind','put')
  if u==S and kind=='withdraw' and 1200<f<2000:a['frame']=ret
  if u==S and kind=='skill' and f<1200:a['frame']=first
  if u==S and kind=='put' and 4900<f<6200:a['frame']=second
  if u==S and kind=='skill' and 5100<f<6500:a['frame']=button
  if u==J and kind=='put':a['frame']=jt
  if u==M and kind=='skill' and 4000<f<4950:a['frame']=mskill
 v['actions'].sort(key=lambda a:a['frame']);b=cp.node(v['actions'],end=6260);dd=b.run()
 alive=[a.uid for a in b.operators.values()];s=b.operators.get(S)
 blessed=bool(s and s.handler.blessing);early=dd['kills']
 if dd['stop']=='requested_frame' and s and J in alive and early>=21:
  b=cp.node(v['actions']);dd=b.run()
 es=dd['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 rec=dict(i=i,root=name,k=dd['kills'],f=dd['through_frame'],stop=dd['stop'],early=early,blessed=blessed,alive=alive,
   drop='w0-f4-a0-n0' in dead,jt=jt,ret=ret,first=first,button=button,second=second,mskill=mskill,a2=sum(k.startswith('w0-f12-') for k in dead),h=round(sum(e.hp for e in b.live.values())/2**32))
 return rec,v
if __name__=='__main__':
 n,w,tag=map(int,sys.argv[1:4]);roots=sys.argv[4:];rng=random.Random(tag);jobs=[];best={}
 for i in range(n):
  ret=rng.choice((1475,1508,1548,1566,1570,1585,1595,1605,1615,1625,1631,1641));sec=ret+3675+rng.choice((0,1,3,6,12,21,35))
  first=rng.choices((602,635,660,680,700,704,705,720),weights=(2,1,1,1,1,12,1,1))[0]
  jobs.append((i,rng.choice(roots),ret,first,sec,rng.choice((5020,5080,5145,5210,5250,5280,5292,5292,5310,5330,5360)),sec+rng.choice((172,180,185,190,196,205,214,228,240,260,290)),rng.choice((4470,4515,4560,4560,4640,4700,4770,4850))))
 with ProcessPoolExecutor(w) as pool,(here/f'earlyreturn-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,v in pool.map(trial,jobs,chunksize=4):
   print(json.dumps(r),file=file);sig=r['root'],r['blessed'],r['stop'],r['early'],r['k'],r['a2'];score=r['f'],-r['h']
   if score>best.get(sig,()) or r['stop']=='stage_victory_projected':
    best[sig]=score;(here/f'earlyreturn-{tag}-{r["i"]}-request.json').write_text(json.dumps(v,indent=2),encoding='utf8')
 print('完成',n,flush=True)
