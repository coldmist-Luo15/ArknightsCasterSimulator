"""Replay the frames around a skill charge using the ordinary JSON battle entry point."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.opening_replay import run_opening
from arkengine.opening_scene import PinnedTables


def verify(request):
    tables = PinnedTables()
    original = run_opening(request, tables=tables)
    first_events = original["mode_replay"]["scenarios"][0]["replay"]["events"]
    charge = next(e for e in first_events if e["kind"] == "cast_started" and e["mode"] == "S3")
    key = charge["apply_frame"]
    rows = []
    for stop in range(key-1, key+2):
        variant = deepcopy(request)
        buttons = [a for a in variant["actions"] if a.get("kind") == "skill"]
        if len(buttons) != 2:
            raise ValueError("需要一次开启和一次手动关闭的回放")
        buttons[-1]["frame"] = stop
        variant["end_frame"] = stop+30
        variant.pop("cost_sample_frames", None)
        variant.pop("sp_sample_frames", None)
        result = run_opening(variant, tables=tables)
        outcomes = []
        for branch in result["mode_replay"]["scenarios"]:
            events = branch["replay"]["events"]
            off, = (e for e in events if e["kind"] == "mode_changed" and e["cause"] == "stopped")
            next_cast, = (e for e in events if e["kind"] == "cast_started" and e["frame"] == off["frame"])
            first_gain = next(e for e in events if e["kind"] == "charge_gained" and e["frame"] > off["frame"])
            outcomes.append(dict(normal_at_stop=off["normal"], extra_at_stop=off["extra"],
                canceled_pending_spell=off["canceled_pending_spell"], next_cast_start=next_cast["frame"],
                next_cast_speed=next_cast["attack_speed"], next_gain=first_gain["frame"],
                next_storage=[first_gain["normal"], first_gain["extra"]]))
        if not outcomes or any(r != outcomes[0] for r in outcomes) or (
            outcomes[0]["extra_at_stop"], outcomes[0]["canceled_pending_spell"]) != (int(stop > key), stop <= key):
            raise ValueError("手动关技边界在可行生命分支中不一致")
        rows.append(dict(stop_input_frame=stop, **outcomes[0]))
    return dict(stage=request["stage_id"], cast_start=charge["frame"], baked_event=charge["baked_event_frame"],
                uninterrupted_gain=key, cases=rows,
                scope="完整场景输入，仅改变关技按键。相邻两帧的变体由模型运行，原片只含原来的关技手法。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(verify(json.loads(args.request.read_bytes())), indent=2, ensure_ascii=False)+"\n"
    if args.output:
        args.output.write_text(report, encoding="utf8")
    else:
        print(report, end="")
