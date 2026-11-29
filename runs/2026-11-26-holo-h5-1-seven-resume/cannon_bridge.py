"""Preserve Logos through the cannon and use a second Mantra skill on the first fast drone."""
import json
import sys

from experiment_rows import run_rows
from observed_timeline import (
    E, J, L, M, S, T, W, FIRST_GUN, SPONSOR, ROUTE, RecalBattle, cast, here,
    load, out, price, put, ready, run_caster_stage, same_inputs, tables, valid_win,
)
from study import plan
from two_decoys import policy
from tools.run_caster_seeds import trial_seeds


DRONES = {"w0-f5-a0-n0", "w0-f6-a0-n0", "w0-f3-a1-n0"}
NEXT_WAVE = {"w0-f9-a1-n0", "w0-f9-a7-n0", "w0-f11-a6-n0", "w0-f11-a9-n0", "w0-f11-a10-n0"}


def turn(b, name):
    if name == "fixed":
        return []
    actions, _ = policy(b, (True, "D9", 5, False, 3500, "E9", 4150))
    if name == "double":
        return actions
    old_tick = b.hostile.coroutines
    keep = False
    pulse = None
    effects = set()

    def discard(frame, operator):
        b.actions[frame] = [x for x in b.actions[frame] if x["operator_id"] != operator]

    def act(action):
        b.actions[action["frame"]].append(action)
        actions.append(action)

    def tick():
        nonlocal keep, pulse
        old_tick()
        f = b.frame
        if b.life <= 0:
            return
        tactic = any(x["operator_id"] == M and x.get("kind") == "withdraw" and x["frame"] < 3331 for x in actions)
        if name in ("bridge", "bridge-early") and f == 2700:
            gun = b.live.get(FIRST_GUN)
            keep = bool(gun and T in b.operators and (gun.hp >= 56500 * 2**32 or gun.col <= 8.84))
            if keep:
                for frame in (2700, 7020, 7480, 9550):
                    discard(frame, T)
        if f < 4000 or f > 10600:
            return
        manta = b.operators.get(T)
        if keep and 4140 <= f <= 5160 and manta:
            threats = [e for e in b.targets(manta, manta.handler.wide) if e.id in DRONES]
            if threats and pulse is None and ready(manta, f):
                pulse = f
                act(cast(f, T))
            usable = any(e.hp > 2800 * 2**32 for e in threats)
            leave = 4810 if name == "bridge-early" else 5100
            if f >= leave or (pulse and f >= pulse + 70 and not usable and b.inventory[J]):
                act(out(f, T))
                effects.add("left_mantra")
        if (tactic or keep) and 4180 <= f < 5415 and "jam" not in effects:
            if b.inventory[J] and b.dp >= 40 and (4, 4) not in b.occupied():
                discard(5415, J)
                act(put(f, J, "E5", "l"))
                effects.add("jam")
        if (tactic or keep) and 5030 <= f <= 5448 and "snow" not in effects:
            if S not in b.operators and b.ready_at[S] <= f and (5, 4) not in b.occupied() and b.dp >= price(b, S):
                discard(5448, S)
                discard(5736, S)
                act(put(f, S, "F5", "r"))
                effects.add("snow")
        if "snow" in effects and "snow_cast" not in effects and 5300 <= f <= 6200:
            snow = b.operators.get(S)
            if snow and ready(snow, f) and any(e.id in DRONES for e in b.targets(snow, snow.handler.skill)):
                act(cast(f, S))
                effects.add("snow_cast")
        if keep and f>=7000 and "return_mantra" not in effects:
            if not manta and b.ready_at[T] <= f and b.dp >= price(b, T) and (3, 8) not in b.occupied():
                act(put(f, T, "D9", "l"))
                effects.add("return_mantra")
        if "return_mantra" in effects and f>=7400 and manta and ready(manta, f) and "cast_mantra" not in effects:
            if any(e.id in NEXT_WAVE for e in b.targets(manta, manta.handler.wide)):
                act(cast(f, T))
                effects.add("cast_mantra")

    b.hostile.coroutines = tick
    return actions


def evaluate(job):
    name, stage, seed, terrain = job
    q = load(ROUTE)
    q.update(battle_random_seed=seed, map_random_seed=terrain)
    b = RecalBattle(tables, q)
    actions = turn(b, name)
    d = b.run()
    dead = {e["target"]:e["frame"] for e in d["events"] if e["kind"]=="enemy_killed"}
    record = dict(i=name,battle=seed,map=terrain,k=d["kills"],f=d["through_frame"],stop=d["stop"],win=valid_win(d),
                  gun=dead.get(FIRST_GUN),drop=dead.get(SPONSOR),first=dead.get("w0-f5-a0-n0"),actions=actions,
                  leak=next(((e["target"],round(e["hp"])) for e in d["events"] if e["kind"]=="enemy_escaped"),None))
    if (stage == "probe" and name != "fixed" or record["win"]) and actions:
        req = plan(q, drop=[a["frame"] for a in q["actions"]], add=same_inputs(d))
        assert run_caster_stage(tables, req)==d
        (here/f"cannon-bridge-{name}-{seed}-{terrain}.json").write_text(json.dumps(dict(request=req,result=d,record=record)),encoding="utf8")
    return record


if __name__ == "__main__":
    mode, tag, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    names = sys.argv[4:] or ["fixed", "double", "deploy", "bridge", "bridge-early"]
    probe = [(588925228,398117685),(1935015943,1434738493),(1601499280,1104354708),
             (628155088,196929602),(176518026,1293292991),(173282207,1076612548),
             (178100010,848248333),(1972121355,1226177444)]
    seeds = probe if mode=="probe" else list(trial_seeds(count,tag))
    run_rows(here/f"cannon-bridge-{tag}-{mode}.jsonl",evaluate,
             [(n,mode,a,b) for a,b in seeds for n in names],4)
