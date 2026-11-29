"""Check the only returning caster's useful range before the last A2 leaves."""
import json

from checkpoint import Checkpoint
from observed_timeline import B,cast,here,run_caster_stage,same_inputs,tables,valid_win
from pinned_inputs import warm
from study import plan,put

if __name__=='__main__':
    warm()
    q=json.loads((here/'protected-61-after-stay.json').read_bytes())['request']
    cp=Checkpoint(q,12400)
    for tile,heading,first,repress in (
        ('F11','u',12645,12743),('F11','u',12635,12734),('F11','u',12650,12748),
        ('F11','r',12645,12743),('F11','l',12645,12743),('F11','d',12645,12743),
        ('E9','u',12645,12743),('E9','r',12645,12743),('D9','u',12645,12743),
        ('F11','u',None,None),('F11','l',None,None)):
        added=[put(12617,B,tile,heading)]
        if first:
            added.extend((cast(first,B),cast(repress,B)))
        v=plan(q,add=added)
        d=cp.node(v['actions']).run()
        es=[(e['frame'],e['kind'],e.get('target'),e.get('reason')) for e in d['events']
            if e['frame']>=12617 and (e.get('operator_id')==B or e['kind']=='enemy_escaped') and e['kind']!='player_input']
        print(tile,heading,first,d['kills'],d['through_frame'],es,flush=True)
        if valid_win(d):
            ver=plan(v,drop=[a['frame'] for a in v['actions']],add=same_inputs(d))
            assert run_caster_stage(tables,ver)==d
            (here/'protected-61-marcille-finish.json').write_text(json.dumps(dict(request=ver,result=d)),encoding='utf8')
            break
