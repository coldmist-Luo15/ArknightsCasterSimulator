"""Trade the early cannon bait and let Eyja cover the first A1 wave."""
import sys
from math import hypot
from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import E,L,M,W,FIRST_GUN,SPONSOR,cast,here,out,price,put,ready
from replay_southern_policy import Tail
from study import plan


class ReverseBait(Tail):
    alternate_opening=True

    def __init__(self,name):
        super().__init__("budget-screen")
        self.shape=name
        self.used=set()

    def prepare(self,q):
        return plan(q,drop=[2899,2953,3296],add=[put(2899,M,"E9","u")])

    def __call__(self,b,act,stats):
        f=b.frame
        def do(k,a):
            self.used.add(k)
            act(a)
        if 2899<=f<=4700:
            p=b.operators.get(M)
            eyja=b.operators.get(E)
            gun=b.live.get(FIRST_GUN)
            for impact,source,spot,_,profile in b.hostile.shells:
                if not 1<=impact-f<=9:
                    continue
                if p and spot==(p.row,p.col) and "take_m" not in self.used:
                    do("take_m",out(f,M))
                if eyja and spot==(eyja.row,eyja.col) and "take_eye" not in self.used:
                    do("take_eye",out(f,E))
            if p and gun is None and "m_kept" not in self.used:
                self.used.add("m_kept")
            if not eyja and 2980<=f<=3340 and b.dp>=price(b,E) and "eyja" not in self.used:
                aim=b.hostile.states.get(FIRST_GUN)
                danger=gun and aim and aim.release and 1<=aim.release-f<=6 and any(a.uid==L for a in aim.targets)
                if danger and self.shape=="second-decoy" and hypot(gun.row-3,gun.col-8)<=2.2:
                    do("eyja",put(f,E,"D9","u"))
                elif f>=3056 and (5,4) not in b.occupied() and (gun is None or f>=3180):
                    do("eyja",put(f,E,"F5","r"))
            if eyja and ready(eyja,f) and "first_eyja_blast" not in self.used:
                target=b.targets(eyja,eyja.handler.skill_cells)
                if any(u.id==SPONSOR or u.id.startswith(("w0-f3-","w0-f5-")) for u in target):
                    do("first_eyja_blast",cast(f,E))
            if eyja and ("first_eyja_blast" in self.used and f>=4080 and eyja.handler.mode is None or f>=4660) and "take_eye" not in self.used:
                do("take_eye",out(f,E))
        if "take_m" in self.used and 6500<=f<=7380 and "returned_m" not in self.used and f>=b.ready_at[M] and b.dp>=price(b,M) and (4,8) not in b.occupied():
            do("returned_m",put(f,M,"E9","l"))
        if 4720<=f<=5470 or 7120<=f<=8640:
            p=b.operators.get(M)
            if p and ready(p,f) and any(not e.cursor.hidden and e.id.startswith(("w0-f5-","w0-f6-","w0-f9-"))
                    for e in b.targets(p,p.handler.ranges[True])):
                if "first_key" not in self.used and (f<5471 or "returned_m" in self.used):
                    b.actions[4900]=[a for a in b.actions[4900] if a["operator_id"]!=M]
                    do("first_key",cast(f,M))
        return super().__call__(b,act,stats)


def play(job):
    return evaluate(job,ReverseBait(job[0]))


if __name__=="__main__":
    tag=sys.argv[1]
    pairs=[(588925228,398117685),(1935015943,1434738493),(628155088,196929602),(1257960646,842931806),
           (499045565,1816409424),(1727549616,1664913877)]
    run_rows(here/f"reverse-bait-{tag}.jsonl",play,[(n,"probe",s,t) for s,t in pairs for n in sys.argv[2:]],3)
