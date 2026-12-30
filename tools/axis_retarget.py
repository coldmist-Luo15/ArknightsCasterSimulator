"""Redirect a spent enemy signal to a still-dangerous enemy seen by the live replay."""

from copy import deepcopy
from math import hypot

from arkengine.action_timeline import _cell
from arkengine.attack_range import range_cells
from tools.axis_document import DIRECTIONS, coord
from tools.axis_roster import Roster
from tools.placement_prior import enemy_range


def expired_buttons(q, row, uid, ready, until):
    """Only rewrite a generated two-part gate. Keep hand-tuned inputs and branches."""
    from .axis_tactics import _changeable

    decisions = {r["index"]: r for r in row.get("axis_decisions", ())}
    gone = {r["instance"]: r["frame"] for r in row.get("leaks", ()) if "instance" in r}
    gone.update(row.get("killed_at", {}))
    first = ready[0][0]
    for i, a in enumerate(q["actions"]):
        if (
            a.get("operator_id") != uid
            or a.get("kind") != "skill"
            or a["frame"] >= until
            or decisions.get(i, {}).get("status") != "waiting"
            or not _changeable(a, uid)
        ):
            continue
        target = a["when"]["all"][1]["target"]
        end = gone.get(target)
        if end is not None and end < first:
            yield i, target, end


def _cells(trajectory, ready):
    """Compress consecutive frames in one square. Gaps and hidden targets split the interval."""
    result = []
    for f, p in trajectory:
        if not any(lo <= f <= hi for lo, hi in ready):
            continue
        tile = _cell(*p[:2])
        if result and result[-1][0] == tile and result[-1][2] + 1 == f:
            result[-1][2] = f
        else:
            result.append([tile, f, f])
    return result


def _window(cells, mask, deadline):
    best = None
    run = None
    for tile, first, last in cells:
        if mask is not None and tile not in mask:
            continue
        if run and run[-1] + 1 == first:
            run = (run[0], run[1], last)
        else:
            run = (tile, first, last)
        length = last - run[1] + 1
        early = max(0, min(last, deadline - 1) - run[1] + 1)
        score = (early, length, -run[1])
        if best is None or score > best[0]:
            best = score, run
    return best


def retarget(q, board, focus, trace, row, shapes, paths, vacancies):
    """Keep the deployment order and all other buttons. Test both local and relocated coverage."""
    from .axis_tactics import _can_move, _move, _skill_mask

    actions = q["actions"]
    key = focus["target"]
    roster = Roster(q, board)
    grid = board.scene.level["mapData"]["map"]
    deadlines = [
        e["frame"]
        for e in trace.get("exchange", {}).get("locks", ())
        if e.get("source") == key and e.get("actor") in board.squad_ids
    ]
    enemy = board.enemy_choices.get(key, {}).get("enemy")
    radius = enemy_range(board.scene.enemies[enemy]) if enemy in board.scene.enemies else 0
    candidates = []
    for i, path in paths.items():
        a = actions[i]
        uid = a["operator_id"]
        ready = trace.get("skill_ready", {}).get(i)
        if not ready or i not in shapes:
            continue
        stale = next(expired_buttons(q, row, uid, ready, focus["until"]), None)
        if not stale:
            continue
        old, previous, end = stale
        card = roster.loadout(uid, roster.record(uid))
        if (card.get("skill_row") or {}).get("skillType") != "MANUAL":
            continue
        cells = _cells(path, ready)
        if not cells:
            continue
        deadline = min((f for f in deadlines if f >= ready[0][0]), default=focus["until"])
        here = a["row"], a["col"]
        masks, range_id = shapes[i]
        raw = board.t.read("excel/range_table.json").get(range_id)
        targets = [(here, a["direction"])]
        if _can_move(a) and vacancies.get(i) and raw:
            targets.extend(
                (tile, d) for tile in (here, *vacancies[i]) for d in masks if (tile, d) != targets[0]
            )
        exposure = {}
        local = best = early = None
        for tile, d in targets:
            tile = tuple(tile)
            deploy = _move(a, tile, d)
            ordinary = (
                masks[d] if tile == here else frozenset(range_cells(raw, deploy, len(grid), len(grid[0])))
            )
            mask = _skill_mask(board, card, deploy, ordinary)
            window = _window(cells, mask, deadline)
            if not window:
                continue
            score, contact = window
            if tile not in exposure:
                # A caster can draw ranged attacks while charging. Use the
                # observed pre-charge path, not a claim that the enemy will fire.
                exposure[tile] = sum(
                    1
                    for f, p in path
                    if f < ready[0][0] and radius and hypot(tile[0] - p[0], tile[1] - p[1]) <= radius
                )
            tactical = (*score, tile == here, d == a["direction"])
            rank = (-exposure[tile], *tactical)
            result = rank, contact, deploy, mask == ordinary
            if early is None or tactical > early[0][1:]:
                early = result
            if tile == here and d == a["direction"]:
                local = result
            if best is None or rank > best[0]:
                best = result
            if mask is None:
                break

        seen = set()
        for option in (best, local, early):
            if option is None:
                continue
            score, ((r, c), first, last), placement, base = option
            origin = placement["row"], placement["col"], placement["direction"]
            if origin in seen:
                continue
            seen.add(origin)
            signal = (
                dict(type="enemy_in_base_range", target=key)
                if base
                else dict(type="enemy_at", target=key, row=r, col=c)
            )
            if any(
                act.get("operator_id") == uid and signal in act.get("when", {}).get("all", ())
                for act in actions
            ):
                continue
            change = deepcopy(q)
            change["actions"][i] = placement
            button = change["actions"][old]
            button["when"]["all"][1] = signal
            button["frame"] = first
            change["actions"].sort(key=lambda cmd: cmd["frame"])
            move = placement != a
            if move:
                location = (
                    f"移到 {coord(placement['row'], placement['col'])} 朝{DIRECTIONS[placement['direction']]}"
                )
            else:
                location = "保留原格朝向"
            gate = "进入基础射程" if base else f"到 {coord(r, c)}"
            why = (
                f"{board.names[uid]} 原第 {old + 1} 手等待 {previous}，该目标 F{end} 已离场，首次就绪 F{ready[0][0]}。"
                f"{location}，原局就绪前落在该敌人射程内约 {-score[0]} 帧。F{first}–{last} 有接触机会。等 {key} {gate}且技力足时开技。"
                "保留后续预约，复核受击、同伴和末波。"
            )
            suffix = "_early" if option is early and option is not best else "_move" if move else ""
            name = f"retarget_{i}_{old}" + suffix
            candidates.append((score, name, change, why))
    for _, name, change, why in sorted(candidates, key=lambda v: v[0], reverse=True):
        yield name, change, why
