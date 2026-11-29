"""Use an imminent northern cannon release rather than range exit to time Logos's retreat."""
import json
from math import hypot

from checkpoint import Checkpoint
from observed_timeline import L,M,NORTH_GUN,T,W,cast,here,ready,run_caster_stage,same_inputs,tables,valid_win
from study import out,plan


STEMS=('snow-inbound-628155088-196929602','safehandoff-1601499280-1104354708','snow-inbound-605846201-1997970174')


def play(stem,q):
    start=10220
    cp=Checkpoint(q,start)
    for name,lead,avoid_retarget in (('base',0,False),('let-target',0,True),('one-before',1,False),('two-before',2,False),
                                    ('five-before',5,False),('no-double',5,True),('then-mantra',2,True)):
        changed=plan(q,drop=[a['frame'] for a in q['actions'] if a['frame']>=start and a['operator_id']==L and a.get('kind')=='withdraw']) if name!='base' else q
        b=cp.node(changed['actions'])
        tick=b.hostile.coroutines
        pressed=set()
        acts=[]

        def turn():
            tick()
            if name=='base' or b.life<=0:
                return
            f=b.frame
            gun=b.live.get(NORTH_GUN)
            logo=b.operators.get(L)
            if lead and gun and logo and T in b.operators and not b.disarmed(gun):
                clock=b.hostile.states.get(NORTH_GUN)
                if clock and clock.release and 1<=clock.release-f<=lead and any(a.uid==L for a in clock.targets):
                    interrupt=b.mantra and b.mantra.can_interrupt(gun)
                    other=any(a.uid!=L and hypot(a.row-gun.row,a.col-gun.col)<=2.3 for a in b.operators.values())
                    if not interrupt and (not avoid_retarget or not other):
                        item=out(f,L)
                        b.actions[f].append(item)
                        acts.append(item)
                        return
            if name=='then-mantra' and gun and not logo and {W,T} <= b.operators.keys() and not b.disarmed(gun):
                clock=b.hostile.states.get(NORTH_GUN)
                if clock and clock.release and 1<=clock.release-f<=2 and any(a.uid==T for a in clock.targets):
                    wolf=b.operators[W]
                    if hypot(wolf.row-gun.row,wolf.col-gun.col)>2.22 and not (b.mantra and b.mantra.can_interrupt(gun)):
                        item=out(f,T)
                        b.actions[f].append(item)
                        acts.append(item)
                        return
            for uid in (W,T,L):
                a=b.operators.get(uid)
                if not a or uid in pressed or not ready(a,f):
                    continue
                if uid==L and not b.targets(a,a.handler.skill_cells):
                    continue
                if uid==T and not b.targets(a,a.handler.wide):
                    continue
                pressed.add(uid)
                step=cast(f,uid)
                b.actions[f].append(step)
                acts.append(step)
        b.hostile.coroutines=turn
        r=b.run()
        shot=[(e['frame'],e['target'].split('_')[-1]) for e in r['events'] if e['kind']=='artillery_mark' and e['source']==NORTH_GUN and e['frame']>=start]
        leak=[(e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped']
        hp={e:round(d['hp']) for e,d in r['remaining'].items()}
        print(stem,name,r['kills'],r['through_frame'],leak,hp,shot,acts,flush=True)
        if r['kills']>=62 and (name=='then-mantra' or (not valid_win(r) and name!='base')):
            pending=[a for f,row in b.actions.items() if f>r['through_frame'] for a in row]
            replay=plan(q,drop=[a['frame'] for a in q['actions']],add=same_inputs(r)+pending)
            assert run_caster_stage(tables,replay)==r
            (here/f'endgame-shell-{name}-{stem}.json').write_text(json.dumps({'request':replay,'result':r}),encoding='utf8')


if __name__=='__main__':
    import sys
    from pinned_inputs import warm
    warm()
    for stem in sys.argv[1:] or STEMS:
        q=json.loads((here/f'logos-response-{stem}.json').read_bytes())['request']
        play(stem,q)
