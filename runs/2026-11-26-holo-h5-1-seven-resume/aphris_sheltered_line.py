"""Route Aphris from D9, outside the first northern caster's firing line."""
import json

from checkpoint import Checkpoint
from observed_timeline import E,L,M,S,T,W,cast,here,ready,run_caster_stage,same_inputs,tables,valid_win
from study import A,out,plan,put,relay


SOURCE='aphris-tail-two-cover-9001.json'
A2={'w0-f12-a0-n0','w0-f12-a1-n0'}


def choices(q):
    for most_place,most_skill in ((3296,4900),(3296,4790),(3210,4900),(3210,4790),(3154,4900)):
        for aim in ('south','vertical','split'):
            drop=[3296,4900,6520,7670,7671,7724,8604,9051,9256]
            add=[put(most_place,M,'E9','l'),cast(most_skill,M),put(6520,A,'D9','l'),
                 relay(7670,'down_b','D8','d'),relay(7671,'west_b','B8','l'),
                 dict(frame=7724,operator_id=A,kind='relay_withdraw',relay='down_b'),
                 dict(frame=7724,operator_id=A,kind='relay_withdraw',relay='west_b'),relay(7724,'down_c','D7','d'),
                 dict(frame=8604,operator_id=A,kind='relay_withdraw',relay='down_c'),
                 relay(9256,'ordinary_tip','D7','u')]
            if aim in ('vertical','split'):
                add.append(relay(8604,'a2_line','D5','u'))
            if aim in ('south','split'):
                add.extend((relay(9051,'bend_s','D7','d'),relay(9052,'aim_s','C7','l')))
            yield f'{most_place}-{most_skill}-{aim}',plan(q,drop=drop,add=add)


def run(q):
    cp=Checkpoint(q,3140)
    for key,c in choices(q):
        b=cp.node(c['actions'])
        tick=b.hostile.coroutines
        used=set()

        def follow():
            tick()
            if b.life<=0:
                return
            f=b.frame
            for uid in (A,W):
                actor=b.operators.get(uid)
                if not actor or uid in used or f<(10000 if uid==A else 11300) or not ready(actor,f):
                    continue
                if uid==A:
                    actor.handler.beam.update()
                    if not {e.id for e in b.targets(actor,actor.handler.beam.cells,tile_only=True)} & A2:
                        continue
                used.add(uid)
                b.actions[f].append(cast(f,uid))
        b.hostile.coroutines=follow
        r=b.run()
        leak=next(((e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped'),None)
        kills={e['target']:e['frame'] for e in r['events'] if e['kind']=='enemy_killed'}
        losses=[(e['frame'],e['operator_id'].split('_')[-1]) for e in r['events'] if e['kind']=='operator_defeated' and e['frame']>=6500]
        print(key,r['kills'],r['through_frame'],leak,kills.get('w0-f9-a1-n0'),losses,flush=True)
        if r['kills']>60 or valid_win(r):
            pending=[a for f,rows in b.actions.items() if f>r['through_frame'] for a in rows]
            proof=plan(c,drop=[a['frame'] for a in c['actions']],add=same_inputs(r)+pending)
            assert run_caster_stage(tables,proof)==r
            (here/f'aphris-sheltered-{key}.json').write_text(json.dumps({'request':proof,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    q=json.loads((here/SOURCE).read_bytes())['request']
    run(q)
