"""从 H5-1 的原始开发轴出发，重算交错失守、最小复现与两步相邻换序。"""

import argparse
from pathlib import Path

from reproduce import HERE, read_report, run_study, snapshot
from tools.axis_revision import solver_revision
from tools.axis_tolerance import run
from tools.eval_seeds import write_json


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--workers", type=int, default=3)
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    args.out.mkdir(parents=True, exist_ok=False)
    source = HERE / "timing" / "H5-1"
    saved = read_report(source / "mixed-runs.json.gz")
    d = read_report(source / "isolate" / "isolate.json")
    name = d["case"]
    spec = dict(
        question="在本版复现当时的原轴和会失守的交错按法",
        milestones=[],
        candidates=[v for v in saved["candidates"] if v["name"] == name],
    )
    original = saved["batches"]
    requests = {k: original[k]["request"] for k in ("baseline", name)}
    study = run_study(spec, requests, saved["pairs"], digest=True, workers=args.workers)
    for k in requests:
        assert snapshot(study["batches"][k]["runs"]) == snapshot(original[k]["runs"]), k
    write_json(args.out / "initial.json", study)
    print("重现成功", study["engine_revision"], solver_revision(), flush=True)
    result = run(
        args.out / "mixed",
        study["batches"]["baseline"],
        list(range(1, 7)),
        workers=args.workers,
        mixed=True,
        isolate=d["budget"],
    )
    repeat = result["diagnosis"]
    assert repeat["case"] == name and repeat["hands"] == d["hands"]
    first = repeat["order"]
    assert first["solo"]["pending"] == 2 and not first["all_clean"]
    report = first["follow_up"]
    print(
        "第二次换序",
        report["earlier"],
        report["middle"],
        report["later"],
        "全守",
        report["all_clean"],
        "另算",
        report["evaluations"],
        "局",
    )
    assert report["all_clean"]
    write_json(args.out / "versions.json", dict(engine=study["engine_revision"], solver=solver_revision()))


if __name__ == "__main__":
    main()
