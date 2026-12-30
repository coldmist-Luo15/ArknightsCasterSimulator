"""从真言的实际授层、首漏和进场费用选择接手人，整局核实触发与后段代价。"""

from collections import Counter
from copy import deepcopy

from arkengine.deployment import FPS
from tools.axis_document import coord, load_document
from tools.axis_solve import audit_options
from tools.eval_seeds import fingerprint
from tools.placement_prior import placements

MANTRA = "char_4204_mantra"
EYJA = "char_180_amgoat"
NYMPH = "char_4146_nymph"


def grants(events):
    """只数执行器发出的授层回执。开技未命中及开技者不在范围内都不能补记。"""
    rounds = []
    current = None
    for e in events:
        kind = e["kind"]
        if kind == "skill_pressed" and e.get("operator_id") == MANTRA and e.get("skill") == 3:
            current = {
                "pressed": e["frame"],
                "mode": e["mode_frame"],
                "end": e["end_frame"],
                "grants": [],
                "overflow": [],
            }
            rounds.append(current)
        if current is None:
            continue
        if e["frame"] >= current["end"] or (
            kind in ("withdraw", "operator_defeated") and e.get("operator_id") == MANTRA
        ):
            current["end"] = min(current["end"], e["frame"])
            current = None
        elif kind == "mantra_palsy_grant":
            current["grants"].append({"frame": e["frame"], "source": e["source"], "targets": e["targets"]})
        elif kind == "mantra_overflow_release":
            current["overflow"].append({"frame": e["frame"], "target": e["target"]})
    eliminated = {e["target"]: e["frame"] for e in events if e["kind"] == "enemy_killed"}
    for win in rounds:
        targets = {key for g in win["grants"] for key in g["targets"]}
        win["defeated"] = {u: eliminated[u] for u in sorted(targets & eliminated.keys())}
    return rounds


def observe(q, board, pair):
    """用一对开发种子完整复现。额外的轨迹只在这局记录，不写进候选。"""
    from tools.axis_batch import Runner, with_legacy_seed
    from tools.seed_simulation import run_seed

    trace = dict(q, trace_enemy_ids=sorted(set(board.enemy_choices) | set(q.get("trace_enemy_ids", ()))))
    runner = Runner(trace)
    runner.settings.digest = True
    evidence = {}

    def details(row, report, battle, scope):
        runner.details(row, report, battle, scope)
        events = report.get("events", ())
        leak = row.get("first_leak")
        if not leak or not battle or not battle.mantra:
            return
        key = leak["instance"]
        rounds = grants(events)
        max_count = int(battle.mantra.board["max_trigger_cnt"])
        for win in reversed(rounds):
            hit = [a for a in win["grants"] if key in a["targets"]]
            if not hit or len(win["grants"]) >= max_count:
                continue
            frame = win["pressed"]
            active = {}
            summons, blocking = {}, {}
            before = None
            for event in events:
                f = event["frame"]
                if f > frame:
                    break
                actor = event.get("operator_id")
                if event["kind"] in ("kalton_spawn", "servant_spawn"):
                    if actor and event.get("servant"):
                        summons[event["servant"]] = actor
                elif event["kind"] in ("kalton_leave", "servant_leave"):
                    summons.pop(event.get("servant"), None)
                elif event["kind"] == "register_block":
                    blocking[event["target"]] = event["holder"]
                elif event["kind"] in ("release_block", "enemy_killed", "enemy_escaped"):
                    blocking.pop(event.get("target"), None)
                elif event["kind"] == "deploy":
                    active[actor] = {k: event[k] for k in ("frame", "paid", "row", "col", "direction")}
                elif event["kind"] in ("withdraw", "operator_defeated"):
                    active.pop(actor, None)
                elif (
                    event["kind"] == "player_input"
                    and f == frame
                    and event["action"].get("operator_id") == MANTRA
                ):
                    before = event["cost_bar"]
            if MANTRA not in active or before is None:
                continue
            path = [
                (e["frame"], e["cell"]) for e in events if e["kind"] == "enemy_cell" and e["target"] == key
            ]
            evidence.update(
                window=win,
                target=key,
                limit=max_count,
                hit_count=len(hit),
                path=path,
                active=active,
                summon_owners=sorted(set(summons.values())),
                blockers=sorted({summons.get(k, k) for k in blocking.values() if k}),
                cost=before,
                impact=hit[0]["frame"],
            )
            break

    r, _ = run_seed(
        with_legacy_seed(trace, pair[0]),
        pair,
        runner.settings,
        {},
        tables=runner.tables,
        inspect_result=details,
    )
    if r["outcome"] == "error" or r["stop"] not in ("stage_defeat", "stage_victory_projected") or r["pruned"]:
        raise ValueError("接力诊断需要完整结算的开发局")
    return dict(pair=pair, replay=r["replay_sha256"], first_leak=r.get("first_leak"), **evidence)


def _coverage(site, proof, arrival):
    # 取旧局中目标在预计交接前后走过的格，移动、索敌和弹道以重放实收为准。
    path = proof["path"]
    stop = min(proof["first_leak"]["frame"], proof["window"]["end"])
    coverage = 0
    for i, (begin, cell) in enumerate(path):
        end = path[i + 1][0] if i + 1 < len(path) else stop
        if cell and tuple(cell) in site.base:
            coverage += max(0, min(stop, end) - max(begin, arrival))
    return coverage


def _exchange(actions, old, uid, site, at, proof):
    """接过原位。原主攻这一轮的未执行技能或中继一并收回，不删除下次部署。"""
    active = proof["active"][old]
    start = next(
        (
            i
            for i, x in enumerate(actions)
            if x["operator_id"] == old
            and x["frame"] == active["frame"]
            and x.get("kind", "deploy") == "deploy"
        ),
        None,
    )
    if start is None or active["frame"] >= at - 1:
        return
    # 有条件的部署和后续返场不能随意平移。只把队员的首次部署提前。
    if any("when" in a for a in actions if a["operator_id"] in (old, uid, MANTRA)):
        return
    helper = next((i for i, x in enumerate(actions) if x["operator_id"] == uid), None)
    if helper is not None and (
        actions[helper].get("kind", "deploy") != "deploy" or actions[helper]["frame"] <= at
    ):
        return
    skip = {helper}
    for i, x in enumerate(actions):
        if i <= start or x["operator_id"] != old:
            continue
        kind = x.get("kind", "deploy")
        if kind == "deploy":
            break
        if x["frame"] >= at - 1:
            skip.add(i)
        if kind == "withdraw":
            break
    keep = [deepcopy(x) for i, x in enumerate(actions) if i not in skip]
    keep.extend(
        [
            {"operator_id": old, "kind": "withdraw", "frame": at - 1},
            {
                "operator_id": uid,
                "frame": at,
                "row": site.at[0],
                "col": site.at[1],
                "direction": site.direction,
            },
        ]
    )
    if uid == NYMPH:
        # 手动开技在真言已进入形态且第一次命中目标之后。只使用上一轮观测到的相对时刻。
        cast = max(proof["impact"] + 1, at + FPS + 1)
        if cast >= min(proof["window"]["end"], proof["first_leak"]["frame"]):
            return
        if any(x["operator_id"] == uid and x["frame"] <= cast for x in actions):
            return
        keep.append({"operator_id": uid, "frame": cast, "kind": "skill"})
    return sorted(keep, key=lambda x: x["frame"])


def proposals(q, board, proof):
    if "target" not in proof:
        return
    pilot = proof["active"][MANTRA]
    cards = {s["operator_id"]: s for s in q["squad"]}

    def sites(uid):
        return placements(board.t, board.scene, [cards[uid]], [])

    main = next(
        (
            s
            for s in sites(MANTRA)
            if s.at == (pilot["row"], pilot["col"]) and s.direction == pilot["direction"]
        ),
        None,
    )
    if main is None:
        return
    source = Counter(e["source"] for e in proof["window"]["grants"])
    frame = proof["window"]["pressed"]
    options = []
    for uid in (EYJA, NYMPH):
        if cards.get(uid, {}).get("skill") != 2 or uid in proof["active"]:
            continue
        choices = sites(uid)
        for actor, live in proof["active"].items():
            at = live["row"], live["col"]
            if actor == MANTRA or actor not in cards or actor in source or at not in main.active:
                continue
            placements_here = [s for s in choices if s.at == at]
            if not placements_here:
                continue
            for order, lead in enumerate((2, 3, 1, 4, 5)):
                # 留一手给退费，再把接手人放在真言开技前一到五秒。完整确认由执行器负责。
                arrival = frame - lead * FPS + 1
                if arrival < 1 or arrival <= live["frame"] + 1:
                    continue
                best = sorted(placements_here, key=lambda s: -_coverage(s, proof, arrival))
                for rank, site in enumerate(best[:2]):
                    amount = _coverage(site, proof, arrival)
                    if rank and not amount:
                        continue
                    actions = _exchange(q["actions"], actor, uid, site, arrival, proof)
                    if not actions:
                        continue
                    dp = proof["cost"]
                    cycle = dp["cycle_length"]
                    # 仅在本局两手之间没有其他动作且未碰到费用上限时作排位提示。
                    estimate = None
                    if (
                        cycle
                        and dp["dp"] < board.scene.level["options"]["maxCost"]
                        and not any(arrival <= a["frame"] < frame for a in q["actions"])
                    ):
                        spent = (frame - arrival + cycle - dp["frame_in_cycle"]) // cycle
                        estimate = dp["dp"] - spent + live["paid"] // 2
                    price = int(
                        board.scene.recal.prepare_panel(
                            uid, "CASTER", deepcopy(site.card["panel_attributes"])
                        )["cost"]
                    )
                    key = (
                        actor in proof["blockers"],
                        actor in proof["summon_owners"],
                        estimate is not None and estimate < price,
                        not amount,
                        rank,
                        order,
                        uid != EYJA,
                        -amount,
                    )
                    options.append(
                        (
                            key,
                            actions,
                            {
                                "donor": actor,
                                "helper": uid,
                                "at": arrival,
                                "tile": coord(*site.at),
                                "direction": site.direction,
                                "coverage": amount,
                                "estimated_dp": estimate,
                                "cost": price,
                                "hypothesis": f"F{arrival - 1} 撤 {actor}，F{arrival} 将 {uid} 放到 {coord(*site.at)} {site.direction}。"
                                f"检查 {proof['target']} 是否收到额外授层，以及本轮撤退对后段的影响。",
                            },
                        )
                    )
    for _, actions, details in sorted(options, key=lambda row: row[0]):
        yield actions, details


def prepare_assist(q, pair, budget):
    from tools.contract_search import rules_for

    board = load_document(q)
    score = rules_for(q).selection(q)[1]["score"]
    proof = observe(q, board, pair)
    choices = []
    inputs = {"baseline": q}
    seen = {fingerprint(q["actions"])}
    for actions, details in proposals(q, board, proof):
        code = fingerprint(actions)
        if code in seen:
            continue
        seen.add(code)
        key = f"assist_{len(choices) + 1:03d}"
        try:
            inputs[key] = audit_options(dict(q, actions=actions))
        except ValueError as exc:
            choices.append(dict(**details, status="blocked", score=score, reason=str(exc)))
        else:
            choices.append(dict(**details, status="ready", key=key, score=score))
        if len(inputs) > budget:
            break
    return {
        "stage_id": q["stage_id"],
        "score": score,
        "candidates": choices,
        "budget": budget,
        "assist": proof,
    }, inputs


def describe(result, proof):
    """按整组披露人选得失。一局触发不代表完成全关目标。"""
    if "target" not in proof:
        return "首个开发局没有真言已授层且仍有触发余量的首漏，只核实了原轴。"
    target = proof["target"]
    lines = [f"\n以开发局的 {target} 为对象，按每条固定操作统计整组表现。"]
    for key, item in result["results"].items():
        counts = Counter()
        for r in item["runs"]:
            windows = r.get("mantra_rounds", ())
            hits = sum(target in a["targets"] for w in windows for a in w["grants"])
            counts[hits] += 1
        kills = sum(any(target in w["defeated"] for w in r.get("mantra_rounds", ())) for r in item["runs"])
        deaths = sum(bool(r.get("defeats")) for r in item["runs"])
        parts = "、".join(f"{m} 次 {n} 局" for m, n in sorted(counts.items()))
        lines.append(f"- {key}，实收授层 {parts}，授层后击杀目标 {kills} 局，有阵亡 {deaths} 局。")
    return "\n".join(lines)
