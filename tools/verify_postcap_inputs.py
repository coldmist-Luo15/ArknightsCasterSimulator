"""从国服 CV-EX-7 的出生调度与原片观测约束满费后的技能操作。"""
import argparse
from fractions import Fraction
import hashlib
import json
from math import ceil, floor
from pathlib import Path
import sys

import av

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.opening_spawns import first_wave_schedule


def elapsed(left, right, edges, initial, time_base):
    """对每个显示速率的切换区间求积分，用其端点包住最早和最晚情形。"""
    if right[0] < left[0]:
        low, high = elapsed(right, left, edges, initial, time_base)
        return -high, -low

    def bound(start, end, extreme):
        total = initial * (end - start)
        rate = initial
        for interval, new_rate in edges:
            delta = new_rate - rate
            total += extreme(delta * max(0, end - max(start, t)) for t in interval)
            rate = new_rate
        return float(total * time_base * 30)

    return bound(left[1], right[0], min), bound(left[0], right[1], max)


def verify(case_path):
    def load(name):
        return json.loads((case_path.parent / name).read_bytes())

    case = load(case_path.name)
    reference = load(case["landmarks"])
    calibration = load(case["calibration_case"])
    clock = load(calibration["calibration_case"])
    panel_source = load(case["panels"])
    video = case_path.parent / clock["video"]
    with video.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    assert digest == reference["video_sha256"] == panel_source["video_sha256"]

    tables = PinnedTables()
    scene = load_opening_scene(tables=tables, stage_id=calibration["stage_id"])

    def birth_delay(enemy):
        prefab = scene.enemies[enemy]["prefabKey"]
        key = prefab["m_value"] if prefab["m_defined"] and prefab["m_value"] else enemy
        return tables.enemy_birth(key)["_delayToBorn"]

    events = first_wave_schedule(scene.level, birth_delay, tables.fixed_timestep())["events"]
    by_id = {row["instance_id"]: row for row in events if row["kind"] == "spawn"}
    start, = (r for r in reference["observations"] if r.get("instance") == case["start_instance"])
    anchors = {}
    for row in [start, *case["spawns"]]:
        event = by_id[row["instance"]]
        if row is start:
            assert row["model_frame"] == event["frame"]
        anchors[row["instance"]] = dict(
            instance=row["instance"], enemy=event["enemy_key"], route=event["route_index"],
            row=event["route_start"]["row"], col=event["route_start"]["col"],
            native_birth_frame=event["frame"], pts=row["pts"], signal=row.get("signal", row.get("event")))

    menu, normal, fast, _ = reference["native_speed"]["levels"]
    rates = {0: 0, 0.2: menu, 1: normal, 2: fast}
    initial = rates[case["initial_speed"]]
    edges = [(r["pts"], rates[r["rate"]]) for r in case["speed_edges"]]
    assert all(left[1] < right[0] for (left, _), (right, _) in zip(edges, edges[1:]))

    panels = {r["pts"][0]: r for r in panel_source["observations"] if r.get("confirmed_action")}
    pairs = [a["pts"] for a in anchors.values()]
    for entry in case["speed_edges"]:
        pairs.extend(entry.get("visible_edges", [entry["pts"]]))
    pairs.extend(r["pts"] for r in panels.values())
    needed = {p for pair in pairs for p in pair} | {p for r in panels.values() for p in r["confirmation_pts"]}
    with av.open(str(video)) as container:
        track = container.streams.video[0]
        time_base = track.time_base
        assert time_base == Fraction(clock["time_base"])
        container.seek(min(needed), stream=track)
        seen = {}
        for index, frame in enumerate(container.decode(track)):
            if frame.pts in needed:
                seen[frame.pts] = index
            if frame.pts >= max(needed):
                break
    assert seen.keys() == needed, sorted(needed - seen.keys())
    assert all(seen[b] == seen[a] + 1 for a, b in pairs)
    cross_checks = []
    values = list(anchors.values())
    for left, right in zip(values, values[1:]):
        low, high = elapsed(left["pts"], right["pts"], edges, initial, time_base)
        ticks = right["native_birth_frame"] - left["native_birth_frame"]
        fits = floor(low) <= ticks <= ceil(high)
        assert fits, (left["instance"], right["instance"], ticks, low, high)
        cross_checks.append(dict(instances=[left["instance"], right["instance"]], native_elapsed=ticks,
                                 video_tick_bounds=[low, high], within_outward_integer_bounds=fits))

    operations = []
    for item in reference["intervals"]:
        if "frozen_logic_frame_estimate" in item:
            pts = item["input_pts"]
            bounds = item["frozen_logic_frame_estimate"]
            paused = True
        elif "estimated_close_logic_frames" in item:
            pts = item["close_pts"]
            bounds = item["estimated_close_logic_frames"]
            paused = False
        else:
            continue
        panel = panels[pts[0]]
        assert panel["pts"] == pts
        operations.append(dict(panel_pts=pts, estimated_panel_frames=bounds, paused=paused,
                               source=case["landmarks"]))

    for item in case["panel_anchors"]:
        panel = panels[item["first_pts"]]
        estimates = []
        for instance in item["instances"]:
            spawn = anchors[instance]
            bounds = elapsed(spawn["pts"], panel["pts"], edges, initial, time_base)
            estimates.append(dict(instance=instance,
                                  logic_frames=[spawn["native_birth_frame"] + v for v in bounds]))
        low = max(floor(e["logic_frames"][0]) for e in estimates)
        high = min(ceil(e["logic_frames"][1]) for e in estimates)
        if low > high:
            raise ValueError(f"两侧出场给出的整数逻辑帧不相交 {item}")
        paused = any(rate == 0 and edge[1] <= panel["pts"][0] and
                     (i + 1 == len(edges) or edges[i + 1][0][0] >= panel["pts"][1])
                     for i, (edge, rate) in enumerate(edges))
        operations.append(dict(panel_pts=panel["pts"], estimated_panel_frames=[low, high], paused=paused,
                               anchored_from_both_sides=len(estimates) == 2, anchor_estimates=estimates))

    selection = case["representative_request"]
    request = load(selection["base"])
    request["end_frame"] = selection["end_frame"]
    request["description"] = ("大眼第146P，满费前沿用 pre-cap-request；满费后逐项确认的八次技能操作"
                              "取 post-cap-clock-result 的代表分支，各按钮录像时窗随报告保存。")
    confirmed = set()
    for operation in operations:
        pts = operation["panel_pts"][0]
        panel = panels[pts]
        action = panel["confirmed_action"]
        operation.update(operator_id=panel["operator_id"], action=action, confirmation_pts=panel["confirmation_pts"],
                         confirmation=panel["scene_note"])
        if action == "panel_only":
            continue
        assert action in ("activate", "stop") and panel["visual_button"] == {"activate": "READY", "stop": "STOP"}[action]
        representative = selection["frames_by_panel_pts"][str(pts)]
        low, high = operation["estimated_panel_frames"]
        assert low <= representative <= high
        confirmed.add(str(pts))
        phase = "after_tick" if operation["paused"] else "input"
        operation.update(representative_panel_frame=representative, representative_phase=phase)
        button = dict(kind="skill", operator_id=panel["operator_id"], frame=representative, phase=phase)
        if pts in selection.get("condition_on_observed_begin_pts", ()):
            assert action == "activate" and panel["operator_id"] == "char_4080_lin" and panel["confirmation_pts"]
            button["observed_outcome"] = operation["observed_outcome"] = "begin_animation"
        request["actions"].append(button)
    assert set(selection["frames_by_panel_pts"]) == confirmed
    return dict(video_sha256=digest, time_base=str(time_base), births=values, elapsed_checks=cross_checks,
                panel_events=operations, scope=case["scope"]), request


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--request", type=Path, help="从当前满费前输入重建代表分支")
    args = parser.parse_args()
    report, playable = verify(args.case)
    encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(encoded, encoding="utf8")
    else:
        print(encoded, end="")
    if args.request:
        args.request.write_text(json.dumps(playable, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
