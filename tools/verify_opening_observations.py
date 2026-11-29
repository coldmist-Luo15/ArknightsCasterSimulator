"""核对正式开局的连续视频帧、抽帧图像和观测表中的时间边界。"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

import av
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reconcile_contract_selection import digest, evidence_path


def verify_boundaries(observation, rows):
    boundaries = observation["boundaries"]
    if not boundaries or len(boundaries) != observation["boundary_count"]:
        raise ValueError("观测边界数量不符")
    previous = -1
    for boundary in boundaries:
        before, after = boundary["frames"]
        if not previous < before < after < len(rows) or after != before + 1:
            raise ValueError(f"边界顺序或相邻帧编号不符：{before}, {after}")
        times = [rows[i]["actual_seconds"] for i in (before, after)]
        if times != boundary["video_seconds"]:
            raise ValueError(f"边界时间与帧清单不符：{before}, {after}")
        previous = before


def verify(path):
    observation = json.loads(path.read_bytes())
    video_path = evidence_path(path.parent, observation["video_manifest"])
    video = json.loads(video_path.read_bytes())
    media = evidence_path(video_path.parent, video["file"])
    manifest_path = evidence_path(path.parent, observation["frame_manifest"])
    manifest = json.loads(manifest_path.read_bytes())
    if any(video[key] != observation[key] for key in ("bvid", "cid")):
        raise ValueError("录像 BV 或 CID 与观测表不符")
    if (media.stat().st_size != video["bytes"] or
            not digest(media) == video["sha256"] == manifest["sha256"] == observation["video_sha256"]):
        raise ValueError("原片大小或 SHA-256 不符")

    rows = manifest["frames"]
    window = observation["window"]
    start, end = window["pts_inclusive"]
    time_base = Fraction(window["video_time_base"])
    if (not rows or len(rows) != window["decoded_frames"] or
            manifest["status"] != "complete" or manifest["unreached_seconds"] or
            Fraction(manifest["time_base"]) != time_base or
            [start, end] != [rows[0]["pts"], rows[-1]["pts"]] or
            [float(t * time_base) for t in (start, end)] != window["video_seconds_inclusive"]):
        raise ValueError("抽帧清单的范围、数量、时基或完成状态不符")
    steps = [b["pts"] - a["pts"] for a, b in zip(rows, rows[1:])]
    if not steps or min(steps) <= 0 or [min(steps), max(steps)] != window["adjacent_pts_delta_ticks"]:
        raise ValueError("相邻帧的 PTS 间隔与观测表不符")
    verify_boundaries(observation, rows)

    decoded_count = 0
    with av.open(str(media)) as container:
        for frame in container.decode(video=0):
            if frame.pts is None or frame.time_base != time_base:
                raise ValueError("视频帧缺少有效的 PTS 或时基不符")
            if frame.pts > end:
                break
            if frame.pts < start:
                continue
            if decoded_count >= len(rows):
                raise ValueError("原片时间窗中含有额外帧")
            row = rows[decoded_count]
            seconds = float(frame.pts * time_base)
            name = f"frame-{decoded_count:03d}.png"
            if (row["file"] != name or frame.pts != row["pts"] or Fraction(row["time_base"]) != time_base
                    or seconds != row["actual_seconds"] or seconds != row["requested_seconds"]):
                raise ValueError(f"抽帧编号或 PTS 与连续解码不符：{name}")
            image_path = evidence_path(manifest_path.parent, name)
            if digest(image_path) != row["sha256"]:
                raise ValueError(f"PNG 的 SHA-256 不符：{name}")
            decoded = frame.to_image()
            with Image.open(image_path) as image:
                if (image.mode != decoded.mode or image.size != decoded.size
                        or image.tobytes() != decoded.tobytes()):
                    raise ValueError(f"PNG 像素与原片不符：{name}")
            decoded_count += 1
    if decoded_count != len(rows):
        raise ValueError(f"时间窗中实际解码 {decoded_count} 帧，清单记录 {len(rows)} 帧")
    return decoded_count, len(observation["boundaries"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    default_path = Path(__file__).resolve().parents[1] / "runs/2026-11-17-phase1b/opening-observations.json"
    parser.add_argument("observation", nargs="?", type=Path, default=default_path)
    frames, boundaries = verify(parser.parse_args().observation)
    print(f"原片、{frames} 张连续帧的 PTS、PNG 哈希和像素均一致，{boundaries} 组观测边界与帧号、时间一致。")
