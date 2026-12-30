"""把形成决策所用的观察与整局结果分开保存。只读回放和候选，不执行战斗。"""

from pathlib import Path

from arkengine.caster_catalog import MORPHEUS
from tools.axis_compare import clean, read_report
from tools.axis_document import coord
from tools.axis_search_log import DIRECTIONS, brief, stamp
from tools.threat_audit import _attack_lines, attacks


def summon_windows(events):
    """记录战斗末帧观察到的卡尔顿占格区间。叠加不占新格，退场帧当晚即可重新判定。"""
    active = {}
    tiles, replaceable = [], []
    for e in events:
        kind = e.get("kind")
        if kind == "kalton_spawn":
            entry = dict(id=e["servant"], at=list(e["position"]), start=e["frame"], until=None)
            active[entry["id"]] = entry
            tiles.append(entry)
        elif kind == "kalton_leave" and (entry := active.pop(e["servant"], None)) is not None:
            entry.update(until=e["frame"], reason=e.get("reason"))
        elif kind == "morphs_skill_effect" and e.get("skill") == 3:
            replaceable.append([e["frame"], None])
        elif (
            replaceable
            and replaceable[-1][1] is None
            and (
                (kind == "morphs_skill_end" and e.get("skill") == 3)
                or (kind in ("withdraw", "operator_defeated") and e.get("operator_id") == MORPHEUS)
            )
        ):
            replaceable[-1][1] = e["frame"]
    return dict(occupied=tiles, replaceable=replaceable)


def field_evidence(events, indexed, receipts, scope):
    """按输入和离场保存精简证据。只报告能匹配的实际事件，不猜未记载的伤害与弹道。"""
    names = {p["operator_id"]: p["name"] for p in scope.get("operators", ())}
    indexed = tuple(indexed)
    orders = [dict(index=i, frame=a["frame"], receipt=receipts.get(i)) for i, a in indexed]
    departures = []
    relevant = []
    casts = []
    impacts = {}
    magazines = []
    for e in events:
        kind = e.get("kind")
        uid = e.get("operator_id") or e.get("source")
        if kind == "relay_capacity" and e.get("delta", 0) > 0:
            magazines.append(dict(actor=uid, start=e["frame"], shots=[]))
        elif magazines and magazines[-1]["actor"] == uid:
            last = magazines[-1]
            if kind == "beam_spell" and "end" not in last:
                last["shots"].append(
                    dict(frame=e["frame"], targets=list(e["targets"]), left=e["remaining_ammo"])
                )
            if kind == "relay_capacity" and e.get("delta", 0) < 0:
                last["end"] = e["frame"]
            if kind == "relay_ready" and "end" in last and e.get("ready", 0) > 0:
                last.setdefault("ready", e["frame"])
        if kind == "bombardier_impact" and e.get("point") and e.get("half_size"):
            key = (e["source"], e["holder"], tuple(e["point"][:2]), tuple(e["half_size"]))
            impacts.setdefault(key, []).append(e["frame"])
        if kind in ("withdraw", "operator_defeated") and uid in names:
            departures.append(dict(kind=kind, actor=uid, frame=e["frame"], dp=e.get("dp")))
        if kind in ("skill_cast", "volcano_cast", "morphs_skill_start", "cast_commit", "iris_cast"):
            if kind == "morphs_skill_start":
                uid = MORPHEUS
            casts.append(dict(frame=e["frame"], actor=uid))
    if departures:
        chains = attacks(events)
        for departure in departures:
            actor = departure["actor"]
            frame = departure["frame"]
            last_by_source = {}
            for row in chains:
                if row["frame"] > frame:
                    continue
                if actor in row["targets"] or any(
                    s.get("target") == actor
                    or (s.get("blast", {}).get("frame", frame + 1) <= frame and actor in s["blast"]["targets"])
                    for s in row["releases"]
                ):
                    last_by_source[row["source"]] = row
            for row in last_by_source.values():
                if row not in relevant:
                    relevant.append(row)
    field = dict(names=names, orders=orders, departures=departures, casts=casts, attacks=relevant)
    if magazines:
        field["magazines"] = magazines
    if impacts:
        field["blasts"] = [
            dict(source=s, holder=h, point=list(p), half_size=list(size), frames=frames)
            for (s, h, p, size), frames in impacts.items()
        ]
    # 按键受理和后续施法分存，避免把长前摇或吟唱的按键误作已命中。
    presses = [
        dict(actor=a["operator_id"], frame=a["frame"], index=i)
        for i, a in indexed
        if a.get("kind") == "skill" and a.get("operator_id") and receipts.get(i) == "已执行"
    ]
    if presses:
        field["presses"] = presses
    if any(e["kind"] == "kalton_spawn" for e in events):
        field["summons"] = summon_windows(events)
    return field


def _lineup(b):
    q = b["request"]
    names = b["runs"][0].get("field", {}).get("names", {})
    return "、".join(
        f"{names.get(uid, uid)} S{p.get('skill', '?')}"
        for p in q["squad"]
        for uid in [p.get("operator_id", p.get("operator", "?"))]
    )


def _outcomes(batch):
    rows = batch["runs"]
    example = next((r for r in rows if not clean(r)), rows[0])
    return f"全守 {sum(map(clean, rows))}/{len(rows)}，{batch['diversity']['distinct']} 种战况。" + (
        f"首个待查样本{brief(example)}。"
        if not clean(example)
        else f"收尾 {stamp(min(r['through_frame'] for r in rows))}–{stamp(max(r['through_frame'] for r in rows))}。"
    )


def _hands(batch):
    rows = batch["runs"]
    example = next((r for r in rows if not clean(r)), rows[0])
    field = example.get("field", {})
    names = field.get("names", {})
    if not field:
        return []
    orders = [{o["index"]: o for o in r.get("field", {}).get("orders", ())} for r in rows]
    out = ["", "|手|操作|原定|实收局数|实收帧范围|", "|---:|---|---:|---:|---|"]
    for i, a in enumerate(batch["request"]["actions"]):
        uid = a.get("operator_id", "")
        kind = a.get("kind", "deploy")
        label = names.get(uid, uid) + {"deploy": "部署", "skill": "开技", "withdraw": "撤退"}.get(kind, kind)
        if "row" in a and "col" in a:
            label += " " + coord(a["row"], a["col"]) + DIRECTIONS.get(a.get("direction"), "")
        if "when" in a:
            label += "（条件）"
        frames = [o[i]["frame"] for o in orders if i in o and o[i]["receipt"] == "已执行"]
        window = f"{stamp(min(frames))}–{stamp(max(frames))}" if frames else "无"
        out.append(f"|{i + 1}|{label}|{stamp(a['frame'])}|{len(frames)}/{len(rows)}|{window}|")
    out.extend(["", "实收仅统计有已执行回执的输入，生效与命中需另查技能和受击事件。未触发的条件不计作拒绝。"])
    if field["departures"]:
        out.extend(["", f"样本编号 {example['index']}的离场与最近一次锁定，以下列同一来源的下一次实际锁定。"])
        for d in field["departures"]:
            verb = "撤退" if d["kind"] == "withdraw" else "阵亡"
            dp = f"，记录费用 {d['dp']}" if d["dp"] is not None else ""
            out.append(f"- {stamp(d['frame'])} {names.get(d['actor'], d['actor'])}{verb}{dp}。")
        out.extend(_attack_lines(field["attacks"], names))
    return out


def _compare(c):
    return (
        f"同过 {c['both_win']}，救回 {c['rescued']}，改坏 {c['harmed']}，"
        f"同败 {c['both_loss']}，待核 {c['unverified']}。"
    )


def _accepted(result):
    chain = set()
    h = result.get("retained", {}).get("hash")
    while h and h not in chain:
        chain.add(h)
        h = result["origins"].get(h, {}).get("parent")
    return chain


def _reason(current, alternative):
    if not alternative["verified"]:
        return "证据未齐"
    if not current or not current["verified"]:
        return "有完整记录"
    if alternative["clean"] < current["clean"]:
        return "全守更少"
    if alternative["clean"] > current["clean"]:
        return "全守更多"
    if current["clean"] == current["evaluated"]:
        if (alternative["members"], alternative["actions"]) > (current["members"], current["actions"]):
            return "人数或操作更多"
        return "同人数同手数，比较各局收尾帧"
    if tuple(alternative["score"]) < tuple(current["score"]):
        return "整局得分较低"
    return "比较同一漏敌余血与已守住的局"


def decision_log(folder, result):
    """输出保留路径和反例。确认集单列，不进入搜索排序。"""
    folder = Path(folder)
    out = [
        f"# {result['stage_id']} 的选轴依据",
        "",
        (
            "先核结算、机制范围和操作回执，再看同组全守局数。等量全守时不交换已守住的局。"
            "全守后优先少人、少操作。两者相同，须每局都不更晚且至少一局更早收尾才替换。"
            "未全守时依次看通关、漏怪、拒绝、击杀，最后才比较同一实例的余血。"
            "规划分数仅安排试验顺序。局数和战况种类分开统计。"
        ),
        "",
    ]
    for version, summary in result["versions"].items():
        root = folder / version
        out.extend([f"## {version}", "", f"共试 {summary['unique']} 条不同的轴。{summary['reason']}。", ""])
        if trial := summary.get("challenge"):
            out.extend(
                [
                    trial["message"],
                    f"这批局参与选轴，仅用于开发。[逐局核对]({version}/challenge/result.json)",
                    "",
                ]
            )
        if "retained" not in summary:
            out.append("本组没有可冻结的完整结果。")
        path = _accepted(summary)
        winner = summary.get("retained", {}).get("hash")
        if winner:
            origin = summary["origins"][winner]
            entry = read_report(root / f"step-{origin['step']:02d}" / "result.json")["batches"][origin["name"]]
            out.extend(
                [
                    f"开发保留 [{_lineup(entry)}]({version}/retained.json)。{_outcomes(entry)}",
                    "首版与保留轴直接复跑。" + _compare(summary["direct"])
                    if "direct" in summary
                    else "没有可直接配对的不同首版。",
                ]
            )
            final = entry
            if "confirmation" in summary:
                c = read_report(root / "confirmation.json")
                final = c["batches"].get("retained", c["batches"]["baseline"])
                out.extend(["", f"[冻结后新局]({version}/confirmation.json) {_outcomes(final)}"])
                if "new_pairs" in summary:
                    out.append(_compare(summary["new_pairs"]))
                if verdict := summary.get("acceptance"):
                    out.append(f"通关 {verdict['passed']}/{verdict['total']}。" + verdict["message"])
                    if verdict["status"] == "clean":
                        out.append(f"[验收轴]({version}/accepted.json)")
                    for loss in verdict["regressions"][:5]:
                        change = (loss["first_difference"] or {}).get("frame")
                        start = f"首次分歧 F{change}" if change is not None else "共同段未见输入分歧"
                        out.append(
                            f"- 第 {loss['index']} 对 {loss['pair']}，{start}，首漏 {loss['first_leaks']}。"
                        )
                if not summary["confirmation"]["verified"] or not all(map(clean, final["runs"])):
                    out.append("新局未全部通过，保留失败证据，未据此重选。")
            else:
                out.append("仅有开发结果，尚未复验。")
            out.extend(_hands(final))
            if "tolerance" in summary:
                data = summary["tolerance"]
                out.extend(
                    [
                        "",
                        f"[晚按检查]({version}/tolerance/delay.md) 另跑 {data['evaluations']} 局，使用开发组，未回写选轴。",
                    ]
                )
                for key, entry in data["hands"].items():
                    tag = "全队" if key == "all" else f"第 {key} 手 {entry['actor']}"
                    out.append(f"- {tag} 从晚按 1 帧起连续通过 {entry['consecutive']} 帧。")
        index = {v["hash"]: v for step in summary["steps"] for v in step["results"].values()}
        for step in summary["steps"]:
            if step["step"] == summary.get("paired_step"):
                continue
            sub = f"step-{step['step']:02d}"
            spec = read_report(root / sub / "study.json")
            reasons = {c["name"]: c["hypothesis"] for c in spec["candidates"]}
            out.extend(
                [
                    "",
                    f"### 第 {step['step']} 轮 · {step['question']}",
                    "",
                    f"[该轮整局记录]({version}/{sub}/result.json)",
                    "",
                ]
            )
            current = index.get(step.get("retained"))
            for label, b in step["results"].items():
                role = (
                    "最终保留"
                    if b["hash"] == winner
                    else "保留路径"
                    if b["hash"] in path
                    else _reason(current, b)
                )
                desc = "原轴" if label == "baseline" else reasons.get(label, label)
                out.append(
                    f"- **{role}** {desc} {b['members']} 人 {b['actions']} 手，全守 {b['clean']}/{b['evaluated']}。{b['example']}。"
                )
        out.append("")
    return "\n".join(out) + "\n"
