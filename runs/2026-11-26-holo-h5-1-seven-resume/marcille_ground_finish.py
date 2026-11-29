"""Keep the two right-side casters around for the four closing targets."""
import json
import sys
from math import hypot
from time import perf_counter

from checkpoint import Checkpoint
from observed_timeline import B, E, L, M, S, T, W, cast, here, price, ready, run_caster_stage, same_inputs,tables,valid_win
from study import out, plan, put


PROOF='logos-response-intercept-late-1557471014-612883695.json'
SOUTH='w0-f11-a6-n0'
NORTH='w0-f11-a7-n0'
GROUPS={'w0-f13-a1-n0','w0-f13-a3-n0','w0-f13-a4-n0'}
TILES=(('C6','r'),('F5','r'),('F7','r'),('E5','r'),('C6','l'),('F7','l'),('E5','l'))


def plans(q,mode):
    if mode=='ground':
        for frame in (9431,9495,9610,9750,9880,9990,10043,10055,10175,10312):
            for tile,face in TILES:
                yield f'{tile}-{face}-{frame}',plan(q,drop=[9443], add=[put(frame,L,tile,face)])
    elif mode=='skills':
        for f in (9230,9310,9410,9500,9530,9566,9610,9700,9800):
            for placement in ([], [put(10043,L,'C6','r')], [put(10043,L,'F7','r')]):
                yield f'truth-{f}-{placement[0]["row"] if placement else "hold"}',plan(q,drop=[9443,9550],add=[cast(f,T)]+placement)
    elif mode=='coupled':
        for f in (9520,9530,9535,9540,9545,9550,9555,9560,9565,9570,9580,9590,9600,9615,9630,9670):
            for l in (9440,9443,9444):
                yield f'truth-{f}-c6-{l}',plan(q,drop=[9443,9550],add=[put(l,L,'C6','r'),cast(f,T)])
        for m in (8615,8627,8640,8650,8654,8658,8664,8670,8675,8680,8688,8695,8701,8712):
            yield f'mostima-{m}',plan(q,drop=[8656],add=[cast(m,M)])
        for w in (9001,9010,9016,9021,9026,9036,9041,9046,9051,9066,9081):
            yield f'wolf-{w}',plan(q,drop=[9031],add=[cast(w,W)])
    elif mode=='book':
        for f in (8570,8590,8605,8620,8635,8640,8645,8650,8655,8660,8665,8675,8680,8685):
            yield f'book-full-{f}',plan(q,drop=[8669,8698],add=[cast(f,B)])
        for press in (8740,8780,8820,8860,8900,8940,8980,9020,9050,9070,9085,9105):
            yield f'book-cut-{press}',plan(q,drop=[8698],add=[cast(press,B)])
        for f in (8560,8580,8600,8615,8625,8630,8633,8641,8645,8650,8660,8670,8680,8690):
            yield f'snow-skill-{f}',plan(q,drop=[8637],add=[cast(f,S)])
        for f in (8635,8650,8660,8670,8680,8690,8697,8700,8704,8713,8720,8730,8740):
            yield f'eye-skill-{f}',plan(q,drop=[8708],add=[cast(f,E)])
    elif mode=='closer':
        for w in (9001,9015,9021,9031,9037,9044,9050,9058,9066,9077,9088,9099,9115,9140,9180,9230):
            for t in (9525,9550,9570,9600,9640,9690):
                yield f'bridge-wolf-{w}-truth-{t}',plan(q,drop=[9031,9550],add=[cast(w,W),cast(t,T)])
    elif mode=='closest':
        for f in (8570,8590,8610,8625,8635,8645,8655,8670,8680):
            yield f'bridge-book-{f}',plan(q,drop=[8669,8698],add=[cast(f,B)])
        for f in (8630,8645,8660,8675,8690,8700,8720,8740,8760,8780):
            yield f'bridge-volcano-{f}',plan(q,drop=[8708],add=[cast(f,E)])
        for f in (8605,8620,8635,8650,8660,8670,8680,8695,8715,8735):
            yield f'bridge-mostima-{f}',plan(q,drop=[8656],add=[cast(f,M)])
    elif mode=='logos-early':
        for leave in (4845,4950,5100,5260,5380,5440,5485,5535,5600,5660):
            yield f'logos-out-{leave}',plan(q,drop=[5754],add=[out(leave,L)])
    elif mode=='logos-redeploy':
        for f in (8710,8770,8830,8890,8950,9015,9054,9070,9090,9120,9140,9170,9190,9210,9230,9250,9270,9290,9315,9340,9365,9390,9415,9430):
            for tile,face in (('C6','r'),('E5','r'),('F5','r'),('F7','r')):
                yield f'early-{tile}-{f}',plan(q,drop=[9443],add=[put(f,L,tile,face)])
    elif mode=='truth-south':
        late=[a['frame'] for a in q['actions'] if a['frame']>=9300 and (a['operator_id'] in (L,T) or a['operator_id']==M and a.get('kind')=='withdraw')]
        for t in (9150,9200,9240,9280,9310,9340,9360,9380,9400,9420,9430,9440,9460,9480):
            move=plan(q,drop=late,add=[cast(t,T),out(9576,M),put(9576,L,'E9','u')])
            yield f'truth-cover-east-{t}',move
            if t in (9240,9310,9360,9380,9400,9420,9440):
                yield f'truth-cover-hold-{t}',plan(q,drop=late,add=[cast(t,T),put(9700,L,'C6','r')])
    elif mode=='last-two':
        logos=[a['frame'] for a in q['actions'] if a['operator_id']==L and a.get('kind')=='skill' and a['frame']>=9576]
        for t in (9480,9500,9515,9530,9540,9555,9560,9565,9575,9585,9600,9610,9620,9640,9660,9680,9700,9740,9780,9820):
            yield f'last-truth-{t}',plan(q,drop=[9550],add=[cast(t,T)])
        for face in ('u','l','r','d'):
            for f in (9576,9590,9620,9650,9680):
                yield f'last-logo-{face}-{f}',plan(q,drop=[9576]+logos,add=[out(f,M),put(f,L,'E9',face)])
        for f in (9455,9510,9555,9576,9630,9710,9800):
            for tile in ('F7','E5','C6'):
                yield f'last-hold-{tile}-{f}',plan(q,drop=[9576]+logos,add=[put(f,L,tile,'r')])
    elif mode=='last-pair':
        for w in (9001,9007,9013,9019,9024,9028,9029,9030,9032,9033,9034,9036,9040,9045,9055,9070,9085,9100,9125,9150):
            yield f'last-wolf-{w}',plan(q,drop=[9031],add=[cast(w,W)])
        snow_frame=next(a['frame'] for a in q['actions'] if a['operator_id']==S and a.get('kind')=='skill' and 8600<=a['frame']<=8800)
        eye_frame=next(a['frame'] for a in q['actions'] if a['operator_id']==E and a.get('kind')=='skill' and 8600<=a['frame']<=9000)
        for op,original,frames in ((S,snow_frame,(8620,8625,8630,8632,8634,8635,8636,8637,8638,8639,8641,8644,8647,8652,8660)),
                                  (M,8656,(8625,8645,8650,8653,8655,8657,8659,8661,8664,8670,8680)),
                                  (E,eye_frame,tuple(eye_frame+offset for offset in (1,4,9,15,25,45)))):
            for f in frames:
                yield f'last-{op.split("_")[-1]}-{f}',plan(q,drop=[original],add=[cast(f,op)])
    else:
        yield 'trace', q


def run(q,mode):
    cp=Checkpoint(q, {'skills':9220,'ground':9410,'coupled':8600,'book':8540,'trace':8520,'closer':8999,'closest':8540,
                      'logos-early':4800,'logos-redeploy':8700,'last-two':9450,'last-pair':8610,'truth-south':9100}[mode])
    assert cp.playable
    for name,c in plans(q,mode):
        start=perf_counter()
        b=cp.node(c['actions'])
        tick=b.hostile.coroutines
        pressed=set()

        def finish():
            tick()
            f=b.frame
            if b.life<=0:
                return
            if mode=='trace' and f in (8625,8630,8637,9015,9055,9170,9250,9410,9430,9443,9520,9600,9850,10043,10130,10153,10400,10750,10900,11000):
                print(f,b.dp,[(k,a.row,a.col,round(a.hp/2**32)) for k,a in b.operators.items()],flush=True)
                print(' targets',[(e.id,round(e.row,2),round(e.col,2),round(e.hp/2**32)) for e in b.live.values() if not e.cursor.hidden],flush=True)
                return
            if mode=='trace' or f<(8800 if mode=='logos-redeploy' else 9450):
                return
            actor=b.operators.get(L)
            if actor and L not in pressed and ready(actor,f):
                targets=b.targets(actor,actor.handler.skill_cells)
                if targets and (targets[0].id in GROUPS | {NORTH,SOUTH} or f<10400):
                    pressed.add(L)
                    b.actions[f].append(cast(f,L))
            actor=b.operators.get(W)
            if f>=10500 and actor and W not in pressed and ready(actor,f):
                pressed.add(W)
                b.actions[f].append(cast(f,W))
        b.hostile.coroutines=finish
        result=b.run()
        if mode!='trace' or result['kills']>=57:
            remain={e:round(d['hp']) for e,d in result['remaining'].items()}
            leak=[(e['target'],round(e['hp'])) for e in result['events'] if e['kind']=='enemy_escaped']
            losses=[(e['frame'],e['operator_id'].split('_')[-1]) for e in result['events'] if e['kind']=='operator_defeated' and e['frame']>=9443]
            print(name,result['kills'],result['through_frame'],leak,remain,losses,round(perf_counter()-start,3),flush=True)
            if mode=='truth-south':
                check=[(e['frame'],e['kind'],e.get('target'),e.get('reason')) for e in result['events'] if 9120<=e['frame']<=9760 and (
                    e.get('operator_id')==T and e['kind'] in ('skill_pressed','skill_rejected') or e.get('source')==SOUTH and e['kind']=='artillery_mark'
                    or e.get('target')==SOUTH and e['kind']=='mantra_attack_interrupted')]
                print('  truth',check,flush=True)
        if result['kills']>(63 if mode in ('last-two','last-pair') and q['battle_random_seed']==1407735752 else 62 if mode in ('last-two','last-pair') else 60) or valid_win(result):
            pending=[a for f,rows in b.actions.items() if f>result['through_frame'] for a in rows]
            checked=plan(c,drop=[a['frame'] for a in c['actions']],add=same_inputs(result)+pending)
            assert run_caster_stage(tables,checked)==result
            suffix=f'-{q["battle_random_seed"]}' if mode=='truth-south' else ''
            (here/f'marcille-finish-{name}{suffix}.json').write_text(json.dumps({'request':checked,'result':result}),encoding='utf8')


if __name__=='__main__':
    from pinned_inputs import warm

    warm()
    mode=sys.argv[1]
    path=sys.argv[2] if len(sys.argv)>2 else PROOF
    q=json.loads((here/path).read_bytes())['request']
    run(q,mode)
