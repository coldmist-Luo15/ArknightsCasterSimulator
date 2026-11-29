"""Pick an available outside-range tile to finish the final A2 on re-entry."""
import json

from checkpoint import Checkpoint
from observed_timeline import E,here,run_caster_stage,same_inputs,tables,valid_win
from pinned_inputs import warm
from snow_inbound import SnowInbound
from study import plan

if __name__=='__main__':
    warm()
    q=json.loads((here/'protected-61-after-stay.json').read_bytes())['request']
    cp=Checkpoint(q,12100)
    b=cp.node(q['actions'])
    tick=b.hostile.coroutines
    helper=SnowInbound('normal-snow-inbound-reserve')
    actions=[]
    def act(item):
        b.actions[item['frame']].append(item)
        actions.append(item)
    def finish():
        tick()
        helper.finish_one(b,act)
        if b.frame in (12380,12414,12500,12617,12737):
            print(b.frame,[(e.id,round(e.hp/2**32),round(e.row,2),round(e.col,2)) for e in b.live.values()],
                  dict(b.ready_at),list(b.operators),flush=True)
    b.hostile.coroutines=finish
    d=b.run()
    print(d['kills'],d['through_frame'],d['remaining_life'],d['stop'],actions,flush=True)
    pending=[a for f,rows in b.actions.items() if f>d['through_frame'] for a in rows]
    proof=plan(q,drop=[a['frame'] for a in q['actions']],add=same_inputs(d)+pending)
    assert run_caster_stage(tables,proof)==d
    (here/'protected-61-final-a2.json').write_text(json.dumps(dict(request=proof,result=d)),encoding='utf8')
