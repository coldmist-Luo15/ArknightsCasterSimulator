"""Reconcile manually observed CC-v2 nodes against a frozen site response.

This is an evidence check, NOT a game contract evaluator or legality proof.
Bonus arithmetic follows the captured site's be()/j() functions, then checks
against independently transcribed video subtotals and total. It never searches
for a selection that happens to fit the score.
"""
import argparse
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

import av
from PIL import Image


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def unique(rows, key):
    result = {}
    for row in rows:
        value = row[key]
        if value in result:
            raise ValueError(f"Duplicate {key}: {value}")
        result[value] = row
    return result


def reconcile(data, observation):
    if data["mapId"] != observation["map_id"]:
        raise ValueError("Map ID mismatch")
    nodes, runes, packs = (unique(data[name], key) for name, key in
                           (("nodes", "id"), ("runes", "runeId"), ("packs", "id")))
    groups = unique(observation["groups"], "pack_id")
    if set(groups) != set(packs):
        raise ValueError("Observed groups do not cover all source packs")
    selected = [node for group in groups.values() for node in group["selected_node_ids"]]
    if len(selected) != len(set(selected)):
        raise ValueError("Duplicate selected node")
    if set(selected) - nodes.keys():
        raise ValueError("Unknown selected node")
    selected = set(selected)
    exclusive = defaultdict(list)
    for nid in selected:
        node = nodes[nid]
        if node["nodeType"] != "NORMAL" or node["runeId"] not in runes:
            raise ValueError("Selected node is not a valid rune node")
        if node.get("mutualExclusionGroup"):
            exclusive[node["mutualExclusionGroup"]].append(nid)
    conflicts = {key: ids for key, ids in exclusive.items() if len(ids) > 1}
    if conflicts:
        raise ValueError(f"Mutual exclusion conflict: {conflicts}")
    result = []
    for pid, pack in packs.items():
        chosen = set(groups[pid]["selected_node_ids"])
        if any(nodes[nid]["slotPackId"] != pid for nid in chosen):
            raise ValueError("Observed node assigned to wrong pack")
        members = [n for n in nodes.values() if n.get("slotPackId") == pid and n["nodeType"] == "NORMAL"]
        if not members:
            raise ValueError("Empty/unknown pack cannot be scored")
        scores = {n["id"]: runes[n["runeId"]]["score"] for n in members}
        if any(type(score) is not int or score < 0 for score in scores.values()):
            raise ValueError("Unexpected node score")
        subtotal = sum(scores[nid] for nid in chosen)
        if subtotal != groups[pid]["observed_node_subtotal"]:
            raise ValueError(f"Observed subtotal mismatch for {pid}")
        partitions = defaultdict(list)
        for n in members:
            partitions[n.get("mutualExclusionGroup")].append(n["id"])
        maximum = 0
        qualifies = True
        for group, ids in partitions.items():
            if group is None:
                maximum += sum(scores[nid] for nid in ids)
                qualifies = qualifies and all(nid in chosen for nid in ids)
            else:
                top = max(scores[nid] for nid in ids)
                maximum += top
                qualifies = qualifies and any(nid in chosen and scores[nid] == top for nid in ids)
        bonus = pack["rewardScore"] if qualifies else 0
        if type(bonus) is not int or bonus < 0:
            raise ValueError("Unexpected pack bonus")
        selections = []
        for n in members:
            rune = runes[n["runeId"]]
            selections.append({"node_id": n["id"], "selected": n["id"] in chosen,
                               "rune_id": n["runeId"], "score": rune["score"],
                               "name": rune["runeName"], "description": rune["description"],
                               "mutual_exclusion_group": n.get("mutualExclusionGroup"),
                               "raw_packed_rune": rune["packedRune"]})
        result.append({"pack_id": pid, "name": pack["slotPackName"], "subtotal": subtotal,
                       "site_maximum": maximum, "bonus": bonus, "nodes": selections,
                       "observation": groups[pid]})
    base = sum(p["subtotal"] for p in result)
    bonus = sum(p["bonus"] for p in result)
    if base + bonus != observation["observed_score"]:
        raise ValueError("Observed total mismatch; do not invent missing selections")
    return {"schema_version": 1, "status": "observed_selection_reconciled_not_executable",
            "map_id": data["mapId"], "selected_count": len(selected),
            "node_score": base, "pack_bonus": bonus, "total": base + bonus,
            "groups": result, "strict_battle_ready": False,
            "limits": observation.get("limits", []) + [
                "网站packedRune可能省略选择器等字段，不能直接作为完整运行配置。",
                "未验证原生计分实现、跨局解锁、活动阶段和执行规则；此工具不是合法性证明。",
                "绿色完成勾和COMPLETED文字不是当前选择，未用它们自动选择节点。",
            ]}


def verified_response(snapshot, name):
    manifest = json.loads((snapshot / "manifest.json").read_bytes())
    record = unique(manifest["sources"], "file")[name]
    path = evidence_path(snapshot, name)
    if path.stat().st_size != record["bytes"] or digest(path) != record["sha256"]:
        raise ValueError(f"Response length or SHA256 mismatch: {name}")
    return json.loads(path.read_bytes()), record


def evidence_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Path escapes evidence directory: {name}")
    return path


def verify_decoded_frames(media, verified):
    pending = iter(sorted(verified, key=lambda row: row["requested_seconds"]))
    target = next(pending, None)
    with av.open(str(media)) as container:
        for frame in container.decode(video=0):
            if target is None:
                break
            if frame.pts is None or float(frame.pts * frame.time_base) < target["requested_seconds"]:
                continue
            decoded = frame.to_image()
            while target and float(frame.pts * frame.time_base) >= target["requested_seconds"]:
                if frame.pts != target["pts"] or frame.time_base != Fraction(target["time_base"]):
                    raise ValueError("Recorded PTS is not the first decoded frame at the requested time")
                with Image.open(target["path"]) as image:
                    if (image.size != decoded.size or image.mode != decoded.mode
                            or image.tobytes() != decoded.tobytes()):
                        raise ValueError(f"Decoded video pixels differ from {target['path']}")
                target = next(pending, None)
    if target is not None:
        raise ValueError("Requested time beyond decoded video")


def verify_frames(root, observation):
    video_manifest = evidence_path(root, observation["video_manifest"])
    video = json.loads(video_manifest.read_bytes())
    if any(video[k] != observation[k] for k in ("bvid", "cid")):
        raise ValueError("Video BV or CID mismatch")
    media = evidence_path(video_manifest.parent, video["file"])
    if media.stat().st_size != video["bytes"] or digest(media) != video["sha256"]:
        raise ValueError("Video length or SHA256 mismatch")

    playback = evidence_path(root, video_manifest.parent / video["source_metadata"])
    response, source = verified_response(playback.parent, playback.name)
    for key in ("url", "resolved_url"):
        url = urlsplit(source[key])
        query = parse_qs(url.query)
        if ((url.scheme, url.netloc, url.path) != ("https", "api.bilibili.com", "/x/player/playurl")
                or query.get("bvid") != [video["bvid"]] or query.get("cid") != [str(video["cid"])]):
            raise ValueError("Playback request BV or CID mismatch")
    data = response["data"]
    if (response["code"] != 0 or data["quality"] != video["quality"]
            or [item["size"] for item in data["durl"]] != [video["bytes"]]):
        raise ValueError("Playback response quality or media size mismatch")

    verified = []
    for group in observation["groups"]:
        path = evidence_path(root, group["frame_manifest"])
        manifest = json.loads(path.read_bytes())
        if manifest["sha256"] != video["sha256"]:
            raise ValueError("Frame manifest refers to a different video")
        frames = unique(manifest["frames"], "file")
        names = group["frame_files"]
        if not names or len(names) != len(group["video_seconds"]):
            raise ValueError("Each group needs a frame for each requested time")
        for name, requested in zip(names, group["video_seconds"]):
            frame = frames[name]
            actual = float(frame["pts"] * Fraction(frame["time_base"]))
            if (not math.isfinite(requested) or requested < 0 or requested != frame["requested_seconds"]
                    or actual != frame["actual_seconds"] or actual < requested):
                raise ValueError("Frame observation time or PTS mismatch")
            image = evidence_path(path.parent, name)
            if digest(image) != frame["sha256"]:
                raise ValueError("Frame SHA256 mismatch")
            verified.append({"pack_id": group["pack_id"], "path": str(image),
                             "requested_seconds": requested, "actual_seconds": actual,
                             "pts": frame["pts"], "time_base": frame["time_base"],
                             "sha256": frame["sha256"], "video_sha256": video["sha256"]})
    verify_decoded_frames(media, verified)
    recording = {k: video[k] for k in ("bvid", "cid", "quality", "bytes", "sha256")}
    recording.update(playback_source=source, decoded_pixels_verified=True)
    return verified, recording


def markdown(report):
    lines = ["# 涤墨815指标选择核对", "", "手工读图后核对；没有按目标分数倒推选择。不是可执行战斗配置。", "",
             f"选中{report['selected_count']}项：节点{report['node_score']}分 + 指标集奖励{report['pack_bonus']}分 = {report['total']}分。", "",
             "| 指标集 | 节点分 | 网站最高节点分 | 奖励分 |", "| --- | --- | --- | --- |"]
    for group in report["groups"]:
        lines.append(f"| {group['name']} | {group['subtotal']} | {group['site_maximum']} | {group['bonus']} |")
    for group in report["groups"]:
        lines += ["", "## " + group["name"], "", "| 状态 | 节点 / 指标ID | 分数 | 名称 | 描述 |",
                  "| --- | --- | --- | --- | --- |"]
        for node in group["nodes"]:
            description = "；".join(node["description"])
            description = re.sub(r"</?span[^>]*>", "", description).replace("|", "\\|")
            state = "选中" if node["selected"] else "未选"
            lines.append(f"| {state} | `{node['node_id']}` / `{node['rune_id']}` | {node['score']} | {node['name']} | {description} |")
    recording = report["recording"]
    frames = report["verified_frames"]
    lines += ["", "## 录像依据", "",
              f"原投稿 `{recording['bvid']}`，分 P 的 CID 为 `{recording['cid']}`。"
              f"按播放请求、清晰度、字节数与本地 SHA-256 核对来源。"
              f"{len(frames)} 次截图引用涉及 {len({f['pts'] for f in frames})} 个不同的视频时刻，"
              "各时刻重新从原视频解码，与留存截图逐像素一致。"]
    lines += ["", "## 限制", ""] + ["- " + text for text in report["limits"]]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--observations", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Output exists; refusing to overwrite")
    response, source = verified_response(args.snapshot, "contracts.response.json")
    observation = json.loads(args.observations.read_bytes())
    frames, recording = verify_frames(args.observations.parent.resolve(), observation)
    report = reconcile(response["data"], observation)
    report["recording"] = recording
    report["source"] = source
    report["observations"] = {"path": str(args.observations.resolve()), "sha256": digest(args.observations)}
    report["verified_frames"] = frames
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temporary:
        staged = Path(temporary) / "report"
        staged.mkdir()
        (staged / "selection.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (staged / "selection.md").write_text(markdown(report), encoding="utf-8")
        staged.rename(args.out)
    print(json.dumps({k: report[k] for k in ("selected_count", "node_score", "pack_bonus", "total", "status")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
