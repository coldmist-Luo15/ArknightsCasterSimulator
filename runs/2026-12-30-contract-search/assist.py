"""固定预算的授层接力和撤退对照。默认只校验仓库内的战报。"""

import argparse
import gzip
import json
from pathlib import Path

from study import (
    HERE,
    INPUTS,
    fingerprint,
    read_json,
    read_report,
    search,
    settled,
    summarize_run,
)

from tools.contract_replay import _one


def pick(doc):
    """仅给杀掉原首漏、无拒绝且首位阵亡有出弹记录的接手方案一次修复机会。"""
    target = doc["plan"]["assist"].get("target")
    choices = []
    for key, result in doc["results"].items():
        row = result["runs"][0]
        if key == "baseline" or not target or row["rejected"] or not settled(row):
            continue
        if not any(target in w["defeated"] for w in row.get("mantra_rounds", ())):
            continue
        if not (row["first_casualty"] or {}).get("release"):
            continue
        choices.append((len(row["defeats"]), -row["through_frame"], -row["kills"], key))
    return min(choices)[-1] if choices else None


def run(dst, request):
    dst.mkdir(parents=True, exist_ok=False)
    logs = {}

    def trial(label, q, **kw):
        path = dst / label
        doc = search(q, path, workers=1, no_deaths=True, **kw)
        axes = {k: read_json(path / f"{k}.json") for k in doc["results"]}
        logs[label] = dict(doc=doc, inputs=axes)
        return doc

    team = trial("team", request, assist=True, budget=4)
    key = pick(team)
    if key:
        release = trial("release", logs["team"]["inputs"][key], rescue=team, budget=1)
        for name in release["results"]:
            if name != "baseline":
                q = logs["release"]["inputs"][name]
                pair = release["plan"]["pairs"][0]
                logs["f0"] = _one((name, q, pair, release["plan"]["score"], True))[1]
    with gzip.open(dst / "assist.json.gz", "xt", encoding="utf8") as f:
        json.dump(logs, f, ensure_ascii=False, separators=(",", ":"))
    return logs


def from_start(row):
    # 与基线的首处分歧由多轴对照器另行附加，单独计算时没有参照。
    data = dict(row, snapshot_frames=[])
    data.pop("first_change", None)
    return data


def verify(logs, *, fixture=True):
    team = logs["team"]["doc"]
    q = logs["team"]["inputs"]["baseline"]
    summaries = {}
    for label in ("team", "release"):
        if label not in logs:
            continue
        doc, inputs = logs[label]["doc"], logs[label]["inputs"]
        plan = doc["plan"]
        assert plan["no_deaths"] and plan["score"] == team["plan"]["score"]
        assert plan["pairs"] == team["plan"]["pairs"]
        assert plan["hashes"] == {k: fingerprint(v) for k, v in inputs.items()}
        assert set(doc["results"]) == set(inputs)
        assert all(v == dict(q, actions=v["actions"]) for v in inputs.values())
        summaries[label] = summarize_run(doc)
    key = pick(team)
    assert ("release" in logs) == bool(key)
    if key:
        release = logs["release"]["doc"]
        assert release["plan"]["source"] == key and release["plan"]["rescue_sha256"] == fingerprint(team)
        assert logs["release"]["inputs"]["baseline"] == logs["team"]["inputs"][key]
        original = team["results"][key]["runs"][0]
        assert release["results"]["baseline"]["runs"][0] == from_start(original)
        for name, result in release["results"].items():
            if name != "baseline":
                assert logs["f0"] == from_start(result["runs"][0])
    if fixture:
        assert q == read_json(INPUTS / "arc-before-grant.json")
        assert logs["release"]["inputs"]["rescue_001"] == read_json(INPUTS / "arc-after-grant.json")
        assert len(summaries["team"]) == 5 and len(summaries["release"]) == 2
        assert all(
            not row["won"] and row["score"] == 825 for group in summaries.values() for row in group.values()
        )
        before, after = summaries["team"]["baseline"], logs["f0"]
        target = team["plan"]["assist"]["target"]
        assert before["kills"] == 23 and before["first_leak"]["frame"] == 5987
        assert before["first_leak"]["instance"] == target
        win = after["mantra_rounds"][-1]
        assert [g["frame"] for g in win["grants"] if target in g["targets"]] == [5754, 5813, 5943]
        assert win["defeated"][target] == 5946 and original["first_casualty"]["release"]["frame"] == 6247
        assert after["kills"] == 24 and settled(after) and not after["defeats"] and not after["rejected"]
        assert after["first_leak"]["frame"] == 6401 and after["first_leak"]["route"] == 26
        print("弧光开发局 23 → 24 杀，首漏 F5987 → F6401。仍未通关。")
    return fingerprint(summaries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", type=Path, help="重算到新目录，包含撤退候选的独立整局复核")
    parser.add_argument("--request", type=Path, help="改用另一份合约请求进行开发对照，需指定 --rerun")
    args = parser.parse_args()
    if args.request and not args.rerun:
        parser.error("--request 需要配合 --rerun")
    data = (
        run(args.rerun, read_json(args.request or INPUTS / "arc-before-grant.json"))
        if args.rerun
        else read_report(HERE / "assist.json.gz")
    )
    print(verify(data, fixture=not args.request))
