"""离线复核弧光旧开发池。无需 Torch，不读取独立验收记录，不调用战斗。"""
import json
import sys
from collections import Counter, defaultdict
from itertools import zip_longest

from extract import g, h, here, read, runs

sys.path.insert(0, str(here.parents[1]))
from tools.axis_compare import clean, pair, settled  # noqa: E402
from tools.axis_signal import examine, render, sample  # noqa: E402

FRAME = 6610
RULES = {"arclight_native_wave_gravity_and_hostiles", "arclight_contract"}


def history():
    paths = sorted((h / "checks").glob("S02-train-*-detail.json"))
    assert len(paths) == 10
    engine = None
    for p in paths:
        paths_ab = (g / "checks" / p.name.replace("S02", "R06"), p)
        a, b = map(read, paths_ab)
        assert a["manifest"]["pool_sha256"] == b["manifest"]["pool_sha256"]
        assert a["manifest"]["policy"]["axes"] == b["manifest"]["policy"]["axes"]
        for doc, name in zip((a, b), ("R06", "S02")):
            policy = doc["manifest"]["policy"]
            engine = engine or policy["engine"]
            assert policy["engine"] == engine and policy["name"] == name
            assert not doc["early_stopped"] and not doc["pruned_count"] and doc["from_frame"] == 0
            assert len(doc["runs"]) == 100
        for i, (x, y) in enumerate(zip(a["runs"], b["runs"], strict=True)):
            assert pair(x) == pair(y)
            for row, doc in ((x, a), (y, b)):
                assert row["index"] == i and not row["combat_unresolved"] and not row["support_only"]
                assert row["stage_id"] == "crisis_v2_04-01" and not row["pruned"]
                assert RULES <= set(row["applied_rules"]) <= RULES | {
                    "morphs_s3_splash_at_last_tracked_position", "tile_center_for_variable_enemy_hit_mount"}
                assert clean(row) == (i in doc["summary"]["clean"])
            first = next((min(k["frame"] for k in (u, v) if k)
                          for u, v in zip_longest(x["actions"], y["actions"]) if u != v), None)
            yield x, y, first


def groups():
    batches = defaultdict(list)
    folder = runs / "2026-12-09-arclight-825b"
    for name in ("routes", "children"):
        for row in read(folder / (name + ".json")):
            batches[row["b"]].append(row["uid"])
    assert len(batches) == 29 and len({k for group in batches.values() for k in group}) == 54
    return batches


def audit():
    batches = groups()
    old, verified, data = Counter(), Counter(), []
    for a, b, f in history():
        change = ("both_win" if clean(a) and clean(b) else "rescued" if clean(b) else
                  "harmed" if clean(a) else "both_loss")
        old[change] += 1
        verified[change if settled(a) and settled(b) else "unverified"] += 1
        data.append(sample(a, b, FRAME, f))
    result = examine(data, FRAME, batches, 500, 10)
    result.update(historical=dict(old), observed=dict(verified), groups=len(batches))
    return result


if __name__ == "__main__":
    result = audit()
    print(result["historical"], result["observed"])
    print(render(result))
    (here / "decision_audit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
