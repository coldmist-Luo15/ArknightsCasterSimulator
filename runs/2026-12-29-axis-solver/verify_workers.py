"""同一组原生 0-4 每轮重建工作进程，对照跨轮复用进程，所有局均从 F0 算。"""

import sys
from contextlib import nullcontext
from time import perf_counter
from pathlib import Path
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.axis_experiment import run_study, DevelopmentPool
from tools.axis_solve import snapshot
from tools.axis_batch import sample_pairs
from tools.eval_seeds import read_json, write_json
from tools.rolling_checkpoints import engine_revision


def run(reuse):
    q = read_json(ROOT / "examples/0-4-iris-haze-s2.json")
    pairs = sample_pairs(q, "random", 2, 992004)
    start = perf_counter()
    rows = []
    with DevelopmentPool(2) if reuse else nullcontext() as pool:
        for i in range(3):
            config = deepcopy(q)
            config["actions"][0]["frame"] += i
            study = run_study(
                dict(candidates=[], milestones=[], question="跨轮进程一致性核查"),
                {"baseline": config},
                pairs,
                digest=True,
                workers=2,
                development_pool=pool,
            )
            runs = study["batches"]["baseline"]["runs"]
            assert all(r["scope_status"] == "observed" and r["replay_sha256"] for r in runs)
            rows.append(
                dict(
                    request=config,
                    digest=snapshot(runs),
                    replays=[r["replay_sha256"] for r in runs],
                    frames=[r["through_frame"] for r in runs],
                )
            )
    return dict(shared=reuse, elapsed=perf_counter() - start, rows=rows, pairs=pairs)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    if out.exists():
        raise FileExistsError(out)
    results = []
    for shared in (False, True, True, False):
        r = run(shared)
        print(shared, round(r["elapsed"], 2), flush=True)
        results.append(r)
        assert r["rows"] == results[0]["rows"] and len({s["digest"] for s in r["rows"]}) == 3
        write_json(out, dict(engine=engine_revision(), runs=results))
