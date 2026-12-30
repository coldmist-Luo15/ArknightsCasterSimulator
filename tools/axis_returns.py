"""从实际退场、下一批出生和首个失守格安排第二轮部署。"""

from copy import deepcopy
from dataclasses import dataclass
from math import ceil

from arkengine.caster_catalog import MORPHEUS
from arkengine.deployment import redeploy_frames
from arkengine.fixed import ONE
from arkengine.natural_cost import NaturalCostClock
from arkengine.volley_damage import _raw_f32
from tools.axis_document import coord
from tools.placement_prior import load_tables

from .axis_draft import Station, contact
from .axis_openers import first_exposure
from .axis_reinforce import _deficits, vacant_frame
from .axis_search_log import DIRECTIONS
from .axis_survival import _collateral
from .axis_tactics import _can_move, _changeable
from .axis_windows import first_charge


@dataclass
class Funds:
    """只推自然回费。抵达上限就停表，保留周期内的小数余量。"""

    clock: NaturalCostClock
    cap: int
    dp: int
    frame: int = 0

    def earliest(self, price):
        # 观察到可部署后，最早下一帧输入。
        wait = self.clock.credit_frame(price - self.dp) if price > self.dp else 0
        return self.frame + wait + 1

    def spend(self, frame, price):
        ticks = frame - self.frame
        if ticks < 0:
            raise ValueError("部署费用须按执行帧记账")
        if self.dp < self.cap:
            steps = min(ticks, self.clock.credit_frame(self.cap - self.dp))
            self.dp = min(self.cap, self.dp + self.clock.advance_ticks(steps))
        self.dp = max(0, self.dp - price)
        self.frame = frame


def _funds(batch, banks, opts, tick, *, skip=()):
    q = batch["request"]
    settings = q.get("clock", {})
    costs = {
        i: banks[a["operator_id"]][0].site.cost
        for i, a in enumerate(q["actions"])
        if i not in skip and a.get("kind", "deploy") == "deploy"
    }
    for row in batch["runs"]:
        accepted = {
            v["index"]: v["frame"]
            for v in row.get("field", {}).get("orders", ())
            if v.get("receipt") == "已执行" and v["index"] in costs
        }
        if set(accepted) != set(costs):
            continue
        timer = NaturalCostClock(
            opts["costIncreaseTime"],
            tick,
            settings.get("cost_model", "native_q32"),
            settings.get("first_cost_frame"),
        )
        budget = Funds(timer, opts["maxCost"], opts["initialCost"])
        times = {}
        for i in sorted(accepted, key=accepted.get):
            uid = q["actions"][i]["operator_id"]
            count = times.get(uid, 0)
            budget.spend(accepted[i], costs[i] * (2 + min(2, count)) // 2)
            times[uid] = count + 1
        yield budget


@dataclass(frozen=True)
class Return:
    station: Station
    at: int
    price: int
    death: int
    charge: int | None
    contact_at: int
    blast_count: int
    gains: tuple


def _reserve(batch, banks, step, *, skip=(), tail=False, skill_rule=_changeable):
    """只外推确实成功部署过、随后被击倒的成员。手排多次进退和自定义操作保留。"""
    actions = batch["request"]["actions"]
    losses = [r for r in batch["runs"] if r.get("first_leak")]
    for i, a in enumerate(actions):
        uid = a.get("operator_id")
        if i in skip or a.get("kind", "deploy") != "deploy" or uid not in banks or not _can_move(a):
            continue
        if any(
            v.get("operator_id") == uid and (v.get("kind") != "skill" or not skill_rule(v, uid))
            for j, v in enumerate(actions)
            if j != i and j not in skip
        ):
            continue
        site = banks[uid][0].site
        panel = site.card["panel_attributes"]
        cd = redeploy_frames(_raw_f32(panel["respawnTime"]), step)
        deaths = []
        for r in losses:
            field = r.get("field", {})
            entry = next(
                (
                    o["frame"]
                    for o in field.get("orders", ())
                    if o["index"] == i and o.get("receipt") == "已执行"
                ),
                None,
            )
            if entry is None:
                continue
            end = r["leaks"][-1]["frame"] if tail else r["first_leak"]["frame"]
            deaths.extend(
                d["frame"]
                for d in field.get("departures", ())
                if d["actor"] == uid
                and d["kind"] == "operator_defeated"
                and entry < d["frame"]
                and d["frame"] + cd + 1 < end
                and not any(
                    o["frame"] <= d["frame"]
                    and o["index"] in skip
                    and actions[o["index"]]["operator_id"] == uid
                    and actions[o["index"]].get("kind") == "deploy"
                    for o in field["orders"]
                    if o.get("receipt") == "已执行"
                )
            )
        if not deaths:
            continue
        skill = site.card.get("skill_row")
        sp = (skill or {}).get("spData", {})
        charge = None
        if (
            skill
            and skill["skillType"] == "MANUAL"
            and sp.get("spType") == "INCREASE_WITH_TIME"
            and sp.get("increment", 0) > 0
        ):
            charge = first_charge(banks[uid][0], returning=True)
        death = max(deaths)
        yield uid, death, death + cd + 1, site.cost * 3 // 2, charge


def _rank(station, at, charge, rows, tasks, first, needed, missing, target_at, until):
    starts = [max(at, ceil(lo)) for j in first for _, lo, hi in station.spans[j] if hi > at and lo < until]
    if not starts:
        return
    cover = contact(station, at, tasks)
    if not any(cover[j] for j in first):
        return
    # 将可分摊的出手额度封顶在实测的失守缺口。首漏之外仍要顾到后续波次。
    saved = sum(min(missing[j], cover[j]) * count for j, count in first.items())
    adjacent = sum(min(missing[j], cover[j]) for j in needed)
    later = sum(min(missing[j], cover[j]) for j in missing if j not in needed)
    start = min(starts)
    defend = min(until, max(start, target_at, at + (charge or 0)))
    splash = _collateral(station, rows, at, defend)
    exposure = first_exposure(station, at, defend)[0]
    # 不把旧弹着当作新局的伤害，先比较能否在首轮输出前避开持续炮火。
    rank = (saved > 0, -splash, -exposure, saved, adjacent, later, station.prior)
    return rank, start, splash, cover


def _choose(batch, context, *, anchor, prefer_core):
    q, rows, tasks = batch["request"], batch["runs"], context["tasks"]
    first, needed = _deficits(tasks, rows)
    if not first:
        return []
    banks = {b[0].uid: b for b in context["banks"] if b and b[0].pick in q["squad"]}
    if not banks or set(banks) != {p["operator_id"] for p in q["squad"]}:
        return []
    deployments = [a for a in q["actions"] if a.get("kind", "deploy") == "deploy"]
    if len(deployments) != len(banks) or any(
        a.get("kind", "deploy") not in ("deploy", "skill") for a in q["actions"]
    ):
        return []
    opts = context["board"].level["options"]
    tick = load_tables("V079").fixed_timestep()
    reserve = list(_reserve(batch, banks, int(tick * ONE)))
    if not reserve:
        return []
    until = min(r["first_leak"]["frame"] for r in rows if r.get("first_leak"))
    born = min(
        (r.get("born_at", {}).get(r["first_leak"]["instance"], until) for r in rows if r.get("first_leak")),
        default=until,
    )
    target_at = born if anchor == "spawn" else max(born, (born + until) // 2) if anchor == "middle" else 0
    missing = {
        i: needed.get(i, 1)
        for i, t in enumerate(tasks)
        if i in needed or (t.due > born and any(t.key not in r.get("killed_at", {}) for r in rows))
    }
    deployed = {a["operator_id"]: (a["row"], a["col"]) for a in deployments}
    taken = set()
    funds = list(_funds(batch, banks, opts, tick))
    if not funds:
        return []
    result = []
    while reserve and len(result) < 3:
        pool = []
        for uid, death, ready, price, charge in reserve:
            if price > opts["maxCost"]:
                continue
            min_frame = max(
                ready,
                target_at - (charge or 0),
                max(budget.earliest(price) for budget in funds),
            )
            if min_frame >= until:
                continue
            for station in banks[uid]:
                cell = station.site.at
                if cell in taken or any(cell == tile and other != uid for other, tile in deployed.items()):
                    continue
                at = vacant_frame(rows, cell, min_frame)
                if at >= until:
                    continue
                choice = _rank(station, at, charge, rows, tasks, first, needed, missing, target_at, until)
                if choice is None:
                    continue
                rank, start, splash, cover = choice
                pool.append(
                    (
                        (prefer_core and uid == MORPHEUS, *rank, -price),
                        Return(station, at, price, death, charge, start, splash, cover),
                    )
                )
        if not pool:
            break
        _, best = max(pool, key=lambda pair: pair[0])
        result.append(best)
        taken.add(best.station.site.at)
        for budget in funds:
            budget.spend(best.at, best.price)
        reserve = [e for e in reserve if e[0] != best.station.uid]
        missing = {i: max(0, v - best.gains[i]) for i, v in missing.items()}
    return result


def _commands(batch, members, *, cast, immediate=False):
    q = deepcopy(batch["request"])
    notes = []
    for member in members:
        s = member.station
        uid = s.uid
        row, col = s.site.at
        tests = [dict(type="deployable", actor=uid, row=row, col=col), dict(type="deployed_once", actor=uid)]
        at = member.at
        q["actions"].append(
            dict(
                kind="deploy",
                operator_id=uid,
                frame=at,
                row=row,
                col=col,
                direction=s.site.direction,
                when=dict(start=at - 1, delay=1, all=tests),
            )
        )
        note = (
            f"{s.site.card['name']}原局 F{member.death} 阵亡，F{at} 起等再部署 {member.price} 费与空位，"
            f"{coord(row, col)} 朝{DIRECTIONS[s.site.direction]}，"
            f"预计 F{member.contact_at} 接敌，旧弹着在准备期可能波及 {member.blast_count} 次。"
        )
        if cast and member.charge is not None:
            start = at if immediate else max(at, member.contact_at)
            tests = [dict(type="deployments", actor=uid, value=2), dict(type="sp_ready", actor=uid)]
            q["actions"].append(
                dict(kind="skill", operator_id=uid, frame=start, when=dict(start=start, delay=0, all=tests))
            )
            note += f"第二次真正落地后，F{start} 起见技力即开。"
        notes.append(note)
    q["actions"].sort(key=lambda a: a["frame"])
    return q, "".join(notes) + "逐局核对前段、转火、第二轮实收与后续接力。"


def _repeating_order(action, uid):
    """可直接续上的自动轮转。自定义条件、手排和只放一次的技能交回原策略。"""
    rule = action.get("when", {})
    tests = rule.get("all")
    ready = dict(type="sp_ready", actor=uid)
    return (
        action.get("phase", "after_tick") == "after_tick"
        and set(rule) == {"start", "delay", "all"}
        and rule["delay"] == 0
        and tests in ([ready], [ready, dict(type="not_stunned", actor=uid)])
    )


def _resume_companions(batch, context):
    """为被提前击倒的队友恢复原位与朝向，保留原有技能循环和所有中继。"""
    from arkengine.area_caster_skills import APHRIS

    q, board = batch["request"], context["board"]
    if board.scene.recal:
        return []
    banks = {b[0].uid: b for b in context["banks"] if b and b[0].uid != APHRIS and b[0].pick in q["squad"]}
    if not banks:
        return []
    step = int(load_tables("V079").fixed_timestep() * ONE)
    options = {}
    for row in batch["runs"]:
        if not row.get("first_leak"):
            continue
        case = dict(request=q, runs=[row])
        for uid, death, ready, price, charge in _reserve(case, banks, step, skill_rule=_repeating_order):
            end = row["first_leak"]["frame"] - (charge or 0) - 2
            if ready - 1 > end or price > board.level["options"]["maxCost"]:
                continue
            actions = q["actions"]
            first = next(
                a for a in actions if a.get("kind", "deploy") == "deploy" and a["operator_id"] == uid
            )
            if not first.get("when") or charge is None:
                continue
            used = {o["index"] for o in row["field"]["orders"] if o["receipt"] == "已执行"}
            if not any(
                i not in used
                and a.get("operator_id") == uid
                and a.get("kind") == "skill"
                and a["when"]["start"] <= end + charge
                for i, a in enumerate(actions)
            ):
                continue
            if uid in options and options[uid][0] <= ready:
                continue
            change = deepcopy(q)
            position = dict(row=first["row"], col=first["col"])
            tests = [
                dict(type="deployable", actor=uid, **position),
                dict(type="deployment_is", actor=uid, value=1),
            ]
            deploy = dict(first, frame=ready, when=dict(start=0, end=end, delay=1, all=tests))
            change["actions"].append(deploy)
            change["actions"].sort(key=lambda a: a["frame"])
            name = banks[uid][0].site.card["name"]
            note = (
                f"{name}在 F{death} 阵亡，预计 F{ready} 能回 {coord(**position)}。"
                f"等冷却、{price} 费和原格可用，只在首漏前有时间蓄技时补一次。保留原循环与中继。"
            )
            options[uid] = ready, ("return_resume_" + uid, change, note)
    return [v[1] for v in sorted(options.values(), key=lambda v: v[0])]


def return_options(batch, context):
    """按首漏敌人出场、半程或可部署时机给出少量整局候选。"""
    if not context:
        return []
    if any(a.get("kind") == "relay_deploy" for a in batch["request"]["actions"]):
        from .axis_aphris import relay_returns

        hosts = relay_returns(batch, context)
        peers = _resume_companions(batch, context)
        return hosts[:1] + peers + hosts[1:]
    variants = []
    controls = []
    for anchor, prefer in (("spawn", True), ("middle", False), ("ready", True)):
        members = _choose(batch, context, anchor=anchor, prefer_core=prefer)
        if not members:
            continue
        variants.append(("return_" + anchor, *_commands(batch, members, cast=True)))
        if anchor == "spawn":
            controls.append(("return_single", *_commands(batch, members[:1], cast=True)))
            controls.append(("return_passive", *_commands(batch, members, cast=False)))
    return variants + controls
