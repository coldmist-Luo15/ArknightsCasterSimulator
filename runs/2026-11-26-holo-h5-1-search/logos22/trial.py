import json
from collections import Counter
from pathlib import Path
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables


OUT = Path(__file__).parent
BASE = json.loads((OUT.parent / "request-22.json").read_bytes())
S, L, E, A, W, M = ("char_1046_sbell2", "char_4133_logos", "char_180_amgoat", "char_4229_aphris",
                     "char_1038_whitw2", "char_213_mostma")


def axis(op, f, tile=None, direction=None):
    if tile is None:
        return dict(operator_id=op, kind="skill", frame=f)
    if tile == "out":
        return dict(operator_id=op, kind="withdraw", frame=f)
    return dict(operator_id=op, frame=f, row=ord(tile[0])-65, col=int(tile[1:])-1, direction=direction)


def run(t, name, steps, runes=None, through=None, seed=0, lappland_skill=1):
    swaps = dict(tyokai_fightback_3="tyokai_immue_3", emppnt_more_2="lunmag_strong_2")
    swaps.update(runes or {})
    ids = [swaps.get(r, r) for r in BASE["recal_rune_ids"]]
    q = dict(BASE, squad=[dict(p, skill=3) if p["operator"]=="谬因" else p for p in BASE["squad"]],
             actions=[axis(*step) for step in steps], recal_rune_ids=ids, battle_random_seed=seed)
    q["squad"] = [dict(p, skill=lappland_skill) if p["operator"]=="荒芜拉普兰德" else p for p in q["squad"]]
    if any(step[0] == "char_501_durin" for step in steps):
        q["squad"][-1] = {"operator": "杜林"}
    if any(step[0] == "char_4141_marcil" for step in steps):
        unused = next(i for i,pick in enumerate(q["squad"]) if pick["operator"] == "谬因")
        q["squad"][unused] = {"operator": "玛露西尔", "skill": 3, "module": "Y"}
    if through: q["end_frame"] = through
    r = run_caster_stage(t, q)
    (OUT / (name+"-request.json")).write_text(json.dumps(q, ensure_ascii=False, indent=2), encoding="utf8")
    (OUT / (name+"-result.json")).write_text(json.dumps(r, ensure_ascii=False), encoding="utf8")
    events = r["events"]
    print(name, r["score"], r["through_frame"], r["kills"], r["stop"],
          [(e["frame"],e.get("kind"),e.get("operator_id"),e.get("enemy"),round(e.get("hp",0)),e.get("reason"))
           for e in events if e["kind"] in ("operator_defeated","deploy_rejected","enemy_escaped","skill_button_rejected")],
          Counter(e["kind"] for e in events if e["kind"] in ("burst_start","elemental_hp","projectile_elimination")),
          flush=True)
    return r
