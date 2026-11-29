"""Put the already retiring Marcille in front of the Logos needed for the sponsor."""
import json
import sys

from checkpoint import Checkpoint
from observed_timeline import B,E,FIRST_GUN,L,SPONSOR,cast,here,load,run_caster_stage,same_inputs,tables,valid_win
from study import out,plan,put


CASES=((338834029,808196347),(577475341,1623893665),(1283021025,1192836086),
       (589476853,1527080212),(625787789,453227734),(1407735752,1982040983))


def play(seed,terrain):
    q=load('nov27-bait-clear-tail')
    q.update(battle_random_seed=seed,map_random_seed=terrain)
    cp=Checkpoint(q,920)
    for early,book,logo in ((2020,'r','r'),(2000,'r','r'),(2040,'r','r'),(2060,'r','r'),(2090,'r','r'),
                            (2020,'d','r'),(2020,'r','d'),(2020,'l','r'),(2020,'u','r')):
        drops=[936,1662,2020,2899,3054,5754]
        additions=[put(936,L,'F5',logo),put(1662,B,'F7',book),cast(early,B),put(2869,E,'D9','l'),out(5420,L)]
        req=plan(q,drop=drops,add=additions)
        b=cp.node(req['actions'])
        tick=b.hostile.coroutines
        flags=set()
        used=[]

        def follow():
            tick()
            f=b.frame
            if not 2700<=f<=3300 or b.life<=0 or B not in b.operators or 'book' in flags:
                return
            locked=next((impact for impact,src,point,_,_ in b.hostile.shells if src.id==FIRST_GUN and point==(5,6)),None)
            clear=FIRST_GUN in b.enemies and FIRST_GUN not in b.live
            if locked and locked-f<=5 or (clear and f>=3020) or f==3250:
                item=out(f,B)
                b.actions[f].append(item)
                flags.add('book')
                used.append(item)
        b.hostile.coroutines=follow
        d=b.run()
        deaths=[(e['frame'],e['operator_id'].split('_')[-1]) for e in d['events'] if e['kind']=='operator_defeated' and e['frame']<5500]
        kills={e['target']:e['frame'] for e in d['events'] if e['kind']=='enemy_killed'}
        leak=next(((e['target'],round(e['hp'])) for e in d['events'] if e['kind']=='enemy_escaped'),None)
        print(seed,early,book,logo,d['kills'],d['through_frame'],kills.get(FIRST_GUN),kills.get(SPONSOR),leak,deaths,used,flush=True)
        if d['kills']>59:
            pa=[a for f,rows in b.actions.items() if f>d['through_frame'] for a in rows]
            ver=plan(req,drop=[a['frame'] for a in req['actions']],add=same_inputs(d)+pa)
            assert run_caster_stage(tables,ver)==d
            (here/f'protected-front-{seed}-{terrain}-{early}-{book}-{logo}.json').write_text(json.dumps({'request':ver,'result':d}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm
    warm()
    for seed,terrain in CASES:
        if len(sys.argv)==1 or str(seed) in sys.argv[1:]:
            play(seed,terrain)
