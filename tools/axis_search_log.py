"""自动生成的战前假设和战后逐实例反例。同一个日志只追加观察。"""

from .axis_compare import clean, pending_reason, settled
from .axis_routes import account

DIRECTIONS = {"LEFT": "左", "RIGHT": "右", "UP": "上", "DOWN": "下"}


def stamp(value):
    return f"F{value}" if value is not None else "待核"


def lineup(plan):
    return "、".join(
        f"{p['name']} S{p['skill']} {p['tile']}朝{DIRECTIONS[p['direction']]}" for p in plan["people"]
    )


def assignment(plan, key):
    roles = plan["assignments"].get(key) or []
    if not roles:
        return "尚无普攻接触"
    first, *others = roles
    return f"{first['name']} {first['first']}→{first['last']}，{stamp(first['until_est'])} 前，" + (
        "接手 " + "、".join(f"{r['name']} {r['last']}" for r in others) if others else "缺接手"
    )


def preflight(draft, names):
    stage = draft["stage"]
    groups = draft["groups"]
    hard = max(groups, key=lambda g: g["pressure"])
    lines = [
        f"## {stage['code']} {stage['name']} 的战前计划",
        "",
        f"原图初费 {draft['initial_cost']}，可用部署位上限 {draft['slots']}。准入 {len(draft['tasks'])} 个敌人。"
        "下表的格、到门帧和回转均为无阻挡预估，仅用于排先后。敌人未到、条件未触发就不按。"
        "正式从 F0 连续算至结算，观察漏怪、拒绝、后段失守及未确认分支。",
        "",
        "### 莫菲丝与可召唤格",
        "",
    ]
    if draft.get("coverage"):
        from .axis_coverage import describe

        lines[-2:-2] = ["### 本关技能与编队入口", "", *describe(draft["coverage"]), ""]
    for m in draft["survey"]:
        if not m["legal"]:
            lines.append(f"- S{m['skill']} 没有满足约束的站位。")
        else:
            tiles = "、".join(m["summonable"]) or "无"
            note = "" if m.get("executable", True) else "仅核对静态格位。当前同场执行器无法派遣。"
            lines.append(
                f"- S{m['skill']} {m['tile']} 朝{DIRECTIONS[m['direction']]}，可召唤格 {tiles}。{note}"
            )
    lines.extend(
        [
            "",
            "多名术师合队时逐人核对自主行动。莫菲丝上场时按卡尔顿实际出现、接敌、阻挡与重召记录验证。",
            *draft["notes"],
            "",
            f"### 先倒排 {hard['name']} {hard['route']}",
            "",
            f"按整批血量、法抗、扣点和远程压力先查 {', '.join(hard['instances'])}，预计最早 {stamp(hard['first_exit_est'])} 到门。"
            "并列批次、开局和侧路一并逐只核对。",
            "",
            "|波·段|路线|起讫|对象|数量|预计到门|第一方案主攻与接手|",
            "|---|---|---|---|---:|---|---|",
        ]
    )
    for g in groups:
        flags = "".join([" 远程" if g["ranged"] else "", " 飞行" if not g["ground"] else ""])
        if g.get("health_pools", 1) > 1:
            flags += f" 每只 {g['health_pools']} 条生命，合计 {g['total_hp']}。首倒可提前放波，复起后击杀才计数"
        lines.append(
            f"|{g['wave']}·{g['fragment']}|{g['route']}|{g['entry']}→{g['goal']}|{g['name']}{flags}|"
            f"{len(g['instances'])}|{stamp(g['first_exit_est'])}–{stamp(g['last_exit_est'])}|"
            f"{assignment(draft['plans'][0], g['instances'][0])}|"
        )
    for p in draft.get("reserve", ()):
        lines.extend(
            [
                "",
                f"备用分工 · {lineup(p)}。按未覆盖或普攻预算不足的目标数重排，"
                f"静态估计有 {p['weak_targets']} 只不足，先试不开手动技能。最难批次的首只，"
                f"{assignment(p, hard['instances'][0])}。按序核对每手足费、致命弹、队友接手与后段。",
            ]
        )
    for name, p in zip(names, draft["plans"], strict=True):
        lines.extend(
            [
                "",
                f"### {name} · {lineup(p)}",
                "",
                f"假设这组分工能在 {p['slots']} 位、合计 {p['cost']} 费下覆盖各路。"
                f"先核最难批次的第一只，{assignment(p, hard['instances'][0])}。"
                "前手已成功部署过，下一人现场足费、可放再下。暂留场接后波。",
                "",
            ]
        )
        if p.get("strategy") == "alternate":
            lines.append("多支队伍依赖同一前排。本组暂去掉重复首发之一，重新选位、排费并核对后半场。")
        lines.extend(f"- {note}" for note in p.get("tactics", ()))
        for estimate in p.get("gate_estimates", ()):
            actor = next(u["name"] for u in p["people"] if u["operator_id"] == estimate["actor"])
            lines.append(
                f"- 分路预估 {actor} 补 {estimate['goal']}，目标 {estimate['instance']}。"
                f"可起手 {len(estimate['attacks_est'])} 次，普攻估计 {estimate['damage_est']:g}，"
                f"编队攻击加成 {estimate['deck_bonus']:.0%} 后估计 {estimate['with_bonus_est']:g}，"
                f"对方生命 {estimate['hp']:g}。以实际发射、命中及转火为准。"
            )
        for u in p["people"]:
            intents = u.get("intents") or ([u["intent"]] if u.get("intent") else [])
            action = "".join(
                (
                    s.get("timing_note")
                    or f"自然回转约 {stamp(s['ready_est'])}，等 {s['name']} {s['target']} 到 {s['tile']} 且技力足时开。"
                )
                for s in intents
            )
            if not action:
                action = "不预排手动技能，核对实际出手。"
            aggro = (
                "在远程射程内，核对首发和下一发锁定、离手及致命弹，必要时另试撤退换防。"
                if u["incoming_est"]
                else "未预见远程接触，仍核对转火与溅射。"
            )
            if lock := u.get("first_threat_est"):
                aggro += (
                    f"预计首怪到门前合计暴露 {u['early_exposure_est']} 帧（多名射手分别累计），"
                    f"最早 {stamp(lock['start'])} 进入 {lock['source']} 射程，需核实际抬手。"
                )
            lines.append(
                f"- {u['name']} {u['tile']} 朝{DIRECTIONS[u['direction']]}，预计 {stamp(u['frame_est'])} 下，"
                f"{u['cost']} 费。{action}{u['task']}{aggro}未确认任务结束前保留，不预支撤退返费或再部署。"
            )
    return "\n".join(lines) + "\n"


def brief(row):
    if not settled(row):
        return "待核，" + pending_reason(row)
    info = f"算至 {stamp(row.get('through_frame'))}，击杀 {len(row.get('killed_at', {}))}，漏 {len(row.get('leaks', []))}，拒绝 {len(row.get('rejected', []))}"
    leak = row.get("first_leak")
    if leak:
        hp = leak.get("hp")
        info += f"，首漏 {stamp(leak['frame'])} {leak['instance']} {leak.get('name', '')}，余血 "
        info += f"{hp:.2f}" if hp is not None else "未知"
    return ("全守通过" if clean(row) else "未全守或有拒绝") + "，" + info


def after_study(study, groups):
    lines = ["", f"### {study['question']} 的结算", ""]
    for name, b in study["batches"].items():
        rows = b["runs"]
        lines.append(
            f"- {name} 全守 {sum(map(clean, rows))}/{len(rows)}，待核 {sum(not settled(r) for r in rows)}。"
        )
        distinct = {}
        for row in rows:
            key = (
                brief(row),
                tuple(sorted(row.get("killed_at", {}))),
                tuple(e["instance"] for e in row.get("leaks", ())),
                tuple(sorted(row.get("born_at", {}))),
                tuple(sorted(row.get("absorbed_at", {}))),
            )
            if key not in distinct:
                distinct[key] = [row, 0]
            distinct[key][1] += 1
        for key, (row, n) in distinct.items():
            lines.append(f"  - {n} 局，{key[0]}。")
            if groups and settled(row) and not clean(row):
                for g, a in zip(groups, account(groups, row), strict=True):
                    if a["pending"] or a["escaped"]:
                        born, absorbed = row.get("born_at", {}), row.get("absorbed_at", {})
                        detail = []
                        for title, keys in (
                            ("被吸收", [k for k in a["pending"] if k in absorbed]),
                            ("已出现未确认击杀", [k for k in a["pending"] if k in born and k not in absorbed]),
                            ("未见进场记录", [k for k in a["pending"] if k not in born and k not in absorbed]),
                        ):
                            if keys:
                                detail.append(title + " " + ", ".join(keys))
                        extra = "，" + "，".join(detail) if detail else ""
                        lines.append(
                            f"    - {g['wave']}·{g['fragment']} {g['route']} {g['name']} 已杀 {len(a['killed'])}/{len(g['instances'])}，"
                            f"漏 {', '.join(a['escaped']) or '无'}{extra}。"
                        )
    return "\n".join(lines) + "\n"
