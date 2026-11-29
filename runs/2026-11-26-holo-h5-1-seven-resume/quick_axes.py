"""Compare edits on one fixed H5-1 battlefield while retaining the unchanged prefix."""
import argparse
import json
from collections import OrderedDict, defaultdict
from pathlib import Path
from time import perf_counter

from checkpoint import Checkpoint
from pinned_inputs import warm
from study import B, run_caster_stage, tables
from tools.run_caster_seeds import trial_seeds


def first_affected(left, right):
    """Keep same-frame input order and Marcille's advance lookup of the next press."""
    if {k:v for k,v in left.items() if k!='actions'} != {k:v for k,v in right.items() if k!='actions'}:
        return 0
    groups=[]
    triggers=[]
    for q in (left,right):
        frames=defaultdict(list)
        buttons=set()
        for a in q['actions']:
            f=a['frame']
            if type(f) is not int or f<0 or a.get('phase','after_tick')!='after_tick':
                return 0
            frames[f].append(a)
            if a['operator_id']==B and a.get('kind') in ('skill','chant_stop'):
                buttons.add(f)
        groups.append(frames)
        pressed=sorted(buttons)
        triggers.append(dict(zip(pressed,pressed[1:]+[None])))
    a,b=groups
    changes=[f for f in a.keys() | b.keys() if a.get(f)!=b.get(f)]
    p,r=triggers
    changes.extend(f for f in p.keys() & r.keys() if p[f]!=r[f])
    return min(changes,default=None)


class AxisSession:
    def __init__(self, reference):
        self.reference=reference
        self.states=OrderedDict()
        self.reference_result=None

    def run(self,q):
        first=first_affected(self.reference,q)
        if 'end_frame' in self.reference or 'end_frame' in q or first==0:
            return run_caster_stage(tables,q),0,False
        if first is None:
            hit=self.reference_result is not None
            if not hit:self.reference_result=run_caster_stage(tables,self.reference)
            return self.reference_result,0,hit
        if self.reference_result and self.reference_result['through_frame']<first:
            return self.reference_result,self.reference_result['through_frame']+1,True
        # Adjacent frame edits usually share this boundary across requests.
        cut=first-first%120
        if not cut:return run_caster_stage(tables,q),0,False
        hit=cut in self.states
        if not hit:
            if len(self.states)>=4:self.states.popitem(last=False)
            self.states[cut]=Checkpoint(self.reference,cut)
        cp=self.states[cut]
        self.states.move_to_end(cut)
        if not cp.playable:
            self.reference_result=cp.prefix_report
            return cp.prefix_report,cp.prefix_report['through_frame']+1,hit
        if cp.prefix_report['settlement'] is not None:
            # The end-of-stage delay lives in the original run loop.
            return run_caster_stage(tables,q),0,False
        return cp.node(q['actions']).run(),cut,hit


def load_request(path):
    return json.loads(Path(path).read_bytes())


def summarize_window(rows, first):
    finished=[r for r in rows if first is None or r['f']<first]
    decided_wins=sum(r['stop']=='stage_victory_projected' for r in finished)
    reachable=len(rows)-len(finished)
    return dict(seeds=len(rows),first_affected=first,already_finished=len(finished),
                reachable=reachable,maximum_possible_wins=decided_wins+reachable)


def screen_seed(jobspec):
    """One worker keeps all edits for a seed together, even when the baseline leaks early."""
    reference, variants, seeds=jobspec
    battle,terrain=seeds
    overrides=dict(battle_random_seed=battle,map_random_seed=terrain)
    session=AxisSession(dict(reference,**overrides))
    rows=[]
    for name,variant in variants:
        result,cut,hit=session.run(dict(variant,**overrides))
        rows.append(dict(request=name,battle=battle,map=terrain,cut=cut,cached=hit,
                         kills=result['kills'],frame=result['through_frame'],stop=result['stop']))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference')
    p.add_argument('variants',nargs='*')
    p.add_argument('--interactive',action='store_true',help='Keep the same seed and snapshots across edits')
    p.add_argument('--trials',type=int,help='Screen this many paired seeds; each worker handles all edits for one seed')
    p.add_argument('--sample-seed',type=int,default=0)
    p.add_argument('--workers',type=int,default=1)
    p.add_argument('--plan-from',metavar='REFERENCE_JSONL',help='Read a matching reference batch and count which seeds can be affected; no battle simulation')
    args=p.parse_args()
    ref=load_request(args.reference)
    if args.plan_from:
        if not args.variants or args.interactive or args.trials is not None or 'end_frame' in ref:
            p.error('Supply complete reference and variant requests for a window estimate')
        route=Path(args.reference).stem.removesuffix('-request')
        rows={}
        for line in Path(args.plan_from).read_bytes().splitlines():
            if not line.strip():continue
            row=json.loads(line)
            if row.get('route')!=route or row.get('unresolved') or row['stop'] not in ('stage_defeat','stage_victory_projected'):
                continue
            key=(row['battle'],row['map'])
            if key in rows and rows[key]!=row:p.error('Conflicting reference outcomes for one seed pair')
            rows[key]=row
        if not rows:p.error('No completed rows for this reference route')
        for path in args.variants:
            variant=load_request(path)
            if 'end_frame' in variant:p.error('Variant must run until settlement')
            print(json.dumps(dict(request=path,**summarize_window(rows.values(),first_affected(ref,variant)))),flush=True)
        raise SystemExit
    if args.trials is not None:
        if not args.variants or args.interactive or min(args.trials,args.workers)<1:
            p.error('Supply variant files and positive trials/workers for batch screening')
        from concurrent.futures import ProcessPoolExecutor
        variants=[(path,load_request(path)) for path in args.variants]
        jobs=((ref,variants,k) for k in trial_seeds(args.trials,args.sample_seed))
        with ProcessPoolExecutor(args.workers,initializer=warm) as pool:
            for rows in pool.map(screen_seed,jobs):
                for row in rows:print(json.dumps(row),flush=True)
        raise SystemExit
    warm()
    session=AxisSession(ref)

    def compare(path):
        start=perf_counter()
        result,cut,hit=session.run(load_request(path))
        print(json.dumps(dict(request=path,seconds=round(perf_counter()-start,3),cut=cut,cached=hit,
                              kills=result['kills'],frame=result['through_frame'],stop=result['stop'])),flush=True)

    for path in args.variants:compare(path)
    if args.interactive:
        import sys
        for line in sys.stdin:
            if line.strip():compare(line.strip())
