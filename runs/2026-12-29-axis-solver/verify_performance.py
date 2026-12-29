"""验证 12 个开发回放的等价性和单进程 CPU 时间。可在当前版本另起一批。"""

import argparse
from collections import Counter
import gc
from itertools import zip_longest
from pathlib import Path
import time

from reproduce import HERE, engine_revision, fingerprint, read_report, write_json
from tools.axis_compare import clean, settled
from tools.axis_review import ReplayRunner

STORE = HERE / "performance"


def batch(queries):
    result = dict(engine=engine_revision(), runs={})
    for name, case in queries.items():
        q = case["request"]
        seeds = case["pairs"][0]
        gc.collect()
        start = time.process_time()
        runner = ReplayRunner(q, [], digest=True)
        r = runner.run(1, seeds)
        report = runner.report
        elapsed = time.process_time() - start
        events = report["events"]
        assert r["replay_sha256"] and not r["pruned"]
        result["runs"][name] = dict(
            cpu=round(elapsed, 4),
            pair=seeds,
            axis=name,
            stage=q["stage_id"],
            digest=r["replay_sha256"],
            frame=r["through_frame"],
            kills=len(r["killed_at"]),
            clean=clean(r),
            settled=settled(r),
            count=len(events),
            events=fingerprint(events),
            row=fingerprint(r),
        )
        del events, runner, r, report
    assert result["engine"] == engine_revision()
    return result


def compare(queries, data, base):
    assert list(queries) == list(data["runs"]) == list(base["runs"])
    different = []
    for name, case in queries.items():
        a, b = base["runs"][name], data["runs"][name]
        assert b["stage"] == case["request"]["stage_id"] and b["pair"] == case["pairs"][0]
        if {**a, "cpu": b["cpu"]} != b:
            different.append(name)
    print(
        data["engine"][:10],
        f"{sum(r['cpu'] for r in data['runs'].values()):.3f} 秒",
        "与对照不同",
        len(different),
        flush=True,
    )
    return different


def audit_traces(queries):
    earlier = read_report(STORE / "speed-reach.json.gz")
    release = read_report(STORE / "release.json.gz")
    saved = read_report(STORE / "first-difference.json.gz")
    traces = read_report(STORE / "traces.json.gz")
    different = compare(queries, release, earlier)
    assert set(saved) == set(traces["earlier"]) == set(traces["release"]) == set(queries)
    totals = Counter()
    for name, case in queries.items():
        before, after = traces["earlier"][name], traces["release"][name]
        proof = saved[name]
        for payload, record, prefix in (
            (before, earlier["runs"][name], "old"),
            (after, release["runs"][name], "new"),
        ):
            row = payload["row"]
            events = payload["events"]
            assert fingerprint(events) == proof[prefix] == record["events"]
            assert fingerprint(row) == proof[prefix + "_row"] == record["row"]
            assert record["digest"] == row["replay_sha256"] and record["count"] == len(events)
            assert record["frame"] == row["through_frame"] and record["kills"] == len(row["killed_at"])
            assert record["settled"] == settled(row) and record["clean"] == clean(row)
            assert case["pairs"][0] == [row["battle_random_seed"], row["map_random_seed"]]
        left, right = before["row"], after["row"]

        def fields(a, b):
            return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))

        assert fields(left, right) == proof["changed"]
        assert fields(left["field"], right["field"]) == proof["fields"]
        differences = [
            [i, a, b] for i, (a, b) in enumerate(zip_longest(before["events"], after["events"])) if a != b
        ]
        assert len(differences) == proof["different_entries"]
        assert (differences[0][0] if differences else len(before["events"])) == proof["common_prefix"]
        assert (differences[0][1:] if differences else None) == proof["first"]
        first = next(
            (
                [i, a, b]
                for i, a, b in differences
                if a is None or b is None or any(a[k] != b[k] for k in a.keys() & b.keys())
            ),
            None,
        )
        assert first == proof["first_common_field_change"]
        if first:
            totals["共享值变化"] += 1
            print(name, "F" + str(first[1]["frame"]), first[1]["kind"], left["outcome"], "→", right["outcome"])
        elif differences:
            assert all(
                b == {**a, "half_size": b["half_size"]} and "half_size" not in a for _, a, b in differences
            )
            totals["只扩展爆炸事件"] += 1
        elif left != right:
            assert proof["changed"] == ["field"] and proof["fields"] == ["presses"]
            totals["只增加操作记录"] += 1
        else:
            totals["相同"] += 1
    assert len(different) == 11 and totals == {
        "相同": 1,
        "只增加操作记录": 5,
        "只扩展爆炸事件": 2,
        "共享值变化": 4,
    }
    print("逐事件复核", dict(totals))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, help="若指定路径，用当前引擎从头再测。")
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    queries = read_report(STORE / "requests.json.gz")
    assert len(queries) == 12
    base = read_report(STORE / "speed-base.json.gz")
    for name in (
        "speed-base",
        "speed-block",
        "speed-window",
        "speed-reach",
        "reverse-reach",
        "reverse-block",
        "reverse-base",
    ):
        print(name, end=" ")
        assert not compare(queries, read_report(STORE / (name + ".json.gz")), base)
    audit_traces(queries)
    if args.output:
        if args.output.exists() or args.output.suffix != ".json":
            raise ValueError("请指定空闲的 JSON 文件名")
        data = batch(queries)
        write_json(args.output, data)
        print("当前版本与早期性能对照的差异", compare(queries, data, base))
        saved = STORE / "release.json.gz"
        if saved.is_file():
            target = read_report(saved)
            if data["engine"] == target["engine"]:
                assert not compare(queries, data, target)
            else:
                print("当前引擎不同于存档，需复查每个差异。")


if __name__ == "__main__":
    main()
