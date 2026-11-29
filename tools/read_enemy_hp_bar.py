"""Measure the solid orange portion of a visible enemy HP bar in calibrated recording frames."""
import argparse
from fractions import Fraction
import hashlib
from itertools import groupby
import json
from pathlib import Path
from statistics import median

import av
from PIL import Image, ImageDraw

from read_cost_bar_clock import bar_width, read_phase


def solid_widths(image, rect):
    # The grey damage trail and yellow energy pips use different colors.
    left, top, right, bottom = rect
    widths = []
    for y in range(top, bottom):
        colors = image.crop((left, y, right, y+1)).get_flattened_data()
        orange = [i for i,(r,g,b) in enumerate(colors) if r-g > 55 and g-b > 25 and g < 160 and r > 150]
        runs = (list(group) for _,group in groupby(enumerate(orange), lambda pair:pair[1]-pair[0]))
        widths.append(max((len(run) for run in runs), default=0))
    return widths


def measure(path, picture=None):
    case = json.loads(path.read_bytes())
    clock = json.loads((path.parent / case["clock_case"]).read_bytes())
    calibrated = json.loads((path.parent / case["clock_result"]).read_bytes())
    video = path.parent / clock["video"]
    with video.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != clock["video_sha256"] or digest != calibrated["video_sha256"]:
        raise ValueError("费用标定与血条取样的原片不一致")
    wanted = {row["pts"]:row for row in case["samples"]}
    rows, tiles = [], []
    with av.open(str(video)) as c:
        track = c.streams.video[0]
        if Fraction(clock["time_base"]) != track.time_base or [track.width,track.height] != clock["resolution"]:
            raise ValueError("原片尺寸或时基不同")
        c.seek(min(wanted), stream=track)
        for f in c.decode(track):
            if f.pts > max(wanted):
                break
            if f.pts not in wanted:
                continue
            item = wanted[f.pts]
            image = f.to_image()
            phase = read_phase(bar_width(image.convert("L"), clock["roi"]), calibrated["phase_width_bands"])
            if phase is None or item["dp"] >= case["dp_cap"]:
                raise ValueError("费用条不能唯一定位该样本")
            tick = (item["dp"] + case["spent"] - clock["initial_dp"]) * clock["frames_per_cost"] + phase
            widths = solid_widths(image, item["bar_roi"])
            rows.append(dict(pts=f.pts, frame=tick, solid_widths=widths, median_pixels=median(widths)))
            if picture:
                crop = image.crop(case["actor_roi"])
                tile = Image.new("RGB", (crop.width*2, crop.height*2+40), "white")
                tile.paste(crop.resize((crop.width*2, crop.height*2)), (0,40))
                ImageDraw.Draw(tile).text((4,13), f"F{tick} / PTS {f.pts} / {median(widths):g}px", fill="black")
                tile.paste(image.crop((477,50,557,72)), (tile.width-81,1))
                tiles.append(tile)
    if len(rows) != len(wanted):
        raise ValueError("原片未解出所有指定样本")
    if tiles:
        w,h = tiles[0].size
        sheet = Image.new("RGB", (w*len(tiles), h), "white")
        for i,tile in enumerate(tiles):
            sheet.paste(tile, (w*i,0))
        sheet.save(picture)
    return dict(video_sha256=digest, target=case["target"], samples=rows,
                interpretation="橙色实血段的像素宽度。范围只含同一目标的血条，数值用于独立核对扣血幅度。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--picture", type=Path)
    args = parser.parse_args()
    data = json.dumps(measure(args.case, args.picture), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(data, encoding="utf-8")
    else:
        print(data, end="")
