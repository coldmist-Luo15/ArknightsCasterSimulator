"""Independently rerun the locally delivered fixed axis using both fresh seeds."""
import json
import sys

from experiment_rows import run_rows
from observed_timeline import here,run_caster_stage,tables,valid_win
from tools.run_caster_seeds import trial_seeds


PATH=here/'deploy-protection-clear-1407735752'/'request.json'


def play(job):
    name,_,seed,terrain=job
    q=json.loads(PATH.read_bytes())
    q.update(battle_random_seed=seed,map_random_seed=terrain)
    d=run_caster_stage(tables,q)
    leak=next(((e['target'],round(e['hp'])) for e in d['events'] if e['kind']=='enemy_escaped'),None)
    w=valid_win(d)
    if w:
        (here/f'protected-fixed-win-{seed}-{terrain}.json').write_text(json.dumps({'request':q,'result':d}),encoding='utf8')
    return dict(i=name,battle=seed,map=terrain,kills=d['kills'],stop=d['stop'],frame=d['through_frame'],win=w,leak=leak)


if __name__=='__main__':
    tag,count=map(int,sys.argv[1:3])
    run_rows(here/f'protected-fixed-{tag}.jsonl',play,[('fixed','sample',s,t) for s,t in trial_seeds(count,tag)],4)
