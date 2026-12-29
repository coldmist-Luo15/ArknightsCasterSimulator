"""核对同预算回归和小范围定位记录。附加 --replayed 可核对从本机重新运行的结果。"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from tools.axis_compare import read_report
from tools.axis_revision import solver_revision
from tools.rolling_checkpoints import engine_revision

FULL = (
    "grid-a",
    "grid-survival",
    "grid-roles",
    "grid-signals",
    "grid-end",
    "grid-release",
    "grid-complete",
    "grid-ordered",
    "grid-history",
)


def check_plan(plan, expected):
    source = json.dumps(plan["sources"], sort_keys=True, separators=(",", ":")).encode()
    assert sha256(source).hexdigest() == plan["solver"]
    for field in ("trials", "rounds", "budget", "start_base", "input_strategy", "stages"):
        assert plan[field] == expected[field], field
    assert plan["trials"] == 1 and plan["rounds"] == 3 and plan["budget"] == 10
    assert plan["input_strategy"] == "stage_only" and len(set(plan["stages"])) == 17


def check_table(table, plan):
    assert table and set(table) <= set(plan["stages"])
    total = Counter()
    for stage, row in table.items():
        assert row["base"] == plan["start_base"] + plan["stages"].index(stage)
        total["stages"] += 1
        if "error" in row:
            assert "versions" not in row
            total["errors"] += 1
            continue
        assert row["versions"] and row["enemies"] > 0
        won = False
        for version, s in row["versions"].items():
            assert 1 <= s["total"] <= plan["budget"] and s["evaluations"] >= s["total"]
            total["versions"] += 1
            total["evaluations"] += s["evaluations"]
            assert s["status"] in ("clean", "partial", "pending")
            if s["status"] == "pending":
                assert "retained" not in s
                total["pending"] += 1
                continue
            best = s["retained"]
            assert not best["pending"] and len(best["hash"]) == 64
            # 表内 passed 是严格全守计数，不是通关计数。
            assert best["passed"] == int(s["status"] == "clean")
            if best["passed"]:
                assert not best["first_leak"] and not best["rejected"]
                won = True
                total[version] += 1
        if won:
            total["any"] += 1
    return total


def compare(a, b):
    assert set(a) == set(b)
    for stage, x in a.items():
        y = b[stage]
        assert {k: v for k, v in x.items() if k != "elapsed"} == {
            k: v for k, v in y.items() if k != "elapsed"
        }, stage


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replayed", type=Path, help="向 run_grid.py 提供最终清单后重新得到的 table.json")
    args = cli.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    manifest = read_report(HERE / "freeze-grid-a.json")
    grids = {}
    for f in sorted(HERE.glob("freeze-grid-*.json")):
        name = f.stem.removeprefix("freeze-")
        plan = read_report(f)
        check_plan(plan, manifest)
        if name == "grid-rescue":
            # search_log.md 中已登记作废，修正字典键集合运算后另开 grid-support。
            assert "grid-rescue 在生成跨线路补位时" in (HERE / "search_log.md").read_text("utf8")
            assert not (HERE / "grids" / (name + ".json.gz")).exists()
            print(name, "候选生成中断，保留清单，未作统计。")
            continue
        table = read_report(HERE / "grids" / (name + ".json.gz"))
        stats = check_table(table, plan)
        if name in FULL:
            assert set(table) == set(plan["stages"])
            grids[name] = table
            print(
                name,
                "至少一个版本全守",
                stats["any"],
                "/ 17",
                "V079",
                stats["V079"],
                "V080",
                stats["V080"],
                "版本组",
                stats["versions"],
                "未装载",
                stats["errors"],
                "无可核轴的版本组",
                stats["pending"],
                "已记回放",
                stats["evaluations"],
            )
        if name == FULL[-1] and (plan["solver"] != solver_revision() or plan["engine"] != engine_revision()):
            print("当前代码版本和存档有差异。存档只能作为当时的结论。")
    assert set(grids) == set(FULL)
    compare(grids["grid-complete"], grids["grid-ordered"])
    compare(grids["grid-ordered"], grids["grid-history"])
    latest = grids["grid-history"]
    prev = read_report(HERE / "freeze-grid-ordered.json")
    current = read_report(HERE / "freeze-grid-history.json")
    assert prev["engine"] == current["engine"]
    a, b = prev["sources"], current["sources"]
    assert a.keys() == b.keys()
    assert {k for k in a if a[k] != b[k]} == {"tools/axis_history.py", "tools/axis_repair.py"}
    plans = {p.parent.name: p for p in (HERE / "stages").glob("*/search_log.md")}
    assert len(plans) == len(latest) == 17 and set(plans) == {r["code"] for r in latest.values()}
    for row in latest.values():
        notes = plans[row["code"]].read_text("utf8")
        assert "战前计划" in notes and "莫菲丝" in notes and row["code"] in notes
        for version, summary in row["versions"].items():
            assert version in notes and summary["retained"]["hash"][:12] in notes
    if args.replayed:
        compare(latest, read_report(args.replayed))
    misses = [r["code"] for r in latest.values() if all(x["status"] != "clean" for x in r["versions"].values())]
    print("无全守", misses, "。三人换序及历史导入修正未改变默认起排的逐图记录。")


if __name__ == "__main__":
    main()
