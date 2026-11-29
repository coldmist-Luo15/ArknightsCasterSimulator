"""Keep a second source of output after Logos's first rear guard finishes."""
import json
import sys

from checkpoint import Checkpoint
from experiment_rows import run_rows
from observed_timeline import L,M,T,W,cast,here,price,put,ready,run_caster_stage,same_inputs,tables,valid_win
from study import out,plan


CASE=here/'logos-response-mature-windup-1899906739-1061351616.json'
ROOT={}
CASES=(('existing',None,None,None),('stay',None,None,None),('out-10540',None,None,None),
       ('out-10585',None,None,None),('out-10630',None,None,None),('east',('E9','u'),9576,None),
       ('center',('C6','r'),9576,None),('center-up',('C6','u'),9576,None),
       ('west-east',('E5','r'),9576,None),('west-west',('E5','l'),9576,None),
       ('wing-west',('F7','l'),9576,None),('wing-east',('F7','r'),9576,None),
       ('snow-platform',('F5','r'),9576,None),('reserve-center',('C6','r'),9840,None),
       ('reserve-west',('E5','r'),9840,None))


def play(job):
    name,place,enter,_=job
    if not ROOT:
        q=json.loads(CASE.read_bytes())['request']
        ROOT.update(q=q,cp=Checkpoint(q,9500))
    q,cp=ROOT['q'],ROOT['cp']
    ops=q
    if name=='stay':
        ops=plan(q,drop=[10500])
    elif name.startswith('out-'):
        ops=plan(q,drop=[10500],add=[out(int(name.split('-')[-1]),L)])
    elif place:
        ops=plan(q,drop=[9576,9876,10500],add=[put(enter,L,*place)])
        if name=='east':
            ops=plan(ops,add=[out(enter,M)])
    b=cp.node(ops['actions'])
    tick=b.hostile.coroutines
    actions=[]
    acted=set()

    def try_cast():
        tick()
        f=b.frame
        if not place or f<9750 or b.life<=0:
            return
        for uid in (L,W):
            actor=b.operators.get(uid)
            if uid in acted or not actor or not ready(actor,f):
                continue
            cells=getattr(actor.handler,'skill_cells',None)
            if (uid==L and cells and b.targets(actor,cells)) or (uid==W and f>=11000 and b.live):
                a=cast(f,uid)
                actions.append(a)
                b.actions[f].append(a)
                acted.add(uid)

    b.hostile.coroutines=try_cast
    r=b.run()
    e=r['events']
    marks=[(x['frame'],x['source'],x['target'].split('_')[-1]) for x in e if x['frame']>=9800 and x['kind']=='artillery_mark']
    lost=[(x['frame'],x['operator_id'].split('_')[-1]) for x in e if x['frame']>=9800 and x['kind']=='operator_defeated']
    leak=next(((x['target'],round(x['hp'])) for x in e if x['kind']=='enemy_escaped'),None)
    total=round(sum(x.hp for x in b.live.values())/2**32)+(leak[1] if leak else 0)
    verdict=dict(name=name,k=r['kills'],frame=r['through_frame'],leak=leak,total=total,marks=marks,lost=lost,actions=actions,win=valid_win(r))
    if verdict['win'] or r['kills']>=62:
        pending=[a for f,rows in b.actions.items() if f>r['through_frame'] for a in rows]
        proof=plan(ops,drop=[a['frame'] for a in ops['actions']],add=same_inputs(r)+pending)
        assert run_caster_stage(tables,proof)==r
        (here/f'protected-61-after-{name}.json').write_text(json.dumps(dict(request=proof,result=r,verdict=verdict)),encoding='utf8')
    return verdict


if __name__=='__main__':
    run_rows(here/'protected-61-after.jsonl',play,list(CASES),3)
