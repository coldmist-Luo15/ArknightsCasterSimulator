"""Replay a player-only request and summarize skill admission, combat progress and settlement."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.opening_replay import run_opening


def verify(path):
    request = json.loads(path.read_bytes())
    if any("observed_outcome" in action for action in request["actions"]):
        raise ValueError("随机分支核对需要未预设结果的技能按钮")
    return summarize(path, request, run_opening(request))


def summarize(path, request, report):
    sp = report["skill_points_by_operator"]["char_4080_lin"]
    active = report.get("lin_s3", {})
    joint = sp.get("combined_incoming_sp") or {}
    selected = "lin_hit_talent_success" in request or "lin_hit_talent_seed" in request
    if selected:
        computed = {row["frame"]:row for row in sp["buttons"]}
        for check in joint["buttons"]:
            row = computed[check["frame"]]
            if check["possible_outcomes"] != [row["outcome"]] or check["before"] != [row["before"]]*2:
                raise ValueError(f"逐帧技力与独立联合受击账本不一致 F{row['frame']}")
    boundary = active.get("sp_button_boundary")
    buttons = list(sp["buttons"])
    if not selected and boundary and boundary.get("attempt"):
        buttons = [button for button in buttons if button["frame"] < boundary["frame"]]
        buttons.append(dict(boundary["attempt"], reason=boundary["reason"]))
    outcome = report.get("battle_outcome") or {}
    terminal = outcome.get("all_scenarios_defeated_by_frame")
    def before_end(frame):
        return terminal is None or frame <= terminal

    combat = []
    for scenario in report["mode_replay"]["scenarios"]:
        replay = scenario["replay"]
        life = replay["enemy_lifecycle"]
        through = min(life["through_frame"], terminal) if terminal is not None else life["through_frame"]
        combat.append(dict(through_frame=through, stop="defeat" if through == terminal else replay["stop"],
                           kills=sum(e["finished_by_frame"] <= through for e in life["finishes"]),
                           exits=[e for e in life["exits"] if e["frame"] <= through]))
    return dict(request=path.name, lin_hit_talent_success=sp.get("lin_hit_talent_success"),
                lin_hit_talent_seed=request.get("lin_hit_talent_seed"),
                ready_frames=[f for f in sp["ready_frames"] if before_end(f)] if selected else None,
                buttons=[r for r in buttons if before_end(r["frame"])],
                skill_point_checks=[r for r in joint.get("buttons", []) if before_end(r["frame"])],
                skill_point_checks_through=min(terminal, joint["through_frame"]) if terminal is not None and joint else joint.get("through_frame"),
                skill_point_boundary=active.get("sp_button_boundary"),
                received_hits=[r for r in sp.get("hit_credits", []) if before_end(r["frame"])], combat=combat,
                battle_outcome=report.get("battle_outcome"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(verify(args.request), ensure_ascii=False, indent=2)+"\n", encoding="utf8")
