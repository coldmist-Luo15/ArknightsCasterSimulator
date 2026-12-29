"""对两条预先冻结的普通图轴做同一池的整局对照，再用 eval_seeds 核对保留轴每一局。"""

import argparse
from pathlib import Path
import sys
import os

ROOT = Path(os.environ.get("AXIS_STUDY_ROOT", Path(__file__).resolve().parents[2])).resolve()
sys.path.insert(0, str(ROOT))
from tools.axis_batch import sample_pairs
from tools.axis_compare import clean, pair, read_report, environment
from tools.axis_experiment import run_study, excluded_pairs
from tools.eval_seeds import evaluate, write_json, fingerprint, stream_key
from tools.rolling_checkpoints import engine_revision
from tools.seed_simulation import Settings


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--exclude", action="append", type=Path, default=[])
    p.add_argument("--base", required=True, type=int)
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--workers", type=int, default=2)
    a = p.parse_args()
    qs = dict(baseline=read_report(a.baseline), retained=read_report(a.candidate))
    if environment(qs["baseline"]) != environment(qs["retained"]):
        raise ValueError("两条轴的环境不同")
    pairs = sample_pairs(qs["baseline"], "random", a.count, a.base)
    blocked = set()
    for f in a.exclude:
        blocked.update(excluded_pairs(read_report(f)))
    assert not blocked.intersection(map(stream_key, pairs))
    a.output.mkdir(parents=True, exist_ok=False)
    for k, q in qs.items():
        write_json(a.output / (k + ".json"), q)
    spec = dict(
        question="同图两条冻结策略整局验收",
        milestones=[],
        baseline="baseline.json",
        candidates=[
            dict(
                name="retained",
                request="retained.json",
                family="frozen",
                hypothesis="核对整局全守、受理与阵容成本",
            )
        ],
        pairs=pairs,
    )
    write_json(a.output / "study.json", spec)
    write_json(
        a.output / "frozen.json",
        dict(
            sha256={k: fingerprint(q) for k, q in qs.items()},
            engine_revision=engine_revision(),
            base=a.base,
            pairs=pairs,
            excluded=sorted(blocked),
        ),
    )
    study = run_study(spec, qs, pairs, workers=a.workers, purpose="confirmation", digest=True)
    write_json(a.output / "confirmation.json", study)
    print(study["comparisons"]["retained"]["clean"], flush=True)
    report = evaluate(
        qs["retained"],
        pairs,
        settings=Settings(prefix=False, digest=True, manual_receipts=True),
        workers=a.workers,
    )
    write_json(a.output / "eval.json", report)
    b = study["batches"]["retained"]
    for x, y in zip(b["runs"], report["runs"], strict=True):
        assert pair(x) == pair(y) and x["replay_sha256"] == y["replay_sha256"]
        assert not x["pruned"] and not y["pruned"]
    print(a.output, b["diversity"], sum(map(clean, b["runs"])), flush=True)


if __name__ == "__main__":
    main()
