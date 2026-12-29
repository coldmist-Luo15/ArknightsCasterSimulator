"""复查从单张地图直接起排与整组反例修正后的差距。见 search_log.md 的冻结规则。"""

import argparse
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools.axis_batch import sample_pairs
from tools.axis_compare import environment, pair, read_report
from tools.axis_experiment import run_study
from tools.axis_native import combat_version
from tools.axis_revision import solver_revision
from tools.eval_seeds import evaluate, fingerprint, stream_key
from tools.rolling_checkpoints import engine_revision
from tools.seed_simulation import Settings

FOLDER = HERE / "holdout"
BASE = 720301
N = 100


def archive(file, data):
    raw = (json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf8")
    with file.open("xb") as output:
        output.write(gzip.compress(raw, compresslevel=6, mtime=0))


def prior():
    last = read_report(HERE / "lessons/CV-EX-8/awake-frozen.json.gz")
    return set(map(tuple, last["excluded"])) | set(map(stream_key, last["pairs"]))


def reference(code):
    if code == "CV-EX-5":
        return HERE / "lessons/CV-EX-5/trim.json"
    if code == "CV-EX-8":
        return HERE / "lessons/CV-EX-8/awake.json"
    return HERE / "axes" / (code + ".json")


def freeze(grid=None):
    table = read_report(HERE / "grids/grid-ordered.json.gz")
    meta = read_report(HERE / "freeze-grid-ordered.json")
    old = prior()
    groups = {}
    for i, sid in enumerate(meta["stages"]):
        record = table[sid]
        code = record["code"]
        version = "V079" if code == "H5-1" else "V080"
        source = (grid / sid / version / "retained.json") if grid else (FOLDER / code / "direct.json")
        q = read_report(source)
        assert fingerprint(q) == record["versions"][version]["retained"]["hash"]
        ref = read_report(reference(code))
        assert combat_version(q) == version
        assert combat_version(ref) == ("V079" if code == "2-2" else version)
        qs = {"baseline": q}
        if combat_version(ref) == version and (q["squad"], q["actions"]) != (ref["squad"], ref["actions"]):
            assert environment(q) == environment(ref)
            qs["retained"] = ref
        base = BASE + i
        pairs = [list(p) for p in sample_pairs(q, "random", N, base)]
        keys = set(map(stream_key, pairs))
        assert keys.isdisjoint(old) and len(keys) == N
        old.update(keys)
        groups[code] = dict(
            version=version,
            base=base,
            pairs=pairs,
            requests=qs,
            sha256={k: fingerprint(v) for k, v in qs.items()},
        )
    assert len(groups) == 17 and sum(len(g["requests"]) for g in groups.values()) == 27
    return dict(
        engine=meta["engine"], solver=meta["solver"], groups=groups, excluded=[list(v) for v in sorted(prior())]
    )


def compatible(plan):
    if plan["engine"] != engine_revision():
        return False
    if plan["solver"] == solver_revision():
        return True
    # 复算只读冻结请求。最后一批仅改动历史取样与诊断，未进入逐局执行。
    old = read_report(HERE / "freeze-grid-ordered.json")
    new = read_report(HERE / "freeze-grid-history.json")
    a, b = old["sources"], new["sources"]
    return (
        old["solver"] == plan["solver"]
        and new["solver"] == solver_revision()
        and new["engine"] == old["engine"] == plan["engine"]
        and a.keys() == b.keys()
        and {k for k in a if a[k] != b[k]} == {"tools/axis_history.py", "tools/axis_repair.py"}
    )


def execute(destination, plan, workers, mode):
    if not compatible(plan):
        raise ValueError("须在冻结版本或仅更新历史导入的发行版本上运行。")
    order = ["CV-EX-8", "CV-EX-7", "CV-EX-5", "SK-3", "4-2", "5-9", "S5-2", "H5-1", "CV-4", "CE-5", "2-2"]
    order += sorted(set(plan["groups"]) - set(order))
    for code in order:
        frozen = plan["groups"][code]
        qs = frozen["requests"]
        pairs = frozen["pairs"]
        folder = destination / code
        folder.mkdir(exist_ok=True, parents=True)
        study = folder / "runs.json.gz"
        print(code, "开始", flush=True)
        if mode in ("both", "study") and not study.exists():
            candidates = (
                []
                if len(qs) == 1
                else [
                    dict(
                        name="retained",
                        family="frozen",
                        request="retained.json",
                        hypothesis="同一新局，比较单局起排与回收失败后保留的轴",
                    )
                ]
            )
            spec = dict(
                question="只给图所得的轴，换一组随机流后还能全守吗",
                baseline="direct.json",
                milestones=[],
                candidates=candidates,
                pairs=pairs,
            )
            purpose = "validation" if len(qs) == 1 else "confirmation"
            report = run_study(spec, qs, pairs, workers=workers, purpose=purpose, digest=True)
            assert report["engine_revision"] == plan["engine"]
            archive(study, report)
        if mode == "study":
            continue
        result = read_report(study)
        assert result["pairs"] == pairs and result["engine_revision"] == plan["engine"]
        key = "retained" if mode == "extra" else "baseline"
        if key not in qs:
            continue
        receipts = folder / (key + ".json.gz")
        if not receipts.exists():
            report = evaluate(
                qs[key],
                pairs,
                workers=workers,
                settings=Settings(prefix=False, digest=True, manual_receipts=True),
            )
            archive(receipts, report)
        for a, b in zip(result["batches"][key]["runs"], read_report(receipts)["runs"], strict=True):
            assert (
                pair(a) == pair(b)
                and a["replay_sha256"] == b["replay_sha256"]
                and not a["pruned"]
                and not b["pruned"]
            )
        print(code, [(k, x["pass_count"], x["clean_count"]) for k, x in result["batches"].items()], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path)
    p.add_argument("--grid", type=Path, help="首次冻结时指向同版从图起排输出")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--mode", choices=("both", "study", "receipts", "extra"), default="both")
    args = p.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    dest = args.destination
    dest.mkdir(exist_ok=True, parents=True)
    manifest = dest / "frozen.json.gz"
    plan = freeze(args.grid)
    if manifest.exists():
        assert read_report(manifest) == plan
    else:
        archive(manifest, plan)
    if not args.grid:
        assert read_report(FOLDER / "frozen.json.gz") == plan
    for code, info in plan["groups"].items():
        target = dest / code
        target.mkdir(exist_ok=True)
        for label, q in info["requests"].items():
            f = target / ("direct.json" if label == "baseline" else "retained.json")
            if not f.exists():
                with f.open("x", encoding="utf8", newline="\n") as h:
                    h.write(json.dumps(q, ensure_ascii=False, indent=2) + "\n")
            assert read_report(f) == q
    print("已冻结", len(plan["groups"]), "图，已排除", len(plan["excluded"]), "对。", flush=True)
    execute(dest, plan, args.workers, args.mode)


if __name__ == "__main__":
    main()
