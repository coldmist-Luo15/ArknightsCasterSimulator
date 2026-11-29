"""Extract selected presentation timestamps, NOT game logic frames.

Requires av (PyAV) and Pillow in the project venv. Use python -I.
All paths are arguments; decoded media is never imported or executed.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import av
import PIL
from PIL import Image, ImageDraw


def extract(video, out, requested):
    if out.exists():
        raise ValueError("Output already exists; refusing to overwrite")
    if not requested or any(not math.isfinite(t) or t < 0 for t in requested):
        raise ValueError("Supply finite nonnegative video timestamps in seconds")
    targets = sorted(set(requested))
    with video.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    out.mkdir(parents=True, exist_ok=False)
    records, tiles = [], []
    with av.open(str(video)) as container:
        stream = container.streams.video[0]
        metadata = {
            "video": str(video.resolve()), "sha256": digest,
            "av_version": av.__version__, "pillow_version": PIL.__version__,
            "width": stream.width, "height": stream.height,
            "average_rate": str(stream.average_rate),
            "time_base": str(stream.time_base), "start_time": stream.start_time,
            "duration_ticks": stream.duration,
            "selection_rule": "first decoded presentation time >= requested seconds",
            "time_origin": "stream PTS origin; not normalized; not game clock",
            "logic_frame_mapping": None, "status": "extracting", "frames": records,
        }
        index = 0
        for frame in container.decode(stream):
            if frame.pts is None:
                continue
            seconds = float(frame.pts * frame.time_base)
            while index < len(targets) and seconds >= targets[index]:
                filename = f"frame-{index:03d}.png"
                image = frame.to_image()
                image.save(out / filename)
                records.append({"requested_seconds": targets[index], "pts": frame.pts,
                                "time_base": str(frame.time_base), "actual_seconds": seconds,
                                "file": filename, "sha256": hashlib.sha256((out / filename).read_bytes()).hexdigest()})
                tile = Image.new("RGB", (640, 390), "#eeeeee")
                image.thumbnail((640, 360))
                tile.paste(image, ((640 - image.width) // 2, 30))
                ImageDraw.Draw(tile).text((10, 8), f"video PTS {seconds:.3f}s (request {targets[index]:.3f}s)", fill="black")
                tiles.append(tile)
                index += 1
            if index == len(targets):
                break
    metadata["unreached_seconds"] = targets[index:]
    metadata["status"] = "complete" if index == len(targets) else "incomplete"
    if tiles:
        sheet = Image.new("RGB", (640 * 3, 390 * ((len(tiles) + 2) // 3)), "white")
        for i, tile in enumerate(tiles):
            sheet.paste(tile, ((i % 3) * 640, (i // 3) * 390))
        sheet.save(out / "contact-sheet.jpg", quality=95)
    (out / "manifest.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if metadata["unreached_seconds"]:
        raise ValueError(f"Timestamps not reached: {metadata['unreached_seconds']}")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seconds", required=True, nargs="+", type=float)
    args = parser.parse_args()
    report = extract(args.video, args.out, args.seconds)
    print(json.dumps({k: report[k] for k in ("status", "width", "height", "average_rate")}, ensure_ascii=False))
    print(f"Extracted {len(report['frames'])} frames; game-frame mapping is unknown")


if __name__ == "__main__":
    main()
