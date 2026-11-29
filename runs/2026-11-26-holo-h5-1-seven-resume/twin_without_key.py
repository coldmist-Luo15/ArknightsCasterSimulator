"""Use both splash casters without giving up the first downed sponsor's device."""
import sys
from dataclasses import dataclass
from experiment_rows import run_rows
from observed_timeline import B,L,M,W,FIRST_GUN,SPONSOR,cast,here,price,ready
from study import A,out,plan,put
from late_handoff import Ending
from aphris_first_lasers import play,LASERS


@dataclass(frozen=True)
class Pair(Ending):
    def prepare(self,q):
        draft=super().prepare(q)
        drop=[2743,3054,3296,4900,6520,8656]
        return plan(draft,drop=drop,squad={M:{"operator_id":B,"skill":3,"module":"Y"}},
                    add=[put(3020,B,"D9","u" if self.name=="twin-without-key" else "l")])

    def act(self,b,issue,flags):
        f=b.frame
        if 3050<=f<=3180 and A in b.operators and "aphris_out" not in flags:
            if FIRST_GUN not in b.live or f==3180:
                issue("aphris_out",out(f,A))
        if 6520<=f<=7050 and "aphris_second" not in flags and A not in b.operators:
            if b.ready_at[A]<=f and b.dp>=price(b,A) and (4,8) not in b.occupied():
                issue("aphris_second",put(f,A,"E9","l"))
        a=b.operators.get(B)
        if not a or not ready(a,f):
            return
        targets=[e.id for e in b.targets(a,a.handler.blast)]
        skill=None
        if 3050<=f<=3265 and FIRST_GUN in targets and "twin_pulse" not in flags:
            skill,ticks="twin_pulse",65
        elif 4500<=f<=5330 and LASERS.intersection(targets) and "sponsor_bridge" not in flags:
            skill,ticks="sponsor_bridge",165
        elif 7820<=f<=8830 and any(e.startswith(("w0-f9-","w0-f11-")) for e in targets) and "last_bridge" not in flags:
            skill,ticks="last_bridge",240
        if skill:
            issue(skill,cast(f,B))
            issue(skill+"_stop",cast(f+ticks,B))


def run(job):
    name,mode,a,b=job
    return play(("magazine-north-bend",mode,a,b),ending=Pair(name),label=name)


if __name__=="__main__":
    pairs=[(1787257439,1190258882),(1304586211,1361216631),(628155088,196929602)]
    run_rows(here/f"twin-without-key-{sys.argv[1]}.jsonl",run,
             [(n,"development",s,t) for s,t in pairs for n in sys.argv[2:]],3)
