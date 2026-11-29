"""Check whether interrupting only the early lethal cannon shot generalizes."""
from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import M,T,cast,here,ready
from protected_delayed_eligibility import DelayedEligibility
from replay_southern_policy import MID
from tools.run_caster_seeds import trial_seeds


class KeepBoth(DelayedEligibility):
    def __init__(self,mode):
        super().__init__('mature-windup')
        self.enabled=mode=='early-lethal'
        self.used=False

    def __call__(self,b,act,stats):
        f=b.frame
        if f in (8210,8400,8800,9250):
            gun=b.live.get(MID)
            stats[f'cannon-gate-{f}']=[round(gun.hp/2**32) if gun else 0,M in b.operators,T in b.operators]
        if self.enabled and not self.used and 7980<=f<=8360:
            gun=b.live.get(MID)
            clock=b.hostile.states.get(MID)
            m=b.operators.get(M)
            t=b.operators.get(T)
            if (gun and clock and m and t and clock.release and 1<=clock.release-f<=10
                    and any(a.uid in (T,M) for a in clock.targets)
                    and t.handler.active and (m.row,m.col) in t.handler.wide and MID in t.handler.members
                    and t.handler.grants < int(t.handler.board['max_trigger_cnt'])
                    and ready(m,f) and not b.mantra.can_interrupt(gun)):
                self.used=True
                b.actions[8656]=[a for a in b.actions[8656] if a['operator_id']!=M]
                act(cast(f,M))
                stats['early-lethal']=[f,clock.release,round(gun.hp/2**32)]
        return super().__call__(b,act,stats)


def play(job):
    return evaluate(job,KeepBoth(job[0]))


if __name__=='__main__':
    seeds=list(trial_seeds(48,282741))
    jobs=[(m,'sample',a,b) for a,b in seeds for m in ('aim-only','early-lethal')]
    run_rows(here/'protected-central-lethal-282741-sample.jsonl',play,jobs,4)
