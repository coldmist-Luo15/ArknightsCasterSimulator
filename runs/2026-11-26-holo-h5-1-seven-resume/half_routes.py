from study import *

target=here.parent/'2026-11-26-holo-h5-1-search/logos22/cash_south-request.json'
q=json.loads(target.read_bytes())
q=plan(q,runes={'global_pcharnum_3':'global_squadnum_2'})
for name,old in [('no_boost',None),('one_cannon','emppnt_level_up_2'),('fast_cards','char_respawntime_2'),('weak_fire','enemy_attri_atk_2')]:
    changes={old:'airforce_lazerd_2'} if old else {}
    for label,second in [('base',None),('earlywolf',6200)]:
        wt=next(a['frame'] for a in q['actions'] if a['operator_id']==W and a.get('kind')=='skill' and a['frame']>5000)
        v=plan(q,runes=changes,drop=(wt,) if second else (),add=(cast(second,W),) if second else ())
        run(f'half_{name}_{label}',v,True)
