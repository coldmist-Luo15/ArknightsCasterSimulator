"""验证留档的输入、配对与复盘摘要。只读本地文件，不运行游戏或重抽样本。"""

import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))

from tools.axis_compare import clean, compare, read_report, settled  # noqa: E402
from tools.axis_experiment import confirm_inputs, diversity  # noqa: E402
from tools.eval_seeds import fingerprint  # noqa: E402
from tools.rolling_checkpoints import engine_revision  # noqa: E402


def check(test, subject):
    if not test:
        raise ValueError(f"核查未通过 · {subject}")


def verify_study(path):
    study = read_report(path)
    batches = study["batches"]
    check(study["engine_revision"] == engine_revision(), f"{path.name} 引擎已更改，须在原版上复核")
    check(study["evaluations"] == sum(len(x["runs"]) for x in batches.values()), path)
    for name, batch in batches.items():
        check(fingerprint(batch["request"]) == batch["request_sha256"], name)
        check(batch["pairs"] == study["pairs"] and not batch.get("screen_only"), name)
        check(batch["clean_count"] == sum(map(clean, batch["runs"])), name)
        if name == "baseline":
            continue
        result = compare(batches["baseline"], batch)
        # 原容错报告早于迟杀统计。该字段留作复查，不回填原报告。
        if path.name == "tolerance.json.gz" and name == "单锁+1":
            gate = next(g for g in result["gates"] if g["name"] == "第三贼已击杀")
            check(gate.pop("completed_later") == 1, "逾期补杀计数")
        check(fingerprint(result) == fingerprint(study["comparisons"][name]), (path.name, name))
    return study


def main():
    results = {p.name: verify_study(p) for p in (here / "results").glob("*.json.gz")}
    check(len(results) == 8, "跨图报告数")
    a, b = results["side-development.json.gz"], results["side-confirm.json.gz"]
    excluded = read_report(here / "excluded.json")
    _, requests, pairs = confirm_inputs(a, "rotate", 100, 918052, exclude=[excluded])
    check(b["development_sha256"] == fingerprint(a), "冻结开发摘要")
    check(b["exclusions"][0]["sha256"] == fingerprint(excluded), "排除表")
    check(b["pairs"] == [list(p) for p in pairs], "复验双种子")
    check(requests["rotate"] == read_report(here / "side-down.json"), "改向轴")
    for key, batch in b["batches"].items():
        check(batch["request"] == requests[key], key)
        check(diversity(batch["runs"]) == dict(battle_seeds=100, map_seeds=100, known=100, distinct=1), key)
        check(batch["clean_count"] == (100 if key == "rotate" else 0), key)
    review = read_report(here / "side-review/comparison.json")
    check(review["study_sha256"] == fingerprint(b), "复盘来源")
    for key, row in zip(("baseline", "candidate"), review["runs"], strict=True):
        replay = read_report(here / "side-review" / (key + ".replay.json.gz"))
        check(fingerprint(replay) == row["row"]["replay_sha256"], key)
    for name in ("far-side", "far-turn"):
        study = results[name + "-development.json.gz"]
        check(study["comparisons"]["move"]["clean"]["rescued"] == 4, name)
    no_gain = results["far-side-contact-only.json.gz"]["batches"]["move"]
    check(no_gain["pass_count"] == 4 and no_gain["clean_count"] == 0, "耐久通过与净胜")
    print("跨图 8 份报告、1-9 冻结前后请求与种子、2 条完整复盘通过。")

    cases = here.parent / "2026-12-29-dimo-decisions" / "results"
    studies = [verify_study(p) for p in cases.glob("*.json.gz")]
    rows = [r for s in studies for b in s["batches"].values() for r in b["runs"]]
    check(len(studies) == 11 and len(rows) == 932, "历史开发池")
    check(len({(r["battle_random_seed"], r["map_random_seed"]) for r in rows}) == 24, "开发池种子数")
    check(
        all(
            set(r["applied_rules"]) == {"dimo_contract", "dimo_native_waves_and_print"}
            and not r["combat_unresolved"]
            and not r["support_only"]
            and r["outcome"] != "error"
            and not r.get("prefix_issue")
            for r in rows
        ),
        "记录范围",
    )
    check(sum(map(settled, rows)) == 832 and not any(map(clean, rows)), "待核与净胜")
    check(sum(bool(r.get("verified_from_f0")) for r in rows) == 641, "分支与 F0 对照")
    print("开发旧档 11 份报告共 932 个组合，原有得失全部复核。")


if __name__ == "__main__":
    main()
