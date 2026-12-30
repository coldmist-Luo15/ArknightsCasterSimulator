"""校验弧光联合加约的输入、通路、分档奖励、结算与逐局摘要。"""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from study import HERE, INPUTS, read_json, read_report, summarize_run, fingerprint, search
from tools.contract_search import change_selection, neighbors, rules_for, audit_options

EXTRA = ("enemy_magical_reduction_1", "enemy_magical_reduction_2", "gx_lyengs_2")
DIGEST = "269742c382c83b0b66b15d9ff2e306b10b2131ae98ea747d865156b93c3f60cc"


def verify(src, doc):
    q = audit_options(src)
    rows = summarize_run(doc)
    plan = doc["plan"]
    assert len(rows) == 585 and plan["no_deaths"]
    assert len(plan["pairs"]) == 1 and tuple(plan["pairs"][0]) == (17, 51)
    assert rows["baseline"]["score"] == 815 and rows["baseline"]["won"]
    assert plan["hashes"]["baseline"] == fingerprint(q)
    ids = {tuple(c["ids"]): c for c in neighbors(q, exchanges=True, combine=EXTRA)}
    assert len(ids) == len(plan["candidates"]) == 584
    scores, leaks = Counter(), Counter()
    for item in plan["candidates"]:
        rebuilt = ids.pop(tuple(item["ids"]))
        assert all(item[k] == v for k, v in rebuilt.items())
        key = item["key"]
        trial = change_selection(q, item["ids"])
        assert plan["hashes"][key] == fingerprint(trial)
        _, tally = rules_for(trial).selection(trial)
        assert tally["score"] == rows[key]["score"] == item["score"] > 815
        assert item["gain"] == item["bonus_delta"] + item["node_delta"]
        assert not rows[key]["won"] and rows[key]["first_leak"]
        scores[item["score"]] += 1
        leaks[rows[key]["first_leak"]["name"]] += 1
    assert not ids and fingerprint(rows) == DIGEST
    print("原轴 815 全守。联合加约 584 组均未获胜。")
    print("选约分档", dict(sorted(scores.items())))
    print("首漏", dict(leaks.most_common()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", type=Path, help="在新目录从 F0 完整重跑")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    base = read_json(INPUTS / "arc-881.json")
    data = (
        search(
            base, args.rerun, workers=args.workers, budget=600, exchanges=True, combine=EXTRA, no_deaths=True
        )
        if args.rerun
        else read_report(HERE / "joint.json.gz")
    )
    verify(base, data)
