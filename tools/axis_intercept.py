"""Generate a lane held by summons and a second, independent relay firing line."""

from arkengine.caster_catalog import MORPHEUS
from arkengine.natural_cost import NaturalCostClock
from tools.placement_prior import load_tables

from .axis_aphris import APHRIS, relay_solo


def summon_lane(stations, tasks, deploy):
    """Evaluate opportunities for actual blocking, not just the summoner's range."""

    def value(s):
        contact = [
            sum(
                hi - max(lo, deploy)
                for cell, lo, hi in t.path
                if cell in s.site.landings and hi > max(lo, deploy)
            )
            for t in tasks
        ]
        # A long pause by one enemy cannot buy coverage on a different route.
        active = sum(
            hi - max(lo, deploy)
            for t in tasks
            for cell, lo, hi in t.path
            if cell in s.site.active and hi > max(lo, deploy)
        )
        return (sum(x > 0 for x in contact), sum(contact), active, -s.exposed, s.prior)

    return max((s for s in stations if s.site.landings), key=value, default=None)


def intercept_starts(board, tasks, banks, required, minimum, maximum, slots):
    """Use existing loadouts and the same slot, DP and tile locks as the basic search."""
    from .axis_draft import Formation, contact, deployment_frame

    if required - {MORPHEUS, APHRIS}:
        return []
    options = board.level["options"]
    timer = NaturalCostClock(options["costIncreaseTime"], load_tables("V079").fixed_timestep())
    leads = [
        s
        for bank in banks
        if bank[0].uid == MORPHEUS
        and bank[0].pick["skill"] == 3
        and bank[0].site.slots <= slots
        and bank[0].site.cost <= options["maxCost"]
        for s in bank
    ]
    if not leads:
        return []
    candidates = []
    for cost in sorted({s.site.cost for s in leads}):
        at = deployment_frame(timer, options["initialCost"], cost)
        s = summon_lane([p for p in leads if p.site.cost == cost], tasks, at)
        if s:
            vec = contact(s, at, tasks)
            if any(vec):
                candidates.append(Formation(((s, at, vec),), cost, s.site.slots, 0.0, vec))
    if not candidates:
        return []
    solo = max(candidates, key=lambda f: sum(f.strengths))
    base, at, first = solo.members[0]
    plans = [solo] if minimum == 1 and APHRIS not in required else []
    if minimum <= 2 <= maximum and slots > solo.slots:
        rays = [[s for s in bank if s.site.at != base.site.at] for bank in banks if bank[0].uid == APHRIS]
        beam = relay_solo(
            board,
            tasks,
            [b for b in rays if b],
            set(),
            slots - solo.slots,
            allies={base.site.at: base.site.direction},
        )
        if beam:
            second = beam.members[0][0]
            price = solo.cost + second.site.cost
            start = deployment_frame(timer, options["initialCost"], price, at)
            if start < max((t.due or 0 for t in tasks), default=0):
                vec = contact(second, start, tasks)
                plans.append(
                    Formation(
                        (*solo.members, (second, start, vec)),
                        price,
                        solo.slots + beam.slots,
                        0.0,
                        tuple(x + y for x, y in zip(first, vec, strict=True)),
                    )
                )
    return plans
