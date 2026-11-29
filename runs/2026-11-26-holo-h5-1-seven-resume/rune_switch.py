from rolling import *
from tools.run_caster_seeds import trial_seeds

def evaluate(job):
 name,root,changes,seed=job
 q=plan(load(root),runes=changes);q.update(battle_random_seed=seed[0],map_random_seed=seed[1]);b=RecalBattle(tables,q)
 d=b.run();es=d['events'];dead={e['target'] for e in es if e['kind']=='enemy_killed'}
 r=dict(name=name,root=root,battle=seed[0],map=seed[1],k=d['kills'],f=d['through_frame'],stop=d['stop'],drop=next((e['frame'] for e in es if e['kind']=='token_gained'),None),
  loss=next(((e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped'),None),mid=sum(k.startswith('w0-f7-') for k in dead),
  alive=[a.uid for a in b.operators.values()],hp=round(sum(e.hp for e in b.live.values())/2**32))
 return r,q

if __name__=='__main__':
 w,tag=map(int,sys.argv[1:3]);roots=sys.argv[3:];keep={}
 choices={'fast':{'enemy_speed_b':'enemy_speed_a'},'guards':{'emppnt_more_2':'lunmag_strong_2'},'bulk':{'enemy_attri_atk_2':'enemy_attri_base_2'},
          'onegun':{'emppnt_level_up_2':'global_costrecovery_2'},'lighterair':{'airforce_lazerd_2':'global_costrecovery_2'},'quickreturn':{'char_respawntime_2':'global_costrecovery_2'}}
 for n in ['fast','bulk']:choices[n+'guards']={**choices[n],**choices['guards']}
 seeds=[(1674068556,1579515129),(833391439,602028003),(0,0),*trial_seeds(7,tag)]
 jobs=[(name,root,changes,seed) for name,changes in choices.items() for seed in seeds for root in roots]
 with ProcessPoolExecutor(w) as pool,(here/f'runecmp-{tag}.jsonl').open('w',encoding='utf8',buffering=1) as file:
  for r,q in pool.map(evaluate,jobs,chunksize=2):
   print(json.dumps(r),file=file);sig=(r['name'],r['root']);score=(r['k'],r['f'],-r['hp'])
   if score>keep.get(sig,()):
    keep[sig]=score;(here/f'runecmp-{tag}-{r["name"]}-{r["root"]}-request.json').write_text(json.dumps(q,indent=2),encoding='utf8')
 print('完成',len(jobs),flush=True)
