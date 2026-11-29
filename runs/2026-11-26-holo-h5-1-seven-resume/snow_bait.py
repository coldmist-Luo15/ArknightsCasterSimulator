"""Use Snow's blessing to absorb one opening shell and draw the next shell before withdrawal."""
import json
import sys

from experiment_rows import run_rows
from observed_timeline import (
    E, L, S, FIRST_GUN, ROUTE, RecalBattle, cast, here, load, out, price, put, ready,
    run_caster_stage, same_inputs, tables, valid_win,
)
from study import plan
from tools.run_caster_seeds import trial_seeds


EARLY_FLIGHT = {"w0-f1-a0-n0", "w0-f1-a1-n0", "w0-f1-a2-n0", "w0-f1-a3-n0", "w0-f1-a4-n0", "w0-f1-a4-n1"}
FIRST_LASERS = {"w0-f5-a0-n0", "w0-f5-a0-n1", "w0-f5-a0-n2", "w0-f6-a0-n0", "w0-f6-a0-n1", "w0-f6-a0-n2"}
LATE_LASERS = {"w0-f9-a1-n0", "w0-f11-a8-n0", "w0-f11-a9-n0", "w0-f11-a10-n0"}


def test(job):
    name, stage, seed, terrain = job
    q = load(ROUTE)
    q.update(battle_random_seed=seed, map_random_seed=terrain)
    if name != "fixed":
        facing = "u" if name == "up640" else "l" if name in ("left640", "left675") else "r"
        q = plan(q, drop=[361, 704, 1670, 2899, 2953, 5448, 5736, 8473, 8637, 8708],
                 add=[put(271, E, "E5", facing), out(1670, E)])
    b = RecalBattle(tables, q)
    old_tick = b.hostile.coroutines
    actions = []
    observed = []
    labels = set()
    marks = []
    cursor = 0

    def emit(label, action):
        b.actions[action["frame"]].append(action)
        labels.add(label)
        actions.append(action)

    def can_put(uid, f, position):
        return uid not in b.operators and b.ready_at[uid] <= f and price(b,uid) <= b.dp and position not in b.occupied()

    def tick():
        nonlocal cursor
        old_tick()
        f = b.frame
        if b.life <= 0:
            return
        eyja = b.operators.get(E)
        snow = b.operators.get(S)
        floor = {"midburn": 730, "lateburn": 790, "left640": 640, "left675": 675, "up640": 640}.get(name, 570)
        if floor <= f <= 1120 and eyja and "early_fire" not in labels and ready(eyja, f):
            count = sum(e.id in EARLY_FLIGHT for e in b.targets(eyja, eyja.handler.skill_cells))
            minimum = 3 if name == "cluster" else 1
            if count >= minimum:
                emit("early_fire",cast(f,E))
                observed.append((f, "early target count", count))
        if 2640 <= f <= 3220:
            gun = b.live.get(FIRST_GUN)
            for event in b.events[cursor:]:
                if event["kind"] == "artillery_mark" and event["source"] == FIRST_GUN:
                    marks.append(event)
            cursor = len(b.events)
            trigger = 2720 if name == "cluster" else 2760
            if f >= trigger and "bait" not in labels and can_put(S, f, (3,8)) and gun:
                emit("bait",put(f,S,"D9","l"))
            if snow and "bait" in labels and "withdraw_bait" not in labels:
                aimed = [e for e in marks if e["target"] == S]
                second_aimed = len(aimed) >= 2
                if not gun or (second_aimed and f >= aimed[-1]["frame"]+14) or f >= 3195:
                    emit("withdraw_bait",out(f,S))
        if 5190 <= f <= 5790 and "second_eyja" not in labels and can_put(E, f, (2,5)):
            emit("second_eyja",put(f,E,"C6","l"))
        if 5460 <= f <= 6300 and eyja and "middle_fire" not in labels and ready(eyja,f):
            if any(e.id in FIRST_LASERS for e in b.targets(eyja,eyja.handler.skill_cells)):
                emit("middle_fire",cast(f,E))
        if 6350 <= f <= 7480 and "second_snow" not in labels and can_put(S,f,(5,4)):
            emit("second_snow",put(f,S,"F5","r"))
        if 7400 <= f <= 8900 and snow and "snow_storm" not in labels and ready(snow,f):
            if any(e.id in LATE_LASERS for e in b.targets(snow,snow.handler.skill)):
                emit("snow_storm",cast(f,S))
        if 8600 <= f <= 9060 and eyja and "late_fire" not in labels and ready(eyja,f):
            if any(e.id in LATE_LASERS for e in b.targets(eyja,eyja.handler.skill_cells)):
                emit("late_fire",cast(f,E))

    if name != "fixed":
        b.hostile.coroutines=tick
    d=b.run()
    es=d["events"]
    dead={e["target"]:e["frame"] for e in es if e["kind"]=="enemy_killed"}
    o = dict(i=name,battle=seed,map=terrain,k=d["kills"],f=d["through_frame"],stop=d["stop"],win=valid_win(d),
             first_gun=dead.get(FIRST_GUN),drop=dead.get("w0-f4-a0-n0"),actions=actions,observed=observed,
             cannon_marks=[(e["frame"],e["target"],e["impact_frame"]) for e in marks],
             blessings=[e["frame"] for e in es if e["kind"]=="blessing_consumed"],
             logos_down=next((e["frame"] for e in es if e["kind"]=="operator_defeated" and e.get("operator_id")==L),None),
             miss=next(((e["target"],round(e["hp"])) for e in es if e["kind"]=="enemy_escaped"),None))
    if name!="fixed" and (stage=="probe" or o["win"]):
        pending = [a for f, group in b.actions.items() if f>d["through_frame"] for a in group]
        v=plan(q,drop=[x["frame"] for x in q["actions"]],add=same_inputs(d)+pending)
        exact = run_caster_stage(tables,v)
        (here/f"snow-bait-{name}-{seed}-{terrain}.json").write_text(json.dumps(dict(request=v,result=d,record=o)),encoding="utf8")
        assert exact==d, (name, seed, [(k,str(x)[:60],str(exact[k])[:60]) for k,x in d.items() if x!=exact[k]][:3])
    return o


if __name__=="__main__":
    stage,tag,count=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
    pairs = [(588925228,398117685),(1935015943,1434738493),(1601499280,1104354708),
             (628155088,196929602),(176518026,1293292991),(1727549616,1664913877)]
    if stage=="sample":
        pairs=list(trial_seeds(count,tag))
    if stage=="narrow":
        pairs=[pairs[0],pairs[2],pairs[3]]
    names=sys.argv[4:] or ["fixed","cluster","early"]
    run_rows(here/f"snow-bait-{tag}-{stage}.jsonl",test,[(name,stage,seed,terrain) for seed,terrain in pairs for name in names],3)
