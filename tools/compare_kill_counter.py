"""Run an opening request and compare its independent death bounds with the observed counter."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables


def with_post_cap_clock(observations, clock):
    if any(observations[k] != clock[k] for k in ("video_sha256","time_base")):
        raise ValueError("满费前后原片或时间单位不一致")
    post = {(r["before"],r["after"],tuple(r["pts"])):r for r in clock["counter"]}
    rows = []
    for source in observations["observed_rows"]:
        key = (source["before"],source["after"],tuple(source["pts"]))
        row = dict(source)
        if key in post:
            timed = post.pop(key)
            row["post_cap_logic_frames"] = timed["estimated_logic_frames"]
            if "since_previous_display" in timed:
                interval = timed["since_previous_display"]
                if not rows or (interval["previous_after"], interval["previous_pts"]) != (rows[-1]["after"], rows[-1]["pts"]):
                    raise ValueError("相对时钟的起点与上一条计数不符")
                row["since_previous_display"] = interval
        rows.append(row)
    if post:
        raise ValueError("满费后计数的原片时间戳与计数表不一致")
    return rows


def compare(life, observations):
    finishes = life["finishes"]
    earliest = sorted(e["first_possible_frame"] for e in finishes)
    latest = sorted(e["finished_by_frame"] for e in finishes)
    rows = []
    for obs in observations:
        post_cap = obs.get("post_cap_logic_frames")
        window = post_cap or obs.get("logic_frame_if_natural_dp")
        if not window or (not post_cap and window[0] > life["through_frame"]):
            break
        a,b = obs["before"],obs["after"]
        if window[0] > life["through_frame"]:
            verdict = "model_not_reached_window"
        elif any(x["frame"] <= window[1] for x in life["exits"]):
            verdict = "exit_requires_separate_counter_attribution"
        elif b > len(finishes):
            verdict = "fewer_confirmed_kills_than_displayed" if window[1] <= life["through_frame"] else "incomplete_window"
        else:
            lo, hi = earliest[a], latest[b-1]
            if window[0] < lo and hi <= window[1]:
                verdict = "within_display_window"
            elif window[0] == lo and hi <= window[1]:
                verdict = "includes_last_frame_showing_previous_count"
            elif hi < window[0] or lo > window[1]:
                verdict = "outside_display_window"
            else:
                verdict = "partially_overlapping_intervals"
        rows.append(dict(counter=[a,b], pts=obs["pts"], displayed_between=window,
                         model_deaths=[[earliest[i],latest[i]] for i in range(a,min(b,len(finishes)))],
                         comparison=verdict))
        if post_cap:
            rows[-1]["clock_basis"] = "independent_spawn_anchors_and_playback_speed"
        interval = obs.get("since_previous_display")
        if interval and 0 < a < b <= len(finishes) and not any(x["frame"] <= window[1] for x in life["exits"]):
            # For a displayed jump compare the last death represented by each new count.
            low = max(0, earliest[b-1] - latest[a-1])
            high = latest[b-1] - earliest[a-1]
            start, end = interval["elapsed_logic_frames"]
            if high == 0:
                timing = "same_model_tick_across_distinct_displays"
            elif low > end or high < start:
                timing = "outside_elapsed_window"
            elif start <= low and high <= end:
                timing = "within_elapsed_window"
            else:
                timing = "partially_overlapping_intervals"
            rows[-1]["since_previous_display"] = dict(**interval, model_elapsed_frames=[low, high], comparison=timing)
    return dict(through_frame=life["through_frame"], finishes=finishes, unresolved=life["unresolved"],
                exits=life["exits"], observations=rows)


def evaluate(request, observations, alternatives):
    tables = PinnedTables()
    reports = []
    for alternative in [None, *alternatives]:
        actions = [dict(a) for a in request["actions"]]
        if alternative:
            old, new = alternative
            item, = [a for a in actions if a.get("kind")=="skill" and a["frame"]==old]
            item["frame"] = new
        # Only the recorded player inputs enter the model. Check display windows after the run.
        report = run_opening(dict(request,actions=actions),tables=tables)
        scenarios = []
        for branch in report["mode_replay"]["scenarios"]:
            replay = branch["replay"]
            scenarios.append(dict(stop=replay["stop"], **compare(replay["enemy_lifecycle"], observations)))
        reports.append(dict(alternative_skill_frame=alternative, requested_end_frame=request.get("end_frame"),
                            next_unresolved_enemy_interaction=report.get("device_timeline", {}).get("next_unresolved_enemy_interaction"),
                            scenarios=scenarios))
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request",type=Path)
    parser.add_argument("observations",type=Path)
    parser.add_argument("--post-cap-clock",type=Path)
    parser.add_argument("--alternative-skill-frame",type=int,nargs=2,action="append",default=[])
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    obs = json.loads(args.observations.read_bytes())
    rows = with_post_cap_clock(obs,json.loads(args.post_cap_clock.read_bytes())) if args.post_cap_clock else obs["observed_rows"]
    result = dict(request=args.request.name, video_sha256=obs["video_sha256"],
                  branches=evaluate(json.loads(args.request.read_bytes()),rows,args.alternative_skill_frame))
    content = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content,end="")
