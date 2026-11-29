"""Investigate the late damage gap from the 60-kill Aphris replay."""
import json
import sys
from time import perf_counter

from checkpoint import Checkpoint
from observed_timeline import E, J, L, M, S, T, W, cast, here, price, ready, run_caster_stage, same_inputs, tables, valid_win
from study import A, out, plan, put, relay


PROOF = "aphris-tail-two-cover-9001.json"
TAIL = {"w0-f11-a1-n0", "w0-f11-a2-n0", "w0-f11-a6-n0", "w0-f11-a7-n0", "w0-f11-a9-n0", "w0-f11-a10-n0",
        "w0-f12-a0-n0", "w0-f12-a1-n0", "w0-f13-a1-n0", "w0-f13-a4-n0"}
WATCH = {8050, 8432, 8522, 8658, 8665, 9050, 9450, 9570, 9611, 9616, 10000, 10412, 10563, 10662, 10900, 11800}


def outcomes(b):
    r = b.run()
    leak = [(e['target'], round(e['hp'])) for e in r['events'] if e['kind'] == 'enemy_escaped']
    deaths = [(e['frame'], e['operator_id']) for e in r['events'] if e['kind'] == 'operator_defeated' and e['frame'] > 8400]
    return r, leak, deaths


def trace(q):
    cp = Checkpoint(q, 8020)
    b = cp.node(q['actions'])
    tick = b.hostile.coroutines

    def observe():
        tick()
        if b.frame not in WATCH:
            return
        print('F', b.frame, 'DP', b.dp, 'ready', {u.split('_')[-1]: b.ready_at[u] for u in (A,E,L,M,S,T,W) if u not in b.operators}, flush=True)
        print('  ops', [(u.split('_')[-1], a.row, a.col, round(a.hp/2**32)) for u,a in b.operators.items()], flush=True)
        print('  foe', [(e.id[3:-3],round(e.row,2),round(e.col,2),round(e.hp/2**32)) for e in b.live.values() if e.id in TAIL and not e.cursor.hidden],flush=True)
        if b.frame in (8658,9611,10412,10662):
            for uid in sorted(TAIL & b.live.keys()):
                e = b.live[uid]
                p = b.hostile.profiles.get(e.key)
                c = b.hostile.states.get(uid)
                if p and c and not e.cursor.hidden:
                    print('  aim', uid, p['kind'], p.get('radius'), c.release, [a.key for a in c.targets],flush=True)
    b.hostile.coroutines = observe
    r=b.run()
    print('end', r['through_frame'], r['kills'],flush=True)


def build(q, mode):
    if mode == 'logos-return':
        for leave in (4640,4740,4790,4845,4910,4980,5028):
            for f,loc,head in ((8530,'F5','r'),(8540,'E5','r'),(8570,'E5','l'),(8610,'C6','r'),(8685,'F7','l')):
                yield f'return-{leave}-{loc}-{f}',plan(q,drop=[5754,10475,11869],add=[out(leave,L),put(f,L,loc,head)])
    elif mode == 'third-bend':
        for second in ('D7','C7','B7'):
            for col in (4,5,6):
                for face in ('u','d'):
                    f=8926
                    cell=f'{second[0]}{col}'
                    keep=[relay(8604,'bridge_line',second,'l'),relay(f,'a2_line',cell,face)]
                    yield f'third-bend-{second}-{cell}-{face}',plan(q,drop=[8604,9051],add=keep)
        for early in (8770,8830,8890,9020,9060):
            change=[dict(frame=early,operator_id=A,kind='relay_withdraw',relay='left_d'),relay(early,'line_left','C7','l')]
            yield f'third-bend-low-{early}',plan(q,drop=[9051],add=change)
    elif mode == 'snow-stays':
        remove=[6798,7351,7950,10474,10714]
        for f in (7440,7550,7650,7780,7880,8010,8150,8280):
            for sn in (8600,8637,8750):
                yield f'snow-{sn}-eye-{f}',plan(q,drop=remove,add=[put(f,E,'C6','l'),cast(sn,S)])
        for f in (8420,8500,8580,8637,8700,8780,8850,8940):
            yield f'snow-alone-{f}',plan(q,drop=remove,add=[cast(f,S)])
    elif mode == 'save-mostima':
        for f in (9581,9583,9585,9587,9592):
            for loc in ('C6','D9','F7','E5'):
                yield f'mostima-{f}-{loc}', plan(q,drop=[9550,10475,11869], add=[
                    out(8435,E),out(8669,T),put(f,L,loc,'r'),put(12030,T,'F7','u'),put(12111,E,'D9','l')])
    elif mode == 'preserve':
        for f in (8400, 8440, 8500, 8521):
            for loc in ('C6','D9','F7'):
                yield f'eyja-{f}-{loc}', plan(q, add=[out(f,E),put(f+3676,E,loc,'r')])
        for f in (8600, 8640, 8660, 8670):
            yield f'mantra-refund-{f}', plan(q, drop=[9550],add=[out(f,T)])
    elif mode == 'mantra':
        for loc in ('F7','C6','E5','D9','F5'):
            for direction in ('r','l','u','d'):
                if (loc,direction) != ('F7','d'):
                    yield f'mantra-{loc}-{direction}',plan(q,drop=[7020,9550],add=[put(7020,T,loc,direction)])
    else:
        for f in (8510, 8550, 8600, 8655, 8660, 8664, 8950, 9380, 9500, 9600, 9608):
            for loc,direction in (('C6','r'),('D9','l'),('F5','u'),('E5','r'),('F7','r')):
                yield f'logos-{f}-{loc}',plan(q,drop=[10475,11869],add=[put(f,L,loc,direction)])


def search(q, mode):
    cp = Checkpoint(q, {'snow-stays':6700,'mantra':6900,'third-bend':8580,'logos-return':4600}.get(mode,8300))
    assert cp.playable
    for name, candidate in build(q, mode):
        start=perf_counter()
        b=cp.node(candidate['actions'])
        tick=b.hostile.coroutines
        seen=set()

        def follow():
            tick()
            f=b.frame
            if 8000<=f<=9020 and mode=='snow-stays' and E not in seen:
                eye=b.operators.get(E)
                if eye and ready(eye,f):
                    targets={e.id for e in b.targets(eye,eye.handler.skill_cells)}
                    if 'w0-f9-a1-n0' in targets or {'w0-f12-a0-n0','w0-f12-a1-n0'}<=targets:
                        seen.add(E)
                        b.actions[f].append(cast(f,E))
            if f < (8550 if mode=='logos-return' else 9000) or b.life <= 0:
                return
            for uid in (A,E,L,M,S,T,W):
                a=b.operators.get(uid)
                if not a or uid in seen or not ready(a,f):
                    continue
                if uid == A or uid == W or uid == M:
                    continue
                if uid == L and not b.targets(a,a.handler.skill_cells):
                    continue
                if uid == E and not b.targets(a,a.handler.skill_cells):
                    continue
                if uid == T and not (f>=9300 and any(e.id in TAIL for e in b.targets(a,a.handler.wide))):
                    continue
                if uid == S and (f<10650 or f<a.handler.frozen_until or not b.targets(a,a.handler.skill)):
                    continue
                seen.add(uid)
                b.actions[f].append(cast(f,uid))
        b.hostile.coroutines=follow
        r, leak, deaths=outcomes(b)
        if r['kills']>=57 or mode in ('mantra','preserve','save-mostima','snow-stays','third-bend','logos-return'):
            shots=[(e['frame'],e['source'],e['target']) for e in r['events'] if e['kind']=='artillery_mark' and e['frame']>=9500]
            remain={u:round(e['hp']) for u,e in r['remaining'].items()} if r['kills']>=57 else {}
            print(name,r['kills'],r['through_frame'],leak,deaths,shots,remain,round(perf_counter()-start,3),flush=True)
        if r['kills'] > 60 or valid_win(r):
            pending=[a for f,row in b.actions.items() if f>r['through_frame'] for a in row]
            checked=plan(candidate,drop=[a['frame'] for a in candidate['actions']],add=same_inputs(r)+pending)
            assert run_caster_stage(tables,checked)==r
            (here/f'aphris-followthrough-{name}.json').write_text(json.dumps({'request':checked,'result':r}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm

    warm()
    q=json.loads((here/PROOF).read_bytes())['request']
    mode=sys.argv[1]
    if mode=='trace':
        trace(q)
    else:
        search(q,mode)
