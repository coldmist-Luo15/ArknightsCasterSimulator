"""对 CV-EX-8 首批开发局同种子改变转火时机，保留完整事件与每手回执。"""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

from holdout import archive
from verify_targets import (
    ACTOR,
    BASE,
    TARGET,
    Q,
    engine_revision,
    fingerprint,
    pair,
    read_report,
    ReplayRunner,
    settled,
)
from tools.axis_compare import clean

FRONT = [f"w1-f0-a{a}-n0" for a in range(8, 13)]


def variant(base, count):
    req = deepcopy(base)
    cast = req["actions"][23]
    assert len(req["actions"]) == 33 and cast["operator_id"] == ACTOR and cast["kind"] == "skill"
    cast["when"]["all"].extend(
        [dict(type="group_kills", targets=FRONT, value=count), dict(type="not_stunned", actor=ACTOR)]
    )
    return req


def simulate(task):
    request, index, seeds = task
    runner = ReplayRunner(request, [], digest=True)
    row = runner.run(index, tuple(seeds))
    if row["outcome"] == "error":
        raise ValueError(row["reason"])
    assert fingerprint(runner.report) == row["replay_sha256"]
    return [row, runner.report["events"]]


def inspect(data, request, seeds, level):
    assert data["request"] == request and data["events_sha256"] == fingerprint(data["games"])
    totals = Counter()
    actors = Counter()
    next_holder = Counter()
    hp_total = 0
    for i, ((row, events), key) in enumerate(zip(data["games"], seeds, strict=True), 1):
        assert pair(row) == tuple(key) and row["index"] == i
        assert settled(row) and not row["pruned"]
        decision = next(x for x in row["axis_decisions"] if x["index"] == 23)
        frame = decision.get("frame")
        if frame is not None:
            assert sum(row["killed_at"].get(u, 10**9) <= frame for u in FRONT) >= level
        impacts = [
            x
            for x in events
            if x["kind"] == "projectile_hit" and x.get("packet") == "chimera" and x.get("source") == ACTOR
        ]
        boss = sum(x["target"] == TARGET for x in impacts)
        finish = [
            x for x in events if x.get("target") in FRONT and x.get("hp_after_q32") == 0 and "damage_q32" in x
        ]
        assert all(row["killed_at"][x["target"]] == x["frame"] for x in finish)
        assert len(finish) == len(set(FRONT) & set(row["killed_at"]))
        actors.update(x["source"] for x in finish)
        hp = 65000 * Q
        for x in events:
            if x.get("target") == TARGET and "damage_q32" in x:
                hp = max(0, hp - x["damage_q32"])
                if not hp:
                    break
                assert hp == x["hp_after_q32"]
        leak = next((x for x in row["leaks"] if x["instance"] == TARGET), None)
        assert hp and leak and abs(hp / Q - leak["hp"]) < 1e-6
        hp_total += hp
        defeats = [
            x["frame"]
            for x in events
            if x["kind"] == "operator_defeated" and x.get("operator_id") == ACTOR and x["frame"] >= 9009
        ]
        forced = [
            x["frame"]
            for x in events
            if x["kind"] == "amiya_forced_withdraw" and x.get("source") == ACTOR and x["frame"] >= 9009
        ]
        if level == 2 and defeats:
            (end,) = defeats
            (fatal,) = [
                x
                for x in events
                if x["frame"] == end
                and x["kind"] == "cliff_hit"
                and x.get("holder") == ACTOR
                and x["hp_after_q32"] == 0
            ]
            assert fatal["source"] == TARGET and fatal["damage_q32"] == 1300 * Q
            burst = [
                x
                for x in events
                if x["kind"] == "cliff_skill_release" and x.get("holder") == ACTOR and x["frame"] < end
            ]
            assert burst and 0 < end - burst[-1]["frame"] < 30
            after = next(x for x in events if x["kind"] == "cliff_start" and x["frame"] > end)
            next_holder[after["holder"].split("#")[0]] += 1
        totals.update(
            win=int(row["outcome"] == "win"),
            clean=int(clean(row)),
            cast=int(frame is not None),
            rejected=len(row["rejected"]),
            hit=len(impacts),
            boss=boss,
            first_down=int(not hp),
            final=int(TARGET in row["killed_at"]),
            defeat=int(bool(defeats)),
            forced=int(bool(forced)),
        )
        print(
            i,
            frame,
            len(impacts),
            boss,
            round(hp / Q),
            len(row["killed_at"]),
            [x["instance"] for x in row["leaks"]],
            defeats,
            forced,
        )
    mean_hp = round(hp_total / (Q * len(seeds)))
    metrics = (totals["win"], totals["cast"], totals["boss"], totals["hit"], totals["defeat"], mean_hp)
    assert (
        metrics == {0: (8, 8, 5, 127, 0, 37866), 2: (8, 8, 39, 131, 6, 28092), 4: (0, 1, 6, 7, 7, 39787)}[level]
    )
    assert not any(totals[k] for k in ("clean", "rejected", "first_down", "final"))
    if level == 2:
        assert next_holder == {"char_338_iris": 1, "token_10073_morphs_ghost": 5}
    print(dict(totals), dict(actors), "首形态平均漏出余血", mean_hp, "下一次普攻锁定", dict(next_holder))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rerun", type=Path, help="从 F0 复算两种按法，指定一个不存在的归档文件")
    cli.add_argument("--workers", type=int, default=4)
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    source = read_report(BASE / "stun.json.gz")
    batch = source["batches"]["awake"]
    pairs = source["pairs"][:8]
    assert pairs == read_report(BASE / "development.json.gz")["pairs"]
    req = batch["request"]
    assert req == read_report(BASE / "awake.json")
    requests = {str(n): variant(req, n) for n in (2, 4)}
    if args.rerun:
        assert not args.rerun.exists() and engine_revision() == source["engine_revision"]
        data = dict(engine=source["engine_revision"], pairs=pairs, variants={})
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for name, q in requests.items():
                games = list(pool.map(simulate, [(q, i, p) for i, p in enumerate(pairs, 1)]))
                data["variants"][name] = dict(request=q, games=games, events_sha256=fingerprint(games))
                print(name, "ok", flush=True)
        archive(args.rerun, data)
        assert fingerprint(data) == fingerprint(read_report(BASE / "frontline.json.gz"))
    else:
        data = read_report(BASE / "frontline.json.gz")
    assert (
        data["engine"] == source["engine_revision"]
        and data["pairs"] == pairs
        and data["variants"].keys() == requests.keys()
    )
    games = list(zip(batch["runs"][:8], read_report(BASE / "first-eight-events.json.gz"), strict=True))
    print("original")
    inspect(dict(request=req, games=games, events_sha256=fingerprint(games)), req, pairs, 0)
    for name, q in requests.items():
        print("wait", name)
        inspect(data["variants"][name], q, pairs, int(name))


if __name__ == "__main__":
    main()
