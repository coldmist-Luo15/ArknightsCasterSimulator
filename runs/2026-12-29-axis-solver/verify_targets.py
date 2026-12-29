"""复核 CV-EX-8 开发局的实际真伤分配。--rerun 从 F0 开始重算原始事件。"""

import argparse
from collections import Counter

from reproduce import HERE, engine_revision, fingerprint, read_report
from tools.axis_compare import pair, settled
from tools.axis_review import ReplayRunner

BASE = HERE / "lessons/CV-EX-8"
TARGET = "w0-f1-a7-n0"
ACTOR = "char_002_amiya"
Q = 1 << 32


def single(items):
    (value,) = items
    return value


def account(row, events):
    assert settled(row) and row["outcome"] == "win" and len(row["leaks"]) == 1
    leak = row["first_leak"]
    assert leak["instance"] == TARGET and leak["max_hp"] == 65000
    assert TARGET not in row["killed_at"]
    hp = int(leak["max_hp"]) * Q
    hits = Counter()
    damage = Counter()
    for x in events:
        if x.get("target") != TARGET or "damage_q32" not in x:
            continue
        # 该条轴没有进入复生。逐次核对首层血量，避免把护盾、免伤、切形态算成直接伤害。
        hp -= x["damage_q32"]
        assert hp == x["hp_after_q32"] and hp > 0
        damage[x["source"]] += x["damage_q32"]
        hits[x["source"]] += 1
    assert abs(hp / Q - leak["hp"]) < 1e-6

    def own(kind):
        return [x for x in events if x["kind"] == kind and x.get("source") == ACTOR]

    button = single(own("cast_commit"))["frame"]
    state = single(own("amiya_chimera_start"))
    start = state["frame"]
    end = single(own("amiya_forced_withdraw"))["frame"]
    assert button < start < end < leak["frame"]
    release = [x for x in own("projectile_release") if x.get("packet") == "chimera"]
    impacts = [x for x in own("projectile_hit") if x.get("packet") == "chimera"]
    assert all(start <= x["frame"] < end for x in release)
    assert all(x["damage_type"] == "true" and x["damage_q32"] == state["attack_q32"] for x in impacts)
    assert not (Counter(x["target"] for x in impacts) - Counter(x["target"] for x in release))
    final_blow = [x for x in impacts if x["hp_after_q32"] == 0]
    assert all(row["killed_at"][x["target"]] == x["frame"] for x in final_blow)
    others = [x for x in impacts if x["target"] != TARGET]
    # 等额换靶仅是算术对照。实际转火会改变杂兵存活、技能、仇恨和下一轮状态。
    remaining = hp - sum(x["damage_q32"] for x in others)
    vulnerable = [
        x
        for x in events
        if x["kind"] == "haze_res_down" and x["target"] == TARGET and x["frame"] < end and x["until"] > start
    ]
    summons = [
        x
        for x in row["field"]["summons"]["occupied"]
        if x["start"] < end and (x["until"] is None or x["until"] > start)
    ]
    crash = [
        x
        for x in events
        if x["kind"] == "kalton_crash_tick" and x["target"] == TARGET and start <= x["frame"] < end
    ]
    return dict(
        button=button,
        start=start,
        end=end,
        leak_frame=leak["frame"],
        hp_q32=hp,
        attack=state["attack_q32"],
        release=len(release),
        impacts=len(impacts),
        post=sum(x["frame"] >= end for x in impacts),
        boss=[x["frame"] for x in impacts if x["target"] == TARGET],
        other_kills=len(final_blow),
        resistance=len(vulnerable),
        summons=len(summons),
        crash=len(crash),
        damage=dict(damage),
        hits=dict(hits),
        spare_q32=remaining,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    data = read_report(BASE / "stun.json.gz")
    batch = data["batches"]["awake"]
    assert batch["request"] == read_report(BASE / "awake.json")
    traces = read_report(BASE / "first-eight-events.json.gz")
    assert data["pairs"][:8] == read_report(BASE / "development.json.gz")["pairs"]
    total = Counter()
    for index, (row, events) in enumerate(zip(batch["runs"][:8], traces, strict=True), 1):
        assert list(pair(row)) == data["pairs"][index - 1]
        if args.rerun:
            assert engine_revision() == data["engine_revision"]
            runner = ReplayRunner(batch["request"], [], digest=True)
            current = runner.run(index, pair(row))
            # 回放在内存中含有元组，档案以 JSON 数组保存，按同一序列化格式严格核对。
            assert fingerprint(current) == fingerprint(row), (index, "row")
            assert fingerprint(runner.report["events"]) == fingerprint(events), (index, "events")
            assert fingerprint(runner.report) == row["replay_sha256"]
        info = account(row, events)
        print(
            index,
            info["button"],
            info["start"],
            info["end"],
            info["release"],
            info["impacts"],
            info["post"],
            info["boss"],
            info["other_kills"],
            info["resistance"],
            info["summons"],
            info["crash"],
            round(info["hp_q32"] / Q),
            round(info["spare_q32"] / Q),
            flush=True,
        )
        for key in ("release", "impacts", "post", "other_kills", "crash"):
            total[key] += info[key]
        total["boss"] += len(info["boss"])
        total["none"] += not info["boss"]
        total["short"] += info["spare_q32"] > 0
    print(dict(total))
    assert total == dict(release=132, impacts=127, post=4, other_kills=19, crash=0, boss=5, none=5, short=2)


if __name__ == "__main__":
    main()
