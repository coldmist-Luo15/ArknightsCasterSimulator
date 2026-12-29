"""按原始双种子从 F0 复算已有两轴，逐局比较事件摘要、回执和结算。"""

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(os.environ.get("AXIS_STUDY_ROOT", HERE.parents[1])).resolve()))

from tools.axis_compare import pair, read_report
from tools.axis_experiment import run_study
from tools.axis_solve import snapshot
from tools.eval_seeds import fingerprint, write_json
from tools.rolling_checkpoints import engine_revision


def reproduce(src, workers):
    name = src.parent.name
    data = read_report(src)
    if data["purpose"] not in ("development", "confirmation") or data["screening"] or data["reuse"]:
        raise ValueError("仅复现没有筛选或复用的开发与确认记录")
    axes = {k: b["request"] for k, b in data["batches"].items()}
    spec = dict(
        question="按存档的双种子和完整请求重新验算",
        milestones=data["milestones"],
        candidates=data["candidates"],
    )
    study = run_study(spec, axes, data["pairs"], purpose=data["purpose"], digest=True, workers=workers)
    results = {}
    for k, b in data["batches"].items():
        now = study["batches"][k]
        assert b["request_sha256"] == fingerprint(axes[k]) == now["request_sha256"]
        old = b["runs"]
        new = now["runs"]
        for i, (x, y) in enumerate(zip(old, new, strict=True), 1):
            assert pair(x) == pair(y) and x.get("replay_sha256") and x["replay_sha256"] == y["replay_sha256"], (
                name,
                k,
                i,
                "事件",
            )
            assert snapshot([x]) == snapshot([y]) and not x["pruned"] and not y["pruned"], (name, k, i, "整局")
        results[k] = dict(axis=b["request_sha256"], rows=len(new), snapshot=snapshot(new))
    print(name, src.name, sum(r["rows"] for r in results.values()), flush=True)
    return dict(
        source=fingerprint(data), original=data["engine_revision"], engine=engine_revision(), branches=results
    )


def main():
    if not __debug__:
        raise RuntimeError("请勿关闭断言")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--workers", type=int, default=3)
    cli.add_argument("--groups", nargs="+")
    args = cli.parse_args()
    root = HERE / "reports"
    groups = args.groups or sorted(p.name for p in root.glob("*") if (p / "dev.json.gz").exists())
    if not groups:
        raise ValueError("没有可复算的组")
    args.out.mkdir(parents=True, exist_ok=True)
    for name in groups:
        for key in ("dev", "confirm"):
            src = root / name / (key + ".json.gz")
            dest = args.out / (name + "-" + key + ".json")
            if dest.exists():
                r = read_report(dest)
                if r["source"] != fingerprint(read_report(src)) or r["engine"] != engine_revision():
                    raise ValueError(f"{dest} 是另一版记录，请另选目录")
                continue
            write_json(dest, reproduce(src, args.workers))


if __name__ == "__main__":
    main()
