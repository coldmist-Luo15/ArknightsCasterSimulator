"""Compare late-board damage and early deaths on a successful and failed cannon lane."""
import collections
from observed_timeline import B,E,FIRST_GUN,L,M,T,W,RecalBattle,load,put,plan,out,tables
from pinned_inputs import warm

warm()
mid='w0-f9-a1-n0'
for seed,terrain in ((1628992184,818739297),(1531638222,751384477),(1624788854,1009010171),(991248629,955226368)):
    q=plan(load('nov27-bait-clear-tail'),drop=[2899,2953],add=[put(2869,E,'D9','l'),out(2953,E)])
    q.update(battle_random_seed=seed,map_random_seed=terrain,end_frame=9500)
    b=RecalBattle(tables,q);r=b.run();v=r['events']
    print(seed,r['kills'],flush=True)
    print([(e['frame'],e['kind'],e.get('operator_id','').split('_')[-1],e.get('target','').split('_')[-1],e.get('source','')) for e in v if 5700<=e['frame']<=9500 and (e['kind'] in ('operator_defeated','deploy_rejected','skill_rejected','operator_withdraw','deploy') or e.get('source')==mid and e['kind'] in ('artillery_mark','artillery_detonation'))],flush=True)
    h=collections.Counter();n=collections.Counter()
    for e in v:
        if 5700<=e['frame']<=9000 and e.get('target')==mid and e.get('damage'):
            key=e['kind'],e.get('operator_id','').split('_')[-1],e['frame']//300*300
            h[key]+=round(e['damage']);n[key]+=1
    print([(k,h[k],n[k]) for k in sorted(h)],flush=True)
