"""把过去的失败转入下一轮开发池。整份历史保留排除，冻结后不回选方案。"""

from collections import defaultdict, deque

from .axis_compare import clean, environment, index_runs, pair, settled
from .axis_experiment import excluded_pairs
from .axis_native import combat_version
from .axis_plan import problem
from .axis_repair import inactive_deployment
from .axis_search import full_series
from .eval_seeds import fingerprint, stream_key


def _reports(data):
    if not isinstance(data, dict):
        raise ValueError("反例需要完整批跑或实验报告")
    if data.get("format") == "arkskill.batch.v1":
        return [("batch", data)]
    if data.get("format") != "arkskill.study.v1" or not data.get("completed") or data.get("screening"):
        raise ValueError("反例需要含逐局数据且没有筛选的完整实验")
    batches = data["batches"]
    if set(data["completed"]) != set(batches) or any(
        b["pairs"] != data["pairs"] or b.get("engine_revision") != data.get("engine_revision")
        for b in batches.values()
    ):
        raise ValueError("历史实验中的候选未对齐")
    return list(batches.items())


def _native_defaults(q):
    """Materialize only the defaults the ordinary executor supplies on load."""
    from arkengine.caster_stage import _ordinary_request
    from tools.axis_native import SHARED, native_tables

    if q["stage_id"] in SHARED or q.get("scene_model") != "caster_combat":
        return q
    return _ordinary_request(native_tables(q), q)


def _same_environment(a, b, map_sha):
    if environment(a) == environment(b):
        return True
    if map_sha is not None or a.get("stage_id") != b.get("stage_id"):
        return False
    return environment(_native_defaults(a)) == environment(_native_defaults(b))


def _take(groups, seen, selected, stop):
    """按问题轮询。重复的双种子只留第一次选中的原因。"""
    buckets = sorted(groups.values(), key=lambda q: (not q[0]["diagnostic"], q[0]["outcome"] == "win"))
    while buckets and len(selected) < stop:
        rest = []
        for bucket in buckets:
            while bucket:
                item = bucket.popleft()
                key = stream_key(item["pair"])
                if key in seen:
                    continue
                seen.add(key)
                selected.append(item)
                break
            if len(selected) >= stop:
                break
            if bucket:
                rest.append(bucket)
        buckets = rest


def cases(history, starts, map_sha, pairs, limit, *, exclude=()):
    """先保护当前轴曾丢掉的通关和全守，再按未确认、失败、带漏通关分层。"""
    if type(limit) is not int or limit < 1:
        raise ValueError("反例数量须是正整数")
    regressions, lost_clean = defaultdict(deque), defaultdict(deque)
    current, others = defaultdict(deque), defaultdict(deque)
    sources, retired = [], set()
    seen = {stream_key(p) for p in pairs}
    for i, report in enumerate(history):
        batches = _reports(report)
        retired.update(excluded_pairs(report))
        source = dict(
            sha256=fingerprint(report),
            engine=report.get("engine_revision"),
            total=len(report["pairs"]),
            batches={},
        )
        indexed = {name: index_runs(b) for name, b in batches}
        for name, b in batches:
            q = b["request"]
            version = combat_version(q)
            if (
                version not in starts
                or b.get("map_sha256") != map_sha
                or not _same_environment(q, starts[version][0][1], map_sha)
            ):
                raise ValueError("反例的关卡、词条、模型、禁用名单或地图包与本轮不符")
            rows = list(indexed[name].values())
            aligned = dict(b, runs=rows)
            # 历史只选种子。逐局确认待核人的部署证据，不把不同局的拒绝或人员混在一起。
            if not b.get("engine_revision") or not full_series(aligned) or not all(
                settled(row) or inactive_deployment(q, row) for row in rows
            ):
                raise ValueError("反例须来自整局结算，待核局只接受一名已部署且回执齐全的成员作诊断")
            is_current = fingerprint(q) == fingerprint(starts[version][0][1])
            source["batches"][name] = dict(
                version=version,
                request=fingerprint(q),
                failed=sum(not clean(r) for r in rows),
                matches_start=is_current,
                diagnostic=sum(not settled(r) for r in rows),
            )
            for j, row in enumerate(rows, 1):
                if clean(row):
                    continue
                diagnostic = not settled(row)
                issue = ("unconfirmed", *row["unconfirmed"]) if diagnostic else problem(row)
                original = indexed.get("baseline", {}).get(pair(row))
                regression = bool(
                    name != "baseline"
                    and original
                    and not diagnostic
                    and settled(original)
                    and (clean(original) or (original["outcome"] == "win" and row["outcome"] == "loss"))
                )
                item = dict(
                    source=i + 1,
                    batch=name,
                    index=j,
                    pair=list(pair(row)),
                    outcome=row["outcome"],
                    issue=list(issue),
                    matches_start=is_current,
                    diagnostic=diagnostic,
                    regression=regression,
                )
                key = (row["outcome"], issue)
                if is_current and regression:
                    regressions[key].append(item)
                    if clean(original):
                        lost_clean[key].append(item)
                (current if is_current else others)[key].append(item)
        sources.append(source)

    selected = []
    # 先覆盖一例从全守退步的旧局，再按问题轮询。多次漏怪通关的退步可能先挤满预算。
    _take(lost_clean, seen, selected, 1)
    _take(regressions, seen, selected, (limit + 1) // 2)
    _take(current, seen, selected, limit)
    _take(others, seen, selected, limit)
    excluded = []
    for report in exclude:
        used = excluded_pairs(report)
        retired.update(used)
        excluded.append(dict(sha256=fingerprint(report), streams=len(used)))
    return dict(sources=sources, selected=selected, retired=sorted(retired), limit=limit, excluded=excluded)


def with_reference(original, starts, context, *, required, minimum):
    """用户显式提供的旧轴优先作基线，只与同版本候选竞争。"""
    version = combat_version(original)
    if version not in starts or not _same_environment(starts[version][0][1], original, None):
        raise ValueError("旧轴关卡、版本、词条、禁用或时钟与本次配置不同")
    from .axis_draft import LOADOUT
    from .placement_prior import load_profile, load_tables

    # A user may have typed a local name or left defaults implicit. Match the
    # resolved card, never drop user-provided equipment, level or custom fields.
    members = []
    for pick in original["squad"]:
        if (
            not isinstance(pick, dict)
            or set(pick) - {*LOADOUT, "operator"}
            or ("operator_id" in pick) == ("operator" in pick)
        ):
            raise ValueError("旧轴编队须提供唯一干员名或 ID 和正式练度装备")
        card = load_profile(load_tables(version), pick)
        members.append({k: card[k] for k in LOADOUT})
    original = dict(_native_defaults(original), squad=members)
    if environment(starts[version][0][1]) != environment(original):
        raise ValueError("旧轴的时钟与当前关卡入口不一致")
    ids = {m["operator_id"] for m in members}
    if (
        len(ids) != len(members)
        or not set(required) <= ids
        or not minimum <= len(ids) <= context["max_operators"]
    ):
        raise ValueError("旧轴违反必选或人数限制")
    from .axis_capabilities import compatible

    slots = 0
    for member in members:
        uid = member["operator_id"]
        sites = [s for bank in context["banks"] for s in bank if s.pick == member]
        deployments = [
            a
            for a in original["actions"]
            if a.get("kind", "deploy") == "deploy" and a.get("operator_id") == uid
        ]
        if (
            not sites
            or not deployments
            or not compatible(ids - {uid}, uid, shared=context["shared"])
            or any(
                not any((a["row"], a["col"]) == s.site.at and a.get("direction") in s.directions for s in sites)
                for a in deployments
            )
        ):
            raise ValueError("旧轴超出可用干员、技能、装备、同场能力或允许站位")
        slots += sites[0].site.slots
    if slots > context["slots"]:
        raise ValueError("旧轴超出本次部署位预算")
    return {version: [("baseline", original, "按原输入复算旧轴"), *starts[version]]}
