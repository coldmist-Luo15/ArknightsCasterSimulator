"""核算同一回放时窗中指定敌人、指定事件的伤害包与每秒伤害。"""
import argparse
import json
from math import isfinite
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True, help="Exclusive frame")
    parser.add_argument("--group", action="append", default=[], metavar="NAME=KIND[,KIND]")
    parser.add_argument("--target", help="Enemy instance ID")
    parser.add_argument("--by-target", action="store_true", help="按实际受击实例列出包数、正伤害包数和首末帧。省略 --group 时按事件原名分别列出")
    parser.add_argument("--source", metavar="FIELD=ID", help="按该回放的来源字段和 ID 精确筛选，例如 operator_id=char_180_amgoat")
    parser.add_argument("--damage-unit", choices=("q32", "hp"), default="q32",
                        help="默认读取 Q32.32 定点数，全息同场入口用 hp 读取生命点数")
    parser.add_argument("--damage-field", help="显式覆盖事件字段，默认依单位取 damage_q32 或 damage")
    args = parser.parse_args()
    if not args.group and not args.by_target:
        parser.error("请给出 --group 或用 --by-target 查看各事件的受击分布")
    source_field, _, source_id = (args.source or "").partition("=")
    if args.source is not None and not (source_field and source_id):
        parser.error("--source 需要 FIELD=ID")
    damage_field = args.damage_field or ("damage" if args.damage_unit == "hp" else "damage_q32")
    report = json.loads(args.replay.read_text(encoding="utf-8-sig"))
    through_frame = report.get("through_frame")
    if type(through_frame) is not int or not 0 <= args.start < args.end <= through_frame + 1:
        parser.error("Window must be nonempty and within the replay's verified frames")

    event_groups = {}
    totals = {}
    for group in args.group:
        name, sep, kinds = group.partition("=")
        kinds = kinds.split(",")
        if not sep or not name or not all(kinds) or name in totals:
            parser.error(f"Invalid group: {group}")
        totals[name] = {"hits": 0, "raw_total": 0}
        for kind in kinds:
            if kind in event_groups:
                parser.error(f"Duplicate event kind: {kind}")
            event_groups[kind] = name

    targets = {}
    source_missing = {}
    for event in report["events"]:
        frame = event["frame"]
        if not args.start <= frame < args.end:
            continue
        kind = event["kind"]
        if args.group:
            name = event_groups.get(kind)
            if name is None:
                continue
        elif damage_field in event:
            name = kind
        else:
            continue
        receiver = event.get("receiver", event.get("target", event.get("id")))
        if args.target is not None and receiver != args.target:
            continue
        if source_field and event.get(source_field) != source_id:
            if event.get(source_field) is None:
                source_missing[kind] = source_missing.get(kind, 0) + 1
            continue
        damage = event.get(damage_field)
        valid_types = (int, float) if args.damage_unit == "hp" else (int,)
        if type(damage) not in valid_types or not isfinite(damage) or damage < 0:
            parser.error(f"F{event['frame']} 的 {event['kind']} 缺少合法的 {damage_field}（{args.damage_unit}）")
        total = totals.setdefault(name, {"hits": 0, "raw_total": 0})
        total["hits"] += 1
        total["raw_total"] += damage
        if args.by_target:
            if not isinstance(receiver, str) or not receiver:
                total["packets_without_receiver_id"] = total.get("packets_without_receiver_id", 0) + 1
                continue
            bucket = targets.setdefault(name, {}).setdefault(receiver, dict(
                hits=0, positive_hits=0, raw_total=0, first_frame=frame, last_frame=frame))
            bucket["hits"] += 1
            bucket["positive_hits"] += damage > 0
            bucket["raw_total"] += damage
            bucket["first_frame"] = min(bucket["first_frame"], frame)
            bucket["last_frame"] = max(bucket["last_frame"], frame)

    seconds = (args.end - args.start) / 30
    scale = (1 << 32) if args.damage_unit == "q32" else 1
    for name, total in totals.items():
        amount = total["raw_total"] / scale
        total.update(amount=round(amount, 4), per_second=round(amount / seconds, 4))
        if args.by_target:
            total["receivers"] = targets.get(name, {})
            for bucket in total["receivers"].values():
                bucket["amount"] = round(bucket["raw_total"] / scale, 4)
    print(json.dumps({
        "window": [args.start, args.end],
        "seconds": seconds,
        "target": args.target,
        "damage_field": damage_field,
        "damage_unit": args.damage_unit,
        "stop": report.get("stop", report.get("status")),
        "through_frame": through_frame,
        "combat_unresolved": report.get("combat_unresolved"),
        "groups": totals,
        **({"source_filter": args.source, "packets_without_source_field": source_missing} if args.source else {}),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
