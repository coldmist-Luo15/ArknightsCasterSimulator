"""从空轴生成纯术分工。静态评分只决定实验顺序，能否过关由正式整局回放判断。"""

from dataclasses import dataclass, replace
from functools import cached_property
from itertools import permutations
from math import ceil
from operator import add
from pathlib import Path

from arkengine.caster_catalog import (
    AMIYA,
    HAZE,
    IRIS,
    MORPHEUS,
    MORPHEUS_NAMES,
    PURGATORY,
)
from arkengine.natural_cost import NaturalCostClock
from arkengine.recal_scene import H5_STAGES, ORIGINAL_H5
from tools.axis_document import coord as position

from .axis_capabilities import ADVICE, MODERN, RECAL, SOLO, available, compatible
from .axis_chant import MARCIL, live_windows
from .axis_motion import incoming_windows, refine
from .axis_openers import diversify_opening, first_cluster, first_exposure, safer_leads
from .axis_routes import passage, threats
from .axis_windows import skill_windows
from .eval_seeds import read_json
from .placement_geometry import purpose, rank_score
from .placement_prior import BENCHMARK, BattleMap, load_profile, load_tables, placements

MODEL = Path(__file__).resolve().parents[1] / "mechanics/prior_model.json"
LOADOUT = ("operator_id", "elite", "level", "potential", "skill", "skill_level", "module", "module_level")


def default_pool(stage=None):
    # Only configurations with an ordinary autonomous executor. Multi-operator
    # compatibility is checked separately. Keep all three Morpheus skills in the survey.
    rows = [
        dict(operator_id=r["operator"], skill=r["skill"], module=r["module"])
        for r in read_json(BENCHMARK)["rows"]
        if available(stage, r["operator"], r["skill"])
    ]
    return sorted(rows, key=lambda p: (p["operator_id"] != MORPHEUS, -(p["skill"] or 0)))


def version(pick):
    name = str(pick.get("operator", pick.get("operator_id"))).strip().casefold()
    return "V080" if name in MORPHEUS_NAMES else "V079"


@dataclass(frozen=True)
class Station:
    pick: dict
    site: object
    prior: float
    exposed: float
    spans: tuple
    directions: frozenset = frozenset()
    incoming: tuple = ()
    receiver_radius: float | None = None
    projected_relay: tuple = ()

    @property
    def uid(self):
        return self.pick["operator_id"]

    @cached_property
    def ident(self):
        return tuple(self.pick.items()), self.site.at, self.site.direction


def stations(board, tasks, pick, model, *, survey_only=False):
    if not isinstance(pick, dict) or set(pick) - {*LOADOUT, "operator", "row", "col", "direction"}:
        raise ValueError("候选请填写术师配置，可附加 row、col 与 direction 约束")
    if ("operator" in pick) == ("operator_id" in pick):
        raise ValueError("候选需指定唯一 operator 或 operator_id")
    tables = load_tables(version(pick))
    card = load_profile(tables, pick)
    if not survey_only and not available(board.identity["stage_id"], card["operator_id"], card["skill"]):
        from .axis_coverage import route
        _, _, why = route(board.identity["stage_id"], card["operator_id"], card["skill"])
        raise ValueError(f"{card['name']} 的该技能不在本关自动组队的执行范围内，{why}")
    profile = {k: card[k] for k in LOADOUT}
    if ("row" in pick) != ("col" in pick) or (
        "row" in pick and any(type(pick[k]) is not int for k in ("row", "col"))
    ):
        raise ValueError("锁格须同时提供整数 row 与 col")
    raw = placements(tables, board.scene, [profile], board.notes, require_executor=not survey_only)
    by_key = {(s.at, s.direction): s for s in raw}
    rows = board.sites(tables, profile, 0.5, raw_sites=raw)
    incoming = {}
    radius = None
    if getattr(board, "exposure_sources", None):
        shape = tables._component_fields(
            "characters",
            profile["operator_id"],
            ("m_Radius",),
            "ranged_ally_collision",
            component_type="CircleCollider2D",
        )
        radius = shape["m_Radius"]
        incoming = incoming_windows(board, radius)
    result = []
    for row in rows:
        tile = row["row"], row["col"]
        if "row" in pick and tile != (pick["row"], pick["col"]):
            continue
        direction = pick.get("direction", row["direction"])
        if direction not in row["directions"]:
            continue
        site = by_key[tile, direction]
        if board.scene.recal:
            panel = board.scene.recal.prepare_panel(
                profile["operator_id"], "CASTER", site.card["panel_attributes"]
            )
            site = replace(site, card=dict(site.card, panel_attributes=panel))
        cells = site.active if site.card["branch"] == "phalanx" else site.base
        spans = tuple(tuple((p, lo, hi) for p, lo, hi in t.path if p in cells and hi > lo) for t in tasks)
        ray = ()
        if not any(spans) and not any(site.active.intersection(p for p, _, _ in t.path) for t in tasks):
            if profile["operator_id"] != "char_4229_aphris":
                continue
            from .axis_aphris import relay_projection

            route = relay_projection(board, tasks, Station(profile, site, 0, 0, spans))
            if not route:
                continue
            first, ray = route
            spans = tuple(
                tuple((p, max(lo, first), hi) for p, lo, hi in task.path if p in ray and hi > max(lo, first))
                for task in tasks
            )
            if not any(spans):
                continue
        prior = rank_score(model, row, purpose(profile))
        risk = incoming.get(tile, ())
        exposure = sum(hi - lo for _, lo, hi in risk) if incoming else board.exposure[tile]
        result.append(
            Station(
                profile,
                site,
                prior,
                exposure,
                spans,
                frozenset([direction] if "direction" in pick else row["directions"]),
                risk,
                radius,
                ray,
            )
        )
    return sorted(result, key=lambda s: -s.prior)


def potential_windows(station, frame, tasks):
    if station.site.card["branch"] != "phalanx":
        return station.spans
    # Phalanx casters cannot be budgeted as continuously firing outside a skill.
    intents = skill_windows(station, frame, tasks)
    periods = [(s["at_est"], s["at_est"] + s["duration"]) for s in intents if s["duration"] > 0]
    return tuple(
        tuple(
            (p, max(lo, low), min(hi, high))
            for p, lo, hi in spans
            for low, high in periods
            if hi > low and lo < high
        )
        for spans in station.spans
    )


def contact_segments(windows):
    """Partition actual overlapping windows once, before considering deployment costs."""
    events = []
    for i, spans in enumerate(windows):
        for _, lo, hi in spans:
            if hi > lo:
                events.extend(((lo, 1, i), (hi, -1, i)))
    active = set()
    last = None
    segments = []
    for at, delta, index in sorted(events):
        if active and at > last:
            segments.append((last, at, tuple(active)))
        if delta == 1:
            active.add(index)
        else:
            active.discard(index)
        last = at
    return segments


def contact(station, frame, tasks, *, segments=None):
    """Split one operator's attack time across simultaneous enemies without double counting."""
    if segments is None:
        segments = contact_segments(potential_windows(station, frame, tasks))
    seconds = [0.0] * len(tasks)
    for lo, hi, active in segments:
        if hi > frame:
            share = (hi - (lo if lo > frame else frame)) / len(active)
            for j in active:
                seconds[j] += share
    panel = station.site.card["panel_attributes"]
    interval = 30 * panel["baseAttackTime"] * 100 / max(1, panel["attackSpeed"])
    return tuple(
        ticks / interval * panel["atk"] * max(0.05, 1 - t.res / 100) / max(t.total_hp, 1)
        for ticks, t in zip(seconds, tasks, strict=True)
    )


@dataclass(frozen=True)
class Formation:
    members: tuple
    cost: int
    slots: int
    score: float
    strengths: tuple
    gate_estimates: tuple = ()

    @cached_property
    def ids(self):
        return tuple(s.uid for s, _, _ in self.members)

    @cached_property
    def key(self):
        return tuple(s.ident for s, _, _ in self.members)


def deployment_frame(timer, initial, cost, previous=-1):
    # A deployable condition is evaluated at the end of the tick.
    credit = timer.credit_frame(cost - initial) if cost > initial else 0
    return 1 + max(previous, credit)


def tactical_value(values, weights):
    return sum(
        w * (1.25 if v >= 2 else (1 if v >= 1 else v) + 0.15 * (v / 2) + (0.1 if v > 0 else 0.0))
        for w, v in zip(weights, values, strict=True)
    )


def select_diverse(forms, limit, key):
    ordered = sorted(forms, key=lambda p: -p.score)
    chosen, keys, rest = [], set(), []
    for p in ordered:
        group = key(p)
        if group in keys:
            rest.append(p)
        else:
            keys.add(group)
            chosen.append(p)
            if len(chosen) >= limit:
                break
    return (chosen + rest)[:limit]


def task_weights(tasks):
    first = min((t.due for t in tasks if t.due is not None), default=0)
    weights = [(t.weight**0.5) * (1 + 0.5 * (t.due is not None and t.due <= first + 150)) for t in tasks]
    total = sum(weights)
    return first, [w / total for w in weights]


class ContactBook:
    """Local to one stage and roster. Phalanx skill windows depend on the deployment frame."""

    def __init__(self, tasks):
        self.tasks = tasks
        self.windows = {}
        self.vectors = {}

    def read(self, station, frame):
        by_frame = self.vectors.setdefault(station.ident, {})
        if frame not in by_frame:
            segments = None
            if station.site.card["branch"] != "phalanx":
                if station.spans not in self.windows:
                    self.windows[station.spans] = contact_segments(station.spans)
                segments = self.windows[station.spans]
            by_frame[frame] = contact(station, frame, self.tasks, segments=segments)
        return by_frame[frame]


def build_formations(board, tasks, banks, required, max_members, slots, beam, *, opening=None, book=None):
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    first, weights = task_weights(tasks)
    pool = [Formation((), 0, 0, 0, (0.0,) * len(tasks))]
    history = []
    contacts = book or ContactBook(tasks)
    shared = board.identity["stage_id"] in H5_STAGES
    solos = set() if shared else set(SOLO)
    anchors = {}
    for depth in range(1, max_members + 1):
        choices = {}
        for current in pool:
            active = set(current.ids)
            used = {s.site.at for s, _, _ in current.members}
            for bank in banks:
                head = bank[0]
                uid = head.uid
                if uid in active or not compatible(active, uid, shared=shared):
                    continue
                missing = required - active - {uid}
                if len(missing) > max_members - depth or (
                    missing and (uid in solos or solos.intersection(missing))
                ):
                    continue
                if current.slots + head.site.slots > slots or head.site.cost > opts["maxCost"]:
                    continue
                cost = current.cost + head.site.cost
                at = deployment_frame(
                    timer, opts["initialCost"], cost, current.members[-1][1] if active else -1
                )
                for s in bank:
                    if s.site.at in used:
                        continue
                    vec = contacts.read(s, at)
                    if not any(vec):
                        continue
                    strengths = tuple(map(add, current.strengths, vec, strict=True))
                    members = (*current.members, (s, at, vec))
                    # Prefer a second firing line where it improves unfinished work.
                    # The learned geometry prior is a weak tie breaker only.
                    score = (
                        tactical_value(strengths, weights) + 0.025 * sum(m.prior for m, _, _ in members) / depth
                    )
                    form = Formation(members, cost, current.slots + s.site.slots, score, strengths)
                    choices[form.key] = form
        if not choices:
            break
        if opening is not None and depth == 1:
            eligible = [p for p in choices.values() if not (p.ids[0] in solos and max_members > 1)]
            anchors = {p.key[0]: p for p in diversify_opening(eligible, tasks, min(3, beam))}
            if not shared:
                from .axis_gates import split_opening

                split = split_opening(eligible, tasks, banks, required, max_members, slots, timer, opts)
                if split is not None:
                    history.append(split)
        # 单核不占用后续编队的搜索宽度。每个首发另保留少量分支，延伸时重新算费、选位与接手。
        solo = [p for p in choices.values() if p.ids[0] in solos] if depth == 1 else []
        if solo:
            history.extend(
                p
                for p in select_diverse(
                    solo, beam, lambda f: (f.ids[0] == MORPHEUS, f.members[0][0].pick["skill"])
                )
                if required <= set(p.ids)
            )
        live = [p for p in choices.values() if p.ids[0] not in solos]
        pool = select_diverse(live, beam, lambda f: (f.ids, tuple(s.pick["skill"] for s, _, _ in f.members)))
        history.extend(p for p in pool if required <= set(p.ids))
        if MORPHEUS in required:
            # Keep a reference per Morpheus skill at this depth. The beam can otherwise
            # drop all S1 candidates except solo when a new series of high-DPS cards is loaded.
            represented = {morphs_skill(f) for f in pool if required <= set(f.ids)}
            alternatives = {}
            for form in live:
                slot = morphs_skill(form)
                if slot is None or slot in represented or not required <= set(form.ids):
                    continue
                if slot not in alternatives or alternatives[slot].score < form.score:
                    alternatives[slot] = form
            history.extend(alternatives.values())
        if anchors:
            seen = {p.key for p in pool}
            for key in anchors:
                extra = select_diverse((p for p in live if p.key[0] == key), min(beam, 2), lambda f: f.ids)
                if not extra:
                    continue
                legal = [p for p in extra if required <= set(p.ids)]
                if legal:
                    anchors[key] = legal[0]
                pool.extend(p for p in extra if p.key not in seen)
        if not pool:
            break
    if opening is not None:
        opening.extend(p for p in anchors.values() if required <= set(p.ids))
    return history


NOTES = {
    IRIS: "清醒可沉睡目标进格时打断，守到醒转爆炸，防止队友失去最后一个靶。",
    HAZE: "减抗交给后手法伤，开技压低血线上限，查投射物与溅射，承伤危险时保留技能。",
    PURGATORY: "后置部署给已经在场的术师补技力，核对实际到账，群攻接密集波。",
    AMIYA: "真伤留给硬目标，技能结束会强撤，下一批交给仍在场的队友。",
    MORPHEUS: "核对可召唤格、实际生成和下一次承伤，未生成的卡尔顿不计作阻挡。",
}


def balance(form):
    """独立于加权总量的备选排序。先顾完全没覆盖的个体，再看预算不足的目标数及最大缺口。"""
    v = form.strengths
    return (
        sum(x <= 0 for x in v),
        sum(x < 1 for x in v),
        -min(v),
        sum(max(0.0, 1 - x) for x in v),
        sum(s.exposed for s, _, _ in form.members),
        sum(at for _, at, _ in form.members),
    )


def deployment_orders(members):
    """Exhaust small lineups. For large ones test each early or late insertion once."""
    order = tuple(s for s, _, _ in members)
    if len(order) <= 6:
        yield from permutations(order)
        return
    yield order
    for i, station in enumerate(order):
        rest = order[:i] + order[i + 1:]
        for j in range(len(order)):
            # Moving either adjacent member creates the same swap.
            if j not in (i, i-1):
                yield rest[:j] + (station,) + rest[j:]


def reorder(board, tasks, forms, chosen, *, book=None):
    """站位保持不变。逐个部署顺序重算费用和接触区间。"""
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], load_tables("V079").fixed_timestep())
    profiles = lambda f: frozenset(tuple(s.pick.items()) for s, _, _ in f.members)
    wanted = {profiles(f) for f in chosen if 2 <= len(f.members) <= len(MODERN)}
    candidates = {}
    cache = book or ContactBook(tasks)
    seen = set()
    for form in forms:
        key = profiles(form)
        placements = frozenset(form.key)
        if key not in wanted or placements in seen:
            continue
        seen.add(placements)
        for order in deployment_orders(form.members):
            members = []
            total, at = 0, -1
            for s in order:
                total += s.site.cost
                at = deployment_frame(timer, opts["initialCost"], total, at)
                vec = cache.read(s, at)
                if not any(vec):
                    break
                members.append((s, at, vec))
            if len(members) != len(order):
                continue
            strengths = tuple(map(sum, zip(*(m[2] for m in members), strict=True)))
            candidate = Formation(tuple(members), total, form.slots, 0.0, strengths)
            if key not in candidates or balance(candidate) < balance(candidates[key]):
                candidates[key] = candidate
    return list(candidates.values())


def materialize(base, form, tasks, *, strategy="cycle"):
    people, actions, squad, assignments = [], [], [], {}
    previous = None
    opening = first_cluster(tasks)
    for s, at, _ in form.members:
        squad.append(s.pick)
        site = s.site
        action = dict(
            kind="deploy", operator_id=s.uid, frame=at, row=site.at[0], col=site.at[1], direction=site.direction
        )
        tests = [dict(type="deployable", actor=s.uid, row=site.at[0], col=site.at[1])]
        if previous:
            tests.append(dict(type="deployed_once", actor=previous))
        action["when"] = dict(start=0, delay=1, all=tests)
        actions.append(action)
        previous = s.uid
        manual = strategy != "coverage" and not (strategy == "gates" and people)
        if manual and s.uid == MARCIL and s.pick["skill"] in (2, 3) and base["stage_id"] not in H5_STAGES:
            intents = live_windows(s, at, tasks, early=strategy == "early")
        else:
            intents = skill_windows(s, at, tasks, strategy=strategy) if manual else []
        for intent in intents:
            actions.append(intent.pop("action"))
        due = tasks[opening[0]].due if opening else at
        exposed, lock = first_exposure(s, at, due)
        people.append(
            dict(
                **s.pick,
                name=site.card["name"],
                tile=position(*site.at),
                direction=site.direction,
                cost=site.cost,
                slots=site.slots,
                frame_est=at,
                prior=round(s.prior, 4),
                task=NOTES.get(s.uid, ADVICE.get(s.uid, "核实选靶、开技和承伤。")),
                incoming_est=round(s.exposed),
                early_exposure_est=round(exposed),
                first_threat_est=lock,
                summonable=[position(*p) for p in sorted(site.landings)],
                intents=intents,
            )
        )
    projected = {s.uid: potential_windows(s, at, tasks) for s, at, _ in form.members}
    for i, t in enumerate(tasks):
        options = []
        for s, at, vec in form.members:
            windows = [(p, max(lo, at), hi) for p, lo, hi in projected[s.uid][i] if hi > at]
            if windows:
                options.append(
                    dict(
                        name=s.site.card["name"],
                        operator_id=s.uid,
                        first=position(*windows[0][0]),
                        last=position(*windows[-1][0]),
                        from_est=round(windows[0][1]),
                        until_est=ceil(windows[-1][2]),
                        budget=round(vec[i], 3),
                    )
                )
        if options:
            primary = max(options, key=lambda x: x["budget"])
            others = sorted((o for o in options if o != primary), key=lambda x: -x["until_est"])
            options = [primary, *others]
        assignments[t.key] = options
    return dict(
        strategy=strategy,
        gate_estimates=list(form.gate_estimates) if strategy == "gates" else [],
        score=round(form.score, 6) if strategy != "coverage" else None,
        weak_targets=balance(form)[1],
        cost=form.cost,
        slots=form.slots,
        people=people,
        assignments=assignments,
        request=dict(base, squad=squad, actions=sorted(actions, key=lambda a: a["frame"])),
    )


def formation_groups(sid, banks, required):
    """Each combat version owns its own beam. A required roster cannot migrate between them."""
    if sid in H5_STAGES:
        yield banks, required
        return
    legacy = [b for b in banks if b[0].uid != MORPHEUS]
    if legacy and required <= {b[0].uid for b in legacy}:
        yield legacy, required
    modern = [b for b in banks if b[0].uid in MODERN]
    if required | {MORPHEUS} <= {b[0].uid for b in modern}:
        yield modern, required | {MORPHEUS}


def morphs_skill(form):
    return next((s.pick["skill"] for s, _, _ in form.members if s.uid == MORPHEUS), None)


def small_squad_frontier(forms, opening, minimum, limit, reserve):
    """Spend a bounded ordinary-stage first pass on attainable sizes in increasing order."""
    sizes = sorted({len(f.ids) for f in forms if len(f.ids) >= minimum})
    if limit < 2 or len(sizes) <= limit:
        return forms, opening
    boundary = sizes[limit - 1]
    # Only change the first replay batch. Keep a higher-coverage fallback for later rounds.
    reserve.append(max((f for f in forms if len(f.ids) > boundary), key=lambda f: f.score))
    return ([f for f in forms if len(f.ids) <= boundary],
            [f for f in opening if len(f.ids) <= boundary])


def pick_plans(forms, opening, tasks, minimum, limit, modern, *, intercepts=()):
    """Preserve the best solo control, skill diversity and different first deployments."""
    eligible = [f for f in forms if len(f.ids) >= minimum]
    if not eligible and not intercepts:
        return [], []
    if not eligible:
        return [(f, "intercept") for f in intercepts[:limit]], []
    ordered = sorted(eligible, key=lambda f: -f.score)
    chosen = []
    seen = set()

    def add(form, strategy="cycle"):
        if form is not None and form.key not in seen and len(chosen) < limit:
            chosen.append((form, strategy))
            seen.add(form.key)

    # Keep a stable single-Morpheus reference if allowed. With room for only
    # one plan, choose according to the configured roster and full-stage score.
    if modern and limit > 1:
        for form in intercepts:
            add(form, "intercept")
        if not any(len(f.ids) == 1 for f in intercepts):
            add(next((f for f in ordered if len(f.ids) == 1), None))
    split = next((f for f in eligible if f.gate_estimates), None)
    if split is not None and limit > 1:
        add(split, "gates")
    # Saturated waves should not let excess damage crowd smaller squads out of
    # the real replay budget. Keep a high-scoring control when there is room.
    complete = [f for f in ordered if all(x >= 1 for x in f.strengths)]
    if complete and limit > 1 and not modern:
        add(min(complete, key=lambda f: len(f.ids)))
    add(ordered[0])
    cluster = first_cluster(tasks)
    exposed = cluster and min(ordered[0].strengths[i] for i in cluster) < 0.55
    if exposed and len(chosen) < limit:
        for alt in opening:
            if len(alt.ids) >= minimum:
                add(alt, "early")
                if modern and len(chosen) >= limit - 1:
                    break
    if modern:
        # Prefer different team sizes as well as different skills. Otherwise
        # the last few slots can all use the same full squad on the same tiles.
        used_sizes = {len(f.ids) for f, _ in chosen}
        used_skills = {morphs_skill(f) for f, _ in chosen}
        while len(chosen) < limit:
            available = [f for f in ordered if f.key not in seen]
            if not available:
                break

            def diversity(f):
                return (
                    morphs_skill(f) not in used_skills,
                    len(f.ids) not in used_sizes,
                    -len(f.ids),
                    not any(p.ids[0] == f.ids[0] for p, _ in chosen),
                    f.score,
                )

            alt = max(available, key=diversity)
            add(alt)
            used_sizes.add(len(alt.ids))
            used_skills.add(morphs_skill(alt))
    for f in select_diverse(eligible, limit, lambda f: len(f.ids)):
        add(f)
    for f in ordered:
        add(f)
        if len(chosen) >= limit:
            break
    # When the same opening occurs across most squad sizes, spend at most two
    # trials on independent starts. Preserve the baseline, split and solo controls.
    if len(chosen) >= 3:
        safe = safer_leads(
            [f for f, _ in chosen], [f for f in opening if len(f.ids) >= minimum], tasks, cluster
        )
        for alt in safe[:2]:
            slots = [
                i
                for i, (f, mode) in enumerate(chosen)
                if i > 0 and mode == "cycle" and len(f.ids) > 1 and f != ordered[0]
            ]
            if not slots:
                break

            def risk_slot(i):
                f = chosen[i][0]
                s, at, _ = f.members[0]
                exposure = first_exposure(s, at, min(tasks[cluster[0]].due, f.members[1][1]))[0]
                repetitions = sum(other.key[0] == f.key[0] for other, _ in chosen)
                return exposure, repetitions, i

            slot = max(slots, key=risk_slot)
            s, at, _ = alt.members[0]
            stop = tasks[cluster[0]].due
            if len(alt.ids) > 1:
                stop = min(stop, alt.members[1][1])
            if risk_slot(slot)[0] <= first_exposure(s, at, stop)[0]:
                continue
            chosen[slot] = alt, "early"
    return chosen, eligible


def rotate_core(
    board, tasks, banks, mandatory, choices, eligible, minimum, maximum, slots, beam, *, book=None
):
    """让只改了后排的候选至少留一个机会重排前两人。"""
    teams = [f for f, _ in choices if len(f.ids) >= 2]
    if len(teams) < 3 or max(map(lambda f: len(f.ids), teams)) < 4 or any(s == "early" for _, s in choices):
        return
    shared = set.intersection(*(set(f.ids) for f in teams)) - mandatory
    if not shared:
        return
    replaceable = [i for i, (f, s) in enumerate(choices) if i and len(f.ids) >= 2 and s == "cycle"]
    if not replaceable:
        return
    order = sorted(shared, key=lambda name: (sum(f.ids.index(name) for f in teams), name))
    repeats = max(sum(f.ids[:2] == t.ids[:2] for t in teams) for f in teams)
    diverse = repeats >= 3 and len(replaceable) >= 2 and len(order) >= 3
    # 一个早期技能提速就可能在窄束里淘汰整套分工。对高度重复的前两手，
    # 逐个移出常见的早期人选后重排；每种组合保留一套完整的强候选。
    proposals = []
    for uid in order[: 4 if diverse else 1]:
        other = [bank for bank in banks if bank[0].uid != uid]
        if len({b[0].uid for b in other}) < max(2, minimum):
            continue
        alternatives = [
            f
            for f in build_formations(
                board,
                tasks,
                other,
                mandatory,
                maximum,
                slots,
                min(beam, 6),
                **({"book": book} if book else {}),
            )
            if len(f.ids) >= max(minimum, 2)
        ]
        if alternatives:
            proposals.append(max(alternatives, key=lambda f: f.score))
            eligible.extend(alternatives)
    starts = {f.ids[:2] for f, _ in choices}
    occupied = {f.key for f, _ in choices}
    selected = []
    for _ in range(2 if diverse else 1):
        live = [a for a in proposals if a.key not in occupied]
        if not live:
            break
        # 只剩一个换人名额时，优先保住真正替换共同先手的队伍。
        alt = max(
            live, key=lambda f: (not selected and order[0] not in f.ids, f.ids[:2] not in starts, f.score)
        )
        selected.append(alt)
        occupied.add(alt.key)
        starts.add(alt.ids[:2])
    for i, alt in zip(replaceable[len(replaceable) - len(selected) :], selected, strict=True):
        choices[i] = alt, "alternate"


def draft(
    stage,
    *,
    pool=None,
    required=(),
    excluded=(),
    max_operators=None,
    min_operators=1,
    slots=None,
    limit=5,
    beam=12,
    recal_rune_ids=None,
    context=None,
):
    if max_operators is None:
        max_operators = 13
    if (
        any(type(v) is not int or v < 1 for v in (limit, beam, min_operators, max_operators))
        or min_operators > max_operators
    ):
        raise ValueError("队伍人数、搜索宽度和候选数量须为正整数，最少人数不能超过上限")
    if slots is not None and (type(slots) is not int or slots < 1):
        raise ValueError("部署位上限须为正整数")
    setup = {}
    if recal_rune_ids is not None:
        if not isinstance(recal_rune_ids, list) or not all(isinstance(x, str) and x for x in recal_rune_ids):
            raise ValueError("全息词条须提供有效 ID 列表")
        setup["recal_rune_ids"] = recal_rune_ids
    board = BattleMap(stage, setup)
    sid = board.identity["stage_id"]
    if sid in H5_STAGES:
        if not board.scene.recal:
            raise ValueError("全息关卡需要明确指定 recal_rune_ids，包括所有必选组")
        max_operators = min(max_operators, 13, board.scene.recal.squad_limit)
    elif board.identity["mode"] != "NORMAL" or board.scene.recal:
        raise ValueError("空轴组队目前支持普通图和 H5-1，其他同场战斗请从完整请求开始")
    else:
        max_operators = min(max_operators, 13, len(MODERN))
    if min_operators > max_operators:
        raise ValueError(f"当前关卡与同场执行器至多可排 {max_operators} 人")
    board.estimated_exposure = refine(board, load_tables("V079"))
    tasks = threats(board)
    model = read_json(MODEL)["placement"]
    opts = board.level["options"]
    available = opts["characterLimit"] - sum(board.scene.predefine_slot_costs.values())
    slots = min(slots or available, available)
    defaults = default_pool(sid)
    survey = []
    catalog = {}
    if sid in H5_STAGES:
        board.notes.append("H5-1 当前执行器没有莫菲丝技能，已从实战分工排除。")
    if sid == ORIGINAL_H5:
        board.notes.append("普通 H5-1 使用原图编队与费用，两张干扰装置在手中。未选全息词条。")
    for p in default_pool() if sid in H5_STAGES else defaults:
        if p["operator_id"] != MORPHEUS:
            continue
        bank = stations(board, tasks, p, model, survey_only=sid in H5_STAGES)
        if sid not in H5_STAGES:
            catalog[tuple(sorted(p.items()))] = bank
        best = next((s for s in bank if s.site.landings), next(iter(bank), None))
        survey.append(
            dict(
                skill=p["skill"],
                module=p["module"],
                legal=bool(bank),
                executable=sid not in H5_STAGES,
                tile=position(*best.site.at) if best else None,
                direction=best.site.direction if best else None,
                summonable=[position(*p) for p in sorted(best.site.landings)] if best else [],
            )
        )
    pool = defaults if pool is None else pool
    if not isinstance(pool, list) or not pool:
        raise ValueError("请提供非空候选干员列表")
    if not all(
        isinstance(v, (tuple, list)) and all(isinstance(u, str) for u in v) for v in (required, excluded)
    ):
        raise ValueError("必选与禁用名单须填写干员 ID 列表")
    required, excluded = set(required), set(excluded)
    if required & excluded:
        raise ValueError("同一干员同时被必选和禁用")
    banks = []
    for p in pool:
        if not isinstance(p, dict):
            raise ValueError("每位候选请使用编队配置")
        if min_operators > 1 and sid not in H5_STAGES and p.get("operator_id") in SOLO:
            continue
        if any(not isinstance(v, (int, str, type(None))) for v in p.values()):
            raise ValueError("候选中的干员、方向、练度与装备须使用对应的标量值")
        key = tuple(sorted(p.items()))
        if key not in catalog:
            catalog[key] = stations(board, tasks, p, model)
        bank = catalog[key]
        if not bank:
            board.notes.append(f"{p.get('operator', p.get('operator_id'))} 无满足约束的有效攻击站位")
        elif bank[0].uid not in excluded:
            banks.append(bank)
    missing = required - {bank[0].uid for bank in banks}
    if missing:
        raise ValueError(f"必选干员不在可用候选中，请提供配置或核对锁格、技能与禁用名单 {sorted(missing)}")
    if context is not None:
        # 保留这次预排中已校验的格位和配置。回放反例后无需重新扫描地图或放宽约束。
        context.update(
            banks=banks,
            board=board,
            tasks=tasks,
            slots=slots,
            shared=sid in H5_STAGES,
            max_operators=max_operators,
        )
    selection, reserve = [], []
    book = ContactBook(tasks)
    for subset, mandatory in formation_groups(sid, banks, required):
        needed = sum(min(bank[0].site.slots for bank in subset if bank[0].uid==uid) for uid in mandatory)
        if len(mandatory) > max_operators or needed > slots:
            continue
        opening = []
        forms = build_formations(board, tasks, subset, mandatory, max_operators, slots, beam, opening=opening, book=book)
        intercepts = ()
        if MORPHEUS in mandatory and limit > 1:
            from .axis_intercept import intercept_starts
            intercepts = intercept_starts(board, tasks, subset, mandatory, min_operators, max_operators, slots)
        if sid not in H5_STAGES:
            forms, opening = small_squad_frontier(forms, opening, min_operators, limit, reserve)
        choices, eligible = pick_plans(forms, opening, tasks, min_operators, limit, MORPHEUS in mandatory,
                                       intercepts=intercepts)
        if MORPHEUS not in mandatory and len(choices) >= 4:
            rotate_core(
                board, tasks, subset, mandatory, choices, eligible, min_operators, max_operators, slots, beam, book=book
            )
        from .axis_compact import diversify

        choices = diversify(
            board,
            tasks,
            subset,
            mandatory,
            choices,
            min_operators,
            max_operators,
            slots,
            limit,
            shared=sid in H5_STAGES,
            modern=MORPHEUS in mandatory,
            reserve=reserve,
        )
        selection.extend(choices)
        if sid not in H5_STAGES and choices:
            reserve.extend(reorder(board, tasks, eligible, [f for f, _ in choices], book=book))
    if not selection:
        raise ValueError("没有满足人数、费用、格位和同场执行能力的配置。请核对必选干员与技能组合")
    base = dict(stage_id=board.identity["stage_id"], scene_model="caster_combat", **setup)
    if sid != RECAL:
        # 所有普通图候选带上与正式入口一致的时钟。专项执行器内部的默认值也应可见，
        # 否则报告无法在未读取入口局部变量时辨认原生出怪和首片段起点。
        from arkengine.caster_stage import _ordinary_request

        base = _ordinary_request(load_tables("V079"), base)
    if excluded:
        base["excluded_operator_ids"] = sorted(excluded)
    plans = []
    for form, strategy in selection:
        plan = materialize(base, form, tasks, strategy=strategy)
        if strategy == "coverage":
            plan["tactics"] = ["单人留场。只靠普攻和自然生成的仆役守路，核对实际落格、承伤和下一只接手。"]
        if strategy == "blocker":
            plan["tactics"] = ["单人先试召唤物接手。核对实际落点和阻挡，留意重召或献祭后漏掉的敌人。"]
        if strategy in ("compact", "reserve_finish", "intercept"):
            from .axis_compact import complete

            complete(plan, form, board, tasks)
            if strategy == "intercept":
                plan["tactics"] = ["按可召唤格与路线的重合选位。核实卡尔顿实际落点、接敌和下一次承伤。"]
        if "char_4229_aphris" in form.ids:
            from .axis_aphris import complete as fit_relays

            fit_relays(plan, form, board, tasks)
        plans.append(plan)
    from .axis_coverage import coverage

    return dict(
        format="arkskill.draft.v1",
        coverage=coverage(sid),
        stage=board.identity,
        map_key=board.map_key,
        notes=list(dict.fromkeys(board.notes)),
        slots=slots,
        initial_cost=opts["initialCost"],
        survey=survey,
        tasks=[
            dict(
                t.description(),
                motion="nominal"
                if t.key in board.nominal
                else "cursor"
                if t.key in board.projected
                else "distance"
                if t.path
                else "unknown",
            )
            for t in tasks
        ],
        groups=passage(tasks),
        reserve=[materialize(base, f, tasks, strategy="coverage") for f in reserve],
        plans=plans,
    )
