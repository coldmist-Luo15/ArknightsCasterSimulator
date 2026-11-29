"""Compare complete H5-1 battles on paired random inputs. Write each result as it finishes."""
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import product
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from tools.run_caster_seeds import trial_seeds

def solve(job):
    from study import tables, load, run_caster_stage
    name, (battle, map_seed) = job
    q = load(name)
    q.pop('end_frame', None)
    q.update(battle_random_seed=battle, map_random_seed=map_seed)
    tables.begin_scene()
    d = run_caster_stage(tables, q)
    assert d['score'] == 22 and d['squad_size'] == 7
    events = d['events']
    out = dict(route=name, battle=battle, map=map_seed, stop=d['stop'], unresolved=d['combat_unresolved'],
               f=d['through_frame'], k=d['kills'], life=d['remaining_life'], spawned=d['spawned'],
               total=d['scheduled'], 
               leaks=[(e['target'],round(e['hp'])) for e in events if e['kind']=='enemy_escaped'],
               drop=next((e['frame'] for e in events if e['kind']=='token_gained'),None),
               failures=[(e['frame'],e.get('operator_id'),e['kind'],e.get('reason')) for e in events if e['kind'].endswith('_rejected')])
    if d['stop']=='stage_victory_projected' and not d['combat_unresolved']:
        (here / f'clear-{name}-{battle}-{map_seed}.json').write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
    return out

if __name__=='__main__':
    from pinned_inputs import warm
    batch, count, workers, *names=sys.argv[1:]
    target=here/f'pairs-{batch}.jsonl'
    completed=set()
    if target.exists():
        for line in target.read_text(encoding='utf8').splitlines():
            record=json.loads(line)
            completed.add((record['route'],(record['battle'],record['map'])))
    pairs=list(trial_seeds(int(count),int(batch)))
    jobs=[(name, pair) for pair, name in product(pairs,names) if (name,pair) not in completed]
    with ProcessPoolExecutor(int(workers), initializer=warm) as pool, target.open('a',encoding='utf8',buffering=1) as save:
        futures={pool.submit(solve,j):j for j in jobs}
        for future in as_completed(futures):
            result=future.result()
            print(json.dumps(result,ensure_ascii=False),file=save)
            if result['stop']=='stage_victory_projected' or result['f']>=8000:
                print(result['route'],result['battle'],result['map'],result['stop'],result['f'],result['k'],result['leaks'],flush=True)
    print(f'完成 {len(jobs)} 局',flush=True)
