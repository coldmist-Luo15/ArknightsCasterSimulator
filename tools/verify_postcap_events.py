"""用实际入场和原片速度换算满费后击杀显示、炮口与热束的观察窗口。"""
import argparse
from bisect import bisect_left
import hashlib
import json
from math import ceil, floor
from pathlib import Path

import av
from PIL import ImageChops

from verify_postcap_inputs import elapsed


def orange_bar(image, box):
    left, top, right, bottom = box
    matches = []
    pixels = image.load()
    for y in range(top, bottom):
        start = None
        for x in range(left, right):
            red, green, blue = pixels[x, y]
            orange = red > 185 and red > green * 1.32 and 82 < green < 172 and blue < 113
            if orange and start is None:
                start = x
            if not orange and start is not None:
                if 733 <= start <= 746 and x - start >= 48:
                    matches.append((start, x - start, y))
                start = None
    left, width, _ = max(matches, key=lambda row: row[1])
    y = min(y for _, span, y in matches if span >= width - 2)
    return dict(x=left, y=y, orange_width=width)


def verify(path):
    def read(name):
        return json.loads((path.parent / name).read_bytes())

    case = read(path.name)
    observation = read(case["video_observations"])
    early, late, config = (read(case[name]) for name in ("early_clock", "late_clock", "late_rates"))
    video = path.parent / observation["video"]
    with video.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    assert digest == observation["video_sha256"] == early["video_sha256"] == late["video_sha256"]
    slow, normal, fast, _ = early["native_speed"]["levels"]
    edges = []
    for row in early["intervals"]:
        if "estimated_close_logic_frames" in row:
            edges.extend([(row["open_pts"], slow), (row["close_pts"], normal)])
        if "double_speed_pts" in row:
            edges.append((row["double_speed_pts"], fast))
    rates = {0: 0, 0.2: slow, 1: normal, 2: fast}
    edges.extend((r["pts"], rates[r["rate"]]) for r in config["speed_edges"])
    assert all(left[1] < right[0] for (left, _), (right, _) in zip(edges, edges[1:]))
    start, = (r for r in early["observations"] if r.get("instance") == case["start_anchor"])
    anchors = [(r["pts"], r["instance"], r["model_frame"]) for r in early["observations"]
               if r.get("instance") and r["pts"][0] >= start["pts"][0]]
    anchors.extend((r["pts"], r["instance"], r["native_birth_frame"]) for r in late["births"][1:])
    starts = [a[0][0] for a in anchors]

    counts = [r for r in observation["observed_rows"] if r["pts"][0] >= starts[0]]
    watched = case["bomber"]["events"]
    pairs = [r["pts"] for r in counts + watched]
    bars = {}
    needed = {p for pair in pairs for p in pair} | set(case["bomber"]["hp_bar_pts"])
    final = case["speed_and_play_control"]
    needed.update(final["pts"])
    seen = {}
    glyph = None
    worst_agreement = 1.0
    checked_frames = 0
    with av.open(str(video)) as container:
        track = container.streams.video[0]
        time_base = track.time_base
        container.seek(min(needed), stream=track)
        for i, frame in enumerate(container.decode(track)):
            pts = frame.pts
            if pts in needed:
                seen[pts] = i
            if pts in case["bomber"]["hp_bar_pts"]:
                bars[pts] = orange_bar(frame.to_image(), case["bomber"]["position_box"])
            if final["pts"][0] <= pts <= final["pts"][1]:
                sample = frame.to_image().crop(final["box"]).convert("L").point(lambda x: 255 if x > final["threshold"] else 0)
                if glyph is None:
                    glyph = sample
                changed = ImageChops.difference(glyph, sample).histogram()[255]
                support = max(glyph.histogram()[255], sample.histogram()[255])
                worst_agreement = min(worst_agreement, 1 - changed / support)
                checked_frames += 1
            if pts >= max(needed):
                break
    assert seen.keys() == needed and all(seen[b] == seen[a] + 1 for a, b in pairs)
    assert worst_agreement >= final["minimum_glyph_agreement"]

    def estimate(pts):
        pos = bisect_left(starts, pts[0])
        adjacent = anchors[max(0, pos - 1):min(len(anchors), pos + 1)]
        estimates = []
        for pair, instance, native in adjacent:
            timing = elapsed(pair, pts, edges, normal, time_base)
            estimates.append(dict(instance=instance, logic_frames=[native + x for x in timing]))
        interval = [max(floor(r["logic_frames"][0]) for r in estimates),
                    min(ceil(r["logic_frames"][1]) for r in estimates)]
        if interval[0] > interval[1]:
            raise ValueError(f"相邻出场给出的时间窗不相交 {pts} {estimates}")
        return dict(estimated_logic_frames=interval, anchor_estimates=estimates)

    counter = []
    for r in counts:
        row = dict(before=r["before"], after=r["after"], pts=r["pts"], **estimate(r["pts"]))
        if counter:
            previous = counter[-1]
            if previous["after"] != r["before"]:
                raise ValueError("相邻计数之间有缺口")
            low, high = elapsed(previous["pts"], r["pts"], edges, normal, time_base)
            row["since_previous_display"] = dict(
                previous_after=previous["after"], previous_pts=previous["pts"],
                elapsed_logic_frames=[max(0, floor(low)), ceil(high)])
        counter.append(row)

    return dict(video_sha256=digest, time_base=str(time_base), counter=counter,
                final_play_control=dict(pts=final["pts"], frames_checked=checked_frames, worst_glyph_agreement=worst_agreement),
                bomber=dict(instance=case["bomber"]["instance"], events=[dict(**e, **estimate(e["pts"])) for e in watched],
                            hp_bar=[dict(pts=p, **record) for p, record in bars.items()]),
                scope="区间给出画面显示的逻辑时间；首次可见位移取整到一个视频像素。最终出场之后的计数只有前方出场锚点。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    record = json.dumps(verify(args.case), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(record, encoding="utf8")
    else:
        print(record, end="")
