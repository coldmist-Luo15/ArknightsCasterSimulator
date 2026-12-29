"""核对逐手延迟、交错延迟、失守子集和换序后的逐局证据。"""

from pathlib import Path
import sys
from copy import deepcopy
from itertools import combinations

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools.axis_compare import clean, pair, read_report
from tools.axis_isolate import narrow, subsets
from tools.axis_solve import snapshot
from tools.axis_timing_order import earlier_slot, _effect, _solo_result, solo_hands
from tools.axis_tolerance import analyze, mixed_result, postpone
from tools.eval_seeds import fingerprint
from tools.rolling_checkpoints import engine_revision

T = HERE / "timing"
LEVELS = list(range(1, 7))


def batches(folder, name):
    s = read_report(folder / (name + ".json.gz"))
    assert s["purpose"] == "development" and not s["reuse"] and not s["screening"]
    assert s["evaluations"] == len(s["batches"]) * len(s["pairs"])
    for b in s["batches"].values():
        assert b["engine_revision"] == s["engine_revision"]
        assert b["request_sha256"] == fingerprint(b["request"])
        assert b["pairs"] == s["pairs"] == [list(pair(r)) for r in b["runs"]]
        assert b["clean_count"] == sum(map(clean, b["runs"]))
        assert all(r["replay_sha256"] and not r["pruned"] for r in b["runs"])
    return s


def repeat(source, b):
    assert b["source"] == fingerprint(source)
    assert b["original"] == source["engine_revision"]
    assert set(b["branches"]) == set(source["batches"])
    for k, p in b["branches"].items():
        q = source["batches"][k]
        assert p == dict(axis=q["request_sha256"], rows=len(q["runs"]), snapshot=snapshot(q["runs"]))
    if b["engine"] != engine_revision():
        print("当前引擎已不同于重演引擎，需另行复算后使用。")


def validate(code):
    folder = T / code
    delay = batches(folder, "delay-runs")
    measured = read_report(folder / "delay.json")
    assert analyze(delay) == measured
    m = batches(folder, "mixed-runs")
    b = m["batches"]["baseline"]
    assert b["request"] == delay["batches"]["baseline"]["request"]
    assert m["pairs"] == delay["pairs"]
    assert snapshot(b["runs"]) == snapshot(delay["batches"]["baseline"]["runs"])
    d = read_report(folder / "mixed.json")
    assert fingerprint(mixed_result(m, LEVELS)) == fingerprint({k: v for k, v in d.items() if k != "diagnosis"})
    if code != "H5-1-order":
        assert b["request"] == read_report(HERE / "axes" / (code + ".json"))
        repeat(delay, read_report(T / "reproduced.json.gz")[code])
    count = sum(v["clean_count"] for k, v in m["batches"].items() if k != "baseline")
    print(code, "逐手与全队含原轴", delay["evaluations"], "局，交错全守", count, "/ 63")
    return delay, m, d


def subset_result(src, report):
    folder = T / "H5-1"
    raw = batches(folder / "isolate", "runs")
    bad = src["batches"][report["case"]]
    sequence = next(c["sequence"] for c in mixed_result(src, LEVELS)["cases"] if c["name"] == report["case"])
    main = raw["batches"]
    for now, old in (("baseline", src["batches"]["baseline"]), ("whole", bad)):
        assert main[now]["request"] == old["request"]
        assert snapshot(main[now]["runs"]) == snapshot([old["runs"][report["index"] - 1]])
    trials = {}
    for i, group in enumerate(subsets(sequence, report["budget"]), 1):
        b = main["part_" + str(i)]
        q = deepcopy(main["baseline"]["request"])
        for j in group:
            postpone(q["actions"][j], sequence[j])
        assert b["request"] == q
        trials[group] = b["runs"][0]
    assert len(trials) + 2 == raw["evaluations"] == report["evaluations"]
    check = narrow(sequence, main["baseline"]["runs"][0], main["whole"]["runs"][0], trials)
    for k, v in check.items():
        assert fingerprint(v) == fingerprint(report[k]), k
    assert report["minimum"] and [h["hand"] for h in report["hands"]] == [4, 10]
    assert report["first_earlier_defeat"]["frame"] == 3313
    proof = batches(folder, "first-seven")
    assert proof["pairs"] == raw["pairs"] and proof["evaluations"] == 129
    ids = (1, 2, 3, 4, 6, 7, 10)
    for n in range(1, len(ids) + 1):
        for hands in combinations(ids, n):
            b = proof["batches"]["delay_" + "_".join(map(str, hands))]
            query = deepcopy(main["baseline"]["request"])
            for hand in hands:
                postpone(query["actions"][hand - 1], sequence[hand - 1])
            assert query == b["request"]
            assert clean(b["runs"][0]) == (not {4, 10} <= set(hands))


def compare_orders(old, other):
    before, mix, diagnosis = old
    after, new, _ = other
    report = diagnosis["diagnosis"]
    subset_result(mix, report)
    name = "H5-1"
    d = report["order"]
    order = batches(T / name / "order", "runs")["batches"]
    candidate, prev = earlier_slot(before["batches"]["baseline"]["request"], d["actor"])
    assert candidate == order["order"]["request"] == after["batches"]["baseline"]["request"]
    assert d["candidate"] == fingerprint(candidate) and d["previous"] == prev
    for k, v in mix["batches"].items():
        target = order["order" if k == "baseline" else k]
        assert d["results"][k] == _effect(v, target)
        assert snapshot(target["runs"]) == snapshot(new["batches"][k]["runs"])
    focus = deepcopy(candidate)
    for item in report["hands"]:
        postpone(focus["actions"][item["hand"] - 1], item["delay"])
    assert focus == order["witness"]["request"] and all(map(clean, order["witness"]["runs"]))
    checks = []
    for hand in solo_hands(candidate, report, (d["actor"], prev)):
        for lag in LEVELS:
            name = f"single_{hand}_{lag}"
            checks.append((hand, lag, name))
            for tag, s in (("before_", before), ("after_", after)):
                b = s["batches"][f"hand_{hand}+{lag}"]
                assert b["request"] == order[tag + name]["request"]
                assert snapshot(b["runs"]) == snapshot(order[tag + name]["runs"])
    assert d["solo"] == _solo_result(order, checks)
    assert d["solo"]["pending"] == 2 and not d["all_clean"]
    print(
        "H5-1 最少两手重现同一首漏。第一次换序保住交错组，仍有两局单手待核。第二次换序另见 verify_orders.py 和 verify_delays.py。"
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("请勿关闭断言")
    validate("CV-EX-7")
    compare_orders(validate("H5-1"), validate("H5-1-order"))
