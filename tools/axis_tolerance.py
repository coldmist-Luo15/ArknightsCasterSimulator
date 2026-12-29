"""测量原轴逐手和全队同时晚按的结果。原始触发、实收位移与整局得失分开记。"""

from collections import Counter, deque
from copy import deepcopy
from pathlib import Path

from .axis_compare import clean, pair, pending_reason, settled
from .axis_experiment import BASE, load_study, run_study
from .axis_search import verified
from .eval_seeds import write_json


def offsets(values):
    if not isinstance(values, (tuple, list)) or not values or any(type(v) is not int or v <= 0 for v in values):
        raise ValueError("晚按量须为正整数帧")
    if len(set(values)) != len(values):
        raise ValueError("晚按帧数请勿重复")
    return sorted(values)


def postpone(a, extra):
    if "when" in a:
        a["when"]["delay"] = a["when"].get("delay", 1) + extra
    else:
        a["frame"] += extra


def design(q, amounts):
    """固定帧改变 frame，条件手只改变 delay，保留原条件、判断窗口、同帧顺序与兜底。"""
    amounts = offsets(amounts)
    count = len(q["actions"])
    for i, action in enumerate(q["actions"]):
        field = "delay" if "when" in action else "frame"
        yield (
            dict(
                name=f"hand_{i + 1}",
                family="delay",
                hypothesis=f"第 {i + 1} 手晚按后能否仍然守住所有波次",
                vary=dict(index=i, field=field, offsets=amounts),
            ),
            None,
        )
    if count > 1:
        for extra in amounts:
            name = f"all+{extra}"
            variant = deepcopy(q)
            for a in variant["actions"]:
                postpone(a, extra)
            yield (
                dict(
                    name=name,
                    request=name + ".json",
                    family="together",
                    hypothesis=f"所有手同时增加 {extra} 帧延迟，后续按实际战况触发。",
                ),
                variant,
            )


def order(row, i):
    return next((v for v in row.get("field", {}).get("orders", ()) if v["index"] == i), None)


def movement(left, right, i):
    a, b = order(left, i), order(right, i)
    if not a or a["receipt"] != "已执行":
        return None
    if not b or b["receipt"] != "已执行":
        return "未受理"
    return b["frame"] - a["frame"]


def analyze(study):
    initial = study["batches"][BASE]
    before = initial["runs"]
    q = initial["request"]
    if not verified(initial):
        raise ValueError("原轴待核，不能计算可操作余量")
    results = {}
    for option in study["candidates"]:
        name = option["name"]
        timing = option.get("timing")
        i = timing["index"] if timing else None
        extra = timing["offset"] if timing else int(name.removeprefix("all+"))
        batch = study["batches"][name]
        rows = batch["runs"]
        if len(before) != len(rows) or any(pair(x) != pair(y) for x, y in zip(before, rows, strict=True)):
            raise ValueError("晚按对照随机流不一致")
        moves = Counter()
        losses = []
        for base, r in zip(before, rows, strict=True):
            if i is not None:
                change = movement(base, r, i)
                moves["原局未受理" if change is None else str(change)] += 1
            if not settled(r) or (clean(base) and not clean(r)):
                losses.append(
                    dict(
                        index=r["index"],
                        first_leak=r.get("first_leak"),
                        rejected=r.get("rejected"),
                        reason=None if settled(r) else pending_reason(r),
                    )
                )
        comp = study["comparisons"][name]["clean"]
        exact = moves[str(extra)] if i is not None else None
        status = (
            "待核"
            if not verified(batch)
            else "失守"
            if comp["harmed"]
            else (
                "原轴未全守"
                if not all(map(clean, before))
                else "实收变化不符"
                if i is not None and exact != len(rows)
                else "通过"
            )
        )
        key = str(i + 1) if i is not None else "all"
        entry = results.setdefault(key, dict(cases=[]))
        entry["cases"].append(
            dict(
                extra=extra,
                name=name,
                status=status,
                clean=sum(map(clean, rows)),
                moves=dict(moves),
                exact=exact,
                paired=comp,
                problems=losses,
            )
        )
    for key, d in results.items():
        d["cases"].sort(key=lambda t: t["extra"])
        d["consecutive"] = 0
        for case in d["cases"]:
            if case["extra"] != d["consecutive"] + 1 or case["status"] != "通过":
                break
            d["consecutive"] += 1
        if key != "all":
            i = int(key) - 1
            a = q["actions"][i]
            uid = a.get("operator_id", "")
            d["actor"] = before[0].get("field", {}).get("names", {}).get(uid, uid)
            d["kind"] = a.get("kind", "deploy")
            d["phase_change"] = a.get("when", {}).get("delay") == 0
    return dict(
        rows=len(before),
        clean=sum(map(clean, before)),
        distinct=initial["diversity"]["distinct"],
        evaluations=study["evaluations"],
        hands=results,
    )


def render(data):
    n = data["rows"]
    lines = [
        "# 晚按检查",
        "",
        f"原轴全守 {data['clean']}/{n}，{data['distinct']} 种可核战况。"
        f"本次连同原轴共回放 {data['evaluations']} 局，使用相同开发种子。",
        "",
        "单手改变固定帧或条件延迟，其他动作依现场触发。每对原局都全守、该手实收均按预期后移且整局仍全守，才给出通过。"
        "连续余量从 1 帧起逐帧计算，跳过的帧不作推断。末行同时改变全队延迟，只看整局，后手位移可能不同。",
        "",
        "|操作|连续通过|偏移|全守|实移符合|改坏|结论|",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for key, d in data["hands"].items():
        label = (
            "全队"
            if key == "all"
            else f"{key} {d['actor']} "
            + dict(deploy="部署", skill="开技", withdraw="撤退").get(d["kind"], d["kind"])
        )
        if d.get("phase_change"):
            label += " *"
        for j, case in enumerate(d["cases"]):
            moved = "—" if key == "all" else f"{case['exact']}/{n}"
            lines.append(
                f"|{label if not j else ''}|{str(d['consecutive']) + ' 帧' if not j else ''}|+{case['extra']}|"
                f"{case['clean']}/{n}|{moved}|{case['paired']['harmed']}|{case['status']}|"
            )
    lines += [
        "",
        "星号表示原条件在本帧输入前判断。延后后改在输入后读取状态。"
        "实移不符包括未触发、兜底、拒绝和实际位移不同。零连续通过帧可能是未逐帧测量或未受理。"
        "此项不模拟网络、动画或真人反应时间。检查不回写保留轴。",
    ]
    for key, d in data["hands"].items():
        for case in d["cases"]:
            if not case["problems"]:
                continue
            bad = case["problems"][0]
            leak = bad["first_leak"]
            details = bad["reason"] or (
                f"F{leak['frame']} 漏 {leak['instance']}，余血 {leak.get('hp')}" if leak else "未全守"
            )
            if bad["rejected"]:
                r = bad["rejected"][0]
                details += f"，第 {r['index'] + 1} 手 F{r['frame']} {r['reason']}"
            lines.extend(["", f"- {case['name']} 第 {bad['index']} 局，{details}。"])
    return "\n".join(lines) + "\n"


def mixed_patterns(count, amounts):
    """固定交错序列。每手恰好取一次零延迟和每个指定档位，不读取战况。"""
    levels = deque([0, *offsets(amounts)])
    if count < 2:
        return
    stagger = []
    while levels:
        stagger.append(levels.popleft())
        if levels:
            stagger.append(levels.pop())
    for shift in range(len(stagger)):
        yield tuple(stagger[(i + shift) % len(stagger)] for i in range(count))


def mixed_design(q, amounts):
    for i, sequence in enumerate(mixed_patterns(len(q["actions"]), amounts), 1):
        v = deepcopy(q)
        for a, n in zip(v["actions"], sequence, strict=True):
            if n:
                postpone(a, n)
        name = f"mix_{i}"
        yield (
            dict(
                name=name,
                request=name + ".json",
                family="mixed",
                hypothesis=f"按原轴手序分别晚按 {list(sequence)} 帧，核对实收时序和整局结果。",
            ),
            v,
        )


def mixed_result(study, amounts):
    base = study["batches"][BASE]
    if not verified(base) or not all(map(clean, base["runs"])):
        raise ValueError("交错晚按检查需要原轴整组全守")
    cases = []
    for (item, q), sequence in zip(
        mixed_design(base["request"], amounts),
        mixed_patterns(len(base["request"]["actions"]), amounts),
        strict=True,
    ):
        name = item["name"]
        b = study["batches"][name]
        if b["request"] != q or b["pairs"] != base["pairs"]:
            raise ValueError("晚按序列或种子与原先计划不同")
        changes = Counter()
        exact = 0
        first = None
        for x, y in zip(base["runs"], b["runs"], strict=True):
            if pair(x) != pair(y):
                raise ValueError("交错晚按回执错位")
            for i, extra in enumerate(sequence):
                delta = movement(x, y, i)
                if delta is None:
                    after = order(y, i)
                    changes["新增受理" if after and after["receipt"] == "已执行" else "两边未受理"] += 1
                elif delta == "未受理":
                    changes["不再受理"] += 1
                elif delta != extra:
                    changes["位移不同"] += 1
                else:
                    exact += 1
            if first is None and not clean(y):
                first = dict(
                    index=y["index"],
                    reason=None if settled(y) else pending_reason(y),
                    leak=y.get("first_leak"),
                    rejected=y.get("rejected"),
                )
        cases.append(
            dict(
                name=name,
                sequence=sequence,
                clean=sum(map(clean, b["runs"])),
                verified=verified(b),
                exact=exact,
                other=dict(changes),
                first=first,
            )
        )
    if set(study["batches"]) != {BASE, *(c["name"] for c in cases)}:
        raise ValueError("交错晚按的结果数量不符")
    return dict(
        rows=len(base["runs"]),
        evaluations=study["evaluations"],
        cases=cases,
        complete=sum(c["verified"] and not c["first"] for c in cases),
    )


def mixed_text(data):
    lines = [
        "# 交错晚按",
        "",
        f"同组 {data['rows']} 局，含原轴共算 {data['evaluations']} 局。"
        "各手轮流取零和各档延迟。条件手只改触发后的等待，原有观察窗和超时兜底保持不变。",
        "",
        "手序与原轴一致。全守看整局。实际受理的帧差还受费用、技力、到格和先前操作影响。"
        "各行只代表所列组合，不能推导任意延迟组合或过关概率。",
        "",
        "| 每手附加帧数 | 全守 | 实收位移与设定相符的手次 | 其余手次 |",
        "|---|---:|---:|---|",
    ]
    for c in data["cases"]:
        details = "、".join(f"{k} {v}" for k, v in c["other"].items()) or "无"
        actual = f"{c['clean']}/{data['rows']}" if c["verified"] else "有待核"
        lines.append(f"| {', '.join(map(str, c['sequence']))} | {actual} | {c['exact']} | {details} |")
    for c in data["cases"]:
        if bad := c["first"]:
            msg = bad["reason"] or ""
            if leak := bad["leak"]:
                msg += f" F{leak['frame']} 漏 {leak['instance']}，余血 {leak.get('hp')}"
            if bad["rejected"]:
                order = bad["rejected"][0]
                msg += f" 第 {order['index'] + 1} 手 F{order['frame']} {order['reason']}"
            lines.extend(["", f"- {c['name']} 第 {bad['index']} 局，{msg.strip() or '未全守'}。"])
    if diagnosis := data.get("diagnosis"):
        from .axis_isolate import describe

        lines.extend(["", "## 失守复现", "", *describe(diagnosis)])
    return "\n".join(lines) + "\n"


def run(folder, initial, amounts, *, workers=1, pack=None, cancel=None, progress=None, mixed=False, isolate=0):
    from .axis_solve import snapshot

    q = initial["request"]
    candidates = list(mixed_design(q, amounts) if mixed else design(q, amounts))
    if not candidates:
        return None
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=False)
    spec = dict(
        question="各手有快有慢时能否仍然全守" if mixed else "保留轴中哪些操作延迟会导致失守",
        baseline="baseline.json",
        candidates=[],
        pairs=initial["pairs"],
        milestones=[],
    )
    if initial.get("map_sha256"):
        spec["map_sha256"] = initial["map_sha256"]
    write_json(root / "baseline.json", q)
    for item, variant in candidates:
        if variant:
            write_json(root / item["request"], variant)
        spec["candidates"].append(item)
    path = root / "study.json"
    write_json(path, spec)
    expanded, requests, _ = load_study(path, pack=pack)
    study = run_study(
        expanded,
        requests,
        initial["pairs"],
        pack=pack,
        workers=workers,
        digest=True,
        cancel=cancel,
        progress=progress,
    )
    write_json(root / "result.json", study)
    baseline = study["batches"][BASE]
    if (
        initial["request_sha256"] != baseline["request_sha256"]
        or initial["engine_revision"] != baseline["engine_revision"]
        or snapshot(initial["runs"]) != snapshot(baseline["runs"])
    ):
        raise ValueError("晚按检查没有复现原局，已保留记录，不能据此判断容错")
    if mixed:
        result = mixed_result(study, amounts)
        if isolate:
            from .axis_isolate import diagnose

            result["diagnosis"] = diagnose(
                root / "isolate",
                study,
                result["cases"],
                isolate,
                workers=workers,
                pack=pack,
                cancel=cancel,
                progress=progress,
            )
            if d := result["diagnosis"]:
                from .axis_timing_order import trial_order

                d["order"] = trial_order(
                    root / "order",
                    study,
                    d,
                    amounts,
                    workers=workers,
                    pack=pack,
                    cancel=cancel,
                    progress=progress,
                )
        write_json(root / "mixed.json", result)
        (root / "mixed.md").write_text(mixed_text(result), encoding="utf8")
        return result
    result = analyze(study)
    write_json(root / "delay.json", result)
    (root / "delay.md").write_text(render(result), encoding="utf8")
    return result
