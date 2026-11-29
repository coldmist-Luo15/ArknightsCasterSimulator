"""Replay the established 64-enemy route where the southern shell threatens two casters."""
import json
import sys
from math import hypot

from checkpoint import Checkpoint
from experiment_rows import run_rows
from observed_timeline import B, E, L, M, T, W, here, price, ready, same_inputs, tables, valid_win
from study import cast, out, plan, put, run_caster_stage


MID = "w0-f9-a1-n0"
SOUTH = "w0-f11-a6-n0"
WING = {"w0-f11-a9-n0", "w0-f11-a10-n0"}


def load_request(seed, terrain):
    path = here / f"logos-response-safehandoff-{seed}-{terrain}.json"
    return json.loads(path.read_bytes())["request"]


def fight(job):
    name, stage, seed, terrain = job
    source = load_request(seed, terrain)
    q = source
    swap = name in {"split-shell", "split-shell-left"}
    if swap:
        q=plan(q,drop=[3296,6426,7020,9576],add=[put(3296,M,"D9","l"),put(6426,B,"E9","l"),
                    put(7020,T,"F7","d" if name=="split-shell" else "l"),out(9576,M),put(9576,L,"D9","u")])
    retime_wolves = name in {"wolves-ready", "wolves-at-bend", "wolves-follow"}
    if retime_wolves:
        q=plan(q,drop=[9031])
    second_stacks = {"prime-mantra":7340, "prime-mantra-compact":7380, "prime-mantra-early":7295}
    move_mantra = name in {"double-mantra", "early-mantra", "double-with-bait"}
    bait_south = retime_wolves or name in {"south-bait", "double-with-bait", "screen-hold", "screen-window"}
    hold_mostima = retime_wolves or name in {"screen-hold", "screen-window"}
    if move_mantra:
        q = plan(q, drop=[7020, 7480, 9550])
    if name in second_stacks:
        q = plan(q,drop=[7480,9550],add=[cast(second_stacks[name],T)])
    cut = 3200 if swap else 8970 if retime_wolves else 6650
    cp = Checkpoint(q, cut)
    b = cp.node(q["actions"])
    old = b.hostile.coroutines
    issued = {}
    snapshots = {}
    def issue(label, action):
        issued[label] = action
        b.actions[action["frame"]].append(action)

    def act():
        old()
        f = b.frame
        if b.life<=0:
            return
        mantra = b.operators.get(T)
        m = b.operators.get(M)
        if stage=="probe" and f in (6820,7020,7220,7380,7550,8440,8615,9000,9250,9350,9425,9520,9700):
            snapshots[f] = {
                "dp":b.dp,
                "mantra_sp":round(mantra.handler.gauge.state.points,2) if mantra else None,
                "pawns": [(u.id,round(u.row,2),round(u.col,2),round(u.hp/2**32)) for u in b.live.values() if u.id in WING|{MID,SOUTH}],
            }
        if move_mantra:
            if 6720<=f<=7030 and "mantra_put" not in issued:
                if b.ready_at[T]<=f and b.dp>=price(b,T) and (3,8) not in b.occupied():
                    issue("mantra_put",put(f,T,"D9","l"))
            if 7120<=f<=9549 and mantra and ready(mantra,f):
                if "first_mantra" not in issued:
                    targets = b.targets(mantra,mantra.handler.wide)
                    if name == "early-mantra" or any(u.id==MID for u in targets) or f>=7480:
                        issue("first_mantra",cast(f,T))
                elif "second_mantra" not in issued and any(u.id in WING|{SOUTH,MID} for u in b.targets(mantra,mantra.handler.wide)):
                    issue("second_mantra",cast(f,T))
        if name in second_stacks and 9310<=f<=9700 and mantra and ready(mantra,f) and "second_mantra" not in issued:
            targets = b.targets(mantra,mantra.handler.wide)
            if any(u.id in WING|{SOUTH,MID} for u in targets):
                issue("second_mantra",cast(f,T))
        if retime_wolves and 9000<=f<=9270 and "wolves" not in issued:
            wolf = b.operators.get(W)
            wing = [e for e in b.live.values() if e.id in WING and not e.cursor.hidden]
            front = max((e.col for e in wing), default=0)
            if wolf and ready(wolf,f) and (name=="wolves-ready" or front >= (4.9 if name=="wolves-at-bend" else 5.3) or f==9270):
                issue("wolves",cast(f,W))
        if not bait_south or not 9300<=f<9576 or "screen" in issued or L in b.operators:
            return
        if b.ready_at[L]>f or b.dp<price(b,L):
            return
        for target in (MID,SOUTH):
            e=b.live.get(target)
            track=b.hostile.states.get(target)
            late_only = retime_wolves or name=="screen-window"
            window = (1,2) if late_only else (3,8)
            if not e or not track or not track.release or not window[0]<=track.release-f<=window[1]:
                continue
            if late_only and b.mantra and b.mantra.can_interrupt(e):
                continue
            row,col=2,5
            if not track.targets or not any(x.uid in (M,T) for x in track.targets):
                continue
            if (row,col) in b.occupied() or hypot(e.row-row,e.col-col)>2.18:
                continue
            if m is None or mantra is None:
                continue
            for when in tuple(b.actions):
                if when>=f:
                    b.actions[when]=[a for a in b.actions[when] if a["operator_id"]!=L and
                        not (hold_mostima and a["operator_id"]==M and a.get("kind")=="withdraw")]
            issue("screen",put(f,L,"C6","r"))
            break
    b.hostile.coroutines = act
    result=b.run()
    leaks=[(e["target"],round(e["hp"])) for e in result["events"] if e["kind"]=="enemy_escaped"]
    deaths=[(e["frame"],e["operator_id"]) for e in result["events"] if e["kind"]=="operator_defeated" and e["frame"]>=6650]
    record=dict(i=name,battle=seed,map=terrain,k=result["kills"],f=result["through_frame"],win=valid_win(result),leak=leaks,actions=issued,deaths=deaths,observations=snapshots)
    if record["win"] or stage=="probe" and issued:
        future=[a for f,actions in b.actions.items() if f>result["through_frame"] for a in actions]
        expanded=plan(q,drop=[a["frame"] for a in q["actions"]],add=same_inputs(result)+future)
        assert run_caster_stage(tables,expanded)==result
        (here/f"southern-{name}-{seed}-{terrain}.json").write_text(json.dumps(dict(request=expanded,result=result,record=record)),encoding="utf8")
    return record


if __name__=="__main__":
    tag=sys.argv[1]
    seeds=[(628155088,196929602),(1257960646,842931806),(1106834848,1419395519),
           (1601499280,1104354708),(1361227615,1311128542),(499045565,1816409424)]
    run_rows(here/f"southern-{tag}.jsonl",fight,
             [(name,"probe",seed,terrain) for seed,terrain in seeds for name in sys.argv[2:]],4)
