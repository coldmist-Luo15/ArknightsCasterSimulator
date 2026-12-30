"""开发池内比较完整策略，避免拼接各局最优动作。"""

from copy import deepcopy
from math import inf

from .axis_compare import clean, compare, environment, index_runs, pair, settled
from .axis_native import combat_version
from .eval_seeds import fingerprint, stream_key


def full_series(batch):
    """核对整组数量、随机流和检查点。战果另需逐局通过 settled。"""
    rows = batch.get("runs", [])
    try:
        seeds = [pair(row) for row in rows]
        if len({stream_key(p) for p in seeds}) != len(rows) or seeds != [
            tuple(p) for p in batch.get("pairs", [])
        ]:
            return False
    except (TypeError, ValueError):
        return False
    request = batch.get("request", {})
    return (
        bool(rows)
        and request.get("end_frame") is None
        and not batch.get("pruned_count")
        and len(rows) == batch.get("total_target_seeds", len(rows))
        and not batch.get("screen_only")
        and not batch.get("early_stopped")
        and len(rows) == len(batch.get("pairs", []))
        and all(
            r.get("stage_id", batch["stage_id"]) == batch["stage_id"]
            and not r.get("scenario_inputs")
            and not r.get("prefix_issue")
            and all(
                r.get("gates", {}).get(g["name"], {}).get("met") is not None
                for g in batch.get("milestones", [])
            )
            for r in rows
        )
    )


def verified(batch):
    return full_series(batch) and all(settled(r) for r in batch["runs"])


def acceptance(study, chosen, *, development_clean):
    """冻结结果只作验收。逐个重算已全守、已通关和受保护目标，不能拿新增胜局抵消旧局退步。"""
    grouped = study["batches"]
    paired = study.get("purpose") == "confirmation"
    if (
        (not paired and study.get("purpose") != "validation")
        or (paired and chosen == "baseline")
        or set(grouped) != {"baseline", chosen}
    ):
        raise ValueError("只验收冻结后的单轴或一对完整策略")
    for batch in grouped.values():
        if batch.get("pairs") != study["pairs"] or batch.get("engine_revision") != study.get("engine_revision"):
            raise ValueError("新局的抽样或引擎版本不匹配")
    final = grouped[chosen]
    rows = list(index_runs(final).values())
    total = len(rows)
    passed = sum(settled(r) and r["outcome"] == "win" for r in rows)
    complete = all(verified(b) for b in grouped.values()) and all(map(settled, rows))
    complete = (
        complete
        and not study.get("reuse")
        and not study.get("screening")
        and set(study.get("completed", [])) == set(grouped)
    )
    complete = (
        complete
        and bool(study.get("engine_revision"))
        and all(row.get("replay_sha256") for batch in grouped.values() for row in batch["runs"])
    )
    losses = []
    if paired:
        comparison = compare(grouped["baseline"], final)
        complete = complete and not comparison["clean"]["unverified"]
        protected = {g["name"] for g in final.get("milestones", []) if g.get("protect")}
        for i, m in enumerate(comparison["matched"], 1):
            harmed = [
                name for name, delta in m["changed_gates"].items() if name in protected and delta == "harmed"
            ]
            lost_clean, lost_pass = m["label"] == "harmed", m["stage_result"] == "harmed"
            if lost_clean or lost_pass or harmed:
                losses.append(
                    dict(
                        index=i,
                        pair=list(pair(m)),
                        clean=lost_clean,
                        stage=lost_pass,
                        protected=harmed,
                        first_difference=m["first_difference"],
                        first_leaks=m["first_leaks"],
                    )
                )
    if not complete:
        status, message = "unverified", "新局证据不完整，不采纳。"
    elif losses:
        status = "regression"
        message = (
            f"新局有 {len(losses)} 对退步，其中 {sum(x['stage'] for x in losses)} 对由通关转为失败，"
            f"{sum(x['clean'] for x in losses)} 对失去全守，不采纳。"
        )
    elif not development_clean or not all(map(clean, rows)):
        status, message = "partial", "开发组和新局尚未全部守住，仅供复盘。"
    else:
        status, message = "clean", "开发组与独立新局均全守，已另存验收轴。"
    return dict(status=status, message=message, regressions=losses, passed=passed, total=total, paired=paired)


def cost(batch):
    q = batch["request"]
    return len(q["squad"]), len(q["actions"])


def score(batch):
    """只在相同整局种子池、相同版本内排序。不以最晚失败、单局最好成绩或异敌血量比较。"""
    if not verified(batch):
        return (-inf,)
    rows = batch["runs"]
    n = sum(map(clean, rows))
    size, inputs = cost(batch)
    if n == len(rows):
        return n, -size, -inputs
    return (
        n,
        sum(r["outcome"] == "win" for r in rows),
        # 关卡失败时已耗尽生命，漏一个扣多点的首领不应因此优先于多解决了一批的方案。
        -sum(len(r["leaks"]) for r in rows if r["outcome"] == "win"),
        -sum(len(r["rejected"]) for r in rows),
        sum(len(r.get("killed_at", {})) for r in rows),
        -sum(len(r["leaks"]) for r in rows),
    )


def victory_set(batch):
    return {pair(r) for r in batch["runs"] if clean(r)}


def margins(a, b):
    """正数表示 b 仍同漏但残血更少。只对同对种子、同实例、同种类和上限计票。"""
    votes = 0
    left = {pair(r): r.get("first_leak") for r in a["runs"]}
    for row in b["runs"]:
        x, y = left.get(pair(row)), row.get("first_leak")
        if (
            x
            and y
            and x.get("instance")
            and x.get("enemy")
            and x.get("max_hp")
            and all(x.get(k) == y.get(k) for k in ("instance", "enemy", "max_hp"))
            and x.get("hp") is not None
            and y.get("hp") is not None
        ):
            votes += (x["hp"] > y["hp"]) - (x["hp"] < y["hp"])
    return votes


def _check_same_pool(a, b):
    if (
        a["pairs"] != b["pairs"]
        or a["stage_id"] != b["stage_id"]
        or any(a.get(k) != b.get(k) for k in ("map_sha256", "engine_revision"))
        or environment(a["request"]) != environment(b["request"])
        or any(
            x.get("model_version") != y.get("model_version") for x, y in zip(a["runs"], b["runs"], strict=True)
        )
    ):
        raise ValueError("比较要求相同关卡、环境、模型版本和开发种子池")


def repair_targets(retained, candidate):
    """只在开发池中定位退步的整局。先查从通关变为失败的局，再查失去全守的局。"""
    if candidate is retained or not retained or not verified(retained) or not verified(candidate):
        return set()
    _check_same_pool(retained, candidate)
    lost = {
        pair(new)
        for old, new in zip(retained["runs"], candidate["runs"], strict=True)
        if old["outcome"] == "win" and new["outcome"] != "win"
    }
    return lost or victory_set(retained) - victory_set(candidate)


def better(a, b):
    """以 a 为当前保留轴。未增加全守数时，不能交换掉已通过的种子。"""
    if not verified(b):
        return False
    if not a or not verified(a):
        return True
    _check_same_pool(a, b)
    if any(
        old["outcome"] == "win" and new["outcome"] != "win"
        for old, new in zip(a["runs"], b["runs"], strict=True)
    ):
        return False
    if len(victory_set(a)) == len(victory_set(b)) and victory_set(a) - victory_set(b):
        return False
    if len(victory_set(a)) == len(a["runs"]) == len(victory_set(b)) and cost(a) == cost(b):
        # 同人数、同手数时只用同一组完整结算帧做帕累托比较。不以一局变快换另一局变慢。
        end_times = [
            (old.get("through_frame"), new.get("through_frame"))
            for old, new in zip(a["runs"], b["runs"], strict=True)
        ]
        return all(type(x) is int and type(y) is int and y <= x for x, y in end_times) and any(
            y < x for x, y in end_times
        )
    return score(b) > score(a) or (score(b) == score(a) and margins(a, b) > 0)


def idle_buttons(request, rows):
    return {
        i
        for i, a in enumerate(request["actions"])
        if a.get("kind") == "skill"
        and rows
        and all(
            any(
                d["index"] == i and d.get("status") in ("waiting", "skipped") and d.get("frame") is None
                for d in row.get("axis_decisions", ())
            )
            for row in rows
        )
    }


def _omit_buttons(actions, buttons):
    """同一轮开技和中继器按同一观测信号送出。不能只删开技，把空投指令留下。"""
    links = []
    for i in buttons:
        action = actions[i]
        when = action.get("when")
        if when:
            links.append((action["operator_id"], {k: v for k, v in when.items() if k != "delay"}))
    return [
        a
        for i, a in enumerate(actions)
        if i not in buttons
        and not (
            a.get("kind") == "relay_deploy"
            and (a["operator_id"], {k: v for k, v in a.get("when", {}).items() if k != "delay"}) in links
        )
    ]


def simplify(request, minimum, required, rows=()):
    """仅精简由求解器新建的轴。重接部署前置关系，不改用户提供的轴或任意现场逻辑。"""
    actions = request["actions"]
    buttons = [i for i, a in enumerate(actions) if a.get("kind") == "skill"]
    # Only a hypothesis. This removal must pass the whole pool, then unseen pairs.
    # A condition which never fired on the current seeds might fire on another one.
    unused = idle_buttons(request, rows)
    if unused:
        q = deepcopy(request)
        q["actions"] = _omit_buttons(q["actions"], unused)
        yield (
            "idle",
            q,
            f"开发池中第 {', '.join(str(i + 1) for i in sorted(unused))} 手技能从未触发，删去后重新整局验收。",
        )
    if len(request["squad"]) > minimum:
        for p in reversed(request["squad"]):
            uid = p["operator_id"]
            if uid in required:
                continue
            q = deepcopy(request)
            q["squad"] = [x for x in q["squad"] if x["operator_id"] != uid]
            q["actions"] = [a for a in q["actions"] if a["operator_id"] != uid]
            # Removing the last V080-only card would move into another search and seed ledger.
            if combat_version(request) != combat_version(q):
                continue
            prev = None
            seen = set()
            roster = {m["operator_id"] for m in q["squad"]}
            for a in q["actions"]:
                if (
                    a.get("kind", "deploy") == "deploy"
                    and a["operator_id"] not in seen
                    and a["operator_id"] in roster
                ):
                    seen.add(a["operator_id"])
                    rule = a.get("when", {})
                    checks = rule.get("all", [])
                    if len(checks) == 2 and checks[1] in (
                        dict(type="deployed", actor=uid),
                        dict(type="deployed_once", actor=uid),
                    ):
                        rule["all"] = [checks[0]]
                        if prev:
                            rule["all"].append(dict(type=checks[1]["type"], actor=prev))
                    prev = a["operator_id"]
            if any(
                t.get("actor") == uid
                for a in q["actions"]
                for k in ("all", "any")
                for t in a.get("when", {}).get(k, ())
            ):
                continue
            yield "drop_" + uid, q, f"去掉 {uid}，按余下人员的顺序重新等费，核对每批是否仍然全守。"
    if len(buttons) > 1:
        q = deepcopy(request)
        q["actions"] = _omit_buttons(q["actions"], buttons)
        yield "autonomous", q, "取消手动开技，检验单靠普攻、被动与自动技能能否整局全守。"
    for i in reversed(buttons):
        q = deepcopy(request)
        removed = actions[i]
        q["actions"] = _omit_buttons(q["actions"], {i})
        yield "omit_" + str(i), q, f"去掉 {removed['operator_id']} 第 {i + 1} 手技能，确认是否实际必需。"


def prefer(batches):
    best = None
    for b in batches:
        if better(best, b):
            best = b
    return best


def frontier(batches, visited, *, generated):
    available = [b for h, b in batches.items() if h not in visited and verified(b)]
    if not available:
        return None
    won = [b for b in batches.values() if verified(b) and len(victory_set(b)) == len(b["runs"])]
    if won:
        if not generated:
            return None
        best = min(map(cost, won))
        # 先保留可立即验证的精简，再交替处理少一人的分支，避免耗尽预算却没试当前全守轴。
        available = [b for b in available if cost(b) <= best or cost(b)[0] < best[0]]
        if not available:
            return None
        live = [b for b in available if cost(b) == best and len(victory_set(b)) == len(b["runs"])]
        near = [b for b in available if cost(b)[0] == best[0] - 1]
        if live and (idle_buttons(live[0]["request"], live[0]["runs"]) or len(visited) % 2 == 1):
            return live[0]
        if near:
            return prefer(near)
        return prefer(available)
    # 暂时打丢原局的探索分支，也可能给出更好的分工。只开放下一轮复盘，
    # 保留轴仍由 better 逐对把关。并列时沿用同目标的残血比较。
    preferred = prefer(available)
    promising = max(available, key=score)
    return promising if score(promising) > score(preferred) else preferred


def unique_options(options, seen, limit):
    out = []
    used = set(seen)
    for name, q, why in options:
        if len(out) >= limit:
            break
        h = fingerprint(q)
        if h not in used:
            out.append((name, q, why))
            used.add(h)
    return out
