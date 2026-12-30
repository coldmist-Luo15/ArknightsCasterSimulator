"""用历史百局的相同种子对检查 H5-1 已有两手修改。仅读取本地研究数据。"""

from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from collections import Counter
from pathlib import Path
import sys

HOME = Path(__file__).resolve().parent
ROOT = HOME.parents[1]
sys.path.insert(0, str(ROOT))

from tools.axis_compare import read_report, pair, clean, settled
from tools.axis_review import ReplayRunner
from tools.eval_seeds import write_json, fingerprint
from tools.rolling_checkpoints import engine_revision


def collect(item):
    name, q, index, seeds = item
    row = ReplayRunner(q, [], digest=True).run(index, seeds)
    return name, compact(row)


def compact(row):
    if row.get("outcome") == "error":
        raise RuntimeError(row["reason"])
    assert row["stop"] in ("stage_defeat", "stage_victory_projected"), row["stop"]
    keys = (
        "index",
        "outcome",
        "through_frame",
        "kills",
        "first_leak",
        "unconfirmed",
        "rejected",
        "replay_sha256",
    )
    return dict(
        {k: row.get(k) for k in keys},
        pair=list(pair(row)),
        clean=clean(row),
        settled=settled(row),
        deaths=row["field"]["departures"],
        casts=[
            [a["index"] + 1, a["status"], a.get("frame")]
            for a in row["axis_decisions"]
            if a["index"] in (10, 12)
        ],
    )


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else HOME / "ablation.json"
    if target.exists():
        raise FileExistsError(target)
    data = read_report(HOME.parent / "2026-12-29-axis-solver/holdout/H5-1/runs.json.gz")["batches"]
    source, dest = data["baseline"], data["retained"]
    revision = engine_revision()
    assert revision == source["engine_revision"] == dest["engine_revision"]
    assert [pair(x) for x in source["runs"]] == [pair(x) for x in dest["runs"]]
    assert len(set(pair(x) for x in source["runs"])) == len(source["runs"]) == 100
    a, b = source["request"], dest["request"]
    assert {**a, "actions": b["actions"]} == b
    assert len(a["actions"]) == len(b["actions"]) == 13
    assert [i for i, (x, y) in enumerate(zip(a["actions"], b["actions"]), 1) if x != y] == [11, 13]
    samples = {
        "initial": list(map(compact, source["runs"])),
        "only11": [],
        "only13": [],
        "both": list(map(compact, dest["runs"])),
    }
    requests = {"initial": a, "both": b}
    jobs = []
    for i in (11, 13):
        q = deepcopy(a)
        q["actions"][i - 1] = b["actions"][i - 1]
        name = f"only{i}"
        requests[name] = q
        jobs.extend((name, q, row["index"], pair(row)) for row in source["runs"])
    with ProcessPoolExecutor(max_workers=10) as pool:
        for n, (name, row) in enumerate(pool.map(collect, jobs), 1):
            samples[name].append(row)
            if n % 25 == 0:
                print(n, name, flush=True)
    counts = {}
    for k, rows in samples.items():
        assert len(rows) == 100 and all(x["pair"] == y["pair"] for x, y in zip(rows, samples["initial"]))
        counts[k] = dict(
            clean=sum(x["clean"] for x in rows),
            unsettled=sum(not x["settled"] for x in rows),
            losses=sum(x["settled"] and x["outcome"] == "loss" for x in rows),
            first_leaks=Counter(x["first_leak"]["name"] for x in rows if x["first_leak"]),
            cast11=sum(x["casts"][0][1] == "triggered" for x in rows),
            cast13=sum(x["casts"][1][1] == "triggered" for x in rows),
        )
    print(counts)
    write_json(
        target,
        dict(
            engine=revision,
            requests={k: fingerprint(q) for k, q in requests.items()},
            counts=counts,
            results=samples,
        ),
    )


if __name__ == "__main__":
    main()
