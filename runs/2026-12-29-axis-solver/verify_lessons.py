"""两个失败样本如何进入下一轮。原开发组和作为反例回收的新局要分开看。"""

from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools.axis_batch import sample_pairs
from tools.axis_compare import clean, pair, read_report, settled
from tools.axis_solve import snapshot
from tools.eval_seeds import fingerprint, stream_key

BASE = HERE / "lessons"


def study(code, label):
    data = read_report(BASE / code / (label + ".json.gz"))
    assert not data["reuse"] and not data["screening"]
    assert set(data["batches"]) == set(data["completed"])
    assert len({stream_key(p) for p in data["pairs"]}) == len(data["pairs"])
    assert data["evaluations"] == len(data["batches"]) * len(data["pairs"])
    for b in data["batches"].values():
        assert b["pairs"] == data["pairs"] == [list(pair(r)) for r in b["runs"]]
        assert b["engine_revision"] == data["engine_revision"]
        assert b["request_sha256"] == fingerprint(b["request"])
        assert b["pass_count"] == sum(r["outcome"] == "win" for r in b["runs"])
        assert b["clean_count"] == sum(map(clean, b["runs"]))
        assert all(r["replay_sha256"] and not r["pruned"] for r in b["runs"])
    return data


def initial_pool():
    all_used = set()
    for tag in ("", "-more", "-fix", "-late"):
        folder = HERE / "reports"
        all_used.update(map(tuple, read_report(folder / ("used" + tag + ".json.gz"))))
        for meta in read_report(folder / ("frozen" + tag + ".json.gz"))["groups"].values():
            all_used.update(map(stream_key, meta["pairs"]))
    return all_used


def confirmation(code, tag, dev, old, new):
    folder = BASE / code
    data = study(code, tag)
    frozen = read_report(folder / (tag + "-frozen.json.gz"))
    assert data["pairs"] == frozen["pairs"] and len(frozen["pairs"]) == 100
    used = set(map(tuple, frozen["excluded"]))
    assert set(map(stream_key, dev["pairs"])) <= used
    assert set(map(stream_key, data["pairs"])).isdisjoint(used)
    assert data["engine_revision"] == frozen["engine_revision"] == dev["engine_revision"]
    assert data["purpose"] == "confirmation"
    a, b = [data["batches"][k] for k in ("baseline", "retained")]
    assert a["request_sha256"] == frozen["sha256"]["baseline"] == dev["batches"][old]["request_sha256"]
    assert b["request_sha256"] == frozen["sha256"]["retained"] == dev["batches"][new]["request_sha256"]
    assert list(map(tuple, data["pairs"])) == list(
        map(tuple, sample_pairs(a["request"], "random", 100, frozen["base"]))
    )
    recon = read_report(folder / (tag + "-receipts.json.gz"))
    assert len(recon["runs"]) == 100
    for x, y in zip(b["runs"], recon["runs"], strict=True):
        assert pair(x) == pair(y) and not y["pruned"] and x["replay_sha256"] == y["replay_sha256"]
    audit(data, old="baseline", new="retained", title=Path(code).name + " " + tag)
    return data


def audit(s, *, old, new, title):
    a, b = [s["batches"][k]["runs"] for k in (old, new)]
    pairs = list(zip(a, b, strict=True))
    good = lambda r: r["outcome"] == "win"
    diff = Counter((good(x), good(y)) for x, y in pairs)
    print(
        title,
        "局数",
        len(b),
        "过关",
        sum(map(good, a)),
        "→",
        sum(map(good, b)),
        "救回",
        diff[False, True],
        "改坏",
        diff[True, False],
        "全守",
        sum(map(clean, a)),
        "→",
        sum(map(clean, b)),
        "待核",
        sum(not settled(x) or not settled(y) for x, y in pairs),
        "候选有拒绝",
        sum(bool(r["rejected"]) for r in b),
    )


def cv8():
    code = "CV-EX-8"
    dev = study(code, "development")
    before = confirmation(code, "first", dev, "baseline", "single_a")
    repair = study(code, "recovery")
    assert repair["pairs"] == dev["pairs"] + before["pairs"]
    assert set(map(stream_key, before["pairs"])) <= initial_pool()
    assert repair["batches"]["baseline"]["request"] == dev["batches"]["baseline"]["request"]
    assert snapshot(repair["batches"]["baseline"]["runs"]) == snapshot(
        dev["batches"]["baseline"]["runs"] + before["batches"]["baseline"]["runs"]
    )
    for name in ("closed", "safe"):
        b = repair["batches"][name]
        assert b["request"] == read_report(BASE / code / (name + ".json"))
        assert all(settled(r) and not r["rejected"] for r in b["runs"])
    prior = before["batches"]["retained"]["runs"]
    assert [i + 1 for i, r in enumerate(prior) if not settled(r)] == [86]
    assert sum(bool(r["rejected"]) for r in prior) == 4
    assert [d["frame"] for d in prior[85]["axis_decisions"] if d.get("receipt") == "未确认"] == [9759, 9759]
    repaired = repair["batches"]["safe"]["runs"][8 + 85]
    assert any(a["frame"] == 10478 and a["receipt"] == "已执行" for a in repaired["field"]["orders"])
    audit(repair, old="closed", new="safe", title=code + " 回收")
    fresh = confirmation(code, "fresh", repair, "closed", "safe")
    assert initial_pool().isdisjoint(map(stream_key, fresh["pairs"]))

    after = study(code, "stun")
    if after["pairs"] != repair["pairs"] + fresh["pairs"]:
        raise AssertionError("回收的三批种子或顺序不一致")
    before = after["batches"]["baseline"]
    actual = after["batches"]["awake"]
    assert before["request"] == repair["batches"]["safe"]["request"]
    assert actual["request"] == read_report(BASE / code / "awake.json")
    prior = repair["batches"]["safe"]["runs"] + fresh["batches"]["retained"]["runs"]
    assert snapshot(prior) == snapshot(before["runs"])
    from copy import deepcopy

    expected = deepcopy(before["request"])
    change = expected["actions"][21]
    assert change["operator_id"] == "char_141_nights"
    change["when"]["all"].append(dict(type="not_stunned", actor="char_141_nights"))
    assert expected == actual["request"]

    def receipt(batch):
        return next(x for x in batch["runs"][108 + 28]["axis_decisions"] if x["index"] == 21)

    old, new = receipt(before), receipt(actual)
    assert (old["frame"], old["receipt"]) == (9759, "拒绝 · stunned")
    assert (new["frame"], new["receipt"]) == (9815, "已执行")
    audit(after, old="baseline", new="awake", title=code + " 等解除")
    print("整局条件核对", status_tally(after, "baseline", "awake"))
    current = confirmation(code, "awake", after, "baseline", "awake")
    stress = read_report(HERE / "timing/H5-1-follow/pressure/frozen.json.gz")
    discarded = set(map(tuple, stress["excluded"])) | set(map(stream_key, stress["pairs"]))
    assert set(map(tuple, read_report(BASE / code / "awake-frozen.json.gz")["excluded"])) == discarded
    for study_result, k, expected in ((after, "awake", 170), (current, "retained", 87)):
        a, b = [study_result["batches"][q] for q in ("baseline", k)]
        assert a["clean_count"] == b["clean_count"] == 0
        assert a["pass_count"] == b["pass_count"] == expected
        assert all(x["outcome"] == y["outcome"] for x, y in zip(a["runs"], b["runs"], strict=True))
        for x in (a, b):
            assert not any("w0-f1-a7-n0" in r["killed_at"] for r in x["runs"])
    print("解除眩晕新局", status_tally(current, "baseline", "retained"))


def status_tally(result, base, new):
    counts = Counter()
    for a, b in zip(*(result["batches"][k]["runs"] for k in (base, new)), strict=True):
        assert pair(a) == pair(b)
        buttons = [next(x for x in r["axis_decisions"] if x["index"] == 21) for r in (a, b)]
        counts[tuple(x.get("receipt") or x["status"] for x in buttons)] += 1
        for k, r in (("旧", a), ("新", b)):
            counts[k + "轴击杀克里夫"] += int("w0-f1-a7-n0" in r["killed_at"])
            counts[k + "轴眩晕拒绝"] += int(any(b["reason"] == "拒绝 · stunned" for b in r["rejected"]))
    return counts


def cv5():
    code = "CV-EX-5"
    d = study(code, "development")
    assert set(map(stream_key, d["pairs"])) <= initial_pool()
    x = d["batches"]["trim"]
    assert x["request"] == read_report(BASE / code / "trim.json")
    diff = d["comparisons"]["trim"]["clean"]
    assert diff["rescued"] == 45 and diff["harmed"] == 16 and x["clean_count"] == 74
    assert Counter(r["first_leak"]["route"] for r in x["runs"] if r["first_leak"]) == {16: 14, 17: 15, 3: 5}
    audit(d, old="baseline", new="trim", title=code + " 开发")
    picked = study(code, "picked")
    expanded = study(code, "expand5")
    waiting = study(code, "guard5")
    extra = study(code, "extra5")
    assert len(picked["pairs"]) == 21 and set(map(tuple, picked["pairs"])) < set(map(tuple, d["pairs"]))
    assert picked["pairs"] == waiting["pairs"]
    assert extra["pairs"] == d["pairs"][:8]
    assert expanded["pairs"] == d["pairs"]
    assert all(test["engine_revision"] == d["engine_revision"] for test in (picked, expanded, waiting, extra))

    # 检查筛选、扩样、再延后使用了同一版请求。相同双种子的完整回放也应相同。
    def compare(subset, key, ref, other):
        chosen = subset["batches"][key]
        prior = ref["batches"][other]
        assert chosen["request"] == prior["request"]
        lookup = {pair(r): r for r in prior["runs"]}
        assert snapshot(chosen["runs"]) == snapshot([lookup[pair(r)] for r in chosen["runs"]])

    compare(picked, "baseline", d, "trim")
    compare(expanded, "baseline", d, "trim")
    compare(picked, "I_AC5", expanded, "relay")
    compare(waiting, "baseline", picked, "I_AC5")
    compare(extra, "baseline", d, "baseline")
    for test, key, counts, task in [
        (picked, "I_AC5", (10, 0), "抽样返场"),
        (expanded, "relay", (17, 26), "扩样返场"),
        (waiting, "alate", (2, 1), "延后返场"),
        (extra, "cycle_0_3054", (4, 1), "额外回转"),
    ]:
        a, b = [test["batches"][k]["runs"] for k in ("baseline", key)]
        delta = Counter((clean(x), clean(y)) for x, y in zip(a, b, strict=True))
        assert (delta[False, True], delta[True, False]) == counts
        if test is not picked:
            assert test["batches"][key]["request"] == read_report(BASE / code / (key + ".json"))
        audit(test, old="baseline", new=key, title=code + " " + task)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("请勿关闭断言")
    cv5()
    cv8()
