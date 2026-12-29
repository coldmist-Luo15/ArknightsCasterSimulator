"""逐组核对十种晚按方式，跨组只按同一百对双种子统计。"""

from collections import Counter

from paired_delays import HERE, LABELS, N, counts, freeze, read_report, stream_key
from verify_lessons import study
from tools.axis_compare import clean, settled

FOLDER = HERE / "timing/H5-1-follow"
DATA = FOLDER / "pressure"


def main():
    if not __debug__:
        raise RuntimeError("请启用断言")
    previous = read_report(FOLDER / "fresh-frozen.json.gz")
    used = set(map(tuple, previous["excluded"])) | set(map(stream_key, previous["pairs"]))
    plan, paired = freeze(read_report(HERE / "axes/H5-1.json"), read_report(FOLDER / "order.json"), used)
    stored = read_report(DATA / "frozen.json.gz")
    for field in ("base", "pairs", "variants"):
        assert stored[field] == plan[field]
    assert stored["excluded"] == [list(p) for p in plan["excluded"]]
    if any(stored[field] != plan[field] for field in ("engine", "solver")):
        print("本机已有其他版本，报告只核对存档。")
    safe = [set(range(N)), set(range(N))]
    affected = [set(), set()]
    unresolved = [set(), set()]
    for name, axes in paired.items():
        s = study(DATA, name)
        assert s["pairs"] == plan["pairs"] and s["engine_revision"] == stored["engine"]
        assert s["purpose"] == "confirmation"
        a, b = [s["batches"][k]["runs"] for k in LABELS]
        for pos, k in enumerate(LABELS):
            target = s["batches"][k]
            assert axes[k] == target["request"]
            safe[pos].intersection_update(i for i, r in enumerate(target["runs"]) if clean(r))
            unresolved[pos].update(i for i, r in enumerate(target["runs"]) if not settled(r))
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            if clean(x) and not clean(y):
                affected[0].add(i)
            if clean(y) and not clean(x):
                affected[1].add(i)
        delta = Counter(counts(s))
        actual = s["comparisons"]["retained"]["clean"]
        for label in ("harmed", "rescued"):
            assert actual[label] == delta[label], name
        print(
            name,
            "全守",
            delta["baseline"],
            "→",
            delta["retained"],
            "救回",
            delta["rescued"],
            "改坏",
            delta["harmed"],
            "两边待核",
            delta["baseline_pending"],
            delta["retained_pending"],
            "有拒绝",
            delta["baseline_rejected"],
            delta["retained_rejected"],
        )
        if name == "witness":
            failure, repair = a[11], b[11]
            leak = failure["first_leak"]
            assert (leak["frame"], leak["instance"]) == (8095, "w0-f11-a5-n0")
            assert repair["killed_at"][leak["instance"]] == 7505 and clean(repair)
    print("同一对种子经受全部十种晚按", len(safe[0]), "→", len(safe[1]), "总对数", N)
    print("有至少一组失去原全守", sorted(i + 1 for i in affected[0]))
    print("有至少一组补成全守", sorted(i + 1 for i in affected[1]))
    print("新顺序有待核", sorted(i + 1 for i in unresolved[1]))


if __name__ == "__main__":
    main()
