"""Trace the seven southern-A1 losses that had already cleared the central cannon."""
import json
from collections import Counter

from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import E, M, T, W, here
from protected_central_lethal import KeepBoth
from replay_southern_policy import SOUTH, WING


def play(job):
    name,mode,battle,terrain=job
    row=evaluate(job,KeepBoth('early-lethal'))
    file=here/f'logos-response-{name}-{battle}-{terrain}.json'
    data=json.loads(file.read_bytes())
    events=data['result']['events']
    sources={}
    for target in (*sorted(WING),SOUTH):
        damage=Counter()
        for e in events:
            if e.get('target')==target and e.get('damage'):
                damage[e.get('operator_id',e['kind'])]+=e['damage']
        sources[target]={key:round(hp) for key,hp in damage.items()}
    row['wing_damage']=sources
    row['late_deaths']=[(e['frame'],e['operator_id'],events[i-1].get('source'))
                        for i,e in enumerate(events) if e['kind']=='operator_defeated'
                        and e['frame']>=8200 and e['operator_id'] in (M,T,E,W)]
    row['wolf_lock']=[(e['frame'],e.get('wolf'),e['target']) for e in events if
                      e['kind']=='wolf_attachment' and e['frame']>=9030]
    row['eyja_attacks']=[(e['frame'],len(e['eligible']),len(e['targets']),sorted(WING.intersection(e['eligible'])),sorted(WING.intersection(e['targets']))) for e in events if e['kind']=='volcano_attack']
    row['fire']=[e['frame'] for e in events if e['kind']=='volcano_mode']
    return row


if __name__=='__main__':
    p=here/'protected-central-lethal-282741-sample.jsonl'
    final=[r for r in map(json.loads,p.read_text().splitlines()) if r['i']=='early-lethal' and not r['win']
           and r['hp'].get('cannon-gate-9250',[1])[0]==0]
    jobs=[('wing-diagnosis','probe',r['battle'],r['map']) for r in final]
    run_rows(here/'wing-diagnosis.jsonl',play,jobs,3)
