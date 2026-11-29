"""Read a regular natural-DP clock from the visible HUD of a pinned recording."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from statistics import median

import av
from PIL import Image


def bar_width(image, roi):
    bar = image.crop(roi["bar"])
    reference = sorted(image.crop(roi["icon"]).get_flattened_data())
    light = reference[int(0.95 * len(reference))]
    dark = median(image.crop(roi["background"]).get_flattened_data())
    if light - dark < 60:
        return None
    threshold = (light + dark) / 2
    widths = []
    for y in range(bar.height):
        row = bar.crop((0, y, bar.width, y+1)).get_flattened_data()
        end = next((i for i, value in enumerate(row) if value < threshold), len(row))
        if any(value >= threshold for value in row[end+1:]):
            continue  # A pointer or overlay can split an otherwise solid bar.
        widths.append(end)
    if len(widths) <= bar.height // 2 or max(widths) - min(widths) > 2:
        return None
    return median(widths)


def phase_bands(widths, count):
    groups = []
    for width in sorted({w for w in widths if w is not None}):
        if not groups or width - groups[-1][-1] > 1:
            groups.append([])
        groups[-1].append(width)
    if len(groups) != count or groups[0][0] != 0 or count < 2:
        raise ValueError("标定窗口未得到从空条开始的完整相位组")
    pitch = median(groups[-1]) / (count - 1)
    if any(abs(width - i * pitch) > 1.25 for i, group in enumerate(groups) for width in group):
        raise ValueError("条长与等间距相位不符")
    return [(g[0], g[-1]) for g in groups]


def read_phase(width, bands):
    if width is not None:
        matches = [i for i, (lo, hi) in enumerate(bands) if lo - 1 <= width <= hi + 1]
        if len(matches) == 1:
            return matches[0]
    return None


def measure(path):
    case = json.loads(path.read_bytes())
    video = path.parent / case["video"]
    with video.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != case["video_sha256"]:
            raise ValueError("参考视频 SHA-256 不符")
    samples = {}
    start, end = case["window_pts"]
    requested = {item["pts"] for item in case["observations"]}
    windows = [*case["calibration_pts"], case["pause_pts"]]
    with av.open(str(video)) as container:
        stream = container.streams.video[0]
        if ([stream.width, stream.height] != case["resolution"]
                or stream.time_base != Fraction(case["time_base"])):
            raise ValueError("视频画幅或 PTS 时基不符")
        container.seek(start, stream=stream)
        for frame in container.decode(stream):
            if frame.pts < start:
                continue
            if frame.pts > end:
                break
            if frame.pts not in requested and not any(lo <= frame.pts <= hi for lo, hi in windows):
                continue
            rgb = frame.reformat(format="rgb24")
            plane = rgb.planes[0]
            image = Image.frombytes("RGB", (rgb.width, rgb.height), bytes(plane), "raw", "RGB", plane.line_size)
            samples[frame.pts] = bar_width(image.convert("L"), case["roi"])
    calibration = [w for pts, w in samples.items() if any(
        lo <= pts <= hi for lo, hi in case["calibration_pts"])]
    period = case["frames_per_cost"]
    bands = phase_bands(calibration, period)
    observed = []
    for item in case["observations"]:
        pts = item["pts"]
        if any(lo <= pts <= hi for lo, hi in case["calibration_pts"]):
            raise ValueError("事件观测与标定采样重叠")
        width = samples[pts]
        phase = read_phase(width, bands)
        cost_units = None if phase is None else item["dp"] * period + phase
        ticks = None if cost_units is None else cost_units + (item["spent"] - case["initial_dp"]) * period
        observed.append(dict(item, width_pixels=width, phase=phase, cost_units=cost_units, cost_clock_frame=ticks))
    lo, hi = case["pause_pts"]
    paused = [read_phase(w, bands) for pts, w in samples.items() if lo <= pts <= hi]
    if lo not in samples or hi not in samples or not paused:
        raise ValueError("暂停区间未完全解码")
    return dict(video_sha256=case["video_sha256"], origin="initial_natural_DP_cycle_phase_zero",
                frames_per_cost=period, calibration_samples=len(calibration),
                measured_calibration_samples=sum(w is not None for w in calibration),
                phase_width_bands=bands, observations=observed,
                pause=dict(pts=[lo, hi], presentation_frames=len(paused),
                           unreadable=paused.count(None), phases=sorted({p for p in paused if p is not None})))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(measure(args.case), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf8")
    else:
        print(report, end="")
