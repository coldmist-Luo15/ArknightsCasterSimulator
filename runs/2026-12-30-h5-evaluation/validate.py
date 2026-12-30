"""按冻结清单用正式战斗入口从 F0 逐局复验，禁用剪枝、重用、抽筛。"""

from pathlib import Path
import sys, json, gzip
from argparse import ArgumentParser
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.axis_experiment import run_study
from tools.axis_compare import clean, settled
from tools.axis_search import acceptance
from tools.rolling_checkpoints import engine_revision
from tools.eval_seeds import fingerprint


def check(path, n, destination):
    if destination.exists():
        raise FileExistsError(destination)
    config = json.loads(path.read_bytes())
    assert config["engine"] == engine_revision()
    req = config["requests"]
    assert config["hashes"] == {k: fingerprint(q) for k, q in req.items()}
    pairs = [tuple(p) for p in config["pairs"]]
    spec = dict(
        question=config["question"],
        candidates=[
            dict(name=k, family="lineup", hypothesis=config["question"]) for k in req if k != "baseline"
        ],
    )
    purpose = "confirmation" if len(req) == 2 else "validation"
    run = run_study(spec, req, pairs, workers=n, purpose=purpose, digest=True)
    chosen = next(reversed(req))
    run["assessment"] = acceptance(run, chosen, development_clean=config["development_clean"])
    for name, batch in run["batches"].items():
        print(
            name,
            Counter((settled(r), r["outcome"], clean(r)) for r in batch["runs"]),
            Counter(v["first_leak"]["route"] for v in batch["runs"] if v["first_leak"]),
            flush=True,
        )
    print("result", run["assessment"]["status"], run["evaluations"], flush=True)
    with gzip.open(destination, "xt", encoding="utf-8", compresslevel=6) as file:
        json.dump(run, file, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("workers", type=int)
    parser.add_argument("--output", type=Path, help="另写 .json.gz，不覆盖既有结果")
    args = parser.parse_args()
    check(args.manifest, args.workers, args.output or args.manifest.with_suffix(".json.gz"))
