"""Compare a complete P146 simulation with separately recorded counter, gauge and result observations."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.compare_kill_counter import compare, with_post_cap_clock
from tools.verify_lin_hit_roll_replay import summarize


def ordinary_volley_check(volleys, events, windows, axe):
    gain_frames = [e["frame"] for e in events if e["kind"] == "charge_gained"]
    gain_windows = [windows[key] for key in ("first_stored_ball", "second_stored_ball", "third_stored_ball")]
    gains_match = (len(gain_frames) == len(gain_windows) and
                   all(left <= frame <= right for frame, (left, right) in zip(gain_frames, gain_windows)))
    releases = []
    for e in events:
        if e["kind"] != "volley_released" or e["mode"] != "Default":
            continue
        first_hits = sorted({case["frames"][0]["frame"] for volley in volleys
            if (volley["mode"], volley["launch_frame"], volley["target"], volley["normal_fired"], volley["extra_fired"])
            == (e["mode"], e["frame"], e["target"], e["normal_fired"], e["extra_fired"])
            for scenario in volley.get("damage", {}).get("scenarios", ())
            for case in scenario["resistance_cases"] if case["frames"]})
        start, end = windows["ordinary_volley_in_flight"]
        hit_start, hit_end = windows["ordinary_volley_hits_axe_while_panel_ready"]
        releases.append(dict(frame=e["frame"], stored=e["normal_fired"], target=e["target"], first_hit_frames=first_hits,
            flight_overlaps_observation=bool(first_hits and max(start, e["frame"]) <= min(end, min(first_hits) - 1)),
            first_hit_within_window=bool(first_hits and hit_start <= min(first_hits) <= max(first_hits) <= hit_end)))
    return dict(model_gain_frames=gain_frames, model_ordinary_volleys=releases, observed_windows=windows,
                all_three_gains_within_windows=gains_match,
                three_stored_shots_released_at_axe=any(r["target"] == axe and r["stored"] == 3 for r in releases))


def verify(request_file, replay_file):
    run = ROOT / "runs/2026-11-20-mode-replay"
    def read(path):
        return json.loads(path.read_bytes())

    request = read(request_file)
    if any("observed_outcome" in a for a in request["actions"]):
        raise ValueError("验收输入不能预设技能成功")
    compressed = replay_file.read_bytes()
    report = json.loads(gzip.decompress(compressed))
    if report["stage_id"] != request["stage_id"] or report["description"] != request["description"]:
        raise ValueError("所选关卡或回放描述与请求不符")
    if report["skill_points_by_operator"]["char_4080_lin"].get("lin_hit_talent_seed") != request.get("lin_hit_talent_seed"):
        raise ValueError("回放与请求使用了不同的模型种子")
    skills = summarize(request_file, request, report)
    early = read(run / "lin-first-two-ready.json")
    last = read(run / "late-panel-ready.json")
    finish = read(run / "settlement-evidence/finish-transition.json")
    counters = read(run.parent / "2026-11-19-mode-replay/kill-counter-windows.json")
    storage = read(run / "late-panel-ordinary-volley.json")
    sword_contact = read(run / "lin-late-shatter-contact.json")
    muzzles = read(run / "late-ordinary-muzzles.json")
    if len({early["source_video_sha256"], last["video_sha256"], finish["video_sha256"],
            counters["video_sha256"], storage["video_sha256"], sword_contact["video_sha256"],
            muzzles["video_sha256"]}) != 1:
        raise ValueError("画面来自不同的原片")
    observed = with_post_cap_clock(counters, read(run / "post-cap-events-result.json"))
    windows = [r["windows"] for r in early["readiness"]] + [[last["estimated_logic_frame_window"]]]
    ready = [dict(frame=f, observed_windows=w, within_display_window=any(a <= f <= b for a, b in w))
             for f, w in zip(skills["ready_frames"], windows, strict=True)]
    outcome = report["battle_outcome"]
    banner = finish["first_banner_clock"]["estimated_frames"]
    finish_projection = outcome.get("finish_game_projection", {})
    projection = finish_projection.get("frames")
    branches = []
    for branch in report["mode_replay"]["scenarios"]:
        replay = branch["replay"]
        life = replay["enemy_lifecycle"]
        rows = compare(life, observed)["observations"]
        last_switch = max(e["frame"] for e in replay["events"] if e["kind"] == "mode_changed")
        observed_storage = {r["event"]:r["estimated_frames"] for r in storage["observations"]}
        reached_33, = (r for r in rows if r["counter"][1] == 33)
        since_kill = reached_33["model_deaths"][-1][1]
        thief = "w0-f5-a8-n3"
        starts = [e for e in replay["events"] if e["kind"] == "cast_started"
                  and e["target"] == thief and e["frame"] <= since_kill]
        last_cast = starts[-1] if starts else None
        resolution = next((e for e in replay["events"] if last_cast and e["frame"] == last_cast["apply_frame"]
                           and e.get("target") == thief and e["kind"] in ("locked_target_dead_at_release", "volley_released")), None)
        next_cast = next((e for e in replay["events"] if resolution and e["kind"] == "cast_started"
                          and e["frame"] >= resolution["frame"]), None)
        last_stop = max(e["frame"] for e in replay["events"] if e["kind"] == "mode_changed"
                        and e["cause"] == "stopped" and e["frame"] < since_kill)
        check_from_stop = [e for e in replay["events"] if last_stop <= e["frame"] < since_kill and e["mode"] == "Default"
                           and e["kind"] in ("volley_released", "charge_gained")]
        muzzle_checks = []
        for obs, kind in zip(muzzles["events"][:-1], ("volley_released", "volley_released", "charge_gained",
                             "volley_released", "volley_released", "volley_released"), strict=True):
            index = len(muzzle_checks)
            event = check_from_stop[index] if index < len(check_from_stop) else None
            start, end = obs["estimated_logic_frames"]
            muzzle_checks.append(dict(observation=obs["event"], window=[start,end],
                frame=event["frame"] if event else None,
                matches=bool(event and event["kind"] == kind and start <= event["frame"] <= end)))
        before_switch = [e for e in replay["events"] if since_kill <= e["frame"] <= last_switch]
        storage_check = ordinary_volley_check(report["mode_replay"]["subsequent_volleys"], before_switch,
                                              observed_storage, "w0-f5-a13-n0")
        kill34, = (r for r in rows if r["counter"][1] == 34)
        first34, last34 = kill34["model_deaths"][-1]
        sword = sword_contact["model"]["instance"]
        # Bind the shatter to the direct attack causing kill 34, even if a later shatter also hits this sword.
        refreshes = {e["refresh_frame"] for e in replay["joint_operator_events"]
                     if first34 <= e["frame"] <= last34 and "refresh_frame" in e
                     and any(change["kill"] == "certain" for change in e["receiver_updates"].values())}
        sword_hits = [e["frame"] for e in replay["joint_operator_events"]
                      if e["kind"] == "lin_s3_shatter" and e["start_frame"] in refreshes
                      and sword in e["receiver_updates"] and sword in e.get("stunned_survivors", ())]
        deaths = {r["instance"]:r["finished_by_frame"] for r in life["finishes"]}
        exits = {r["instance"]:r["frame"] for r in life["exits"]}
        stuns = {(s["instance_id"], s["frame"]) for e in replay["joint_operator_events"] for s in e.get("confirmed_stuns", [])}
        applied = {(s["instance_id"], s["frame"]) for s in report["lin_s3"].get("applied_stuns", [])}
        removed = deaths | exits
        branches.append(dict(stop=replay["stop"], through=life["through_frame"], kills=len(deaths), exits=exits,
            ordinary_events_before_kill_33=muzzle_checks,
            attack_at_kill_33=dict(target=thief, lock_frame=last_cast["frame"] if last_cast else None,
                target_death=deaths.get(thief), resolution=resolution["kind"] if resolution else None,
                resolution_frame=resolution["frame"] if resolution else None,
                next_action=next_cast["action"] if next_cast else None,
                same_frame_charge=bool(next_cast and next_cast["target"] is None and next_cast["frame"] == resolution["frame"]),
                user_observation=storage["user_review_at_kill_33"]["observation"]),
            storage_before_last_switch=storage_check,
            shatter_after_kill_34=dict(sword=sword, selection_frames=sorted(refreshes),
                surviving_sword_hit_frames=sword_hits),
            unaccounted_spawns=sorted(set(report["final"]["wave_birth_records"])-deaths.keys()-exits.keys()),
            unresolved=life["unresolved"], unsupported_stuns=sorted(applied-stuns),
            inconsistent_removals={k:v for k,v in report["device_timeline"]["shared_removal_deadlines"].items()
                                   if removed.get(k) != v}, display_changes=len(rows),
            absolute_verdicts=dict(Counter(r["comparison"] for r in rows)),
            outside_display_window=[r for r in rows if r["comparison"] == "outside_display_window"],
            outside_elapsed_window=[r["counter"] for r in rows if r.get("since_previous_display", {}).get("comparison")
                                    == "outside_elapsed_window"]))
    return dict(request=request_file.name, request_sha256=hashlib.sha256(request_file.read_bytes()).hexdigest(),
        replay=replay_file.name, replay_sha256=hashlib.sha256(compressed).hexdigest(), video_sha256=counters["video_sha256"],
        model_seed=skills["lin_hit_talent_seed"], ready=ready, branches=branches, battle_outcome=outcome,
        observed_settlement=dict(counter=[40,40], life=3, stars=3, banner_window=banner,
            source="settlement-evidence/contact-sheet.jpg"),
        banner_and_finish_windows_overlap=bool(projection and projection[0] <= banner[1] and projection[1] >= banner[0]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("replay", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(args.request, args.replay), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf8")
    else:
        print(result, end="")
