"""复核 H5-1 的六种顺序、两次自动换序及固定新局。"""

from copy import deepcopy
from itertools import permutations

from verify_timing import HERE, LEVELS, T, batches
from verify_lessons import confirmation, initial_pool
from tools.axis_compare import clean, read_report
from tools.axis_solve import snapshot
from tools.axis_timing_order import _effect, _solo_result, earlier_slot, next_slot, solo_hands
from tools.axis_tolerance import analyze, mixed_result, postpone
from tools.eval_seeds import fingerprint, stream_key
from tools.rolling_checkpoints import engine_revision

FOLLOW = T / "H5-1-follow"
AUTO = FOLLOW / "auto"


def permuted(original, ids):
    result = deepcopy(original)
    previous = None
    for hand in (1, *ids, 7, 10):
        action = result["actions"][hand - 1]
        assert action["kind"] == "deploy"
        action["when"]["all"][1:] = [dict(type="deployed_once", actor=previous)] if previous else []
        previous = action["operator_id"]
    return result


def moved(axis, changes):
    result = deepcopy(axis)
    for change in changes:
        postpone(result["actions"][change["hand"] - 1], change["delay"])
    return result


def compare_middle(original):
    s = batches(T / "H5-1", "middle")
    assert len(s["batches"]) == 24 and len(s["pairs"]) == 9
    d = read_report(T / "H5-1/isolate/isolate.json")
    choices = []
    for ids in permutations((3, 4, 6)):
        q = permuted(original, ids)
        prefix = "seq" + "".join(map(str, ids))
        cases = {
            "baseline" if ids == (3, 4, 6) else prefix: q,
            prefix + "_both": moved(q, d["hands"]),
            prefix + "_late5": moved(q, [dict(hand=10, delay=5)]),
            prefix + "_late6": moved(q, [dict(hand=10, delay=6)]),
        }
        for key, v in cases.items():
            assert s["batches"][key]["request"] == v, key
        if all(s["batches"][key]["clean_count"] == len(s["pairs"]) for key in cases):
            choices.append(prefix)
    assert choices == ["seq463", "seq643"]
    print("固定四种按法均全守", choices)
    return s


def check_delays(folder, chosen):
    delay = batches(folder, "delay-runs")
    mixed = batches(folder, "mixed-runs")
    for source in (delay, mixed):
        base = source["batches"]["baseline"]
        assert chosen["request"] == base["request"] and chosen["pairs"] == base["pairs"]
        assert snapshot(chosen["runs"]) == snapshot(base["runs"])
        assert all(all(map(clean, b["runs"])) for b in source["batches"].values())
    measured = analyze(delay)
    assert measured == read_report(folder / "delay.json")
    assert len(measured["hands"]) == 14 and all(r["consecutive"] == 6 for r in measured["hands"].values())
    expected = mixed_result(mixed, LEVELS)
    assert (
        fingerprint(expected) == fingerprint(read_report(folder / "mixed.json")) and expected["complete"] == 7
    )
    print(
        folder.name,
        delay["evaluations"],
        "次原组与单项，交错另算",
        mixed["evaluations"] - len(mixed["pairs"]),
        "局",
    )
    return delay, mixed


def verify_auto(original, before, after):
    today = read_report(AUTO / "versions.json")
    group = batches(AUTO, "mixed")
    info = read_report(AUTO / "mixed.json")
    diagnosis = info["diagnosis"]
    trial = diagnosis["order"]
    follow = trial["follow_up"]
    assert not trial["all_clean"] and follow["all_clean"]
    assert today["engine"] == group["engine_revision"]
    if today["engine"] != engine_revision():
        print("引擎已更新，使用这些旧记录前请重演。")
    previous = read_report(T / "H5-1/mixed.json")["diagnosis"]
    assert {k: v for k, v in diagnosis.items() if k != "order"} == {
        k: v for k, v in previous.items() if k != "order"
    }
    assert {k: v for k, v in trial.items() if k != "follow_up"} == previous["order"]
    for name, old_file in (("mixed", "mixed-runs"), ("isolate", "isolate/runs"), ("order", "order/runs")):
        current = batches(AUTO, name)
        old = batches(T / "H5-1", old_file)
        assert current["pairs"] == old["pairs"]
        assert current["engine_revision"] == today["engine"]
        assert set(current["batches"]) == set(old["batches"])
        for key, b in current["batches"].items():
            prev = old["batches"][key]
            assert b["request"] == prev["request"] and snapshot(b["runs"]) == snapshot(prev["runs"])
    first, _ = earlier_slot(original, trial["actor"])
    second, actor = next_slot(original, first, trial)
    assert (
        second == permuted(original, (4, 6, 3)) == read_report(FOLLOW / "order.json")
        and actor == follow["neighbour"]
    )
    assert follow["candidate"] == fingerprint(second)
    observation = batches(AUTO, "follow")
    a, mixed = after
    assert observation["engine_revision"] == today["engine"]
    assert observation["pairs"] == group["pairs"] == a["pairs"]
    now = observation["batches"]
    for k, b in group["batches"].items():
        actual = now["order" if k == "baseline" else k]
        assert follow["results"][k] == _effect(b, actual)
        target = mixed["batches"][k]
        assert actual["request"] == target["request"] and snapshot(actual["runs"]) == snapshot(target["runs"])
    assert now["witness"]["request"] == moved(second, diagnosis["hands"])
    assert all(map(clean, now["witness"]["runs"])) and follow["witness"] == 9
    checks = []
    for i in solo_hands(original, diagnosis, (trial["actor"], trial["previous"], actor)):
        for lag in LEVELS:
            key = f"single_{i}_{lag}"
            checks.append((i, lag, key))
            for tag, table in (("before_", before), ("after_", a)):
                b = table["batches"][f"hand_{i}+{lag}"]
                assert now[tag + key]["request"] == b["request"]
                assert snapshot(now[tag + key]["runs"]) == snapshot(b["runs"])
    assert _solo_result(now, checks) == follow["solo"] and not follow["solo"]["issues"]
    assert follow["evaluations"] == observation["evaluations"] == 522
    print(
        "两次自动换序各算",
        trial["evaluations"],
        follow["evaluations"],
        "局。第二次单手全守",
        follow["solo"]["clean"],
    )


def main():
    if not __debug__:
        raise RuntimeError("请启用断言")
    old = read_report(HERE / "axes/H5-1.json")
    middle = compare_middle(old)
    after = check_delays(FOLLOW, middle["batches"]["seq463"])
    check_delays(T / "H5-1-other", middle["batches"]["seq643"])
    verify_auto(old, batches(T / "H5-1", "delay-runs"), after)
    recovery = batches(FOLLOW, "recovery")
    assert recovery["batches"]["baseline"]["request"] == old
    assert recovery["batches"]["retained"]["request"] == read_report(FOLLOW / "order.json")
    assert recovery["pairs"] == sum(
        (read_report(HERE / f"reports/H5-1/{k}.json.gz")["pairs"] for k in ("dev", "confirm")), []
    )
    assert len(recovery["pairs"]) == 109 and all(
        all(map(clean, b["runs"])) for b in recovery["batches"].values()
    )
    new = confirmation(FOLLOW, "fresh", recovery, "baseline", "retained")
    assert all(all(map(clean, b["runs"])) for b in new["batches"].values())
    exclusion = set(map(tuple, read_report(FOLLOW / "fresh-frozen.json.gz")["excluded"]))
    prior = read_report(HERE / "lessons/CV-EX-8/fresh-frozen.json.gz")
    assert initial_pool() <= exclusion and set(map(stream_key, prior["pairs"])) <= exclusion


if __name__ == "__main__":
    main()
