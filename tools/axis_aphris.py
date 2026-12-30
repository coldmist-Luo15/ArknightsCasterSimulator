"""谬因的折线路线与中继器手牌。用原生规则判合法性及转向，候选一律交回整局。"""

from copy import deepcopy
from dataclasses import dataclass
from math import ceil

from arkengine.aphris_relays import AphrisRelays
from arkengine.area_caster_skills import APHRIS
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_ranges import DIRECTION, skill_range_cells
from arkengine.natural_cost import NaturalCostClock
from tools.placement_prior import load_tables

from .axis_document import coord
from .axis_windows import first_charge


@dataclass(frozen=True)
class Beam:
    relays: tuple
    cells: tuple
    turns: int


def _stock(tables, card):
    ev = caster_prefab_evidence(
        tables,
        APHRIS,
        card["skill"],
        skill_level=card["skill_level"],
        module_id=card["module"],
        module_level=card["module_level"],
    )
    return AphrisRelays(tables, card, ev)


def _unit(p, direction, key=None):
    unit = dict(row=p[0], col=p[1], direction=direction)
    if key is not None:
        unit["relay"] = key
    return unit


def _legal(scene, station, reserved, model):
    """用战斗中的手牌检查空地，不猜测哪些特殊地块能放。"""
    host = _unit(station.site.at, station.site.direction)
    allowed = set()
    for r, row in enumerate(scene.level["mapData"]["map"]):
        for c in range(len(row)):
            token = _unit((r, c), "UP", "trial")
            trial = deepcopy(model)
            trial.deploy(0, token, scene, host, model.cost, reserved)
            if token["relay"] in trial.active:
                allowed.add((r, c))
    return allowed


def _beams(tables, scene, station, allies, stock, *, limit=None):
    """只在现有射线上延长或拐弯，保留原生判定中的顺向、回环和地图边界。"""
    site = station.site
    grid = scene.level["mapData"]["map"]
    start = _unit(site.at, site.direction)
    allowed = _legal(scene, station, set(allies), stock)
    peers = [_unit(p, d) for p, d in allies.items()]
    turns = stock.capacity + stock.extra
    if site.card["skill"] == 2:
        turns = stock.capacity
    if limit is not None:
        turns = min(turns, limit)

    def extend(chosen, offset, incoming):
        units = [_unit(p, d, str(i)) for i, (p, d) in enumerate(chosen)]
        area = skill_range_cells(
            tables,
            site.card,
            dict(
                rows=len(grid),
                cols=len(grid[0]),
                placement=start,
                relays=units,
                allied_turns=[*peers, *units],
            ),
        )
        cells = tuple(map(tuple, area["cells"]))
        if chosen:
            yield Beam(chosen, cells, area["dir_change_times"][-1])
        if len(chosen) >= turns:
            return
        for idx in range(offset + 1, len(cells)):
            pos = cells[idx]
            if pos not in allowed:
                continue
            delta = (pos[0] - cells[idx - 1][0], pos[1] - cells[idx - 1][1])
            for direction, step in DIRECTION.items():
                if step == (-delta[0], -delta[1]):
                    continue
                if step == delta and incoming == direction and site.card["skill"] == 2:
                    continue
                yield from extend((*chosen, (pos, direction)), idx, direction)

    yield from extend((), 0, site.direction)


def _coverage(tasks, start, until):
    by_cell = {}
    for i, t in enumerate(tasks):
        for pos, lo, hi in t.path:
            ticks = min(hi, until) - max(lo, start)
            if ticks > 0:
                by_cell.setdefault(pos, []).append((i, ticks))
    return by_cell


def _best(beam_options, tasks, start, until):
    """兼顾当轮必须处理的目标、同一折线经过的人数、停留时间和转折延迟。"""
    lookup = _coverage(tasks, start, until)
    required = {i for i, t in enumerate(tasks) if t.due and start < t.due <= until}
    urgent = {i for i in required if tasks[i].due <= start + 300}
    if not lookup:
        return None

    def rank(beam):
        exposure = {}
        for p in beam.cells:
            for i, ticks in lookup.get(p, ()):
                exposure[i] = exposure.get(i, 0) + ticks
        hits = exposure.keys()
        # 一次施法可以覆盖整条折线上的多只敌人；不把总覆盖当作实际伤害。
        value = sum(min(1, v / 90) * tasks[i].weight ** 0.5 for i, v in exposure.items())
        return (len(hits & urgent), len(hits & required), len(hits), value, -len(beam.relays), -beam.turns)

    winner = max(beam_options, key=rank, default=None)
    if not winner:
        return None
    value = rank(winner)
    if not value[2]:
        return None
    return value, winner


def _opening(station, at):
    card = station.site.card
    params = {v["key"]: v["value"] for v in card["skill_row"]["blackboard"]}
    charge = ceil(30 * params.get("charge_time", 0))
    interval = card["panel_attributes"]["baseAttackTime"] + params.get("base_attack_time", 0)
    count = int(params.get("attack@trigger_time", 0))
    active = ceil(30 * (interval * count if count else card["skill_row"]["duration"]))
    refill = ceil(30 * card["skill_row"]["spData"]["spCost"])
    return at + first_charge(station) + 1, charge, active, refill


def mapping_delay(tables, station, stock):
    """Earliest relay age which survives through the AUTO spell, without squad SP bonuses."""
    from arkengine.caster_start import resolve_cast_start
    from arkengine.skill_recovery import READY_EPSILON, deploy_skill

    card = station.site.card
    gauge, _ = deploy_skill(tables, card, 0)
    state = gauge.state
    remaining = state.cost - state.points
    if remaining <= 0:
        ticks = 0
    else:
        ticks = (remaining * state.timer.period - READY_EPSILON) // gauge.step + 1
    direction = station.site.direction
    ev = caster_prefab_evidence(
        tables,
        APHRIS,
        1,
        skill_level=card["skill_level"],
        module_id=card["module"],
        module_level=card["module_level"],
    )
    gate = resolve_cast_start(
        tables,
        ev,
        frame=ticks,
        phase="before_coroutines",
        trigger="AUTO",
        sp=state.cost,
        direction=direction,
        facing="Back" if direction == "UP" else "Front",
        owner_state="idle",
    )
    # DECK processes timeouts first. A tie at the activation frame loses the token.
    return max(1, gate["spell_frame"] - stock.duration + 1)


def _mapping_value(tasks, card, stock, first, spell):
    """Compare permanent paths by each enemy's HP budget before and after the actual opening."""
    from .axis_openers import first_cluster

    cluster = first_cluster(tasks)
    panel = card["panel_attributes"]
    bonus = next(v["value"] for v in card["skill_row"]["blackboard"] if v["key"] == "atk")
    period = 30 * panel["baseAttackTime"] * 100 / panel["attackSpeed"]
    table = {}
    for i, task in enumerate(tasks):
        amount = panel["atk"] * max(0.05, 1 - task.res / 100) / (period * max(1, task.total_hp))
        for pos, lo, hi in task.path:
            normal = max(0, min(hi, spell) - max(first, lo))
            powered = max(0, hi - max(lo, first, spell))
            if not (normal or powered):
                continue
            piece = amount * ((normal + powered) * (1 + stock.atk_bonus) + powered * bonus)
            row = table.setdefault(pos, {})
            row[i] = row.get(i, 0) + piece

    def rank(beam):
        shares = {}
        for pos in beam.cells:
            for i, value in table.get(pos, {}).items():
                shares[i] = min(1, shares.get(i, 0) + value)
        cover = [shares.get(i, 0) for i in cluster]
        return (min(cover, default=0), sum(cover), sum(shares.values()), len(shares), -beam.turns)

    return rank


def mapping_start(board, tasks, bank, *, allies=None):
    from .axis_draft import Formation, contact, deployment_frame
    from .axis_openers import first_exposure

    options = board.level["options"]
    tables = load_tables("V079")
    timer = NaturalCostClock(options["costIncreaseTime"], tables.fixed_timestep())
    sample = bank[0]
    stock = _stock(tables, sample.site.card)
    if max(sample.site.cost, stock.cost) > options["maxCost"]:
        return
    at = deployment_frame(timer, options["initialCost"], sample.site.cost)
    age = mapping_delay(tables, sample, stock)
    first = max(at + age, timer.credit_frame(sample.site.cost + stock.cost - options["initialCost"]) + 1)
    spell = at + age + stock.duration - 1
    rank = _mapping_value(tasks, sample.site.card, stock, first, spell)
    candidates = []
    for s in bank:
        beam = max(_beams(tables, board.scene, s, allies or {}, stock), key=rank, default=None)
        if not beam:
            continue
        opening, fraction, later, count, turns = rank(beam)
        if not count:
            continue
        exposed, _ = first_exposure(s, at, spell)
        safety = 1 / (1 + exposed / 90)
        value = (opening * safety, fraction * safety, later * safety, count, -s.exposed, turns, s.prior)
        candidates.append((value, s))
    if not candidates:
        return
    _, station = max(candidates, key=lambda row: row[0])
    vec = contact(station, at, tasks)
    return Formation(((station, at, vec),), station.site.cost, station.site.slots, 0.0, vec)


def relay_projection(board, tasks, station):
    """One legal opening route for a host with no straight-line contacts.

    Keep its timing and cells together. Never treat the union of mutually
    exclusive paths as a single attack or assign contacts before paying DP.
    """
    from .axis_draft import deployment_frame

    t = load_tables("V079")
    opts = board.level["options"]
    stock = _stock(t, station.site.card)
    if max(station.site.cost, stock.cost) > opts["maxCost"]:
        return
    timer = NaturalCostClock(opts["costIncreaseTime"], t.fixed_timestep())
    at = deployment_frame(timer, opts["initialCost"], station.site.cost)
    first = max(at + 1, timer.credit_frame(station.site.cost + stock.cost - opts["initialCost"]) + 1)
    end = max((task.due or 0 for task in tasks), default=0)
    beams = list(_beams(t, board.scene, station, {}, stock))
    if not beams:
        return
    if station.pick["skill"] == 1:
        age = mapping_delay(t, station, stock)
        first = max(first, at + age)
        rank = _mapping_value(tasks, station.site.card, stock, first, at + age + stock.duration - 1)
        beam = max(beams, key=rank)
    else:
        ready, charge, active, refill = _opening(station, at)
        if station.pick["skill"] == 2:
            best = _best(beams, tasks, max(first, ready), first + stock.duration)
        else:
            first = max(first, ready + charge)
            best = _best(beams, tasks, first, min(end, first + active + refill))
        if not best:
            return
        _, beam = best
    return first, beam.cells


def relay_solo(board, tasks, banks, required, slots, *, allies=None):
    """直线覆盖很差的安全格也能通过折线接敌；给最佳折线一次独立的开局机会。"""
    from .axis_draft import Formation, contact, deployment_frame

    if required - {APHRIS}:
        return None
    tables = load_tables("V079")
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], tables.fixed_timestep())
    options = []
    for bank in banks:
        sample = bank[0]
        if (
            sample.uid != APHRIS
            or sample.site.slots > slots
            or sample.site.cost > opts["maxCost"]
            or sample.pick["skill"] not in (1, 2, 3)
        ):
            continue
        stock = _stock(tables, sample.site.card)
        at = deployment_frame(timer, opts["initialCost"], sample.site.cost)
        ready, charge, active, refill = _opening(sample, at)
        if sample.pick["skill"] == 1:
            selected = mapping_start(board, tasks, bank, allies=allies)
            if not selected:
                continue
            bank = (selected.members[0][0],)
            # Compare S1 over the first token cycle. The final route is selected over all waves below.
            ready = max(
                at + mapping_delay(tables, sample, stock),
                timer.credit_frame(sample.site.cost + stock.cost - opts["initialCost"]) + 1,
            )
            active, refill = stock.duration, stock.cooldown
        for s in bank:
            beams = _beams(tables, board.scene, s, allies or {}, stock)
            best = _best(beams, tasks, ready + charge, ready + charge + active + refill)
            if not best:
                continue
            key, _ = best
            options.append((key, -s.exposed, s.prior, s, at))
    if not options:
        return None
    _, _, _, station, at = max(options, key=lambda x: x[:3])
    vec = contact(station, at, tasks)
    return Formation(((station, at, vec),), station.site.cost, station.site.slots, 0.0, vec)


def _sp_order(uid, at, start, gates, delay):
    return dict(
        operator_id=uid,
        frame=at + delay - 1,
        when=dict(start=start, delay=delay, all=[dict(t) for t in gates]),
    )


def _describe(beam):
    arrows = {"DOWN": "下", "UP": "上", "LEFT": "左", "RIGHT": "右"}
    return " → ".join(coord(*p) + "朝" + arrows[d] for p, d in beam.relays)


def complete(plan, form, board, tasks):
    """同一个观察信号发出一组操作。技能真正就绪才开，同时安排挂载后的按序重铺。"""
    owner = next(((i, s, f) for i, (s, f, _) in enumerate(form.members) if s.uid == APHRIS), None)
    if not owner:
        return
    index, s, deploy = owner
    if s.pick["skill"] not in (1, 2, 3):
        return
    tables = load_tables("V079")
    stock = _stock(tables, s.site.card)
    opts = board.level["options"]
    timer = NaturalCostClock(opts["costIncreaseTime"], tables.fixed_timestep())
    others = {a.site.at: a.site.direction for a, _, _ in form.members if a.uid != APHRIS}
    beams = list(_beams(tables, board.scene, s, others, stock))
    if not beams:
        return
    person = plan["people"][index]
    notes = []
    actor = form.members[-1][0].uid
    owner_ready, charge, active, refill = _opening(s, deploy)
    end = max((t.due or 0 for t in tasks), default=0)
    issued = []
    cost = 0
    if s.pick["skill"] == 1:
        if stock.cost > opts["maxCost"]:
            return
        age = mapping_delay(tables, s, stock)
        first = max(
            form.members[-1][1] + 1,
            deploy + age,
            timer.credit_frame(form.cost + stock.cost - opts["initialCost"]) + 1,
        )
        rank = _mapping_value(tasks, s.site.card, stock, first, deploy + age + stock.duration - 1)
        beam = max(beams, key=rank)
        if not rank(beam)[3]:
            return
        point, facing = beam.relays[0]
        gates = [dict(type="deployed", actor=APHRIS), dict(type="dp", value=stock.cost)]
        if age > 1:
            gates.append(dict(type="deployed_frames", actor=APHRIS, value=age - 1))
        if actor != APHRIS:
            gates.append(dict(type="deployed_once", actor=actor))
        issued.append(
            dict(
                kind="relay_deploy", **_unit(point, facing, "line1"), **_sp_order(APHRIS, first, 0, gates, 1)
            )
        )
        cost = stock.cost
        notes.append(
            f"谬因 S1 本次部署至少 {age} 帧后在 {_describe(beam)} 放中继器，"
            "兼顾首波与后段。按正常回技保留原器，遇眩晕需复核到期与生效顺序。"
        )
    elif s.pick["skill"] == 2:
        # S2 引导按队友与中继器的实际朝向转折，普通中继器不享受弹药形态的上限提升。
        if stock.cost > opts["maxCost"]:
            return
        first = max(
            form.members[-1][1] + 1, timer.credit_frame(form.cost + stock.cost - opts["initialCost"]) + 1
        )
        if first >= end:
            return
        best = _best(beams, tasks, max(first, owner_ready), first + stock.duration)
        if not best:
            return
        _, beam = best
        point, facing = beam.relays[0]
        gates = [dict(type="deployed", actor=APHRIS), dict(type="dp", value=stock.cost)]
        if actor != APHRIS:
            gates.append(dict(type="deployed_once", actor=actor))
        for n, at in enumerate(range(first, ceil(end), stock.duration + stock.cooldown + 1)):
            issued.append(
                dict(
                    kind="relay_deploy",
                    **_unit(point, facing, f"line{n + 1}"),
                    **_sp_order(APHRIS, at, at - 1, gates, 1),
                )
            )
            cost += stock.cost
        notes.append(f"谬因 S2 先在 {_describe(beam)} 布线，按持续与回收冷却重铺。开技后同时核对队友方向。")
    else:
        # 同一组的开技、中继器均在帧末观察。开技延迟一帧，其他手等待挂载清场及下一帧出卡。
        # 首轮可把部分回费与蓄力重叠。此处不预支其他干员的费用，副手未落地时宁可等。
        intents = []
        ready = owner_ready
        previous = []
        # 轮次上限来自最后到门时间。真实退态以弹药和现场技力为准。
        for n in range(ceil(end / max(1, charge + active + refill))):
            start = max(form.members[-1][1], ready - 1)
            if start + charge >= end:
                break
            # 弹药在没有目标时不消耗。第二轮的最早回转可能远早于实收，
            # 后续折线须覆盖到末波，不能只为早已走掉的敌人排路。
            horizon = end if n else min(end, start + 1 + charge + active + refill)
            best = _best(beams, tasks, start + charge, horizon)
            if not best:
                break
            _, beam = best
            total = len(beam.relays) * stock.cost
            reserve = total
            if not n:
                while reserve > stock.cost and timer.credit_frame(total - reserve + 1) + 4 < charge:
                    reserve -= 1
            if reserve > opts["maxCost"]:
                break
            at = max(start + 1, timer.credit_frame(form.cost + cost + reserve - opts["initialCost"]) + 1)
            if at + charge >= end:
                break
            gates = [dict(type="sp_ready", actor=APHRIS), dict(type="dp", value=reserve)]
            if not board.scene.recal:
                gates.append(dict(type="not_stunned", actor=APHRIS))
            if actor != APHRIS:
                gates.append(dict(type="deployed_once", actor=actor))
            if previous:
                # 上轮推迟至本轮时，整组放弃。避免两次开技和两批中继器共用一次技力。
                cutoff = start - max(a["when"]["delay"] for a in previous) - 1
                if cutoff < previous[0]["frame"] - 1:
                    break
                for action in previous:
                    action["when"]["end"] = cutoff
            group_start = len(issued)
            issued.append(dict(kind="skill", **_sp_order(APHRIS, at, start, gates, 1)))
            delay = 3
            for j, (point, facing) in enumerate(beam.relays, 1):
                missing = j * stock.cost - reserve
                delay = max(delay + 1, timer.credit_frame(missing) + 2 if missing > 0 else 0)
                issued.append(
                    dict(
                        kind="relay_deploy",
                        **_unit(point, facing, f"beam{n + 1}_{j}"),
                        **_sp_order(APHRIS, at, start, gates, delay),
                    )
                )
            previous = issued[group_start:]
            cost += total
            note = (
                f"第 {n + 1} 轮从 F{start} 等技力和至少 {reserve} 费。开技回收旧器后，"
                f"按 {_describe(beam)} 重铺，预算 {total} 费。"
            )
            intents.append(
                dict(
                    at_est=at,
                    ready_est=ready,
                    duration=active,
                    timing_note=note,
                    beam_est=[coord(*p) for p in beam.cells],
                )
            )
            ready = at + charge + active + refill
        if not issued:
            return
        plan["request"]["actions"] = [
            a for a in plan["request"]["actions"] if a["operator_id"] != APHRIS or a["kind"] != "skill"
        ]
        person["intents"] = intents
        notes.append("弹尽时整组撤回。能否赶上下一轮以实际退态、回费和技力为准。")
    plan["cost"] += cost
    plan.setdefault("tactics", []).extend(notes)
    plan["request"]["actions"].extend(issued)
    plan["request"]["actions"].sort(key=lambda a: a["frame"])


def _threat_before_death(rows, tasks, begin, end):
    """Trace a fatal area hit back to its shooter. Its chosen holder need not be the casualty."""
    deadlines = {}
    for row in rows:
        if not row.get("first_leak"):
            continue
        field = row.get("field", {})
        losses = {
            (d["actor"], d["frame"])
            for d in field.get("departures", ())
            if d["actor"] != APHRIS and d["kind"] == "operator_defeated" and begin < d["frame"] < end
        }
        for chain in field.get("attacks", ()):
            for release in chain.get("releases", ()):
                blast = release.get("blast") or {}
                if not any((uid, blast.get("frame")) in losses for uid in blast.get("targets", ())):
                    continue
                source = chain["source"]
                deadlines[source] = min(deadlines.get(source, end), release["frame"])
    if not deadlines:
        return {}
    before = {}
    for task in tasks:
        if task.key not in deadlines:
            continue
        for p, lo, hi in task.path:
            ticks = min(hi, deadlines[task.key]) - max(lo, begin)
            if ticks > 0:
                before[p] = before.get(p, 0) + ticks
    return before


def _defense_score(beam, early, all_paths):
    # A loop in the beam does not add time on the same tile.
    cells = set(beam.cells)
    danger = sum(early.get(p, 0) for p in cells)
    tracked = {}
    for p in cells:
        for i, ticks in all_paths.get(p, ()):
            tracked[i] = tracked.get(i, 0) + ticks
    return round(danger), sum(min(200, v) for v in tracked.values()), len(tracked), -len(beam.relays)


def _generation(action, n):
    """Each additional host turn is tied to an already successful deployment."""
    gates = action.get("when", {}).get("all", ())
    return [t.get("value") for t in gates if t["type"] == "deployment_is" and t.get("actor") == APHRIS] == [n]


def _same_target(test, actions, indices, order):
    if test.get("type") != "enemy_hp" or test.get("value") != 100:
        return False
    return any(
        _generation(order, n) and test in actions[idx].get("when", {}).get("all", ())
        for n, idx in enumerate(indices[1:], 2)
    )


def _last_death(row, indices, cooldown):
    leak = row.get("first_leak")
    if not leak:
        return
    field = row.get("field", {})
    losses = sorted(
        d["frame"]
        for d in field.get("departures", ())
        if d["actor"] == APHRIS and d["kind"] == "operator_defeated"
    )
    if len(losses) != len(indices) or losses[-1] + cooldown >= leak["frame"]:
        return
    if len(indices) > 1:
        receipts = {o["index"]: o["frame"] for o in field.get("orders", ()) if o.get("receipt") == "已执行"}
        for i, idx in enumerate(indices):
            if idx not in receipts or not (losses[i - 1] if i else -1) < receipts[idx] <= losses[i]:
                return
    return losses[-1], leak, field.get("escape_path", {})


def _observed_goals(tasks, losses):
    """Keep only a previously observed escape, without leaking that route into runtime inputs."""
    from dataclasses import replace

    known = {}
    for _, leak, route in sorted(losses, key=lambda v: v[1]["frame"]):
        if route.get("target") == leak["instance"] and route.get("spans"):
            known.setdefault(leak["instance"], tuple((tuple(p), lo, hi) for p, lo, hi in route["spans"]))
    return [replace(t, path=known[t.key]) if t.key in known else t for t in tasks]


def _fixed_peers(deps, squad):
    """A conditional replacement on the same tile retains the allied turn in the ray."""
    peers = {p["operator_id"]: [] for p in squad if p["operator_id"] != APHRIS}
    for a in deps:
        uid = a["operator_id"]
        if uid == APHRIS:
            continue
        if uid not in peers:
            return False
        peers[uid].append(a)
    for uid, turns in peers.items():
        if len(turns) == 1:
            continue
        if len(turns) != 2:
            return False
        first, other = turns
        if any(first[k] != other[k] for k in ("row", "col", "direction")):
            return False
        if other.get("when", {}).get("all") != [
            dict(type="deployable", actor=uid, row=first["row"], col=first["col"]),
            dict(type="deployment_is", actor=uid, value=1),
        ]:
            return False
    return True


def relay_returns(batch, context):
    """After a real death, compare returning to the old ray and moving to the missed lane."""
    from arkengine.deployment import redeploy_frames
    from arkengine.fixed import ONE
    from arkengine.volley_damage import _raw_f32

    from .axis_openers import first_exposure

    q = batch["request"]
    actions = q["actions"]
    board, tasks = context["board"], context["tasks"]
    if board.scene.recal:
        return []
    deps = [a for a in actions if a.get("kind", "deploy") == "deploy"]
    host = [a for a in actions if a.get("operator_id") == APHRIS]
    indices = [
        i
        for i, a in enumerate(actions)
        if a.get("operator_id") == APHRIS and a.get("kind", "deploy") == "deploy"
    ]
    n = len(indices)
    if not n or not _fixed_peers(deps, q["squad"]) or not any(a.get("kind") == "relay_deploy" for a in host):
        return []
    if any(not _generation(actions[j], k) for k, j in enumerate(indices[1:], 1)):
        return []
    allowed = {"sp_ready", "not_stunned", "deployed_once", "dp"}
    if n > 1:
        allowed.add("deployment_is")
    # Preserve a user's manual or independently triggered card sequence.
    for a in host:
        if a.get("kind", "deploy") == "deploy":
            continue
        rule = a.get("when", {})
        if (
            a["kind"] not in ("skill", "relay_deploy")
            or rule.get("fallback", "skip") != "skip"
            or not any(t["type"] == "sp_ready" and t["actor"] == APHRIS for t in rule.get("all", ()))
            or any(t["type"] not in allowed and not _same_target(t, actions, indices, a) for t in rule["all"])
            or n > 1
            and not any(_generation(a, k) for k in range(1, n + 1))
        ):
            return []
    bank = next(
        (
            b
            for b in context["banks"]
            if b and b[0].uid == APHRIS and b[0].pick["skill"] == 3 and b[0].pick in q["squad"]
        ),
        None,
    )
    if not bank:
        return []
    tables = load_tables("V079")
    card = bank[0].site.card
    cooldown = redeploy_frames(
        _raw_f32(card["panel_attributes"]["respawnTime"]), int(tables.fixed_timestep() * ONE)
    )
    losses = [loss for r in batch["runs"] if (loss := _last_death(r, indices, cooldown))]
    if not losses:
        return []
    at = min(f for f, _, _ in losses) + cooldown + 1
    cutoff = min(leak["frame"] for _, leak, _ in losses)
    goals = {leak["instance"] for _, leak, _ in losses}
    if n > 1:
        tasks = _observed_goals(tasks, losses)
    urgent = [t for t in tasks if t.key in goals]
    if not urgent:
        return []
    stock = _stock(tables, card)
    previous = actions[indices[-1]]
    peers = {(a["row"], a["col"]): a["direction"] for a in deps if a["operator_id"] != APHRIS}
    until = max(t.due or 0 for t in tasks)
    ready, charge, _, _ = _opening(bank[0], at)
    if ready + charge >= cutoff:
        return []
    danger = _threat_before_death(batch["runs"], tasks, ready + charge, cutoff)
    paths = _coverage(tasks, ready + charge, until)
    # A deployed replacement also changes aggro. Let the original team finish
    # if it can do so before the last viable handoff on the observed route.
    after = at
    if n > 1 and len(goals) == 1:
        from .axis_compare import clean, settled

        target = next(iter(goals))
        observed = [
            r["killed_at"][target]
            for r in batch["runs"]
            if target in (r.get("killed_at") or {}) and settled(r) and clean(r)
        ]
        if observed:
            after = max(at, max(observed) + 2)
    late_start = ready + charge + (after - at)
    delayed = []
    protect = []
    candidates = []
    for s in bank:
        if s.site.at in peers:
            continue
        choices = list(_beams(tables, board.scene, s, peers, stock))
        if after > at and late_start < cutoff:
            late = _best(choices, urgent, late_start, cutoff)
            if late and len(late[1].relays) * stock.cost <= board.level["options"]["maxCost"]:
                hazard, _ = first_exposure(s, after, cutoff)
                delayed.append((late[0], -hazard, s, late[1]))
        if danger and choices:
            safety, _ = first_exposure(s, at, cutoff)
            guarded = max(choices, key=lambda beam: _defense_score(beam, danger, paths))
            score = _defense_score(guarded, danger, paths)
            if score[0] and len(guarded.relays) * stock.cost <= board.level["options"]["maxCost"]:
                protect.append((score, -safety, s, guarded))
        # A late return must first catch the actual leak. Earlier waves may
        # already have spawned and cleared long before the route projection.
        best = _best(choices, urgent if n > 1 else tasks, ready + charge, cutoff if n > 1 else until)
        if not best:
            continue
        key, beam = best
        if len(beam.relays) * stock.cost > board.level["options"]["maxCost"]:
            continue
        exposure, _ = first_exposure(s, at, cutoff)
        hits = sum(
            any(p in beam.cells and min(lim, cutoff) > max(begin, ready + charge) for p, begin, lim in t.path)
            for t in urgent
        )
        same = s.site.at == (previous["row"], previous["col"]) and s.site.direction == previous["direction"]
        candidates.append((hits, key, -exposure, same, s, beam))
    if not candidates:
        return []
    proposals = []
    used = set()
    variants = []
    if delayed:
        variants.append(("pending", *max(delayed, key=lambda v: v[:2])[-2:]))
    if protect:
        variants.append(("protect", *max(protect, key=lambda v: v[:2])[-2:]))
        variants.append(("protect_safe", *max(protect, key=lambda v: (v[0][0], v[1], v[0][1:]))[-2:]))
    for label, rank in (
        ("cover", lambda v: v[:3]),
        ("safe", lambda v: (v[0], v[2], v[1])),
        ("original", lambda v: (v[3], v[0], v[1])),
    ):
        variants.append((label, *max(candidates, key=rank)[-2:]))
    for label, s, beam in variants:
        planned = after if label == "pending" else at
        identity = s.ident, beam.relays, planned
        if identity in used:
            continue
        used.add(identity)
        changed = deepcopy(q)
        for a in changed["actions"]:
            if n == 1 and a["operator_id"] == APHRIS and a.get("kind") in ("skill", "relay_deploy"):
                a["when"]["all"].append(dict(type="deployment_is", actor=APHRIS, value=1))
        deploy = dict(previous, **_unit(s.site.at, s.site.direction), frame=planned)
        cast_at = ready + planned - at
        deploy["when"] = dict(
            start=planned - 1 if label == "pending" else 0,
            delay=1,
            all=[
                dict(type="deployment_is", actor=APHRIS, value=n),
                dict(type="deployable", actor=APHRIS, row=deploy["row"], col=deploy["col"]),
            ],
        )
        if n > 1 and len(goals) == 1:
            # Require the original target to still be on the field.
            deploy["when"]["all"].append(dict(type="enemy_hp", target=next(iter(goals)), value=100))
        gates = [
            dict(type="deployment_is", actor=APHRIS, value=n + 1),
            dict(type="sp_ready", actor=APHRIS),
            dict(type="not_stunned", actor=APHRIS),
            dict(type="dp", value=len(beam.relays) * stock.cost),
        ]
        if label == "pending":
            # Basic attacks can finish the job while the second SP gauge fills.
            gates.append(dict(type="enemy_hp", target=target, value=100))
        orders = changed["actions"]
        orders.extend((deploy, dict(kind="skill", **_sp_order(APHRIS, cast_at, 0, gates, 1))))
        occupied = {a.get("relay") for a in orders}
        for i, (p, face) in enumerate(beam.relays, 1):
            key = f"return_{i}" if n == 1 else f"return{n + 1}_{i}"
            while key in occupied:
                key += "_"
            orders.append(
                dict(
                    kind="relay_deploy", **_unit(p, face, key), **_sp_order(APHRIS, cast_at, 0, gates, 3 + i)
                )
            )
        orders.sort(key=lambda a: a["frame"])
        price = s.site.cost * (2 + min(2, n)) // 2
        why = (
            f"谬因倒下后约 F{at} 可再部署。等 {price} 费与空位落 {coord(*s.site.at)}，"
            f"再等技力与 {len(beam.relays) * stock.cost} 费，按 {_describe(beam)} 重铺。复核首漏与尾波。"
        )
        if n > 1:
            why += f"只接第 {n} 次阵亡之后的缺口。"
            if len(goals) == 1:
                why += f"等 {next(iter(goals))} 仍在场才上，已退场则保留费用。"
        if label == "pending":
            why += f"其他满命局最晚 F{planned - 2} 击杀，F{planned - 1} 才检查是否仍需接手。"
        if label.startswith("protect"):
            why += "优先截击曾以溅射击倒队友的敌人，须在其离手前接敌。"
        proposals.append(("return_relay_" + label, changed, why))
    return proposals
