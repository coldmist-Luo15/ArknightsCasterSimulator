"""把从模拟回放核实的操作按同一帧序导出给打轴器和玩家。"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path


def integer(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} 必须为非负整数")
    return value


def position(row, col):
    index = integer(row, "row") + 1
    letters = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return f"{letters}{integer(col, 'col') + 1}"


def cell(value):
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def window_note(node):
    if not node["nominal_wins"]:
        return "本批准点无胜例"
    window = node["accepted_window"]
    if window is None:
        outcome = node["outcome_window"]
        if outcome and (outcome["early_frames"] or outcome["late_frames"]):
            return f"F{outcome['first_frame']}–F{outcome['last_frame']} 保住整局胜例，按键待核"
        return "操作窗口待核"
    early, late = window["early_frames"], window["late_frames"]
    pressed = node["nominal_accepted_wins"]
    partial = [s for s in node.get("symmetric_windows", ()) if 0 < s["accepted_wins"] < pressed]
    if early or late:
        margins = [f"可早 {early} 帧"] if early else []
        if late:
            margins.append(f"可晚 {late} 帧")
        text = "、".join(margins) + f"（F{window['first_frame']}–F{window['last_frame']}）"
    else:
        adjacent = [s for s in node["offsets"] if abs(s["offset"]) == 1]
        if len(adjacent) == 2 and all(s["retained_wins"] < node["nominal_wins"] and not s["unsettled"] for s in adjacent):
            text = "本批早、晚 1 帧均损失准点胜例"
        else:
            text = "按原帧，邻帧容错待核"
    if partial:
        bands = [partial[-1]] if partial[0]["accepted_wins"] == partial[-1]["accepted_wins"] else [partial[0], partial[-1]]
        for band in bands:
            text += f"，±{band['radius_frames']} 帧内仍有 {band['accepted_wins']}/{pressed} 个原胜例都能按出并通关"
    if pressed < node["nominal_wins"]:
        text += f"，准点有 {pressed}/{node['nominal_wins']} 个胜例确认按出"
    return text


def render(axis, windows=None, optimization=None):
    steps = []
    for step in axis["steps"]:
        frame = integer(step["frame"], "frame")
        seconds, ff = divmod(frame, 30)
        minutes, ss = divmod(seconds, 60)
        operation = step["operation"].strip()
        if not operation:
            raise ValueError("操作说明不能为空")
        if "row" in step or "col" in step:
            operation += " · " + position(step["row"], step["col"])
        if step.get("direction"):
            operation += " 朝" + {"UP": "上", "DOWN": "下", "LEFT": "左", "RIGHT": "右"}[step["direction"]]
        phase = "—"
        bar = step.get("cost_bar") or {}
        if "frame_in_cycle" in bar:
            k = integer(bar["frame_in_cycle"], "frame_in_cycle")
            length = integer(bar["cycle_length"], "cycle_length")
            if k >= length:
                raise ValueError("回费帧序超出本周期")
            phase = f"{k}/{length - 1}"
        elif bar.get("stopped_at_cap"):
            phase = "费用封顶"
        steps.append((frame, f"{minutes:02}:{ss:02}:{ff:02}", operation, phase, step.get("cost", "—")))
    if not steps:
        raise ValueError("没有已核实的操作可导出")
    steps.sort(key=lambda item: item[0])  # 保留输入中已核实的同帧执行先后。
    nodes = []
    for frame, group in groupby(steps, key=lambda item: item[0]):
        nodes.append({"frame": frame, "name": " → ".join(item[2] for item in group), "color": "#4682b4"})
    lines = [f"# {axis['title']}", "", axis["setup"], "", axis["result"], ""]
    notes = {}
    if optimization is not None:
        if [s["frame"] for s in axis["steps"]] != [n["frame"] for n in optimization["nodes"]]:
            raise ValueError("核实操作的帧序与精修后的请求不一致")
        final = optimization["final_after"]
        if not optimization["final_inputs_confirmed"] or final["unsettled_count"] or final["pruned_count"]:
            raise ValueError("终验中仍有未确认的输入、剪枝或未结算种子")
        wins, total = final["pass_count"], final["evaluated_seeds"]
        lines.extend([f"独立终验 {wins}/{total}（{wins/total:.1%}）。关键机制与参战范围通过本次回放检查。", ""])
        fail = final["failure_summary"]
        if fail["failed_seeds"]:
            leaks = "、".join(f"{enemy}（{n} 次）" for enemy, n in fail["frequent_leaked_enemies"])
            frames = "、".join(f"F{f}（{n} 局）" for f, n in fail["first_leak_frames"])
            lines.extend([f"失败 {fail['failed_seeds']} 局。高频首漏 {frames or '未记录'}。漏怪 {leaks or '未记录'}。", ""])
        packs = {e["index"]: f"暂停包 {p} 第 {j} 手" for p, pack in enumerate(optimization["pause_packs"], 1)
                 for j, e in enumerate(pack, 1)}
        for i, node in enumerate(optimization["nodes"]):
            window = node["window"]
            measured = f"F{window[0]}–F{window[1]}" if window else "待取得同组胜例窗口"
            category = "确定性" if node["node_type"] == "deterministic" else "概率敏感"
            cue = axis["steps"][i].get("anchor") or ("就绪即按" if node["ready_anchor"] else "按实测费用尺")
            manual = [s for s in (packs.get(i), "暂停卡帧" if node["precise_pause"] else None) if s]
            notes[i] = " | ".join(cell(s) for s in (cue, category, measured, "，".join(manual) or "—"))
    if windows is not None:
        counts = Counter(item[0] for item in steps)
        for node in windows["nodes"]:
            frame = node["frame"]
            if frame in counts:
                if not node["whole_node"] or len(node["planned_inputs"]) != counts[frame]:
                    notes[frame] = "未核实整段窗口"
                else:
                    notes[frame] = ("整段" if counts[frame] > 1 else "") + window_note(node)
        sample = (f"固定种子对 {windows['seed_pair'][0]} / {windows['seed_pair'][1]}"
                  if windows.get("seed_pair") else f"{windows['trials']} 组种子，抽样编号 {windows['sample_seed']}")
        lines.extend([f"逐节点测试使用{sample}，准点通关 {windows['nominal_wins']}/{windows['trials']} 局。"
                      "每次只移动一处，其余操作照原轴。下表列出逐帧保住原胜例且已核对按键的范围。", ""])
    header = "| 分:秒:帧 | 逻辑帧 | 费用条 | 费用 | 具体操作 |"
    rule = "|---|---:|---|---|---|"
    if optimization is not None:
        header = "| 序号 " + header + " 触发锚点 | 节点类型 | 实测窗口 | 暂停操作 |"
        rule = "|---:" + rule + "---|---|---|---|"
    lines.extend([header + (" 已测容错 |" if windows is not None else ""),
                  rule + ("---|" if windows is not None else "")])
    previous = None
    for i, (frame, stamp, op, phase, cost) in enumerate(steps):
        row = f"| {stamp} | F{frame} | {phase} | {cell(cost)} | {cell(op)} |"
        if optimization is not None:
            row = f"| {i+1} " + row + " " + notes[i] + " |"
        if windows is not None:
            note = notes.get(frame, "未核实整段窗口") if previous != frame else "同帧接上手"
            row += f" {cell(note)} |"
        lines.append(row)
        previous = frame
    lines.extend(["", "从开局 F0 计时，每秒 30 帧。费用条按本轮实际长度显示，31 帧周期的末格为 30/30。"])
    return json.dumps(nodes, ensure_ascii=False, indent=2) + "\n", "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("axis", type=Path, help="已核实的操作记录 JSON")
    parser.add_argument("--out", required=True, type=Path, help="本次打图的交付目录")
    evidence = parser.add_mutually_exclusive_group()
    evidence.add_argument("--windows", type=Path, help="逐节点扫描生成的 JSON，用于在人工表上注明已测容错")
    evidence.add_argument("--optimization", type=Path, help="精修报告 optimization_report.json，配合同轴的 --request")
    parser.add_argument("--request", type=Path, help="核对窗口所用的原请求，默认取操作记录同目录的 request.json")
    args = parser.parse_args()
    axis = json.loads(args.axis.read_bytes())
    windows = json.loads(args.windows.read_bytes()) if args.windows else None
    optimization = json.loads(args.optimization.read_bytes()) if args.optimization else None
    if windows is not None or optimization is not None:
        if windows is not None and windows.get("mode") != "one_node_at_a_time":
            parser.error("--windows 需要 --scan-nodes 生成的报告")
        request_file = args.request or args.axis.with_name("request.json")
        if not request_file.is_file():
            parser.error("请用 --request 指向这份操作记录的模拟请求，以匹配逐帧窗口")
        request = json.loads(request_file.read_bytes())
        encoded = json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        report = optimization if optimization is not None else windows
        if sha256(encoded).hexdigest() != report.get("request_sha256"):
            parser.error("窗口来自不同的模拟请求，请使用本轴的逐节点报告")
        if optimization is not None and [s["frame"] for s in axis["steps"]] != [a["frame"] for a in request["actions"]]:
            parser.error("操作记录须按精修请求的每手顺序填写")
    ruler, table = render(axis, windows, optimization)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "costbarruler.json").write_text(ruler, encoding="utf-8")
    (args.out / "操作轴.md").write_text(table, encoding="utf-8")


if __name__ == "__main__":
    main()
