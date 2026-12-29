"""对冻结的 H5-1 两个部署顺序作固定压力测试。每个条件复用同一百对种子。"""

import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path

from reproduce import HERE, engine_revision, fingerprint, pair, read_report, run_study, write_json
from tools.axis_batch import sample_pairs
from tools.axis_compare import clean, environment, settled
from tools.axis_revision import solver_revision
from tools.axis_tolerance import mixed_design, postpone
from tools.eval_seeds import stream_key

BASE = 695125
N = 100
LABELS = ("baseline", "retained")


def conditions(q):
    result = {}
    witness = read_report(HERE / "timing/H5-1/isolate/isolate.json")["hands"]
    single = read_report(HERE / "timing/H5-1/order/order-result.json")["solo"]["issues"]
    for key, hands in [("witness", witness)] + [(f"hand_{i['hand']}_{i['delay']}", [i]) for i in single]:
        changed = deepcopy(q)
        for item in hands:
            postpone(changed["actions"][item["hand"] - 1], item["delay"])
        result[key] = changed
    for item, changed in mixed_design(q, list(range(1, 7))):
        result[item["name"]] = changed
    assert len(result) == len(set(map(fingerprint, result.values()))) == 10
    return result


def freeze(before, after, exclude):
    assert environment(before) == environment(after)
    assert before["squad"] == after["squad"]
    cases = [conditions(q) for q in (before, after)]
    pairs = [list(p) for p in sample_pairs(before, "random", N, BASE)]
    assert len(set(map(stream_key, pairs))) == N
    assert set(map(stream_key, pairs)).isdisjoint(exclude)
    paired = {case: dict(zip(LABELS, (group[case] for group in cases), strict=True)) for case in cases[0]}
    plan = dict(
        engine=engine_revision(),
        solver=solver_revision(),
        base=BASE,
        pairs=pairs,
        excluded=sorted(exclude),
        variants={case: {n: fingerprint(q) for n, q in qs.items()} for case, qs in paired.items()},
    )
    return plan, paired


def counts(data):
    cases = Counter()
    for a, b in zip(*(data["batches"][k]["runs"] for k in LABELS), strict=True):
        assert pair(a) == pair(b)
        if not settled(a) or not settled(b):
            cases["pending"] += 1
        else:
            cases[
                "both"
                if clean(a) and clean(b)
                else "harmed"
                if clean(a)
                else "rescued"
                if clean(b)
                else "neither"
            ] += 1
        if clean(a) and not clean(b):
            cases["lost_including_unknown"] += 1
        for k, r in zip(LABELS, (a, b), strict=True):
            cases[k] += int(clean(r))
            cases[k + "_pending"] += int(not settled(r))
            cases[k + "_rejected"] += int(bool(r["rejected"]))
    return dict(cases)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--fresh", type=Path, default=HERE / "timing/H5-1-follow/fresh-frozen.json.gz")
    cli.add_argument("--other", type=Path, default=HERE / "timing/H5-1-follow/order.json")
    cli.add_argument("--workers", type=int, default=3)
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("不能关闭断言")
    original = read_report(HERE / "axes/H5-1.json")
    candidate = read_report(args.other)
    previous = read_report(args.fresh)
    assert previous["sha256"] == dict(baseline=fingerprint(original), retained=fingerprint(candidate))
    used = set(map(tuple, previous["excluded"])) | set(map(stream_key, previous["pairs"]))
    plan, paired = freeze(original, candidate, used)
    args.out.mkdir(parents=True, exist_ok=False)
    write_json(args.out / "frozen.json", plan)
    for name, qs in paired.items():
        spec = dict(
            question="两种部署顺序执行相同晚按指令时，原全守是否受到损害",
            milestones=[],
            candidates=[dict(name="retained", request="retained.json", family="order", hypothesis=name)],
        )
        result = run_study(spec, qs, plan["pairs"], workers=args.workers, purpose="confirmation", digest=True)
        assert result["engine_revision"] == plan["engine"] and solver_revision() == plan["solver"]
        assert all(b["request_sha256"] == plan["variants"][name][k] for k, b in result["batches"].items())
        write_json(args.out / (name + ".json"), result)
        print(name, counts(result), flush=True)


if __name__ == "__main__":
    main()
