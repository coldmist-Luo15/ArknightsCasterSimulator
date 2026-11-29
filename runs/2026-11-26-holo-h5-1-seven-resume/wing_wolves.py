"""Keep the third wolf cast available after a missed ready check or early aura loss."""
import json

from checkpoint import Checkpoint
from experiment_rows import run_rows
from observed_timeline import M,T,W,cast,here,ready,run_caster_stage,same_inputs,tables,valid_win
from replay_southern_policy import WING
from study import plan


Q={}


def play(job):
    name,_,battle,terrain=job
    proof=here/f'logos-response-wing-diagnosis-{battle}-{terrain}.json'
    if not proof.exists():
        proof=here/f'logos-response-early-lethal-{battle}-{terrain}.json'
    if (battle,terrain) not in Q:
        q=json.loads(proof.read_bytes())['request']
        if len(Q)>=2:
            Q.pop(next(iter(Q)))
        Q[battle,terrain]=(q,Checkpoint(q,8970))
    q,cp=Q[battle,terrain]
    original=next((a['frame'] for a in q['actions'] if a['operator_id']==W and
                   a.get('kind')=='skill' and 8970<=a['frame']<=9150),9031)
    inputs=[a for a in q['actions'] if not (a['frame']==original and a['operator_id']==W)]
    b=cp.node(inputs if name!='original' else q['actions'])
    tick=b.hostile.coroutines
    act=[]
    def follow():
        tick()
        f=b.frame
        if name=='original' or act or not original<=f<=9420:
            return
        w=b.operators.get(W)
        if not w or not ready(w,f):
            return
        if name=='on-wing' and not {M,T}<=b.operators.keys():
            approaching=any(key in b.live and not b.live[key].cursor.hidden and b.live[key].col>=4.85 for key in WING)
            if not approaching and f<9280:
                return
        item=cast(f,W)
        b.actions[f].append(item)
        act.append(item)
    b.hostile.coroutines=follow
    d=b.run()
    es=d['events']
    leaks=[(e['target'],round(e['hp'])) for e in es if e['kind']=='enemy_escaped']
    result=dict(i=name,battle=battle,map=terrain,kills=d['kills'],frame=d['through_frame'],win=valid_win(d),
                leak=next(iter(leaks),None),press=act,
                wing_damage=round(sum(e['damage'] for e in es if e['kind'] in ('wolf_aura_hit','wolf_attached_hit')
                     and e.get('target') in WING and e['frame']>=8970)),
                wing_kills=[(e['target'],e['frame']) for e in es if e['kind']=='enemy_killed' and e['target'] in WING])
    if result['win'] or result['kills']>=58:
        pending=[a for f,rows in b.actions.items() if f>d['through_frame'] for a in rows]
        fixed=plan(q,drop=[a['frame'] for a in q['actions']],add=same_inputs(d)+pending)
        assert run_caster_stage(tables,fixed)==d
        (here/f'wing-wolves-{name}-{battle}-{terrain}.json').write_text(json.dumps(dict(request=fixed,result=d,verdict=result)),encoding='utf8')
    return result


if __name__=='__main__':
    names=('original','on-ready','on-wing')
    rows=[r for r in map(json.loads,(here/'wing-diagnosis.jsonl').read_text().splitlines())]
    seeds=[(r['battle'],r['map']) for r in rows]+[(988651509,235348917)]
    run_rows(here/'wing-wolves-probe.jsonl',play,[(m,'probe',b,t) for b,t in seeds for m in names],4)
