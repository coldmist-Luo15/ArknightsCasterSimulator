"""核对报告基础统计及 H70 邻帧的净胜局交集。"""

import json
from collections import Counter

from extract import h, here, read, runs


def jitter():
    study = read(here / "matrix.json.gz")["H70"]
    plan = read(h / "segments/H70.plan")["plans"]
    sets = {}
    normalized = []
    for frame in range(6652, 6657):
        column = study["names"].index(str(frame))
        variant = plan[str(frame)]
        for step in variant:
            step.pop("label", None)
        assert variant[0]["move"] == {"6644": frame}
        variant[0]["move"]["6644"] = 6654
        normalized.append(variant)
        sets[frame] = {key for key, row in study["rows"].items() if row[column][0]}
    assert all(v == normalized[0] for v in normalized)
    detail = {}
    for f in range(6653, 6656):
        early, hit, late = [sets[j] for j in range(f - 1, f + 2)]
        detail[f] = {
            "wins": [len(early), len(hit), len(late)],
            "all_three": len(early & hit & late),
        }
    return {
        "n": study["n"],
        "detail": detail,
        "flip": [
            len(sets[6654] & sets[6655]),
            len(sets[6655] - sets[6654]),
            len(sets[6654] - sets[6655]),
        ],
    }


def labels():
    values = Counter()
    axes = set()
    battle = set()
    maps = set()
    with (runs / "2026-12-10-arclight-815-prob/checkpoints.jsonl").open(encoding="utf-8-sig") as f:
        for line in f:
            row = json.loads(line)
            values[row["outcome"]] += 1
            axes.add(row["axis_sha256"])
            battle.add(row["battle_random_seed"])
            maps.add(row["map_random_seed"])
    return {"values": values, "axes": len(axes), "battle": len(battle), "maps": len(maps)}


def verify():
    data = read(here / "probe.json")["dimo"]
    for code in ["V07", "W01", "W04"]:
        replay = read(runs.parent / ".arkdata" / "dimo825" / f"{code}.json")
        assert not replay["combat_unresolved"] and replay["combat_scope"]["status"] == "observed"
        assert not any(
            x["participation"] == "support_only" for x in replay["combat_scope"]["operators"]
        )
        assert {x["rule"] for x in replay["applied_rules"]} == {
            "dimo_contract",
            "dimo_native_waves_and_print",
        }
        assert [replay[k] for k in ["battle_random_seed", "map_random_seed"]] == [
            1772114329,
            176021653,
        ]
        leak = next(x for x in replay["events"] if x["kind"] == "enemy_escaped")
        assert leak["frame"] == data[code]["frame"] and abs(leak["hp"] - data[code]["hp"]) < 0.001
    prior = read(runs.parent / "mechanics/prior_model.json")
    stages = {
        s: g["historical_cases"]
        for g in prior["cv"]["folds"]
        for s in g["stages"]
        if g["historical_cases"]
    }
    out = {k: prior[k] for k in ["maps", "training_sites", "source_wins", "historical_placements"]}
    out["recall_at_5"] = prior["cv"]["placement"]["recall_at_5"]
    out["cases"] = stages
    return out


if __name__ == "__main__":
    results = {"jitter": jitter(), "checkpoints": labels(), "placement": verify()}
    print(results)
    (here / "audit.json").write_text(json.dumps(results, indent=2), encoding="utf8")
