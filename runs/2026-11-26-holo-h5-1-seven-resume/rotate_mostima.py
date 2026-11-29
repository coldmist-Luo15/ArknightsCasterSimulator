"""Finish the first A1 wave on Mostima's southern tile, then free D9 for Mantra."""
import sys
from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import L,M,T,W,cast,here,out,price,put,ready
from replay_southern_policy import Tail
from study import plan

LASERS={f"w0-f{g}-a0-n{i}" for g in (5,6) for i in range(3)}


class Rotation(Tail):
    def __init__(self,mode):
        super().__init__("tail-save")
        self.mode=mode
        self.done=set()

    def prepare(self,q):
        return plan(q,drop=[3296,6642,8656,9031,9576],add=[put(3296,M,"D9","l"),put(9576,L,"E9","u")])

    def __call__(self,b,act,stats):
        f=b.frame
        def done(label,a):
            self.done.add(label)
            act(a)
        m=b.operators.get(M)
        if m and 5790<=f<=6960 and "m_left" not in self.done:
            wave_missing=any(u.id in LASERS for u in b.live.values())
            if (self.mode=="rotate-quick" and not wave_missing and f>=5970 or f>=6960):
                done("m_left",out(f,M))
        w=b.operators.get(W)
        if w and ready(w,f):
            if f>=6642 and f<=7050 and "middle" not in self.done:
                done("middle",cast(f,W))
            elif f>=9015 and f<=9730 and "late" not in self.done:
                if any(e.id.startswith(("w0-f11-","w0-f12-")) and not e.cursor.hidden for e in b.live.values()):
                    done("late",cast(f,W))
        if "m_left" in self.done and "m_return" not in self.done and 9700<=f<=11280 and not m and b.ready_at[M]<=f and b.dp>=price(b,M):
            for r,c,tile in ((5,6,"F7"),(4,4,"E5"),(5,4,"F5")):
                if (r,c) not in b.occupied():
                    done("m_return",put(f,M,tile,"r"))
                    break
        if m and "m_return" in self.done and ready(m,f) and "final_clock" not in self.done:
            if b.targets(m,m.handler.ranges[True]):
                done("final_clock",cast(f,M))
        return super().__call__(b,act,stats)


def play(job):
    return evaluate(job,Rotation(job[0]))


if __name__=="__main__":
    pairs=[(628155088,196929602),(499045565,1816409424),(1257960646,842931806),(1601499280,1104354708)]
    run_rows(here/f"rotate-mostima-{sys.argv[1]}.jsonl",play,[(name,"probe",a,b) for a,b in pairs for name in sys.argv[2:]],3)
