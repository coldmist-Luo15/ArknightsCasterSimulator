"""Replace a threatened Mostima during Logos's protected deployment window."""
import json
import sys
from math import hypot

from checkpoint import Checkpoint
from observed_timeline import L,M,T,W,cast,here,price,ready,run_caster_stage,same_inputs,tables,valid_win
from replay_southern_policy import SOUTH
from study import out,plan,put


CASES=('625787789-453227734','589476853-1527080212','1557471014-612883695','551317787-2086239378',
       '628155088-196929602','917981655-1482109289','1407735752-1982040983')


def play(seed):
    root=json.loads((here/f'logos-response-front-30-{seed}.json').read_bytes())['request']
    suffix=[a['frame'] for a in root['actions'] if a['frame']>=9300 and (a['operator_id']==L or a['operator_id']==M and a.get('kind')=='withdraw')]
    q=plan(root,drop=suffix)
    cp=Checkpoint(q,9300)
    if not cp.playable:
        return
    for lead in (27,20,12,4):
        for tile,face in (('E9','l'),('E9','d'),('E9','u'),('F7','d'),('E5','r')):
            b=cp.node(q['actions'])
            tick=b.hostile.coroutines
            flags=set()
            used=[]

            def act(tag,item):
                flags.add(tag)
                used.append(item)
                b.actions[item['frame']].append(item)

            def turn():
                tick()
                f=b.frame
                if b.life<=0:
                    return
                m=b.operators.get(M)
                if 9420<=f<=10020 and 'put' not in flags and b.ready_at[L]<=f:
                    duet=m and T in b.operators and (m.row,m.col)==(4,8)
                    pending=any(source.id==SOUTH and hypot(m.row-r,m.col-c)<=p['splash']+.1 and end-f==lead
                                for end,source,(r,c),_,p in b.hostile.shells) if duet else False
                    if pending:
                        refund=min(int(m.card['panel_attributes']['cost']),m.paid//2) if tile=='E9' else 0
                        if b.dp+refund>=price(b,L):
                            if tile=='E9':
                                act('out',out(f,M))
                            act('put',put(f,L,tile,face))
                    elif f>=9576 and not duet and (4,8) not in b.occupied() and b.dp>=price(b,L):
                        act('put',put(f,L,'E9',face))
                for uid in (L,W):
                    actor=b.operators.get(uid)
                    if actor and uid not in flags and (uid==L or f>=11250) and ready(actor,f) and b.live:
                        if uid!=L or b.targets(actor,actor.handler.skill_cells):
                            act(uid,cast(f,uid))
            b.hostile.coroutines=turn
            r=b.run()
            leak=next(((e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped'),None)
            screen=[(e['frame'],e['operator_id']) for e in r['events'] if e['kind']=='manual_deployment_damage_blocked']
            print(seed,lead,tile,face,r['kills'],r['through_frame'],leak,screen,used,flush=True)
            if r['kills']>=62:
                pending=[a for f,rows in b.actions.items() if f>r['through_frame'] for a in rows]
                replay=plan(q,drop=[a['frame'] for a in q['actions']],add=same_inputs(r)+pending)
                assert run_caster_stage(tables,replay)==r
                (here/f'protected-handoff-{seed}-{lead}-{tile}-{face}.json').write_text(json.dumps({'request':replay,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for seed in sys.argv[1:] or CASES:
        play(seed)
