"""Move the first wolves forward in time, then leave Mantra on D9 for both waves."""
import sys
from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import B,E,L,M,T,W,FIRST_GUN,SPONSOR,cast,here,out,price,put,ready
from replay_southern_policy import Tail
from study import plan


class WolfFirst(Tail):
    def __init__(self, name):
        super().__init__("budget-screen")
        self.layout=name
        self.used=set()

    def prepare(self,q):
        return plan(q,drop=[1938,2219,2700,3152,3404,6642,7020,9031],
                    add=[put(1938,W,"E5","r"),put(3152,T,"D9","l")])

    def __call__(self,b,act,stats):
        f=b.frame
        wolf=b.operators.get(W)
        def do(label,action):
            self.used.add(label)
            act(action)
        if 2180<=f<=2810 and wolf and "early_wolves" not in self.used and ready(wolf,f):
            gun=b.live.get(FIRST_GUN)
            if gun and (f>=2360 or gun.hp>=76000*2**32):
                do("early_wolves",cast(f,W))
        if 3045<=f<=3260 and wolf and "left" not in self.used:
            if FIRST_GUN not in b.live or f==3260:
                do("left",out(f,W))
        a=b.operators.get(T)
        if 3380<=f<=4530 and a and ready(a,f) and "mantra_early" not in self.used:
            opposing=b.targets(a,a.handler.wide)
            if any(u.id==SPONSOR or u.id.startswith(("w0-f3-","w0-f5-")) for u in opposing):
                do("mantra_early",cast(f,T))
        if 6420<=f<=7310 and W not in b.operators and "returned" not in self.used:
            if b.ready_at[W]<=f and b.dp>=price(b,W) and (5,10) not in b.occupied():
                do("returned",put(f,W,"F11","l"))
        if not wolf or "returned" not in self.used or not ready(wolf,f):
            return super().__call__(b,act,stats)
        delay="bank" in self.layout
        if 7000<=f<=7880 and not delay and "middle_wolves" not in self.used:
            if any(e.id.startswith(("w0-f9-","w0-f11-")) and not e.cursor.hidden for e in b.live.values()):
                do("middle_wolves",cast(f,W))
        if 9020<=f<=9800 and "end_wolves" not in self.used:
            do("end_wolves",cast(f,W))
        return super().__call__(b,act,stats)


def play(job):
    return evaluate(job,WolfFirst(job[0]))


if __name__=="__main__":
    tag=sys.argv[1]
    pairs=[(588925228,398117685),(1935015943,1434738493),(628155088,196929602),(1257960646,842931806),
           (499045565,1816409424),(1727549616,1664913877)]
    run_rows(here/f"wolf-first-{tag}.jsonl",play,[(n,"probe",s,t) for s,t in pairs for n in sys.argv[2:]],4)
