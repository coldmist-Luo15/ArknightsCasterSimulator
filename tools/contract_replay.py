"""合约提分的逐局证据。不同指标的战斗分别从 F0 开始，首差只用于定位。"""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from itertools import chain, zip_longest
from math import ceil

from arkengine.arclight_scene import STAR
from arkengine.battle_features import FEATURE_NAMES
from arkengine.caster_prefabs import _json_values
from tools.axis_batch import Runner, with_legacy_seed
from tools.axis_compare import clean, settled
from tools.contract_branch import Opening, shared_frame
from tools.eval_seeds import axis_id, fingerprint
from tools.rolling_checkpoints import append_settled, engine_revision
from tools.seed_simulation import Monitor, run_seed


def _event(e):
    return {
        k: e[k]
        for k in (
            "frame",
            "kind",
            "target",
            "source",
            "operator_id",
            "instance",
            "enemy",
            "attacker",
            "reason",
            "row",
            "col",
            "hp_after",
            "damage",
            "cost_after",
            "sp",
            "target_position",
            "release_frame",
            "ready_frame",
            "parent",
            "attack",
            "dp",
            "targets",
        )
        if k in e
    }


def objective_counts(events, schedule, hud):
    """区分原图敌人、弹出或派生单位与不计入防卫目标的星星。"""
    planned = {
        entry["instance_id"]
        for entry in schedule
        if entry.get("kind") == "spawn" and entry["enemy_key"] != STAR
    }
    spawned = {e["target"] for e in events if e["kind"] == "spawn"}
    killed = {e["target"] for e in events if e["kind"] == "enemy_killed"}
    escaped = {e["target"] for e in events if e["kind"] == "enemy_escaped"}
    if hud != {"processed": len((killed | escaped) & planned), "total": len(planned)}:
        raise ValueError("原生单位账本和面板计数不一致")
    return dict(
        planned=len(planned),
        spawned=len(planned & spawned),
        killed=len(planned & killed),
        escaped=len(planned & escaped),
        not_spawned=len(planned - spawned),
        extra_killed=len(killed - planned),
        extra_escaped=len(escaped - planned),
    )


def casualty(events):
    """只关联同帧实际结算为零血的命中。相邻锁敌不等于致死来源。"""
    for idx, loss in enumerate(events):
        if loss["kind"] != "operator_defeated":
            continue
        uid = loss["operator_id"]
        hit = None
        for i in range(idx - 1, -1, -1):
            e = events[i]
            if e["frame"] != loss["frame"]:
                break
            if (
                uid in (e.get("operator_id"), e.get("target"))
                and e.get("target", uid) == uid
                and e.get("hp_after") == 0
                and e.get("damage", 0) > 0
            ):
                hit = _event(e)
                break
        locks = [
            _event(e)
            for e in events[:idx]
            if e["kind"] in ("enemy_attack_start", "enemy_spell_start")
            and (uid in (e.get("targets") or ()) or e.get("target") == uid)
        ]
        release = None
        if hit and hit.get("source") and hit["kind"] == "enemy_spell_hit":
            # 已锁定但被打断的法弹不会出现在释放记录里。只使用同来源、同目标的实际出弹。
            release = next(
                (
                    _event(e)
                    for e in reversed(events[:idx])
                    if e["kind"] == "enemy_spell_release"
                    and e.get("target") == uid
                    and e.get("source") == hit["source"]
                ),
                None,
            )
        return dict(loss=_event(loss), lethal_hit=hit, recent_locks=locks[-2:], release=release)
    return None


def _one(job, monitor_factory=Monitor):
    name, request, pair, expected, no_deaths = job
    runner = Runner(request)
    runner.settings.checkpoints = True
    runner.settings.digest = True
    trace = []

    def observe(row, report, battle, scope):
        runner.details(row, report, battle, scope)
        events = report.get("events", ())
        row["defeats"] = [_event(e) for e in events if e["kind"] == "operator_defeated"]
        row["defeated_enemies"] = sum(e["kind"] == "enemy_killed" for e in events)
        row["spawns"] = sum(e["kind"] == "spawn" for e in events)
        row["objectives"] = objective_counts(events, battle.schedule["events"], report.get("hud_count"))
        row["first_casualty"] = casualty(events)
        if getattr(battle, "mantra", None):
            from tools.contract_support import grants

            row["mantra_rounds"] = grants(events)
        trace.extend(
            _event(e)
            for e in events
            if e["kind"]
            in {
                "spawn",
                "enemy_killed",
                "enemy_escaped",
                "operator_defeated",
                "deploy",
                "withdraw",
                "skill_pressed",
                "skill_button",
                "player_input",
                "enemy_attack_start",
                "enemy_spell_start",
                "enemy_spell_release",
            }
            or e["kind"].endswith("_rejected")
            or "hp_after" in e
        )

    row, samples = run_seed(
        with_legacy_seed(request, pair[0]),
        pair,
        runner.settings,
        {},
        tables=runner.tables,
        inspect_result=observe,
        monitor_factory=monitor_factory,
    )
    row.setdefault("first_leak", None)
    row["credited"] = qualifies(row, expected, no_deaths=no_deaths)
    if row.get("score") != expected and row["outcome"] != "error":
        raise ValueError("实际场景分数与预排不一致")
    if not settled(row):
        samples = []
    if samples:
        meta = dict(
            stage_id=request["stage_id"],
            axis_sha256=axis_id(request),
            scope_status=row["scope_status"],
            engine_revision=engine_revision(),
            main_operator=runner.settings.primary,
            feature_names=list(FEATURE_NAMES),
            battle_random_seed=pair[0],
            map_random_seed=pair[1],
            outcome=row["outcome"],
            pruned=row["pruned"],
            final_pass=row["outcome"] == "win",
            final_leaks=len(row["leaks"]),
            final_remaining_hp_ratio=row["final_remaining_hp_ratio"],
        )
        samples = [dict(s, **meta) for s in samples]
    return name, _json_values(row), _json_values(trace), samples


def qualifies(row, expected, *, no_deaths=False):
    return bool(
        clean(row)
        and row.get("stop") == "stage_victory_projected"
        and row.get("score") == expected
        and row.get("objectives", {}).get("planned", 0) > 0
        and row["objectives"]["planned"] == row["objectives"].get("killed")
        and (not no_deaths or not row.get("defeats"))
    )


def difference(baseline, trial):
    """实战轨迹的第一处可见分歧，不把相关性写成死因。"""
    for left, right in zip_longest(baseline, trial):
        if left != right:
            return dict(baseline=left, trial=right)
    return None


def summarize(rows, scores):
    results = {}
    parts = []
    # 对每条固定策略独立计数。不能在同一组随机数中逐局挑最高分。
    for name, runs in rows.items():
        total = len(runs)
        wins = sum(v["credited"] for v in runs)
        unresolved = sum(not settled(v) for v in runs)
        rejected = sum(bool(v.get("rejected")) for v in runs)
        pair_counts = Counter()
        for a, b in zip(rows["baseline"], runs, strict=True):
            key = (
                "unverified"
                if not settled(a) or not settled(b)
                else {
                    (True, True): "both",
                    (True, False): "lost",
                    (False, True): "rescued",
                    (False, False): "neither",
                }[a["credited"], b["credited"]]
            )
            pair_counts[key] += 1
        results[name] = dict(
            selected_score=scores[name],
            won_score=scores[name] if wins else None,
            credited=wins,
            count=total,
            unresolved=unresolved,
            rejected=rejected,
            paired=dict(pair_counts),
            runs=runs,
        )
        parts.append(
            f"- {name} 选约 {scores[name]} 分，符合条件 {wins}/{total}，待核或异常 {unresolved} 局，有拒绝 {rejected} 局。"
        )
    top = max((s["won_score"] for s in results.values() if s["won_score"] is not None), default=None)
    verdict = "没有符合条件的胜局。" if top is None else f"本组最高可核胜局 {top} 分。"
    return dict(
        results=results, highest_won_score=top, summary=verdict + "只作开发对照。\n\n" + "\n".join(parts)
    )


def _family(jobs):
    # 同一进程顺序执行，整局轨迹和抽样点分别保留。按实际输入复核后才允许共用开局。
    at = shared_frame([j[1] for j in jobs])
    opening = Opening(at)
    return [_one(job, opening.factory) for job in jobs]


def _families(plan, requests, scores, size):
    # 换约、条件动作和早开局不共用战斗状态。每组只处理同一对随机流。
    width = min(6, ceil(len(scores) * len(plan["pairs"]) / size))
    if width > 1 and (shared_frame(list(requests.values())) or 0) < 300:
        width = 1
    names = list(scores)
    for pair in plan["pairs"]:
        for i in range(0, len(names), width):
            yield [
                (name, requests[name], pair, scores[name], plan["no_deaths"]) for name in names[i : i + width]
            ]


def compare(plan, requests, *, workers, checkpoints):
    from .contract_search import contract_revision

    if contract_revision() != plan["contract_revision"]:
        raise ValueError("合约工具或求解依赖与冻结版本不符")
    scores = {"baseline": plan["score"]}
    scores.update({r["key"]: r["score"] for r in plan["candidates"] if r["status"] == "ready"})
    if set(scores) != set(requests) or {k: fingerprint(v) for k, v in requests.items()} != plan["hashes"]:
        raise ValueError("候选与冻结请求不匹配")
    revision = engine_revision()
    if revision != plan["engine_revision"]:
        raise ValueError("本次战斗引擎与登记版本不符")
    rows = {k: [] for k in scores}
    samples = []
    size = min(workers, len(scores) * len(plan["pairs"]))
    with ProcessPoolExecutor(max_workers=size) if size > 1 else nullcontext() as pool:
        jobs = _families(plan, requests, scores, size)
        batches = pool.map(_family, jobs) if pool else map(_family, jobs)
        for name, row, trace, extra in chain.from_iterable(batches):
            if name == "baseline":
                baseline = trace
            else:
                row["first_change"] = difference(baseline, trace)
            rows[name].append(row)
            samples.extend(extra)
    if engine_revision() != revision or contract_revision() != plan["contract_revision"]:
        raise ValueError("计算中引擎或合约工具版本有变，未合并结果")
    result = summarize(rows, scores)
    if "assist" in plan:
        from .contract_support import describe

        result["summary"] += "\n" + describe(result, plan["assist"])
    return dict(result, plan=plan, rolling=append_settled(checkpoints, samples, plan["stage_id"]))
