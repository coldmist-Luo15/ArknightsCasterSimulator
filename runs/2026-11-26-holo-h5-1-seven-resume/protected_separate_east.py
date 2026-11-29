"""Separate the long-range slowing caster from the southern cannon's splash."""
import json
import sys

from checkpoint import Checkpoint
from observed_timeline import B,E,L,M,S,T,W,cast,here,ready,run_caster_stage,same_inputs,tables,valid_win
from study import plan,put


CASES=('625787789-453227734','589476853-1527080212','1407735752-1982040983','1557471014-612883695')


def setup(q):
    sweep=[a['frame'] for a in q['actions'] if a['frame']>=8500 and (a['operator_id']==L or a['operator_id']==M and a.get('kind')=='withdraw')]
    for facing in ('u','r','l','d'):
        for enter,skill in ((7020,7480),(7290,7660),(7470,7860)):
            add=[put(enter,T,'C6',facing),cast(skill,T),put(8473,E,'D9','l'),put(9740,L,'E5','r')]
            yield f'west-truth-{facing}-{enter}',plan(q,drop=sweep+[7020,7480,8473],add=add)
    for face in ('u','r','l'):
        for skill in (4900,4830):
            add=[put(3296,M,'F5','r'),cast(skill,M),put(5448,S,'C6',face),put(6426,B,'E9','l'),put(8473,E,'F7','r'),put(9740,L,'E5','r')]
            yield f'west-key-{face}-{skill}',plan(q,drop=sweep+[3296,4900,5448,6426,8473],add=add)


def snow_reserve(q):
    late=[a['frame'] for a in q['actions'] if a['frame']>=8150 and (a['operator_id'] in (L,S,B) or a['operator_id']==M and a.get('kind')=='withdraw')]
    for mc in (8200,8350,8490,8630):
        for heading in ('r','l'):
            for face in ('d','l'):
                drops=late+[6426,7020,7305,7461,7902]
                add=[dict(frame=6798,operator_id=S,kind='withdraw'),put(6799,B,'F5',heading),put(7020,T,'F7',face),
                     cast(mc,B),put(9740,L,'E9','u')]
                yield f'reserve-snow-{heading}-{face}-{mc}',plan(q,drop=drops,add=add)


def run(seed,reserve=False):
    q=json.loads((here/f'logos-response-front-30-{seed}.json').read_bytes())['request']
    cp=Checkpoint(q,6700 if reserve else 3200)
    assert cp.playable
    for key,c in (snow_reserve(q) if reserve else setup(q)):
        b=cp.node(c['actions'])
        tick=b.hostile.coroutines
        pressed=set()

        def turn():
            tick()
            f=b.frame
            if f<9820 or b.life<=0:
                return
            if reserve and 10474<=f<=11300 and S not in pressed and S not in b.operators and b.ready_at[S]<=f:
                for row,col,tile in ((4,4,'E5'),(5,6,'F7'),(2,5,'C6')):
                    if (row,col) not in b.occupied() and b.dp>=int(b.cards[S]['panel_attributes']['cost']*2):
                        b.actions[f].append(put(f,S,tile,'r'))
                        pressed.add(S)
                        break
            if reserve and S in b.operators and 'snow' not in pressed:
                snow=b.operators[S]
                if ready(snow,f) and b.targets(snow,snow.handler.skill):
                    b.actions[f].append(cast(f,S))
                    pressed.add('snow')
            for uid in (T,L,W,M):
                actor=b.operators.get(uid)
                if not actor or uid in pressed or not ready(actor,f) or uid in (M,W) and f<11250:
                    continue
                cells=(actor.handler.wide if uid==T else actor.handler.skill_cells if uid==L else actor.handler.ranges[True] if uid==M else None)
                if cells is not None and not b.targets(actor,cells):
                    continue
                pressed.add(uid)
                b.actions[f].append(cast(f,uid))
        b.hostile.coroutines=turn
        r=b.run()
        leak=next(((x['target'],round(x['hp'])) for x in r['events'] if x['kind']=='enemy_escaped'),None)
        losses=[(x['frame'],x['operator_id'].split('_')[-1]) for x in r['events'] if x['kind']=='operator_defeated' and x['frame']>=7300]
        print(seed,key,r['kills'],r['through_frame'],leak,losses,flush=True)
        if r['kills']>=62 or valid_win(r):
            pending=[a for f,row in b.actions.items() if f>r['through_frame'] for a in row]
            proof=plan(c,drop=[a['frame'] for a in c['actions']],add=same_inputs(r)+pending)
            assert run_caster_stage(tables,proof)==r
            (here/f'protected-separate-{seed}-{key}.json').write_text(json.dumps({'request':proof,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for seed in [arg for arg in sys.argv[1:] if arg!='reserve'] or CASES:
        run(seed,'reserve' in sys.argv[1:])
