"""Keep Marcille and Aphris together by assigning the opening lock lane to Marcille."""
import sys

from study import A,out,plan,put
from observed_timeline import B,L,S,T,cast,here,price,ready
from late_handoff import Ending
from aphris_first_lasers import play
from experiment_rows import run_rows


class Line(Ending):
    def prepare(self,q):
        q=super().prepare(q)
        drop=[a["frame"] for a in q["actions"] if a["operator_id"]==L]
        op_face="r" if self.name=="twin-casters" else "d"
        return plan(q,drop=drop+[1670,1938,2219,7020,7480,9550],
                    squad={L:{"operator_id":B,"skill":3,"module":"Y"}},
                    add=[put(1086,B,"F7",op_face),out(1654,S),put(2050,T,"E5","l"),
                         cast(2255,T),cast(1240,B),cast(1425,B),cast(2290,B),cast(2485,B)])

    def act(self,b,issue,flags):
        f=b.frame
        mar=b.operators.get(B)
        if 3270<=f<=10350 and mar and ready(mar,f):
            watch={e.id for e in b.targets(mar,mar.handler.blast)}
            if 3660<=f<=4360 and watch.intersection({"w0-f4-a0-n0","w0-f3-a0-n0","w0-f3-a1-n0"}) and "sponsor_blast" not in flags:
                issue("sponsor_blast",cast(f,B))
                issue("sponsor_stop",cast(f+95,B))
            if 5930<=f<=7010 and any(e.startswith(("w0-f5-","w0-f6-","w0-f8-")) for e in watch) and "block_six" not in flags:
                issue("block_six",cast(f,B))
                issue("block_stop",cast(f+120,B))
            if 7490<=f<=8000 and any(e.startswith(("w0-f9-","w0-f11-")) for e in watch) and "center" not in flags:
                issue("center",cast(f,B))
                issue("center_stop",cast(f+170,B))
            if 8090<=f<=8600 and any(e.startswith(("w0-f11-","w0-f12-")) for e in watch) and "north" not in flags:
                issue("north",cast(f,B))
                issue("north_stop",cast(f+186,B))
        t=b.operators.get(T)
        if 9250<=f<=10500:
            if not t and "late_mantra_put" not in flags and b.ready_at[T]<=f and b.dp>=price(b,T):
                if (4,4) not in b.occupied():
                    issue("late_mantra_put",put(f,T,"E5","r"))
            elif t and ready(t,f) and "late_mantra_cast" not in flags:
                if any(e.id.startswith(("w0-f11-","w0-f12-","w0-f13-")) for e in b.targets(t,t.handler.wide)):
                    issue("late_mantra_cast",cast(f,T))


def test(job):
    name,mode,battle,terrain=job
    return play(("magazine-north-bend",mode,battle,terrain),ending=Line(name),label=name)


if __name__=="__main__":
    pairs=[(1787257439,1190258882),(1304586211,1361216631),(628155088,196929602)]
    run_rows(here/f"hybrid-line-{sys.argv[1]}.jsonl",test,
             [(name,"development",s,t) for s,t in pairs for name in sys.argv[2:]],3)
