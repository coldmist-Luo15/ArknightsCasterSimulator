"""Play a selected Sbell opening on H5-1 against the complete wave."""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[2]))
from arkengine.opening_scene import PinnedTables
from arkengine.recal_battle import RecalBattle

SNOW, APHRIS, MOST, EYJA = "char_1046_sbell2", "char_4229_aphris", "char_213_mostma", "char_180_amgoat"
DEPLOY = lambda f, u, r, c, d: dict(frame=f, operator_id=u, row=r, col=c, direction=d)
SKILL = lambda f, u: dict(frame=f, operator_id=u, kind="skill")
WITHDRAW = lambda f, u: dict(frame=f, operator_id=u, kind="withdraw")


def run(tables, name, axis, score=24, squad=None, save=False, swaps=None, omit=()):
    q = json.loads((OUT.parent / "live24-request.json").read_bytes())
    if squad:
        q["squad"] = squad
    if score == 23:
        q["recal_rune_ids"].remove("char_exclude_tavasn_3")
        q["recal_rune_ids"].append("char_exclude_tavasn_2")
    elif score == 22:
        q["recal_rune_ids"].remove("global_costrecovery_2")
    q["recal_rune_ids"] = [(swaps or {}).get(k,k) for k in q["recal_rune_ids"] if k not in omit]
    q["actions"] = axis
    b = RecalBattle(tables, q)
    result = b.run()
    timeline = [e for e in result["events"] if e["kind"] in ("enemy_escaped","operator_defeated","deploy_rejected",
        "enemy_killed","snow_attraction","artillery_mark","skill_button_rejected","withdraw","skill_button")]
    print(name, result["through_frame"],result["kills"],[(e["frame"],e["kind"],e.get("operator_id"),e.get("target"),e.get("hp"),e.get("reason")) for e in timeline],flush=True)
    if save:
        (OUT / (name + "-request.json")).write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding="utf-8")
        (OUT / (name + "-result.json")).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    return result


if __name__ == "__main__":
    tables = PinnedTables()
    for name,r,c,press in (("snow_center",5,6,970),("snow_right",4,8,1075),("snow_exit",5,10,1103)):
        run(tables,name,[DEPLOY(721,SNOW,r,c,"RIGHT"),SKILL(press,SNOW),
                         DEPLOY(2161,APHRIS,5,4,"RIGHT"),SKILL(2374,APHRIS)],save=True)
