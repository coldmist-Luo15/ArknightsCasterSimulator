"""用既有开发局复查 CV-EX-5 两个小样本候选。默认只读归档。"""

import argparse
from pathlib import Path

from holdout import HERE, archive, read_report
from tools.axis_compare import clean, pair, settled
from tools.axis_experiment import run_study
from tools.axis_solve import snapshot
from tools.eval_seeds import fingerprint
from tools.rolling_checkpoints import engine_revision

FOLDER = HERE / "lessons/CV-EX-5"
SOURCES = {
    "baseline": "development",
    "trim": "development",
    "relay": "expand5",
    "cycle_0_3054": "extra5",
    "alate": "guard5",
}
CHECKS = (("baseline", "cycle_0_3054"), ("relay", "alate"), ("trim", "alate"))


def examine(result, old, pairs):
    assert result["pairs"] == pairs and result["purpose"] == "development" and result["digest"]
    assert result["engine_revision"] == read_report(HERE / "freeze-grid-history.json")["engine"]
    assert set(result["batches"]) == set(old)
    records = {}
    counts = {
        "baseline": (57, 45),
        "trim": (79, 74),
        "relay": (72, 65),
        "cycle_0_3054": (85, 74),
        "alate": (86, 81),
    }
    for name, b in result["batches"].items():
        prior = old[name]
        assert fingerprint(b["request"]) == prior["request_sha256"] == fingerprint(prior["request"])
        assert list(map(pair, b["runs"])) == list(map(tuple, pairs))
        rows = {pair(x): x for x in b["runs"]}
        subset = [rows[pair(x)] for x in prior["runs"]]
        assert snapshot(subset) == snapshot(prior["runs"]), name
        assert len(rows) == 108 and all(
            x["replay_sha256"] and not x["pruned"] and not x.get("rejected") for x in rows.values()
        )
        pending = [(i, x["outcome"], x["unconfirmed"]) for i, x in enumerate(b["runs"], 1) if not settled(x)]
        expected = [(58, "unsettled", ["艾雅法拉"])] if name == "cycle_0_3054" else []
        assert pending == expected, (name, pending)
        records[name] = b["runs"]
        wins = sum(settled(x) and x["outcome"] == "win" for x in b["runs"])
        full = sum(map(clean, b["runs"]))
        assert counts[name] == (wins, full) == (b["pass_count"], b["clean_count"])
        print(name, "old", len(subset), "win", wins, "clean", full, "pending", pending)
    assert result["evaluations"] == 540
    for (source, dest), expected in zip(
        CHECKS, [(107, 40, 11, 37, 9), (108, 24, 8, 22, 8), (108, 23, 16, 20, 13)], strict=True
    ):
        cases = [
            (i, a, b)
            for i, (a, b) in enumerate(zip(records[source], records[dest], strict=True), 1)
            if settled(a) and settled(b)
        ]
        lost_win = [i for i, a, b in cases if a["outcome"] == "win" and b["outcome"] == "loss"]
        rescued = [i for i, a, b in cases if a["outcome"] == "loss" and b["outcome"] == "win"]
        lost_clean = [i for i, a, b in cases if clean(a) and not clean(b)]
        gained = [i for i, a, b in cases if not clean(a) and clean(b)]
        assert (len(cases), len(gained), len(lost_clean), len(rescued), len(lost_win)) == expected
        print(
            source,
            "->",
            dest,
            "settled",
            len(cases),
            "new_clean",
            len(gained),
            "lost_clean",
            lost_clean,
            "new_win",
            len(rescued),
            "lost_win",
            lost_win,
        )


def replay_pending(result):
    from tools.axis_review import ReplayRunner

    batch = result["batches"]["cycle_0_3054"]
    old = batch["runs"][57]
    assert engine_revision() == result["engine_revision"]
    runner = ReplayRunner(batch["request"], [], digest=True)
    row = runner.run(58, pair(old))
    assert fingerprint(row) == fingerprint(old)
    assert fingerprint(runner.report) == row["replay_sha256"]
    events = runner.report["events"]
    caster = "char_180_amgoat"
    active = [(x["frame"], x["kind"]) for x in events if x.get("source") == caster]
    assert active == [(1502, "deployment"), (4741, "ordinary_attack"), (4762, "cast_target_dead")]
    locks = [
        (x["frame"], x["holder"])
        for x in events
        if x["kind"] == "bombardier_start" and x["source"] == "w0-f4-a0-n0" and 6300 <= x["frame"] <= 6650
    ]
    assert locks == [(f, "token_10073_morphs_ghost#" + str(n)) for f, n in ((6336, 36), (6471, 37), (6606, 40))]
    assert any(
        x["kind"] == "bombardier_hit"
        and x.get("holder") == caster
        and x["source"] == "w0-f4-a0-n0"
        and x["frame"] == 6510
        and x["hp_after_q32"] == 0
        for x in events
    )
    assert row["unconfirmed"] == ["艾雅法拉"] and not row["leaks"] and row["through_frame"] == 9282
    print("开发第 58 对", active, locks, row["outcome"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", type=Path, help="从零复算并保存到新文件，拒绝覆盖既有结果")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--pending", action="store_true", help="单独从 F0 复查第 58 对艾雅法拉为何待核")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    reports = {k: read_report(FOLDER / (k + ".json.gz")) for k in sorted(set(SOURCES.values()))}
    old = {name: reports[source]["batches"][name] for name, source in SOURCES.items()}
    pairs = reports["development"]["pairs"]
    assert [len(b["runs"]) for b in old.values()] == [108, 108, 108, 8, 21]
    if args.rerun:
        assert not args.rerun.exists()
        assert engine_revision() == read_report(HERE / "freeze-grid-history.json")["engine"]
        requests = {name: batch["request"] for name, batch in old.items()}
        spec = dict(
            question="扩大到原有开发局后，莫菲丝额外开技、阿米娅延后返场能否保住原有全守和通关？",
            milestones=[],
            baseline="baseline.json",
            candidates=[
                dict(
                    name=k, request=k + ".json", family="frozen", hypothesis="复算开发样本，保留所有失败和退步"
                )
                for k in list(requests)[1:]
            ],
        )
        result = run_study(spec, requests, pairs, workers=args.workers, purpose="development", digest=True)
        archive(args.rerun, result)
    else:
        result = read_report(FOLDER / "shortlist.json.gz")
    examine(result, old, pairs)
    if args.rerun:
        reference = read_report(FOLDER / "shortlist.json.gz")
        for k, batch in result["batches"].items():
            assert snapshot(batch["runs"]) == snapshot(reference["batches"][k]["runs"]), k
    if args.pending:
        replay_pending(result)


if __name__ == "__main__":
    main()
