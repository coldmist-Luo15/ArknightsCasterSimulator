"""离线复核封存的配对、逐局回执和验收结论。只读报告，不重新模拟。"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from tools.axis_batch import sample_pairs
from tools.axis_compare import clean, environment, pair, read_report
from tools.axis_experiment import diversity
from tools.axis_search import acceptance, verified
from tools.axis_solve import snapshot
from tools.eval_seeds import fingerprint, stream_key
from tools.rolling_checkpoints import engine_revision

REPORTS = HERE / "reports"


def check(code, frozen, revision, prior, seen):
    stage = frozen["stage"]
    folder = REPORTS / code
    status = frozen.get("status", "clean")
    asset = (HERE / "axes" / (code + ".json")) if status == "clean" else folder / "candidate.json"
    axis = read_report(asset)
    original = read_report(folder / "original.json")
    assert stage == original["stage_id"] == axis["stage_id"]
    assert environment(axis) == environment(original)
    assert fingerprint(axis) == frozen["candidate"] and fingerprint(original) == frozen["old"]
    want = [tuple(p) for p in frozen["pairs"]]
    assert want == list(map(tuple, sample_pairs(original, "random", frozen["count"], frozen["base"])))
    keys = {stream_key(p) for p in want}
    assert len(keys) == len(want) == frozen["count"] == 100 and keys.isdisjoint(seen)
    seen.update(keys)
    dev, test, ev = (read_report(folder / (name + ".json.gz")) for name in ("dev", "confirm", "receipts"))
    assert test["pairs"] == frozen["pairs"] and test["purpose"] == "confirmation"
    assert dev["purpose"] == "development" and dev["pairs"]
    assert {stream_key(p) for p in dev["pairs"]} <= prior
    for s in (dev, test):
        assert s["engine_revision"] == revision and not s["screening"] and not s["reuse"]
        assert set(s["batches"]) == set(s["completed"])
        label = frozen.get("development_branch", "retained") if s is dev else "retained"
        assert {"baseline", label} <= set(s["batches"])
        if s is test:
            assert len(s["batches"]) == 2
        for name, request in (("baseline", original), (label, axis)):
            batch = s["batches"][name]
            rows = batch["runs"]
            assert batch["request"] == request and batch["request_sha256"] == fingerprint(request)
            assert batch["engine_revision"] == revision and verified(batch)
            assert batch["pairs"] == s["pairs"] == [list(pair(r)) for r in rows]
            assert all(r["stage_id"] == stage and r["replay_sha256"] and not r["pruned"] for r in rows)
            assert batch["diversity"] == diversity(rows)
            assert batch["clean_count"] == sum(map(clean, rows))
            assert batch["pass_count"] == sum(r["outcome"] == "win" for r in rows)
    development = dev["batches"][frozen.get("development_branch", "retained")]
    dev_clean = all(map(clean, development["runs"]))
    assert acceptance(test, "retained", development_clean=dev_clean)["status"] == status
    assert test["engine_revision"] == dev["engine_revision"] == revision
    before, after = (test["batches"][name] for name in ("baseline", "retained"))
    assert before["map_sha256"] == after["map_sha256"]
    for x, y in zip(after["runs"], ev["runs"], strict=True):
        assert pair(x) == pair(y) and x["replay_sha256"] == y["replay_sha256"] and not y["pruned"]
    count = len(dev["pairs"])
    print(
        f"{code:16} 开发 {dev['batches']['baseline']['clean_count']}/{count} → {development['clean_count']}/{count}，"
        f"新局全守 {before['clean_count']} → {after['clean_count']}，"
        f"可分辨战况 {before['diversity']['distinct']} → {after['diversity']['distinct']}　{status}"
    )
    return count


def check_reproduction(groups):
    saved = REPORTS / "reproduced.json.gz"
    if not saved.exists():
        print("未附同局重演记录，本次只核查存档。")
        return
    records = read_report(saved)
    assert set(records) == {code + "-" + key for code in groups for key in ("dev", "confirm")}
    total = 0
    versions = set()
    for name, r in records.items():
        code, key = name.rsplit("-", 1)
        study = read_report(REPORTS / code / (key + ".json.gz"))
        assert study["engine_revision"] == r["original"] and fingerprint(study) == r["source"]
        assert set(study["batches"]) == set(r["branches"])
        versions.add(r["engine"])
        for k, v in r["branches"].items():
            b = study["batches"][k]
            assert v == dict(axis=b["request_sha256"], rows=len(b["runs"]), snapshot=snapshot(b["runs"]))
            total += v["rows"]
    print(f"附有 {total} 局同种子复算记录，全部回执与结果摘要相符。")
    if versions != {engine_revision()}:
        print("当前引擎与复算记录不一致。可用 reproduce.py 在本机另跑。")


def main():
    if not __debug__:
        raise RuntimeError("请在启用断言的普通 Python 模式下运行。")
    groups = {}
    seen = set()
    pairs = 0
    passed = set()
    for tag in ("", "-more", "-fix", "-late"):
        frozen = read_report(REPORTS / ("frozen" + tag + ".json.gz"))
        prior = set(map(tuple, read_report(REPORTS / ("used" + tag + ".json.gz"))))
        assert len(prior) == frozen["blocked"] and seen <= prior
        seen.update(prior)
        for code, info in frozen["groups"].items():
            assert code not in groups
            check(code, info, frozen["engine"], prior, seen)
            groups[code] = info
            pairs += info["count"]
            if info.get("status", "clean") == "clean":
                passed.add(code)
    assert len(groups) == 20 and len(passed) == 15 and pairs == 2000
    assert passed == {p.stem for p in (HERE / "axes").glob("*.json")}
    print(f"共 {len(groups)} 组 {pairs} 对，{len(passed)} 张图通过。两套入口逐局回执一致。")
    check_reproduction(groups)


if __name__ == "__main__":
    main()
