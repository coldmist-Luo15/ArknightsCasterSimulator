"""Replay deliberate changes to the seven-operator, reduced laser-drone trial."""
from trial import OUT, PinnedTables, axis, run_caster_stage, json

BASE = json.loads((OUT / "cross_airforce_lazerd_2-request.json").read_bytes())


def step(t, name, *, omit=(), add=(), squad=None):
    q = dict(BASE, actions=sorted([a for a in BASE["actions"] if a["frame"] not in omit] +
                                  [axis(*s) for s in add], key=lambda a: a["frame"]))
    if squad is not None:
        q["squad"] = squad
    r = run_caster_stage(t, q)
    for typ, doc in (("request",q), ("result",r)):
        (OUT / f"{name}-{typ}.json").write_text(json.dumps(doc,ensure_ascii=False),encoding="utf8")
    print(name, r["through_frame"], r["kills"], [
        (e["frame"],e["kind"],e.get("operator_id"),e.get("enemy"),round(e.get("hp",0)))
        for e in r["events"] if e["kind"] in ("enemy_escaped","operator_defeated","deploy_rejected")],flush=True)
    return r
