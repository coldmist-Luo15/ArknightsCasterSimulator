"""Use Aphris to open the cannon lane and Marcille to cover the late A2 pair."""
import json
import sys

from checkpoint import Checkpoint
from experiment_rows import run_rows
from observed_timeline import B,E,L,S,T,W,cast,here,price,ready,run_caster_stage,same_inputs,tables,valid_win
from study import out,plan,put


SOURCE='aphris-tail-two-cover-9001.json'
PAIRS=((1787257439,1190258882),(628155088,196929602),(1557471014,612883695),(1407735752,1982040983),
       (917981655,1482109289),(588925228,398117685))
FIRST='w0-f0-a9-n0'
MID='w0-f9-a1-n0'
A2={'w0-f12-a0-n0','w0-f12-a1-n0'}


def play(job):
    key,_,s,t=job
    face,early,late=key.split('-')
    early,late=int(early),int(late)
    source=json.loads((here/SOURCE).read_bytes())['request']
    remove=[a['frame'] for a in source['actions'] if a['operator_id']==T]
    q=plan(source,drop=remove,squad={T:{'operator_id':B,'skill':3,'module':'Y'}})
    q.update(battle_random_seed=s,map_random_seed=t)
    cp=Checkpoint(q,1920)
    b=cp.node(q['actions'])
    tick=b.hostile.coroutines
    tags=set()
    used=[]

    def act(label,a):
        tags.add(label)
        used.append(a)
        b.actions[a['frame']].append(a)

    def turn():
        tick()
        f=b.frame
        if b.life<=0:
            return
        book=b.operators.get(B)
        if 1938<=f<=2070 and 'put' not in tags and b.dp>=price(b,B):
            act('put',put(f,B,'E5',face))
        if book and f>=early and f<2675 and 'opening' not in tags and ready(book,f):
            cover={e.id for e in b.targets(book,book.handler.blast)}
            if cover and (FIRST in cover or len(cover)>=2 or f>=early+58):
                act('opening',cast(f,B))
                act('short',cast(f+122,B))
        if book and f>=2700 and f<3260 and 'cannon' not in tags and ready(book,f):
            if FIRST in {e.id for e in b.targets(book,book.handler.blast)}:
                act('cannon',cast(f,B))
                act('cut',cast(f+105,B))
        if book and f>=3030 and f<3280 and 'out' not in tags:
            if not book.handler.chant or f==3279:
                act('out',out(f,B))
        if 6900<=f<=7350 and 'return' not in tags and not book and b.ready_at[B]<=f and b.dp>=price(b,B) and (5,6) not in b.occupied():
            act('return',put(f,B,'F7','l'))
        if book and 7660<=f<=8150 and 'middle' not in tags and ready(book,f):
            if MID in {e.id for e in b.targets(book,book.handler.blast)}:
                act('middle',cast(f,B))
                act('mid-stop',cast(f+135,B))
        if book and late<=f<=8750 and 'late' not in tags and ready(book,f):
            act('late',cast(f,B))
        if f>=11250 and 'wolf' not in tags and W in b.operators and ready(b.operators[W],f) and b.live:
            act('wolf',cast(f,W))

    b.hostile.coroutines=turn
    r=b.run()
    killed={e['target']:e['frame'] for e in r['events'] if e['kind']=='enemy_killed'}
    row=dict(i=key,battle=s,map=t,kills=r['kills'],frame=r['through_frame'],gun=killed.get(FIRST),sponsor=killed.get('w0-f4-a0-n0'),
             a2={k:killed.get(k) for k in sorted(A2)},leak=next(((e['target'],round(e['hp'])) for e in r['events'] if e['kind']=='enemy_escaped'),None))
    if r['kills']>=59 or valid_win(r):
        pending=[a for f,case in b.actions.items() if f>r['through_frame'] for a in case]
        checked=plan(q,drop=[a['frame'] for a in q['actions']],add=same_inputs(r)+pending)
        assert run_caster_stage(tables,checked)==r
        (here/f'aphris-marcille-{key}-{s}-{t}.json').write_text(json.dumps({'request':checked,'result':r}),encoding='utf8')
    return row


if __name__=='__main__':
    options=(('r',2150,8160),('r',2280,8240),('r',2410,8320),('l',2150,8160),('l',2280,8240),('l',2410,8320))
    run_rows(here/'aphris-marcille-pair-probe.jsonl',play,[(f'{d}-{f}-{g}','probe',s,t) for d,f,g in options for s,t in PAIRS],4)
