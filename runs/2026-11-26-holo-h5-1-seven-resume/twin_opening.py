"""Keep Marcille's later field while Aphris covers the first two ground routes."""
import json
import sys
from experiment_rows import run_rows
from pinned_inputs import warm
from observed_timeline import L,S,T,B,FIRST_GUN,SPONSOR,ROUTE,RecalBattle,cast,here,load,price,ready,tables
from study import A,out,plan,put,relay


def play(job):
    name,mode,seed,terrain=job
    warm()
    root=load(ROUTE)
    q=plan(root,drop=[361,704,936,1238,1670,1938,2219,2700,5448,5736,8637],
           squad={S:{"operator_id":A,"skill":3,"module":"Y"}},
           add=[put(421,A,"E5","r"),cast(632,A),put(1110,L,"F7","r"),cast(1412,L),
                put(2060,T,"C6","u"),cast(2340,T),out(2740,T),out(3230,A)])
    q.update(battle_random_seed=seed,map_random_seed=terrain)
    b=RecalBattle(tables,q)
    old=b.hostile.coroutines
    flags=set()
    actions=[]
    def add(label,a):
        flags.add(label)
        b.actions[a["frame"]].append(a)
        actions.append(a)
    def remove(f,n):
        add("pull_"+n,dict(frame=f,operator_id=A,kind="relay_withdraw",relay=n))
    def tick():
        old()
        f=b.frame
        a=b.operators.get(A)
        if not a or f<722 or a.handler.mode!="magazine":
            return
        card=a.handler.field.card
        if card.ready and b.dp>=card.cost:
            if "pivot_left" not in flags:
                add("pivot_left",relay(f,"west_down","E6","d"))
            elif "west_down" in card.active and "sweep_ground" not in flags:
                add("sweep_ground",relay(f,"west_cross","D6","l"))
            if 1850<=f and "rotate_cannon" in flags and "east_upper" not in flags:
                add("east_upper",relay(f,"climb_up","E8","u"))
            elif "east_upper" in flags and "climb_up" in card.active and "east_tip" not in flags:
                add("east_tip",relay(f,"climb_fire","F8","r"))
        if "rotate_cannon" not in flags and (f>=1870 if name=="twin-bank" else f>=1710):
            early=[e for e in b.live.values() if not e.cursor.hidden and e.id.startswith(("w0-f1-","w0-f2-"))]
            if not early or f>=2010:
                flags.add("rotate_cannon")
                for n in ("west_down","west_cross"):
                    if n in card.active:
                        remove(f,n)
    b.hostile.coroutines=tick
    d=b.run()
    dead={e["target"]:e["frame"] for e in d["events"] if e["kind"]=="enemy_killed"}
    return dict(i=name,battle=seed,map=terrain,k=d["kills"],f=d["through_frame"],win=d["remaining_life"]==1 and d["kills"]==d["scheduled"] and not d["combat_unresolved"],
                gun=dead.get(FIRST_GUN),sponsor=dead.get(SPONSOR),
                loss=next(((e["target"],round(e["hp"])) for e in d["events"] if e["kind"]=="enemy_escaped"),None),actions=actions,
                rejects=[(e["frame"],e["operator_id"],e.get("reason")) for e in d["events"] if e["kind"]=="deploy_rejected"])


if __name__=="__main__":
    run_rows(here/f"twin-opening-{sys.argv[1]}.jsonl",play,
         [(n,"gate",s,t) for s,t in [(1787257439,1190258882),(628155088,196929602)] for n in sys.argv[2:]],2)
