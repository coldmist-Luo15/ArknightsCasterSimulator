"""Reserve a later paralysis grant when the second wave exposes only one wolf on the cannon."""
import sys
from math import hypot

from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import B,E,M,T,W,cast,here,price,put
from protected_bait import CORE_PROBE
from protected_central_guard import CentralGuard
from replay_southern_policy import MID
from tools.run_caster_seeds import trial_seeds


CASES=(*CORE_PROBE,(1599982897,2110473975),(190896138,2002206111),(958232254,7021251),(1899906739,1061351616))


class CannonRelay(CentralGuard):
    def __init__(self,name):
        super().__init__('threat-guard-aim' if name.endswith('-aim') else 'threat-guard')
        self.variant=name
        self.checkpoint_frame=2590 if name.endswith('-aim') else 7400
        self.relay=False
        self.eyja=False
        self.mana=False

    @staticmethod
    def discard(b,frame,uid):
        b.actions[frame]=[a for a in b.actions[frame] if a['operator_id']!=uid]

    def __call__(self,b,act,stats):
        f=b.frame
        if f==7479:
            wolf=b.operators.get(W)
            truth=b.operators.get(T)
            gun=b.live.get(MID)
            self.relay=bool(wolf and truth and gun and not gun.cursor.hidden
                            and sum(unit['mode']=='attached' and unit['target']==MID for unit in wolf.handler.units)<2)
            if self.relay:
                if self.variant.startswith('relayed'):
                    self.discard(b,7480,T)
                    act(cast(7530,T))
                if '-book' in self.variant:
                    self.discard(b,8271,B)
                    act(cast(8245,B))
        if self.relay and not self.eyja and 'early-eye' in self.variant and 8290<=f<8473:
            gun=b.live.get(MID)
            mostima=b.operators.get(M)
            truth=b.operators.get(T)
            a2=b.live.get('w0-f9-a7-n0')
            relevant=(gun and not gun.cursor.hidden and gun.col>=7.3 and hypot(gun.row-2,gun.col-5)>2.44)
            approach=not a2 or hypot(a2.row-2,a2.col-5)>2.46
            if relevant and approach and mostima and truth and (2,5) not in b.occupied() and b.dp>=price(b,E) and b.ready_at[E]<=f:
                self.discard(b,8473,E)
                act(put(f,E,'C6','l'))
                self.eyja=True
        return super().__call__(b,act,stats)


def play(job):
    return evaluate(job,CannonRelay(job[0]))


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='sample':
        pairs=list(trial_seeds(80,282721))
    else:
        pairs=CASES[:4]+(CASES[6],CASES[7],CASES[8],CASES[9],CASES[11])
    run_rows(here/f'protected-cannon-relay-{mode}.jsonl',play,[(name,mode,s,t) for s,t in pairs for name in sys.argv[2:]],4)
