"""Repeat Lin's hit-recovery rolls on a reference timeline or run the full battle per seed."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.fixed import ONE
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables
from arkengine.skill_recovery import LIN_DRAW_OPTIONS, READY_EPSILON, NaturalSkillPoints, RecoveryTimer, lin_hit_draw, lin_native_stream


def read_json(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as stream:
        return json.load(stream)


def replay_buttons(sp, seed, *, native=False):
    """Replay the gauge until the first differing button. Later hits could then change."""
    reference = sp["combined_incoming_sp"]
    end = reference["through_frame"]
    if any(row.get("observed_outcome") for row in sp["buttons"]):
        raise ValueError("受击重抽需要无预设开技结果的回放")
    params = {k:v for k,v in sp.items() if k not in LIN_DRAW_OPTIONS}
    params["lin_hit_native_seed" if native else "lin_hit_talent_seed"]=seed
    stream=lin_native_stream(params)
    hits = {r["frame"]: r["incoming"] for r in reference["samples"] if r["incoming"]}
    buttons = {r["frame"]: r for r in sp["buttons"]}
    casts = {r["cast_frame"] for r in sp["buttons"] if r["outcome"] == "begin_animation"}
    changes = {r["frame"]:r["stopped"] for r in sp["modifier_changes"]}
    gauge = NaturalSkillPoints(sp["initial_sp"], sp["cost"], sp["cost"], RecoveryTimer(sp["period_q32"]))
    step = sp["step_q32"]
    amount = sp["hit_recovery"]["rolls"][0]["sp"]
    previous = sp["deployment_frame"]
    stopped = False
    checks = []
    rate_changes = {r["frame"]:r["period_q32"] for r in sp.get("period_changes",())}

    def check_button():
        outcome = button["outcome"]
        if outcome in ("rejected", "begin_animation"):
            outcome = "begin_animation" if gauge.points >= gauge.cost else "rejected"
        checks.append(dict(frame=frame, sp=gauge.points, outcome=outcome))
        return outcome != button["outcome"]

    for frame in sorted(set(hits) | buttons.keys() | casts | changes.keys() | rate_changes.keys()):
        if frame > end:
            break
        if not stopped and gauge.points < gauge.maximum:
            # Freeze the fractional timer on the very tick the last point is gained.
            needed = gauge.timer.remaining + (gauge.maximum - gauge.points - 1) * gauge.timer.period
            steps_to_cap = (needed - READY_EPSILON) // step + 1
            gauge.advance(min(steps_to_cap, frame - previous) * step)
        previous = frame
        if changes.get(frame) is False:
            stopped = False
        button = buttons.get(frame)
        for phase in ("OBJECTS", "COROUTINES"):
            if phase == "COROUTINES" and frame in casts:
                gauge.points -= gauge.cost
                stopped = True
            if stream is not None or not stopped:
                sources = (h["source"] for h in hits.get(frame, ()) if h["phase"] == phase)
                for index, source in enumerate(sources):
                    if lin_hit_draw(params,frame,phase,index,source,stream) and not stopped:
                        gauge.points = min(gauge.cost, gauge.points + amount)
            if phase == "OBJECTS" and frame in rate_changes:
                from arkengine.mostima_aura import set_period
                set_period(gauge,rate_changes[frame],stopped=stopped)
            if button and (button.get("input_phase") == "after_tick") == (phase == "COROUTINES"):
                if check_button():
                    return checks, frame
    return checks, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["buttons", "battle"])
    parser.add_argument("input", type=Path, help="buttons 使用完整回放；battle 使用原始操作请求")
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--native",action="store_true",help="以普通战斗原生随机器连续重抽林的合格受击")
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count 需要正整数")
    data = read_json(args.input)
    started = perf_counter()
    results = Counter()
    if args.mode == "buttons":
        sp = data["skill_points_by_operator"]["char_4080_lin"]
        for seed in range(args.first, args.first + args.count):
            _, frame = replay_buttons(sp,seed,native=args.native)
            results[str(frame) if frame is not None else "matched_through_reference_horizon"] += 1
        print(json.dumps(dict(through_frame=sp["combined_incoming_sp"]["through_frame"],
                              first_button_divergence=results)))
    else:
        tables = PinnedTables()
        request = {k:v for k,v in data.items() if k not in LIN_DRAW_OPTIONS}
        for seed in range(args.first, args.first + args.count):
            start = perf_counter()
            field="lin_hit_native_seed" if args.native else "lin_hit_talent_seed"
            report = run_opening({**request,field:seed},tables=tables)
            result = report.get("battle_outcome") or {}
            results[result.get("status", "unresolved")] += 1
            print(json.dumps(dict(seed=seed, seconds=round(perf_counter()-start, 3),
                                  outcome=result.get("status", "unresolved"),
                                  reason=result.get("reason"), life=result.get("final_life_bounds"))), flush=True)
            del report
        print(json.dumps(dict(outcomes=results)))
    print(json.dumps(dict(count=args.count,rng="native_Lin_hits_only",
                          elapsed_seconds=round(perf_counter()-started,3))))


if __name__ == "__main__":
    main()
