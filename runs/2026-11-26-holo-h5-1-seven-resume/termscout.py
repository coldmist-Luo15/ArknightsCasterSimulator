from concurrent.futures import ProcessPoolExecutor
from study import *

def case(job):
    route, tag, changes=job
    q=plan(load(route),runes=changes)
    name='rules-'+route+'-'+tag
    d=run(name,q,True)
    es=d['events']
    return dict(route=name,k=d['kills'],f=d['through_frame'],drop=next((e['frame'] for e in es if e['kind']=='token_gained'),None),
                death=[(e['frame'],e['operator_id']) for e in es if e['kind']=='operator_defeated'],
                first=next(((e['enemy'],e['target'],e['hp']) for e in es if e['kind']=='enemy_escaped'),None))

if __name__=='__main__':
    jobs=[]
    for route in ('marks-3086-370','tune-1-1646-743','volcano_lower_lane'):
        options={'leader':{'emppnt_more_2':'lunmag_strong_2'},'retaliate':{'tyokai_immue_3':'tyokai_fightback_3'},'cannonmute':{'enemy_silenceImmue_a':'enemy_silenceImmue_b'}}
        for tag in ('leader','retaliate'):
            options[tag+'mute']={**options[tag],**options['cannonmute']}
        options['both']={**options['leader'],**options['retaliate']}
        for tag,changes in options.items():jobs.append((route,tag,changes))
    with ProcessPoolExecutor(3) as pool:
        results=list(pool.map(case,jobs))
    (here/'termscout-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
