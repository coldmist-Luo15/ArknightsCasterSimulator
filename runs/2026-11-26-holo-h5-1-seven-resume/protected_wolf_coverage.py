"""Give Marcille a direct cannon lane after the wolves pick their targets."""
import sys

from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import B,E,M,T,W,cast,here,put
from protected_bait import CORE_PROBE
from protected_central_guard import CentralGuard
from study import plan
from tools.run_caster_seeds import trial_seeds


CASES=(*CORE_PROBE,(1599982897,2110473975),(190896138,2002206111),
       (1899906739,1061351616),(1346529002,724658462))


class WolfCoverage(CentralGuard):
    def __init__(self,name):
        super().__init__('threat-guard-aim' if 'aim' in name else 'threat-guard')
        self.variant=name
        self.checkpoint_frame=2590 if 'aim' in name else 6400

    def prepare(self,q):
        q=super().prepare(q)
        additions=[]
        removals=[]
        if self.variant.startswith('down'):
            additions.append(put(6426,B,'F7','d'))
            removals.append(6426)
        if '-early' in self.variant:
            removals.extend((7305,7461))
            additions.extend((cast(6830,B),cast(6920,B)))
        if '-hand' in self.variant:
            removals.append(8271)
            additions.append(cast(8245,B))
        if '-decoy' in self.variant:
            additions.extend((cast(6799,B),cast(6897,B)))
        if '-short' in self.variant:
            removals.extend((7305,7461))
            additions.extend((cast(7305,B),cast(7403,B)))
        return plan(q,drop=removals,add=additions)


def play(job):
    return evaluate(job,WolfCoverage(job[0]))


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='sample':
        pairs=list(trial_seeds(72,282690))
    elif mode=='targeted':
        pairs=(CASES[0],CASES[1],CASES[2],CASES[4],CASES[6],CASES[7])
    else:
        pairs=CASES
    run_rows(here/f'protected-wolf-coverage-{mode}.jsonl',play,[(name,mode,s,t) for s,t in pairs for name in sys.argv[2:]],4)
