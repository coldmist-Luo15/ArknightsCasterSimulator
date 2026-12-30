"""核对普通图的请求、样本、整局资格和人数。只读随附结果，不替代逐帧重跑。"""

from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from tools.axis_compare import clean, settled, read_report, pair
from tools.eval_seeds import fingerprint, read_json, stream_key


def totals(report):
    best = []
    for s in report.values():
        candidates = [
            (v["retained"]["people"], v["retained"]["actions"])
            for v in s["versions"].values()
            if v["status"] == "clean"
        ]
        if candidates:
            best.append(min(candidates))
    return (
        len(best),
        sum(a for a, _ in best),
        sum(b for _, b in best),
        sum(a == 1 for a, _ in best),
        sum(a == b == 1 for a, b in best),
    )


def automatic(archived, pools, dev, original, jitter):
    """普通十轴搜索的输入、逐步分支、输出与另外抽取的延迟矩阵。"""
    grid = read_report(HERE / "grid-ammo.json.gz")
    manifest = read_json(HERE / "freeze-grid-ammo.json")
    assert set(grid) == set(original)
    assert all(r["versions"] == original[sid]["versions"] for sid, r in grid.items() if sid != "hard_05-01")
    assert totals(grid) == (16, 26, 64, 12, 10)
    auto = read_report(HERE / "automatic.json.gz")
    axis = read_json(HERE / "accepted/H5-1-auto.json")
    for name in ("auto2-default", "auto2-1", "auto1-default"):
        doc = auto[name]
        summary = doc["search"]
        assert summary["config"] == ({"max_operators": 1} if name == "auto2-1" else {})
        assert summary["reference_sha256"] is None and summary["replay_reference_sha256"] is None
        assert summary["budget_per_version"] == 10 and summary["rounds"] == 3
        assert len(summary["pairs"]) == 1 and not summary["challenge_pairs"]
        assert set(map(stream_key, summary["pairs"])) <= dev
        v = summary["versions"]["V079"]
        assert v["unique"] == 10 and v["status"] == "clean" and v["replays"] == 15
        assert v["retained"]["hash"] == fingerprint(doc["retained"])
        if name.startswith("auto2"):
            assert doc["retained"] == axis and summary["solver_revision"] == manifest["solver"]
        else:
            assert doc["retained"] == archived["cold"]["batches"]["solo"]["request"]
        seen = set()
        for step, reports in zip(v["steps"], doc["steps"], strict=True):
            assert reports["pairs"] == summary["pairs"] and reports["engine_revision"] == manifest["engine"]
            for key, batch in reports["batches"].items():
                digest = fingerprint(batch["request"])
                assert digest == batch["request_sha256"] == step["results"][key]["hash"]
                assert [list(pair(r)) for r in batch["runs"]] == summary["pairs"]
                assert sum(map(clean, batch["runs"])) == batch["clean_count"]
                seen.add(digest)
        assert len(seen) == v["unique"]
        steps = [s["batches"] for s in doc["steps"]]
        start = steps[0]["lineup_4"]
        assert len(start["runs"][0]["killed_at"]) == 55
        assert steps[1]["baseline"]["request"] == start["request"]
        assert len(start["runs"][0]["field"]["magazines"]) == 2
        assert sum(a["kind"] == "skill" for a in start["request"]["actions"]) == 4
        assert [len(steps[1][k]["runs"][0]["killed_at"]) for k in ("ammunition_1", "ammunition_2")] == [
            58,
            61,
        ]
        assert steps[2]["baseline"]["request"] == steps[1]["ammunition_2"]["request"]
        assert steps[2]["ordinary_tail"]["request"] == doc["retained"]
        assert steps[2]["ordinary_tail"]["clean_count"] == 1
    assert fingerprint(axis) == grid["hard_05-01"]["versions"]["V079"]["retained"]["hash"]
    assert (
        archived["auto"]["batches"]["baseline"]["request"]
        == archived["finalh5"]["batches"]["baseline"]["request"]
    )
    assert archived["auto"]["batches"]["solo"]["request"] == axis
    assert all(
        r["through_frame"] == 9020
        and clean(r)
        and len(r["killed_at"]) == 62
        and r["receipt_counts"] == {"已执行": 11}
        for r in archived["auto"]["batches"]["solo"]["runs"]
    )
    initial = auto["delays"]["cold-delay"]
    adjusted = [x for x in auto["delays"]["cold-window"] if x["name"][0] == 84]
    assert len(initial) == len(adjusted) == 80
    assert sum(x["result"]["c"] for x in initial) == 65 and all(x["result"]["c"] for x in adjusted)
    assert adjusted[0]["request"] == axis
    used = dev.union(jitter, *pools.values())
    for code in ("wide", "auto"):
        ticket = read_json(HERE / f"jitter-{code}.json")
        trials = read_report(HERE / f"jitter-{code}.json.gz")
        selected = archived[code]["batches"]["solo" if code == "auto" else "wide"]
        assert ticket["baseline"] == selected["request"] == read_json(HERE / f"accepted/H5-1-{code}.json")
        assert selected["clean_count"] == 100
        streams = set(map(stream_key, ticket["pairs"]))
        assert len(streams) == 100 and streams.isdisjoint(used)
        used |= streams
        assert trials["hashes"] == ticket["hashes"] and trials["engine_revision"] == manifest["engine"]
        assert set(trials["runs"]) == set(ticket["hashes"]) and len(trials["runs"]) == 80
        for rows in trials["runs"].values():
            assert [r["pair"] for r in rows] == ticket["pairs"]
            assert all(r["clean"] and r["settled"] and not r["pruned"] and not r["rejected"] for r in rows)
        print(code, "单人输入延迟含基准 8000 局全守")
    print("默认预算，自动调整弹药后", totals(grid))


def audit():
    old = read_report(HERE.parent / "2026-12-29-axis-solver/grids/grid-history.json.gz")
    grid = read_report(HERE / "grid-v1.json.gz")
    assert set(old) == set(grid) and len(grid) == 17
    manifest = read_json(HERE / "freeze-grid-v1.json")
    assert manifest["budget"] == 10 and manifest["trials"] == 1 and manifest["rounds"] == 3
    release = read_report(HERE / "grid-release.json.gz")
    final_source = read_json(HERE / "freeze-grid-release.json")
    assert final_source["engine"] == manifest["engine"]
    assert set(release) == set(grid)
    for sid, s in release.items():
        assert s["base"] == grid[sid]["base"]
        for version, r in s["versions"].items():
            original = grid[sid]["versions"][version]
            assert r["status"] == original["status"] and r["retained"] == original["retained"]
    assert totals(old) == (16, 33, 70, 10, 8)
    assert totals(grid) == totals(release) == (16, 27, 60, 11, 10)
    development = read_report(HERE / "development.json.gz")
    assert development["solver"] == manifest["solver"]
    dev = set(map(stream_key, development["excluded"]))
    for sid, summary in grid.items():
        assert summary["base"] == old[sid]["base"]
        for version, info in summary["versions"].items():
            q = development["ordinary"][sid][version]
            assert info["retained"]["hash"] == fingerprint(q)
            assert len(q["actions"]) == info["retained"]["actions"]
            assert len(q["squad"]) == info["retained"]["people"]
    print("开发组，依次为全守图数、最少人数和、手数和、单人图数、一人一手图数。", totals(old), totals(grid))

    starts = development["experiments"]
    for study in starts.values():
        result = study["search"]
        assert result["engine_revision"] == manifest["engine"]
        assert result["budget_per_version"] == 10 and result["rounds"] == 3
        assert set(map(stream_key, result["pairs"] + result["challenge_pairs"])) <= dev
        for version, q in study["retained"].items():
            ranking = result["versions"][version]
            assert ranking["retained"]["hash"] == fingerprint(q)
            if version in study["extra"]:
                extra = study["extra"][version]
                assert extra["pairs"] == result["challenge_pairs"]
                source = extra["batches"][ranking["challenge"]["selected"]]
                assert source["request"] == q
                assert all(clean(r) for r in source["runs"])
    assert len(starts["prior-default"]["retained"]["V079"]["squad"]) == 6
    for old_case in ("prior-2", "prior-3"):
        assert starts[old_case]["search"]["versions"]["V079"]["status"] == "partial"

    archived = {}
    pools = {}
    for p in sorted(HERE.glob("freeze-*.json")):
        if p.stem.startswith("freeze-grid-"):
            continue
        key = p.stem.removeprefix("freeze-")
        ticket = read_json(p)
        data = read_report(p.with_suffix(".json.gz"))
        assert ticket["engine"] == data["engine_revision"] == manifest["engine"]
        assert data["pairs"] == ticket["pairs"] and ticket["count"] == len(data["pairs"]) == 100
        assert not data["reuse"] and not data["screening"]
        assert set(ticket["hashes"]) == set(data["batches"]) == set(data["completed"])
        assert data["evaluations"] == len(data["batches"]) * 100
        streams = set(map(stream_key, data["pairs"]))
        assert len(streams) == 100
        if key == "pair-v1":  # 定向研究重新使用了这批样本，归入开发。
            assert streams <= dev
        else:
            assert not streams & dev
            pools[key] = streams
        counts = {}
        for name, b in data["batches"].items():
            assert b["request"] == ticket["requests"][name]
            assert fingerprint(b["request"]) == b["request_sha256"] == ticket["hashes"][name]
            assert [list(pair(r)) for r in b["runs"]] == ticket["pairs"]
            assert all(
                not r["pruned"] and r["stop"] in ("stage_victory_projected", "stage_defeat")
                for r in b["runs"]
            )
            counts[name] = sum(map(clean, b["runs"]))
            assert b["clean_count"] == counts[name]
        print(key, counts, data["assessment"]["status"])
        archived[key] = data
    for x, y in combinations(pools, 2):
        if {x, y} == {"duo", "lean"}:
            assert pools[x] == pools[y]
        else:
            assert pools[x].isdisjoint(pools[y])
    jitter = read_json(HERE / "jitter.json")
    times = set(map(stream_key, jitter["pairs"]))
    assert len(times) == 100 and times.isdisjoint(dev.union(*pools.values()))
    for code, sample, name in [
        ("H5-1", "finalh5", "duo"),
        ("4-2", "final42", "solo"),
        ("CV-4", "cv4", "solo"),
        ("S5-2", "s52", "baseline"),
        ("SK-3", "holdsk", "solo"),
        ("1-9", "final19", "solo"),
    ]:
        batch = archived[sample]["batches"][name]
        assert grid[batch["stage_id"]]["code"] == code
        assert all(clean(r) and settled(r) for r in batch["runs"])
        assert batch["request"] == read_json(HERE / "accepted" / (code + ".json"))
        if code == "H5-1":
            assert batch["request"] == starts["challenge2-default"]["retained"]["V079"] == jitter["baseline"]
            assert batch["request"] == archived["duo"]["batches"]["duo"]["request"]
            assert [
                r["clean_count"] for r in starts["challenge2-default"]["extra"]["V079"]["batches"].values()
            ] == [100, 100, 99]
            assert all(
                len(r["killed_at"]) == 62 and r["receipt_counts"] == {"已执行": 8} for r in batch["runs"]
            )
        else:
            assert batch["request"] == development["ordinary"][batch["stage_id"]]["V079"]
            assert len(batch["request"]["squad"]) == len(batch["request"]["actions"]) == 1
    relay = archived["relay"]["batches"]
    assert relay["baseline"]["request"] == jitter["baseline"]
    solo = relay["solo"]
    axis = read_json(HERE / "accepted/H5-1-solo.json")
    assert axis == solo["request"] and len(axis["squad"]) == 1
    assert sum(a["kind"] == "relay_deploy" for a in axis["actions"]) == 6
    assert all(
        clean(r)
        and settled(r)
        and r["through_frame"] == 8868
        and len(r["killed_at"]) == 62
        and r["receipt_counts"] == {"已执行": 11}
        for r in solo["runs"]
    )
    spaced = archived["spaced"]["batches"]
    assert spaced["baseline"]["request"] == axis
    slower = read_json(HERE / "accepted/H5-1-spaced.json")
    assert slower == spaced["spaced"]["request"] and len(slower["squad"]) == 1
    assert all(
        clean(r)
        and settled(r)
        and r["through_frame"] == 8868
        and len(r["killed_at"]) == 62
        and r["receipt_counts"] == {"已执行": 10}
        for r in spaced["spaced"]["runs"]
    )
    probes = read_report(HERE / "relay-variants.json.gz")
    assert probes["engine"] == manifest["engine"]
    window = [
        x["q"]["actions"][7]["frame"]
        for x in probes["cases"]["rcheck"]
        if x["choice"][0] == "shift" and x["r"]["c"]
    ]
    assert window == list(range(5608, 5612))
    assert any(x["q"] == slower and x["r"]["c"] for x in probes["cases"]["rmargin"])
    report = read_report(HERE / "jitter.json.gz")
    assert report["hashes"] == jitter["hashes"] and report["engine_revision"] == jitter["engine"]
    assert set(report["runs"]) == set(jitter["hashes"]) and len(report["runs"]) == 62
    for rows in report["runs"].values():
        assert [r["pair"] for r in rows] == jitter["pairs"]
        assert all(r["settled"] and r["clean"] and not r["pruned"] and not r["rejected"] for r in rows)
    print("双人按键延迟含基准", 62 * 100, "局全守")
    for source in ("pool-before.json", "pool-v1.json"):
        cases = read_json(HERE / source)
        rows = [r for stage in cases["stages"] for r in stage["rows"]]
        assert len(rows) == 518
        print(source, "无可选站位", sum(not r["eligible"] for r in rows))
    sweep = read_report(HERE / "sweep-v1.json.gz")
    assert (
        sweep["solver"] == manifest["solver"]
        and sweep["engine"] == manifest["engine"]
        and sweep["same_solver"]
    )
    assert len(sweep["cases"]) == 518
    assert all(
        not r.get("error") and not r["rejected"] and fingerprint(r["request"]) == r["hash"]
        for r in sweep["cases"]
    )
    print("锁单卡首发", Counter((r["full"], r["settled"]) for r in sweep["cases"]))
    op = next(
        r
        for r in sweep["cases"]
        if r["loadout"]["operator_id"] == "char_4229_aphris" and r["loadout"]["skill"] == 3
    )
    assert op["emitted"]["relay_deploy"] == op["emitted"]["relay_withdraw"] == 6
    assert op["kills"] == 55 and op["first_leak"]["frame"] == 8219
    automatic(archived, pools, dev, release, times)
    print("核对通过。")


if __name__ == "__main__":
    audit()
