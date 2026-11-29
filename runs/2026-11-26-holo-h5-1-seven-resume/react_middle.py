"""Trigger an ally's charged skill on the visible central gun's attack animation."""
from math import floor
from rolling import *
from experiment_rows import run_rows

middle = 'w0-f9-a1-n0'
cache = OrderedDict()


def react(b, setting):
    mode, check, deployment, facing, mantra_at = setting
    moved = []
    if deployment:
        old = b.actions[8473]
        original = next(a for a in old if a['operator_id'] == E)
        old.remove(original)
        b.actions[deployment].append(put(deployment, E, 'C6', facing))
    if mantra_at and mantra_at != 7480:
        base_cast = next(a for a in b.actions[7480] if a['operator_id'] == T)
        b.actions[7480].remove(base_cast)
        b.actions[mantra_at].append(cast(mantra_at, T))
    if mode == 'none':
        return moved
    clock = b.hostile.coroutines
    used = set()

    def watch():
        clock()
        f = b.frame
        if f < 7300 or f > 8890:
            return
        gun = b.live.get(middle)
        mantra = b.mantra
        if not gun or not mantra or not mantra.active or mantra.grants >= 3:
            return
        cell = (floor(gun.row + .5), floor(gun.col + .5))
        if cell not in mantra.wide or gun.cursor.hidden:
            return
        c = b.hostile.states.get(middle)
        if check != 'on_entry':
            if c is None or c.release is None:
                return
            wait = b.hostile.profiles[gun.key]['wait']
            if f != c.release - wait + 4:
                return
            if check == 'unprotected' and mantra.can_interrupt(gun):
                return
        elif f % 6 or mantra.can_interrupt(gun):
            return
        for uid in mode.split(','):
            actor = b.operators.get(uid)
            if uid in used or not actor or (actor.row,actor.col) not in mantra.wide:
                continue
            if ready(actor, f):
                action = cast(f,uid)
                b.actions[f].append(action)
                used.add(uid)
                moved.append(action)
                break
    b.hostile.coroutines = watch
    return moved


def play(job):
    i, p, war, nav = job
    if (war,nav) not in cache:
        q = load('nov27-bait-clear-tail')
        q.update(battle_random_seed=war,map_random_seed=nav)
        if len(cache) >= 4:
            cache.popitem(last=False)
        cache[war,nav] = Checkpoint(q,7190),q
    cp,q = cache[war,nav]
    moved = []
    if cp.playable:
        b = cp.node(q['actions'])
        moved = react(b,p)
        d = b.run()
    else:
        d = cp.prefix_report
    events = d['events']
    kills = {e['target']:e['frame'] for e in events if e['kind']=='enemy_killed'}
    return dict(i=i,params=p,battle=war,map=nav,k=d['kills'],f=d['through_frame'],
                stop=d['stop'],gun=kills.get(middle),moved=moved,
                marks=[e['frame'] for e in events if e['kind']=='artillery_mark' and e['source']==middle],
                east=sum(e['kind']=='operator_defeated' and e['operator_id'] in (M,T,W) and 7000<e['frame']<9500 for e in events))


if __name__ == '__main__':
    args = list(map(int,sys.argv[1:4]))
    workers,tag,limit = args
    opts=[('none','',0,'l',7480)]
    for land,face,start in [(0,'l',7480),(7670,'d',7480),(7670,'l',7480),(7820,'d',7550)]:
        for skills in [M, E+','+M, M+','+E]:
            for case in ('unprotected','windup','on_entry'):
                opts.append((skills,case,land,face,start))
    rows=[json.loads(l) for l in (here/'pairs-271330.jsonl').read_bytes().splitlines()]
    valid=[(v['battle'],v['map']) for v in rows if v['route']=='nov27-bait-clear-tail' and v['k']>=36]
    random.Random(tag).shuffle(valid)
    wins=(551317787,2086239378)
    seeds=[wins]+[s for s in valid if s!=wins][:limit]
    jobs=[(i,p,war,nav) for war,nav in seeds for i,p in enumerate(opts)]
    run_rows(here/f'react-middle-{tag}.jsonl',play,jobs,workers)
