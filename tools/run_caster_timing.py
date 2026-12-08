"""在相同种子上测固定轴的单手窗口，以及前后两手分别早按或晚按时的整局结果。"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from .run_caster_seeds import DEFAULT_WORKERS, evaluate_batch, seed_request, trial_seeds

WAIT_REFERENCE_FRAMES = 15


def select_actions(request, frames, *, operator_id=None, kind=None):
    actions = request["actions"]
    if not frames:
        raise ValueError("请选择至少一帧操作")
    selected = {
        i for i, action in enumerate(actions)
        if action["frame"] in frames
        and (operator_id is None or action.get("operator_id") == operator_id)
        and (kind is None or action.get("kind", "deploy") == kind)
    }
    missing = frames.difference(actions[i]["frame"] for i in selected)
    if missing:
        raise ValueError(f"请求在这些帧没有符合条件的操作 {sorted(missing)}")
    return selected


def shifted_variant(request, groups, offsets):
    actions = request["actions"]
    shifts = {i: (group_id, delta) for group_id, (group, delta) in enumerate(zip(groups, offsets, strict=True))
              for i in group}
    watches = [[] for _ in groups]
    shifted = []
    slots = Counter()
    # Tie order comes from the original request, including when two shifted frames collide.
    ordered = sorted((a["frame"] + shifts.get(i, (None, 0))[1], i) for i, a in enumerate(actions))
    for frame, i in ordered:
        if frame < 0:
            raise ValueError("提前后有操作早于 F0")
        if i in shifts:
            watches[shifts[i][0]].append((frame, slots[frame]))
        shifted.append(dict(actions[i], frame=frame))
        slots[frame] += 1
    return dict(request, actions=shifted), watches


def shift_actions(request, frames, offset, *, operator_id=None, kind=None):
    group = select_actions(request, frames, operator_id=operator_id, kind=kind)
    return shifted_variant(request, [group], [offset])[0]


def planned_inputs(actions, watches):
    """The preceding timeline input can be another operator or the previous button on this frame."""
    by_frame = defaultdict(list)
    previous = None
    for action in actions:
        frame = action["frame"]
        by_frame[frame].append(dict(frame=frame, kind=action.get("kind", "deploy"),
                                    operator_id=action.get("operator_id"), previous_input_frame=previous,
                                    frames_since_previous_input=None if previous is None else frame - previous))
        previous = frame
    return [[by_frame[f][i] for f, i in group] for group in watches]


def linked_offsets(first_offsets, follow_offsets, original_gap, gap_range=None):
    pairs = set(product(first_offsets, follow_offsets))
    if gap_range is not None:
        lo, hi = gap_range
        if not 0 <= lo <= hi:
            raise ValueError("--gap-range 的起点需非负且小于或等于终点")
        for first in first_offsets:
            for gap in range(lo, hi + 1):
                pairs.add((first, first + gap - original_gap))
    return sorted(pairs)


def paired_transitions(nominal, runs):
    return Counter(f"{a['outcome']}_to_{b['outcome']}" for a, b in zip(nominal, runs, strict=True))


def report_offsets(offsets, reports):
    base = reports[offsets.index(0)]
    nominal = base["runs"]
    result = []
    for offset, report in zip(offsets, reports, strict=True):
        transitions = paired_transitions(nominal, report["runs"])
        result.append(dict(offset_frames=offset, transitions=transitions, **report))
    win_every_offset = sum(all(r["outcome"] == "win" for r in pair)
                           for pair in zip(*(r["runs"] for r in reports), strict=True))
    return dict(nominal_wins=base["wins"], wins_at_every_tested_offset=win_every_offset, offsets=result)


def consecutive_ranges(values):
    ranges = []
    for value in sorted(values):
        if ranges and ranges[-1][1] + 1 == value:
            ranges[-1][1] = value
        else:
            ranges.append([value, value])
    return ranges


def group_state(row, group):
    if "inputs" not in row:
        return "unconfirmed"
    return next((r["status"] for r in row["inputs"][group] if r["status"] != "accepted"), "accepted")


def node_window(frame, offsets):
    """Keep a continuous interval through zero for the same nominal winning seeds."""
    base, base_group = offsets[0]
    nominal = {i for i, row in enumerate(base["runs"]) if row["outcome"] == "win"}
    pressed = {i for i in nominal if group_state(base["runs"][i], base_group) == "accepted"}
    good, confirmed = set(), set()
    common, common_pressed = nominal.copy(), pressed.copy()
    winners_by_offset = {}
    samples = []
    for delta, (report, group) in sorted(offsets.items()):
        rows = report["runs"]
        wins = {i for i, row in enumerate(rows) if row["outcome"] == "win"}
        states = [group_state(row, group) for row in rows]
        accepted = {i for i in wins if states[i] == "accepted"}
        winners_by_offset[delta] = (wins, accepted)
        common &= wins
        common_pressed &= accepted
        if nominal and nominal <= wins:
            good.add(delta)
            if pressed and pressed <= accepted:
                confirmed.add(delta)
        samples.append(dict(offset=delta, wins=len(wins), retained_wins=len(nominal & wins),
                            retained_accepted_wins=len(pressed & accepted), unsettled=report["unsettled"],
                            inputs=dict(Counter(states))))

    def around_zero(verified):
        for lo, hi in consecutive_ranges(verified):
            if lo <= 0 <= hi:
                return dict(first_frame=frame + lo, last_frame=frame + hi, early_frames=-lo, late_frames=hi)
        return None

    symmetric = []
    winning, pressing = nominal.copy(), pressed.copy()
    radius = 1
    while -radius in winners_by_offset and radius in winners_by_offset:
        for delta in (-radius, radius):
            wins, accepted = winners_by_offset[delta]
            winning &= wins
            pressing &= accepted
        symmetric.append(dict(radius_frames=radius, wins=len(winning), accepted_wins=len(pressing)))
        radius += 1
    return dict(nominal_wins=len(nominal), nominal_accepted_wins=len(pressed),
                outcome_window=around_zero(good), accepted_window=around_zero(confirmed),
                symmetric_windows=symmetric,
                wins_at_every_tested_offset=len(common), accepted_wins_at_every_tested_offset=len(common_pressed),
                offsets=samples)


def scan_nodes(request, frames, offsets, seeds, *, workers, operator_id=None, kind=None):
    actions = request["actions"]
    if not frames:
        frames = {a["frame"] for a in actions if (operator_id is None or a.get("operator_id") == operator_id)
                  and (kind is None or a.get("kind", "deploy") == kind)}
    selected = select_actions(request, frames, operator_id=operator_id, kind=kind)
    at = defaultdict(set)
    for i in selected:
        at[actions[i]["frame"]].add(i)
    frames = sorted(at)
    groups = [at[f] for f in frames]
    baseline, base_watches = shifted_variant(request, groups, [0] * len(groups))
    planned = planned_inputs(baseline["actions"], base_watches)
    counts = Counter(a["frame"] for a in actions)
    variants, watches, indices = [baseline], [base_watches], []
    for group_index, (frame, group) in enumerate(zip(frames, groups)):
        columns = {0: (0, group_index)}
        for delta in offsets:
            if delta == 0 or frame + delta < 0:
                continue
            columns[delta] = (len(variants), 0)
            variant, watch = shifted_variant(request, [group], [delta])
            variants.append(variant)
            watches.append(watch)
        indices.append(columns)
    reports = evaluate_batch(variants, seeds, workers=workers, watches=watches)
    nodes = []
    for f, group, inputs, columns in zip(frames, groups, planned, indices, strict=True):
        gap = inputs[0]["frames_since_previous_input"]
        wait = f if gap is None else gap
        result = node_window(f, {d: (reports[i], g) for d, (i, g) in columns.items()})
        nodes.append(dict(frame=f, whole_node=len(group) == counts[f], planned_inputs=inputs,
                          frames_since_previous_input=gap, wait_from_frame=f - wait,
                          wait_frames=wait, review_wait=wait >= WAIT_REFERENCE_FRAMES, **result))
    return dict(mode="one_node_at_a_time", wait_reference_frames=WAIT_REFERENCE_FRAMES, trials=reports[0]["trials"],
                nominal_wins=reports[0]["wins"], variants=len(variants), nodes=nodes)


def report_linked(offsets, reports, gap):
    nominal = reports[offsets.index((0, 0))]["runs"]
    clear_wins = {}
    executed_wins = {}
    cells = []
    for (first, follow), report in zip(offsets, reports, strict=True):
        counts = [Counter(), Counter()]
        both_accepted = 0
        shared_wins = set()
        clear_wins[first, follow] = {i for i, row in enumerate(report["runs"]) if row["outcome"] == "win"}
        for i, row in enumerate(report["runs"]):
            a, b = group_state(row, 0), group_state(row, 1)
            counts[0][a] += 1
            counts[1][b] += 1
            if a == b == "accepted":
                both_accepted += 1
                if row["outcome"] == "win":
                    shared_wins.add(i)
        executed_wins[first, follow] = shared_wins
        cells.append(dict(first_offset=first, follow_offset=follow, gap_frames=gap + follow - first,
                          both_inputs_accepted=both_accepted, confirmed_wins=len(shared_wins),
                          first_inputs=counts[0], follow_inputs=counts[1],
                          transitions=paired_transitions(nominal, report["runs"]), **report))
    nominal_confirmed = executed_wins[0, 0]
    windows = []
    for first in sorted({a for a, _ in offsets}):
        row = {b: wins for (a, b), wins in executed_wins.items() if a == first}
        safe = [b for b, wins in row.items() if nominal_confirmed and nominal_confirmed <= wins]
        clears = [b for b in row if clear_wins[0, 0] and clear_wins[0, 0] <= clear_wins[first, b]]
        windows.append(dict(first_offset=first, follow_ranges_preserving_nominal_wins=consecutive_ranges(clears),
                            follow_ranges_preserving_nominal_confirmed_wins=consecutive_ranges(safe),
                            gap_ranges_preserving_nominal_wins=consecutive_ranges(gap + b - first for b in clears),
                            gap_ranges_preserving_nominal_confirmed_wins=consecutive_ranges(gap + b - first for b in safe),
                            confirmed_wins_at_every_follow_offset=len(set.intersection(*row.values()))))
    return dict(nominal_wins=sum(r["outcome"] == "win" for r in nominal),
                nominal_confirmed_wins=len(nominal_confirmed), windows_by_first_offset=windows,
                wins_at_every_combination=len(set.intersection(*clear_wins.values())),
                confirmed_wins_at_every_combination=len(set.intersection(*executed_wins.values())), cells=cells)


def scan_offsets(values, bounds):
    result = {0, *(values or ())}
    if bounds:
        lo, hi = bounds
        if lo > hi:
            raise ValueError("扫描区间的起点须小于或等于终点")
        result.update(range(lo, hi + 1))
    return sorted(result)


def ready_option(frame, baseline, report):
    inputs = Counter()
    lost_inputs = lower_life = missed = accepted_wins = 0
    for before, after in zip(baseline["runs"], report["runs"], strict=True):
        state = group_state(after, 0)
        inputs[state] += 1
        accepted_wins += state == "accepted" and after["outcome"] == "win"
        if state != "accepted" and not (state == "not_reached" and group_state(before, 0) == "not_reached"):
            missed += 1
        if before["outcome"] == after["outcome"] == "win" and after["remaining_life"] < before["remaining_life"]:
            lower_life += 1
        if "inputs" in before and "inputs" in after:
            for old, new in zip(before["inputs"][1], after["inputs"][1], strict=True):
                if old["status"] == "accepted" and new["status"] != "accepted":
                    if new["status"] != "not_reached" or after["outcome"] != "win":
                        lost_inputs += 1
    transitions = paired_transitions(baseline["runs"], report["runs"])
    executable = inputs["accepted"] > 0 and not missed
    selectable = (executable and accepted_wins > 0 and not report["unsettled"] and not lower_life
                  and not transitions["win_to_loss"] and not lost_inputs)
    return dict(frame=frame, inputs=inputs, executable=executable, selectable=selectable,
                wins=report["wins"], losses=report["losses"], unsettled=report["unsettled"],
                accepted_wins=accepted_wins, transitions=transitions, wins_with_less_life=lower_life,
                lost_other_inputs=lost_inputs,
                winning_life=sum(r["remaining_life"] for r in report["runs"] if r["outcome"] == "win"))


def pick_ready_actions(request, frames, offsets, seeds, *, workers, operator_id=None, kind=None):
    """Choose fixed inputs in timeline order. Each next decision sees the already selected prefix."""
    actions = [dict(a) for a in sorted(request["actions"], key=lambda a: a["frame"])]
    working = dict(request, actions=actions)
    seeds = list(seeds)
    if not seeds:
        raise ValueError("选择时机至少需要一对种子")
    groups = defaultdict(set)
    for i, action in enumerate(actions):
        action_kind = action.get("kind", "deploy")
        if action_kind in ("deploy", "skill") and (kind is None or kind == action_kind):
            if (not frames or action["frame"] in frames) and (operator_id is None or action.get("operator_id") == operator_id):
                groups[action["frame"]].add(i)
    if not groups or set(frames) - groups.keys():
        raise ValueError("所选节点需要有符合干员筛选的部署或手动技能")
    nodes = []
    indices = set(range(len(actions)))
    for frame, group in groups.items():
        watches = [group, indices - group]
        incumbent, watch = shifted_variant(working, watches, [0, 0])
        baseline, = evaluate_batch([incumbent], seeds, workers=workers, watches=[watch], readiness=True)
        if not nodes:
            original_counts = {k: baseline[k] for k in ("wins", "losses", "unsettled")}

        # Keep each operator's deployments and skill cycles in order, even if the resource was ready much earlier.
        earliest, latest = 0, None
        for i in group:
            actor = actions[i].get("instance_id", actions[i].get("operator_id"))
            for j, other in enumerate(actions):
                if j in group or other.get("instance_id", other.get("operator_id")) != actor:
                    continue
                if j < i:
                    earliest = max(earliest, other["frame"])
                else:
                    latest = other["frame"] if latest is None else min(latest, other["frame"])

        signals = defaultdict(set)
        for row in baseline["runs"]:
            if "inputs" in row:
                for receipt in row["inputs"][0]:
                    for field in ("deployable_since", "sp_ready_since", "redeploy_ready_frame"):
                        value = receipt.get(field)
                        if value is not None and (latest is None or value <= latest) and value >= earliest:
                            signals[value].add(field)
        candidates = {frame + d for d in offsets}
        for ready in signals:
            candidates.update(range(ready - 1, ready + 3))
        candidates = sorted(t for t in candidates if t != frame and earliest <= t and (latest is None or t <= latest))
        by_frame = {frame: baseline}
        if candidates:
            variants, receipts = zip(*(shifted_variant(working, watches, [t - frame, 0]) for t in candidates))
            results = evaluate_batch(variants, seeds, workers=workers, watches=receipts)
            by_frame.update(zip(candidates, results, strict=True))
        options = [ready_option(t, baseline, result) for t, result in sorted(by_frame.items())]
        legal = [o["frame"] for o in options if o["executable"]]
        choices = [o for o in options if o["selectable"]]
        chosen = frame
        if choices:
            best = max(choices, key=lambda o: (o["wins"], o["winning_life"], o["accepted_wins"], -o["frame"]))
            chosen = best["frame"]
        first = min(legal, default=None)
        wait = chosen - first if choices else None
        decision = "keep_unverified"
        if choices:
            decision = "first_accepted" if wait == 0 else "hold"
        nodes.append(dict(original_frame=frame, chosen_frame=chosen, first_accepted_tested_frame=first,
                          decision=decision, wait_after_first_tested_frames=wait,
                          actions=[actions[i].copy() for i in sorted(group)],
                          signals=[dict(frame=t, source=sorted(fields)) for t, fields in sorted(signals.items())],
                          options=options))
        for i in group:
            actions[i]["frame"] = chosen
        chosen_rows = by_frame[chosen]["runs"]

    final = dict(working, actions=sorted(actions, key=lambda a: a["frame"]))
    verified, = evaluate_batch([final], seeds, workers=workers)
    for expected, actual in zip(chosen_rows, verified["runs"], strict=True):
        if any(expected.get(k) != actual.get(k) for k in ("outcome", "through_frame", "remaining_life", "reason")):
            raise ValueError("候选轴的独立整局复跑与选轴结果不一致")
    return dict(mode="pick_ready", trials=len(seeds), original=original_counts, nodes=nodes, verification=verified,
                candidate_request=seed_request(final, *seeds[0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--frame", type=int, action="append",
                        help="原操作帧。重复填写默认一起移动；逐节点模式下各自测试")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--scan-nodes", action="store_true",
                        help="逐节点给出原帧前后的连续容错。同帧操作依序一起移动，省略 --frame 检查整条轴，默认早晚各 2 帧")
    modes.add_argument("--pick-ready", action="store_true",
                       help="为部署与手动技能比较就绪、原帧与延后，逐手合成候选轴并从 F0 复核。默认另测原帧前 5 后 2 帧")
    parser.add_argument("--candidate-output", type=Path, help="另存 --pick-ready 选出的可复跑请求")
    parser.add_argument("--operator-id", help="只移动指定干员的操作")
    parser.add_argument("--kind", help="只移动指定类型的操作，例如 deploy、withdraw、skill")
    parser.add_argument("--offset", type=int, action="append",
                        help="偏移帧数，可重复填写，自动包含 0 帧对照")
    parser.add_argument("--offset-range", type=int, nargs=2, metavar=("MIN", "MAX"), help="逐帧扫描闭区间")
    parser.add_argument("--follow-frame", type=int, help="独立扫描后手的原帧，与前手取所有偏移组合")
    parser.add_argument("--follow-operator-id", help="只选择后手的指定干员")
    parser.add_argument("--follow-kind", help="只选择后手的指定操作类型")
    parser.add_argument("--follow-offset", type=int, action="append", help="后手相对原帧的偏移，可重复")
    parser.add_argument("--follow-offset-range", type=int, nargs=2, metavar=("MIN", "MAX"), help="后手逐帧扫描闭区间")
    parser.add_argument("--gap-range", type=int, nargs=2, metavar=("MIN", "MAX"),
                        help="从移动后的前手起，逐帧测试到后手的间隔。每个前手另保留后手固定原帧的对照")
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--trials", type=int, help="独立种子对数")
    selection.add_argument("--seed-pair", type=int, nargs=2, metavar=("BATTLE", "MAP"),
                           help="检查指定种子对")
    parser.add_argument("--sample-seed", type=int, default=0)
    parser.add_argument("--sample-map-seed", action="store_true")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.workers < 1 or args.trials is not None and args.trials < 1:
        parser.error("--workers 和 --trials 需要正整数")
    if args.output.resolve() == args.request.resolve():
        parser.error("结果路径与输入请求重合")
    if args.candidate_output and (not args.pick_ready or args.candidate_output.resolve() in
                                  (args.request.resolve(), args.output.resolve())):
        parser.error("--candidate-output 需要 --pick-ready，且应与输入请求、报告使用不同路径")
    linked = args.follow_frame is not None
    if not (args.scan_nodes or args.pick_ready or args.frame):
        parser.error("请选择 --frame，或用 --scan-nodes、--pick-ready 检查整条轴")
    if (args.scan_nodes or args.pick_ready) and linked:
        parser.error("两手联动请单独使用 --frame 和 --follow-frame")
    if not linked and any((args.follow_operator_id, args.follow_kind, args.follow_offset, args.follow_offset_range, args.gap_range)):
        parser.error("后手选项需要 --follow-frame")
    if linked and len(set(args.frame)) != 1:
        parser.error("两手联动需各选一个原帧，可按干员和操作类型筛选同帧输入")

    try:
        request = json.loads(args.request.read_bytes())
        frames = set(args.frame or ())
        fixed_map = None if args.sample_map_seed else request.get("map_random_seed")
        seeds = [tuple(args.seed_pair)] if args.seed_pair else trial_seeds(args.trials, args.sample_seed, fixed_map)
        if args.scan_nodes or args.pick_ready:
            bounds = args.offset_range
            if bounds is None and (args.pick_ready or args.offset is None):
                bounds = (-5, 2) if args.pick_ready else (-2, 2)
            compare = pick_ready_actions if args.pick_ready else scan_nodes
            report = compare(request, frames, scan_offsets(args.offset, bounds), seeds, workers=args.workers,
                             operator_id=args.operator_id, kind=args.kind)
            request_json = json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            report.update(request=str(args.request), request_sha256=sha256(request_json.encode()).hexdigest(),
                          seed_pair=args.seed_pair, sample_seed=None if args.seed_pair else args.sample_seed,
                          fixed_map_seed=fixed_map if not args.seed_pair else args.seed_pair[1])
            args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if args.candidate_output:
                args.candidate_output.write_text(json.dumps(report["candidate_request"], ensure_ascii=False, indent=2) + "\n",
                                                 encoding="utf-8")
            summary = (dict(chosen_frames=[n["chosen_frame"] for n in report["nodes"]], wins=report["verification"]["wins"])
                       if args.pick_ready else dict(variants=report["variants"]))
            print(json.dumps(dict(nodes=len(report["nodes"]), trials=report["trials"], **summary)))
            return
        first_offsets = scan_offsets(args.offset, args.offset_range)
        groups = [select_actions(request, frames, operator_id=args.operator_id, kind=args.kind)]
        if linked:
            groups.append(select_actions(request, {args.follow_frame}, operator_id=args.follow_operator_id, kind=args.follow_kind))
            if groups[0] & groups[1]:
                raise ValueError("前后手选中了同一项输入，请用 --kind 或 --operator-id 区分")
            original_gap = args.follow_frame - args.frame[0]
            offsets = linked_offsets(first_offsets, scan_offsets(args.follow_offset, args.follow_offset_range),
                                     original_gap, args.gap_range)
        else:
            offsets = [(delta,) for delta in first_offsets]
        variants, watches = zip(*(shifted_variant(request, groups, pair) for pair in offsets))
        reports = evaluate_batch(variants, seeds, workers=args.workers, watches=watches if linked else None)
        if linked:
            results = report_linked(offsets, reports, original_gap)
            results.update(follow_frame=args.follow_frame, follow_operator_id=args.follow_operator_id, follow_kind=args.follow_kind)
            if args.gap_range is not None:
                results["requested_gap_range"] = args.gap_range
            rows = results["cells"]
        else:
            results = report_offsets(first_offsets, reports)
            rows = results["offsets"]
        for row, variant, watch in zip(rows, variants, watches, strict=True):
            row["planned_inputs"] = planned_inputs(variant["actions"], watch)
        report = dict(request=str(args.request), frames=sorted(frames), operator_id=args.operator_id,
                      kind=args.kind, trials=reports[0]["trials"],
                      sample_seed=None if args.seed_pair else args.sample_seed,
                      map_seed_mode="fixed" if args.seed_pair or fixed_map is not None else "sampled",
                      **results)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (KeyError, OSError, ValueError) as exc:
        parser.exit(2, f"操作窗口复跑失败：{exc}\n")

    if linked:
        summary = dict(nominal_wins=report["nominal_wins"], nominal_confirmed_wins=report["nominal_confirmed_wins"],
                       confirmed_wins_at_every_combination=report["confirmed_wins_at_every_combination"],
                       windows_by_first_offset=report["windows_by_first_offset"])
    else:
        summary = dict(wins_at_every_tested_offset=report["wins_at_every_tested_offset"],
                       wins_by_offset={r["offset_frames"]:r["wins"] for r in report["offsets"]})
    print(json.dumps(dict(trials=report["trials"], **summary), ensure_ascii=False))


if __name__ == "__main__":
    main()
