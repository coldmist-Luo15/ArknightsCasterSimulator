"""Spend the first Mantra deployment cost on Eyjafjalla's early attack and team aura."""
import sys

from experiment_rows import run_rows
from logos_damage_response import evaluate
from observed_timeline import E,T,FIRST_GUN,cast,here,out,price,put,ready
from replay_southern_policy import Tail
from study import plan


class Opening(Tail):
    alternate_opening=True

    def __init__(self,name):
        super().__init__("budget-screen")
        self.tile = name.removeprefix("early-").upper()
        self.early_cast = False
        self.left = False
        self.mantra = False
        self.mantra_cast = False
        self.mantra_left = False

    def prepare(self,q):
        return plan(q,drop=[1938,2219,2700,2899,2953],add=[put(1938,E,self.tile,"u" if self.tile=="D9" else "l")])

    def __call__(self,b,act,stats):
        f=b.frame
        if 2080<=f<=3140:
            self.early(b,act,stats)
        if 2500<=f<=3320:
            self.restore(b,act)
        return super().__call__(b,act,stats)

    def early(self,b,act,stats):
        eyja=b.operators.get(E)
        if not eyja or self.left:
            return
        gun=b.live.get(FIRST_GUN)
        origin=(eyja.row,eyja.col)
        lands=[impact for impact,enemy,spot,_,profile in b.hostile.shells if spot==origin]
        danger=min(lands,default=4000)
        if f>=3138 or f>=danger-7 or gun is None and f>=2720:
            act(out(f,E))
            self.left=True
            return
        if self.early_cast or not gun or not ready(eyja,f) or gun not in b.targets(eyja,eyja.handler.skill_cells):
            return
        if danger>f+38:
            act(cast(f,E))
            self.early_cast=True

    def restore(self,b,act):
        f=b.frame
        if not self.mantra and (self.left or f>=2735) and f<=2980 and b.dp>=price(b,T) and (4,4) not in b.occupied():
            act(put(f,T,"E5","l"))
            self.mantra=True
        a=b.operators.get(T)
        if a and f>=3304 and not self.mantra_left:
            act(out(f,T))
            self.mantra_left=True
        elif a and not self.mantra_cast and ready(a,f):
            target=b.targets(a,a.handler.wide)
            if any(e.id.startswith(("w0-f3","w0-f2")) for e in target):
                act(cast(f,T))
                self.mantra_cast=True


def play(job):
    return evaluate(job,None if job[0]=="safehandoff" else Opening(job[0]))


if __name__=="__main__":
    tag=sys.argv[1]
    pairs=[(628155088,196929602),(499045565,1816409424),(588925228,398117685),
           (1935015943,1434738493),(1106834848,1419395519),(1257960646,842931806)]
    run_rows(here/f"early-eyja-{tag}.jsonl",play,[(n,"probe",s,t) for s,t in pairs for n in sys.argv[2:]],4)
