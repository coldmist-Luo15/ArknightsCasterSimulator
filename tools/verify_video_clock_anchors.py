"""Cross-check spawn and skill landmarks against adjacent frames of the CV-EX-7 recording."""
import argparse
import hashlib
from itertools import product
import json
from math import ceil, floor
from pathlib import Path
import struct
import sys

import av

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.opening_spawns import first_wave_schedule
from read_cost_bar_clock import bar_width, read_phase
from tools.verify_mystic_rounding import LIB, DIGEST
from tools.v079_instructions import check_sites


def menu_speed_levels():
    lib = LIB.read_bytes()
    meta = (LIB.parents[2]/"assets/bin/Data/Managed/Metadata/global-metadata.dat").read_bytes()
    if (hashlib.sha256(lib).hexdigest() != DIGEST or hashlib.sha256(meta).hexdigest()
            != "cfb33cca91580e3aa19372b965fad93e184cb8e3bb3c2fef1a61c3100c89d0c0"):
        raise ValueError("战斗变速的国服 V079 数据不符")
    def metadata(offset, size):
        return bytes(b ^ (0x66 if pos<4096 or (pos-4096)%65536 < 16384 else 0)
                     for pos,b in enumerate(meta[offset:offset+size],offset))
    pointer, = struct.unpack_from("<Q",lib,0xcb44f40-4096)
    tag, = struct.unpack_from("<Q",lib,pointer-4096)
    if tag != 0x8000001d:
        raise ValueError("速度表数组的静态字段引用不同")
    header = struct.unpack("<68I",metadata(0,272))
    owner, index = struct.unpack("<II",metadata(header[46]+8*((tag & 0x1fffffff)>>1),8))
    record, = (row for row in struct.iter_unpack("<17I8H2I",metadata(header[40],header[41])) if row[2] == owner)
    field = record[8]+index
    offset, = (off for fid,_,off in struct.iter_unpack("<IIi",metadata(header[16],header[17])) if fid == field)
    levels = struct.unpack("<4f",metadata(header[18]+offset,16))
    assert levels == (0.20000000298023224, 1.0, 2.0, 4.0)
    checked = check_sites(lib, {"normal_stage_character_menu":{
        0x33a22bc:"mov w1, #1", 0x33a22c8:"bl #0x268a438", 0x33a27f8:"bl #0x268a4f8",
        0x268a4dc:"mov w1, wzr", 0x268a4e4:"b #0x26722fc", 0x2672424:"strb w8, [x19, #0x234]",
        0x2672484:"bl #0x2cfab44", 0x2cfabac:"mov w0, w19", 0x26724a4:"ldr x8, [x8, #0x30]",
        0x26724bc:"ldr s0, [x8, #0x20]", 0x26724c4:"bl #0x26725ac", 0x2624c30:"mov w1, #4",
        0x2624c44:"ldr x1, [x20]", 0x2624c50:"bl #0x8fedc04", 0x2624c60:"str x19, [x0, #0x30]!"}},
        {0x2688000:0x10000,0x2cf8000:0x30000})
    return dict(levels=levels, field_id=field, metadata_offset=hex(header[18]+offset), instructions=checked)


def verify(path):
    case = json.loads(path.read_bytes())
    folder = path.parent
    clock = json.loads((folder / case["calibration_case"]).read_bytes())
    calibrated = json.loads((folder / case["calibration_result"]).read_bytes())
    video = folder / clock["video"]
    with video.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != calibrated["video_sha256"]:
            raise ValueError("录像摘要与标定不符")
    tables = PinnedTables()
    scene = load_opening_scene(stage_id=case["stage_id"], tables=tables)

    def birth_delay(enemy):
        prefab = scene.enemies[enemy]["prefabKey"]
        fields = tables.enemy_birth(prefab["m_value"] if prefab["m_defined"] and prefab["m_value"] else enemy)
        if fields["_delayToBorn"] and fields["_onlyDelayToBornOnTileStart"]:
            raise ValueError("出生延时依赖入口地形")
        return fields["_delayToBorn"]

    wave = first_wave_schedule(scene.level, birth_delay, tables.fixed_timestep())
    spawns = {e["instance_id"]:e for e in wave["events"] if e["kind"] == "spawn"}
    ready = json.loads((folder / case["skill_replay"]).read_bytes())["skill_points"]["ready_frames"]
    needed = {t for a in case["observations"] for t in a["pts"]}
    for pair in case.get("normal_speed_menu_pairs", ()):
        needed.update(pair["open_pts"] + pair["close_pts"] + pair.get("double_speed_pts", []))
    for pressed in case.get("paused_inputs_before_spawn", ()):
        needed.update(pressed["input_pts"] + pressed["resume_pts"])
    seen = {}
    with av.open(str(video)) as container:
        track = container.streams.video[0]
        for index, frame in enumerate(container.decode(track)):
            if frame.pts > max(needed):
                break
            if frame.pts in needed:
                width = bar_width(frame.to_image().convert("L"), clock["roi"])
                seen[frame.pts] = index, read_phase(width, calibrated["phase_width_bands"])
        time_base = track.time_base
    results = []
    for item in case["observations"]:
        first, last = (seen[pts] for pts in item["pts"])
        if last[0] != first[0] + 1:
            raise ValueError("用于核对的画面不相邻")
        row = dict(item)
        if "instance" in item:
            birth = spawns[item["instance"]]
            if birth["enemy_key"] != item["enemy"] or birth["route_index"] != item["route"]:
                raise ValueError("录像中的入口或兵种与实例绑定不符")
            model = birth["frame"]
        else:
            model = ready[item["ready_index"]]
        row["model_frame"] = model
        if item["dp"] < 99:
            frames = [(item["dp"] + item["spent"] - clock["initial_dp"]) * clock["frames_per_cost"] + sample[1]
                      for sample in (first, last)]
            row["independent_dp_window"] = frames
            if not frames[0] < model <= frames[1]:
                raise ValueError(f"遮盖费用所得模型帧 {model} 未落入观测窗口 {frames}")
        results.append(row)
    intervals = []
    for speed, pairs in ((1, case.get("continuous_normal_speed_pairs", [])), (2, case["continuous_double_speed_pairs"])):
        for a, b in pairs:
            left, right = results[a], results[b]
            elapsed = (right["pts"][1] - left["pts"][1]) * time_base
            projected = float(elapsed * 30 * speed)
            expected = right["model_frame"] - left["model_frame"]
            if abs(projected - expected) > 3:
                raise ValueError("连续播放窗口的两个出场时钟不相容")
            intervals.append(dict(pair=[a,b], speed=speed, video_seconds=float(elapsed), video_frame_equivalent=projected,
                                  independent_schedule_ticks=expected))
    speeds = menu_speed_levels()
    speed_menu, speed_normal, speed_double = speeds["levels"][:3]
    for pressed in case.get("paused_inputs_before_spawn", ()):
        spawn = results[pressed["spawn"]]
        button, resumed = pressed["input_pts"], pressed["resume_pts"]
        if button[1] >= resumed[0] or any(seen[b][0] != seen[a][0]+1 for a,b in (button,resumed)):
            raise ValueError("暂停中的按钮或恢复边界不符")
        speed = pressed["speed_after_resume"]
        if speed not in speeds["levels"] or resumed[0] > spawn["pts"][1]:
            raise ValueError("恢复速度或出场顺序不符")
        delays = [max(0,float(time_base*30*speed)*(t-r)) for t,r in product(spawn["pts"],resumed)]
        intervals.append(dict(**pressed, frozen_logic_frame_estimate=[
            floor(spawn["model_frame"]-max(delays)), ceil(spawn["model_frame"]-min(delays))]))
    for segment in case.get("normal_speed_menu_pairs", ()):
        left, right = (results[i] for i in segment["pair"])
        opened, closed = segment["open_pts"], segment["close_pts"]
        boundaries = [opened, closed]
        if "double_speed_pts" in segment:
            boundaries.append(segment["double_speed_pts"])
        if any(seen[end][0] != seen[start][0]+1 for start,end in boundaries):
            raise ValueError("面板或倍速切换边界不是两个相邻的呈现帧")
        elapsed, from_left, from_right = [], [], []
        for a,b,c,d,e in product(left["pts"], opened, closed, right["pts"], segment.get("double_speed_pts", [None])):
            fast = d if e is None else e
            if not a <= b <= c <= fast <= d:
                raise ValueError("录像中的时间边界次序错误")
            before = float(time_base*30) * ((b-a)*speed_normal + (c-b)*speed_menu)
            after = float(time_base*30) * ((fast-c)*speed_normal + (d-fast)*speed_double)
            elapsed.append(before+after)
            from_left.append(left["model_frame"]+before)
            from_right.append(right["model_frame"]-after)
        ticks = right["model_frame"] - left["model_frame"]
        if not min(elapsed) <= ticks <= max(elapsed):
            raise ValueError("用实包慢放速度换算出的录像区间与两次出场不符")
        # Intersect estimates from the two independently scheduled spawns. Round outwards
        # because a displayed spawn or input can straddle a simulation tick.
        lower = max(min(from_left), min(from_right))
        upper = min(max(from_left), max(from_right))
        if lower > upper:
            raise ValueError("两个出场时刻推算出的按钮区间不相交")
        intervals.append(dict(**segment, equivalent_ticks=[min(elapsed),max(elapsed)], independent_schedule_ticks=ticks,
                              estimated_close_logic_frames=[floor(lower),ceil(upper)]))
    return dict(video_sha256=calibrated["video_sha256"], observations=results, intervals=intervals, native_speed=speeds,
                scope="出场帧来自独立关卡调度。原片按独立可见信号定位时间，面板边沿和出场显影各占相邻两张画面。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.dumps(verify(args.case), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf-8")
    else:
        print(data, end="")
