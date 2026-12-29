"""逐一核对 17 图的独立留出组，含所有逐局回执和未全守样本。"""

import argparse
from collections import Counter
from pathlib import Path

from holdout import FOLDER, N, compatible, freeze, read_report
from tools.axis_compare import clean, pair, settled
from tools.axis_experiment import diversity


def compare_receipts(rows, report):
    assert report["evaluated_seeds"] == report["total_target_seeds"] == N
    assert not report["early_stopped"] and not report["pruned_count"]
    assert report["pass_count"] == sum(r["outcome"] == "win" for r in rows)
    for a, b in zip(rows, report["runs"], strict=True):
        assert pair(a) == pair(b) and a["replay_sha256"] == b["replay_sha256"]
        # 快速统计没有给首漏附加姓名等字段，逐项比对原始字段与所有漏怪。
        for key, v in b.items():
            if key == "leaks":
                for item, detail in zip(v, a[key], strict=True):
                    assert item == {k: detail[k] for k in item}
            else:
                assert v == a[key], (pair(a), key)


def check(code, entry, root, revision, extra):
    folder = root / code
    assert read_report(folder / "direct.json") == entry["requests"]["baseline"]
    study = read_report(folder / "runs.json.gz")
    dual = len(entry["requests"]) == 2
    assert study["purpose"] == ("confirmation" if dual else "validation")
    assert not study["reuse"] and not study["screening"] and study["digest"]
    assert study["engine_revision"] == revision
    assert study["pairs"] == entry["pairs"] and study["evaluations"] == N * len(entry["requests"])
    batches = study["batches"]
    assert batches.keys() == entry["requests"].keys() == set(study["completed"])
    stats = {}
    for label, req in entry["requests"].items():
        batch = batches[label]
        rows = batch["runs"]
        assert batch["engine_revision"] == revision
        assert batch["request"] == req and batch["request_sha256"] == entry["sha256"][label]
        assert batch["pairs"] == entry["pairs"] == [list(pair(r)) for r in rows]
        assert batch["diversity"] == diversity(rows)
        assert batch["evaluated_seeds"] == batch["total_target_seeds"] == N
        assert not batch["pruned_count"] and not batch["early_stopped"] and len(rows) == N
        assert all(
            r["replay_sha256"] and not r["pruned"] and r["model_version"] == entry["version"] for r in rows
        )
        ok = sum(map(clean, rows))
        passed = sum(r["outcome"] == "win" for r in rows)
        pending = sum(not settled(r) for r in rows)
        rejected = sum(bool(r["rejected"]) for r in rows)
        assert batch["clean_count"] == ok and batch["pass_count"] == passed
        first = Counter(r["first_leak"]["name"] for r in rows if r["first_leak"])
        stats[label] = dict(
            clean=ok,
            passed=passed,
            pending=pending,
            rejected=rejected,
            distinct=batch["diversity"]["distinct"],
            people=len(req["squad"]),
            actions=len(req["actions"]),
            first=first,
        )
        receipts = folder / (label + ".json.gz")
        if label == "baseline" or extra or receipts.is_file():
            compare_receipts(rows, read_report(receipts))
    diff = Counter()
    if dual:
        for a, b in zip(batches["baseline"]["runs"], batches["retained"]["runs"], strict=True):
            if not (settled(a) and settled(b)):
                diff["unverified"] += 1
            elif clean(a) != clean(b):
                diff["rescued" if clean(b) else "harmed"] += 1
            else:
                diff["both_win" if clean(a) else "both_loss"] += 1
        assert diff == Counter(study["comparisons"]["retained"]["clean"])
    return stats, diff


def markdown(results):
    lines = [
        "# 从单局起排到百局复验",
        "",
        "每张图预先保留一条从地图直接排出的轴。给它 100 对未用过的战斗与地图种子。十张图有同版本的修订轴，经过失败局复测和调整，也用相同的种子重算。两侧的人数、按键数可能不同。这里检验已见地图换种子后的表现。",
        "",
        "原版、修订两列依次为编队与手数、通关局数、全守局数。救回与改坏只数两边都可核实的全守变化。拒绝与待核按局数分别列出。可辨战况按原版结算、击杀帧、漏怪与受理记录去重。",
        "",
        "| 图 | 直接起排 | 修订 | 救回 / 改坏 | 原版拒绝 / 待核 | 修订拒绝 / 待核 | 可辨战况 |",
        "| --- | --- | --- | --- | --- | --- | ---: |",
    ]
    totals = Counter()
    for code, (stats, diff) in results.items():
        a = stats["baseline"]
        b = stats.get("retained")
        totals["passed"] += a["passed"]
        totals["clean"] += a["clean"]
        totals["maps"] += a["clean"] == N
        totals["rejected"] += a["rejected"]
        totals["pending"] += a["pending"]
        if b:
            totals["old"] += a["clean"]
            totals["new"] += b["clean"]
            totals.update(diff)

        def score(s):
            return f"{s['people']}人 {s['actions']}手 · {s['passed']} / {s['clean']}" if s else "—"

        def issues(s):
            return f"{s['rejected']} / {s['pending']}" if s else "—"

        change = f"{diff['rescued']} / {diff['harmed']}" if b else "—"
        lines.append(
            f"| [{code}]({code}/direct.json) | {score(a)} | {score(b)} | {change} | {issues(a)} | {issues(b)} | {a['distinct']} |"
        )
    lines += [
        "",
        f"直接起排的 17 组中，{totals['maps']} 组百局全守。合计 1,700 局中有 {totals['passed']:,} 局过关，{totals['clean']:,} 局全守，{totals['rejected']} 局存在指令拒绝，{totals['pending']} 局待核。",
        "",
        f"有两条同版不同轴的 10 图对照，原版 {totals['old']} 局全守，修订版 {totals['new']} 局全守。救回 {totals['rescued']}，改坏 {totals['harmed']}，仍有 {totals['unverified']} 对未核实。分母同为 1,000。不能把这批已见图的结果当作陌生地图通过率。",
        "",
        "## 直接起排版的首漏",
        "",
    ]
    for code, (stats, _) in results.items():
        a = stats["baseline"]
        if a["clean"] == N:
            continue
        reasons = "、".join(f"{name} {n} 局" for name, n in a["first"].most_common(3)) or "未发生漏怪"
        lines.append(f"- {code}　{reasons}。")
    lines += [
        "",
        "直接起排版优先采用 V080。H5-1 只有 V079。2-2 的修订轴为 V079，因版本不同不作配对。另六图的动作与编队相同，均只核查直接起排版。CV-EX-5 与 CV-EX-8 仍是开发方案。表中每张图的链接均为本次验证的直接起排轴，用于复查，不能视为推荐攻略。",
        "",
        "[冻结清单](frozen.json.gz)包含全部输入与此前 4,781 对排除记录。同一图中每对种子只在对照两边共用。重复核对的回放不增加样本量。",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--extra", action="store_true", help="另核对修订轴的第二入口回执")
    parser.add_argument("--markdown", type=Path, help="另存汇总到一个新文件")
    parser.add_argument("--code", choices=list(freeze()["groups"]))
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("请启用断言")
    plan = freeze()
    assert plan == read_report(args.folder / "frozen.json.gz")
    if not compatible(plan):
        print("当前版本与冻结清单有差异，只验证历史存档。")
    results = {}
    for code, entry in plan["groups"].items():
        if args.code and args.code != code:
            continue
        stats, diff = check(code, entry, args.folder, plan["engine"], args.extra)
        print(code, [(k, s["clean"], s["passed"], s["pending"], s["rejected"]) for k, s in stats.items()])
        results[code] = (stats, diff)
    if args.code:
        return
    doc = markdown(results)
    if args.markdown:
        with args.markdown.open("x", encoding="utf8", newline="\n") as f:
            f.write(doc)
    saved = FOLDER / "README.md"
    if saved.exists():
        assert saved.read_text("utf8") == doc


if __name__ == "__main__":
    main()
