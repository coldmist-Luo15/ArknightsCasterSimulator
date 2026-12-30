"""H5-1 单人与双人方案的完整延迟矩阵。每条延迟策略从 F0 连算到结算。"""

from copy import deepcopy
import gzip
import json
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from tools.axis_tolerance import mixed_design, postpone
from tools.axis_compare import clean, settled, pair, read_report
from tools.axis_experiment import run_study
from tools.rolling_checkpoints import engine_revision
from tools.eval_seeds import fingerprint, read_json


def variants(q):
    yield "baseline", q
    for d in range(1, 7):
        v = deepcopy(q)
        for a in v["actions"]:
            postpone(a, d)
        yield f"all_{d}", v
    for meta, v in mixed_design(q, list(range(1, 7))):
        yield meta["name"], v
    for i in range(len(q["actions"])):
        for d in range(1, 7):
            v = deepcopy(q)
            postpone(v["actions"][i], d)
            yield f"hand_{i + 1}_{d}", v


def summarize(report, manifest=HERE / "jitter.json"):
    doc = read_json(manifest)
    assert report["engine_revision"] == doc["engine"]
    assert len(report["runs"]) == len(doc["hashes"])
    assert len({tuple(p) for p in doc["pairs"]}) == len(doc["pairs"])
    good = [True] * len(doc["pairs"])
    summary = {}
    for key, rows in report["runs"].items():
        assert report["hashes"][key] == doc["hashes"][key]
        assert [list(r["pair"]) for r in rows] == doc["pairs"]
        assert all(r["stop"] in ("stage_victory_projected", "stage_defeat") and not r["pruned"] for r in rows)
        for i, row in enumerate(rows):
            good[i] &= row["clean"]
        summary[key] = sum(r["clean"] for r in rows)
    print(f"独立样本 {len(good)} 对，含基准每对 {len(summary)} 条，全部条件都零漏且可核 {sum(good)} 对。")
    print("有损失的延迟组", {k: v for k, v in summary.items() if v != len(good)})
    print("待核", sum(not x["settled"] for group in report["runs"].values() for x in group))
    return summary


def experiment(target, workers, manifest=HERE / "jitter.json"):
    doc = read_json(manifest)
    if engine_revision() != doc["engine"]:
        raise ValueError("请在冻结版本复验")
    if target.exists():
        raise FileExistsError(target)
    requests = dict(variants(doc["baseline"]))
    assert doc["hashes"] == {k: fingerprint(q) for k, q in requests.items()}
    spec = dict(
        question=doc.get("question", "双人八手在逐手、同时和交错晚按时的整局变化"),
        candidates=[
            dict(name=k, family="delay", hypothesis="按冻结输入逐局观察实收")
            for k in requests
            if k != "baseline"
        ],
    )

    def progress(i, n):
        if i % 5 == 0:
            print(i, n, flush=True)

    study = run_study(
        spec, requests, [tuple(t) for t in doc["pairs"]], workers=workers, digest=True, progress=progress
    )
    keys = ("through_frame", "replay_sha256", "stop", "pruned", "first_leak", "outcome", "rejected")

    def receipt(row):
        return dict(
            {k: row[k] for k in keys},
            pair=pair(row),
            settled=settled(row),
            clean=clean(row),
            executed=[
                x.get("frame") if x.get("receipt") == "已执行" else None for x in row["axis_decisions"]
            ],
        )

    report = dict(
        engine_revision=study["engine_revision"],
        hashes=doc["hashes"],
        runs={k: [receipt(r) for r in b["runs"]] for k, b in study["batches"].items()},
    )
    with gzip.open(target, "xt", encoding="utf8") as f:
        json.dump(report, f, ensure_ascii=False, separators=(",", ":"))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, help="写新 .json.gz，不指定时核对本轮结果")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--manifest", type=Path, default=HERE / "jitter.json")
    args = p.parse_args()
    report = (
        experiment(args.output, args.workers, args.manifest)
        if args.output else read_report(args.manifest.with_suffix(".json.gz"))
    )
    summarize(report, args.manifest)
