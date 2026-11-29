"""Use Aphris for the first cannon while retaining Marcille for later waves."""
import json
import sys

from experiment_rows import run_rows
from observed_timeline import B,E,J,L,M,S,T,W,ROUTE,RecalBattle,cast,here,load,price,ready,same_inputs,tables
from study import A,out,plan,put,relay,run_caster_stage


AIR={"w0-f11-a9-n0","w0-f11-a10-n0"}
FIRST="w0-f0-a9-n0"
SPONSOR="w0-f4-a0-n0"
LASERS={f"w0-f{g}-a0-n{i}" for g in (5,6) for i in range(3)}
MID="w0-f9-a1-n0"


def load_hybrid(job):
    name,stage,seed,terrain=job
    source=load(ROUTE)
    q=plan(source,drop=[a["frame"] for a in source["actions"] if a["operator_id"] in {S,B} or a["frame"] in {936,1238,3296,7020}],
           squad={S:{"operator_id":A,"skill":3,"module":"Y"}},
           add=[put(421,B,"E5","r"),cast(704,B),cast(894,B),cast(1260,B),cast(1380,B),
                out(1645,B),put(996,L,"F7","r"),cast(1298,L),put(1662,A,"F5","r"),cast(2365,A),out(3054,A),
                put(3296,M,"D9","l"),put(5448,B,"F5","r"),put(6520,A,"E9","l"),put(7020,T,"F7","d")])
    if name=="long-first":
        q=plan(q,drop=[894,1260,1380])
    if name=="west-third":
        q=plan(q,drop=[1260,1380],add=[cast(1170,B)])
    if name=="swap-truth":
        q=plan(q,drop=[3296,6520,7020],add=[put(3296,M,"E9","l"),put(6520,A,"F7","l"),put(7020,T,"D9","l")])
    q.update(battle_random_seed=seed,map_random_seed=terrain)
    b=RecalBattle(tables,q)
    old=b.hostile.coroutines
    extra=[]
    used=set()
    def issue(key,a):
        used.add(key)
        extra.append(a)
        b.actions[a["frame"]].append(a)
    def short_blast(f,key,tail):
        issue(key,cast(f,B))
        issue(key+"_release",cast(f+tail,B))
    def tick():
        old()
        f=b.frame
        if b.life<=0 or f<5480:
            return
        mar=b.operators.get(B)
        if mar and ready(mar,f):
            if 5555<=f<=6130 and "jam_blast" not in used:
                t=b.targets(mar,mar.handler.blast)
                if any(e.id in LASERS for e in t):
                    short_blast(f,"jam_blast",132)
            if 6850<=f<=8350 and "bridge_blast" not in used:
                t=b.targets(mar,mar.handler.blast)
                if any(e.id in {MID,"w0-f9-a6-n0","w0-f9-a7-n0"} for e in t):
                    short_blast(f,"bridge_blast",168)
            if 8360<=f<=9210 and "end_blast" not in used:
                t=b.targets(mar,mar.handler.blast)
                if len([e for e in t if e.id.startswith("w0-f11-")])>=2:
                    issue("end_blast",cast(f,B))
        a=b.operators.get(A)
        if not a or f<7492:
            return
        if ready(a,f) and "mag" not in used:
            issue("mag",cast(f,A))
        fields=a.handler.field.card
        cannon=b.live.get(MID)
        if name!="swap-truth" and a.handler.mode=="magazine" and fields.ready and b.dp>=fields.cost and cannon:
            if cannon.row<1.5:
                if "aim-down" not in used:
                    issue("aim-down",relay(f,"aim_down","E8","d"))
                elif "aim_down" in fields.active and "aim-west" not in used:
                    issue("aim-west",relay(f,"aim_west","B8","l"))
            elif "shift" not in used:
                for key in list(fields.active):
                    issue("remove_"+key,dict(frame=f,operator_id=A,kind="relay_withdraw",relay=key))
                issue("shift",relay(f,"aim_cross","E7","d"))
            elif cannon.col<6.3 and "aim_cross" in fields.active and "west-cross" not in used:
                issue("west-cross",relay(f,"aim_west_c","C7","l"))
    b.hostile.coroutines=tick
    d=b.run()
    logged=d["events"]
    dead={e["target"]:e["frame"] for e in logged if e["kind"]=="enemy_killed"}
    win=d["score"]==22 and d["squad_size"]==7 and d["kills"]==d["spawned"]==d["scheduled"] and d["stop"]=="stage_victory_projected" and d["remaining_life"]==1 and not d["combat_unresolved"]
    r=dict(i=name,battle=seed,map=terrain,k=d["kills"],f=d["through_frame"],win=win,first=sum(i in dead for i in LASERS),gun=dead.get(FIRST),drop=dead.get(SPONSOR),
           loss=next(((e["target"],round(e["hp"])) for e in logged if e["kind"]=="enemy_escaped"),None),
           opdeaths=[(e["frame"],e["operator_id"]) for e in logged if e["kind"]=="operator_defeated"],actions=extra)
    if win or stage=="probe":
        future=[a for f,rows in b.actions.items() if f>d["through_frame"] for a in rows]
        unfolded=plan(q,drop=[a["frame"] for a in q["actions"]],add=same_inputs(d)+future)
        assert run_caster_stage(tables,unfolded)==d
        (here/f"hybrid-{name}-{seed}-{terrain}.json").write_text(json.dumps(dict(request=unfolded,result=d,record=r)),encoding="utf8")
    return r


if __name__=="__main__":
    pairs=[(628155088,196929602),(588925228,398117685),(499045565,1816409424)]
    run_rows(here/f"hybrid-{sys.argv[1]}.jsonl",load_hybrid,[(n,"probe",s,t) for s,t in pairs for n in sys.argv[2:]],4)
