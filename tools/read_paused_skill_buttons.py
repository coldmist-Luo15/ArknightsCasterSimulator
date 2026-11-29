"""Read the playback control on either side of P146 skill-panel dismissals."""
import argparse
import hashlib
import json
from pathlib import Path

import av
from PIL import ImageStat


RUN = Path(__file__).resolve().parents[1] / "runs/2026-11-19-mode-replay"
# Consecutive source pictures: panel visible, then dismissed. The early pairs
# have an independent DP-clock measurement in the two video-result files.
EARLY = [
    ("黑键", "READY", 392400, 392928), ("黑键", "STOP", 419616, 420160),
    ("黑键", "READY", 723392, 723920), ("黑键", "STOP", 748480, 749008),
    ("林", "READY", 944416, 944944), ("黑键", "READY", 979648, 980176),
]
TRIANGLE = (1077, 83, 1080, 86)
BARS = (1086, 75, 1089, 78)


def read():
    panels = json.loads((RUN / "late-skill-panels.json").read_bytes())
    video = RUN / panels["video"]
    with video.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == panels["video_sha256"]
    frames = {}
    for file in (RUN.parent / "2026-11-19-skill-recovery/video-result.json", RUN / "later-buttons-video-result.json"):
        report = json.loads(file.read_bytes())
        frames.update({r["pts"]:r["cost_clock_frame"] for r in report["observations"]})
    cases = [dict(operator=op, button=btn, pts=[a,b], logic_frames=[frames[a],frames[b]]) for op,btn,a,b in EARLY]
    for r in panels["observations"]:
        cases.append(dict(operator="林" if r["operator_id"]=="char_4080_lin" else "黑键", button=r["visual_button"],
                          pts=r["pts"], logic_frames=r["logic_frames_if_natural_dp"],
                          **({"action":r["confirmed_action"]} if "confirmed_action" in r else {})))
    samples = {}
    with av.open(str(video)) as container:
        stream = container.streams.video[0]
        for case in cases:
            a,b = case["pts"]
            container.seek(a, stream=stream)
            pts = []
            for f in container.decode(stream):
                if f.pts < a:
                    continue
                if f.pts > b:
                    break
                pts.append(f.pts)
                im = f.to_image().convert("L")
                triangle, bars = [round(ImageStat.Stat(im.crop(box)).mean[0],1) for box in (TRIANGLE,BARS)]
                control = ("play" if triangle > 200 and bars < 100 else
                           "pause" if bars > 200 and triangle < 120 else "unclassified")
                samples[f.pts] = dict(playback_control=control, triangle_luma=triangle, bars_luma=bars)
            assert pts == case["pts"], (case,pts)
            case["samples"] = [samples[t] for t in pts]
    return dict(video_sha256=panels["video_sha256"], triangle_roi=TRIANGLE, bars_roi=BARS, observations=cases,
                interpretation="play为可恢复播放的三角键，表示当前暂停；pause为可暂停的双杠键，表示当前播放。采样只判定对应原片的状态，两张画面之间的短暂宏操作仍可能未被拍到。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(read(), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(result,encoding="utf-8")
    else:
        print(result,end="")
