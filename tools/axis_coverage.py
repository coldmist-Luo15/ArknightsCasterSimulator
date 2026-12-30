"""Report stage dispatch per benchmark skill. Registration alone never proves participation."""

import argparse
from collections import Counter
from pathlib import Path

from arkengine.caster_catalog import GALLUS, REMOVED_SKILL_SLOTS
from arkengine.caster_stage import ORDINARY_STAGE_SKILLS, run_gallus_stage
from tools.axis_capabilities import SOLO, available
from tools.axis_native import SHARED
from tools.eval_seeds import read_json, write_json
from tools.placement_prior import BENCHMARK, load_tables

LABELS = {
    "team": "支持条件输入和同场行动",
    "solo": "支持单人条件输入，混队缺独立行动",
    "specialist": "已有专项入口，条件输入或同场行动待接",
    "unregistered": "未在本图整局入口登记",
}


def route(stage, uid, slot):
    if stage in SHARED:
        try:
            handler = SHARED[stage].factory(uid, dict(skill=slot))
        except ValueError as exc:
            return "unregistered", None, str(exc)
        return "team", handler.__name__, LABELS["team"]
    if stage and stage.startswith(("crisis_v2_", "level_recalrune_")):
        return "unregistered", None, "本图尚未装载对应词条和战斗时钟"
    if available(stage, uid, slot):
        if slot in SOLO.get(uid, ()):
            from arkengine.caster_stage import SOLO_STAGE_HANDLERS

            return "solo", SOLO_STAGE_HANDLERS[uid][0].__name__, LABELS["solo"]
        from arkengine.caster_squad_stage import ACTORS
        from arkengine.morphs_stage import MorpheusBattle
        from arkengine.squad_runtime import HANDLERS

        handler = HANDLERS.get((uid, slot), ACTORS.get(uid, MorpheusBattle))
        return "team", handler.__name__, LABELS["team"]
    handler = run_gallus_stage if uid == GALLUS else ORDINARY_STAGE_SKILLS.get((uid, slot))
    if handler:
        return "specialist", handler.__name__, LABELS["specialist"]
    return "unregistered", None, LABELS["unregistered"]


def coverage(stage):
    units = load_tables("V080").read("excel/character_table.json")
    items = {}
    for p in read_json(BENCHMARK)["rows"]:
        uid, slot = p["operator"], p["skill"]
        if (uid, slot) not in items:
            status, handler, reason = route(stage, uid, slot)
            items[uid, slot] = dict(
                operator_id=uid,
                name=units[uid]["name"],
                skill=slot,
                status=status,
                handler=handler,
                reason=reason,
                modules=[],
            )
        items[uid, slot]["modules"].append(p["module"])
    rows = list(items.values())
    supported = [v for v in rows if v["status"] in ("team", "solo")]
    all_ids = {v["operator_id"] for v in rows}
    enabled = {v["operator_id"] for v in supported}
    return dict(
        stage_id=stage,
        operators=len(all_ids),
        skills=len(rows),
        configurations=sum(len(v["modules"]) for v in rows),
        enabled_operators=len(enabled),
        enabled_skills=len(supported),
        enabled_configurations=sum(len(v["modules"]) for v in supported),
        missing_operators=sorted(units[k]["name"] for k in all_ids - enabled),
        by_skill=dict(Counter(v["status"] for v in rows)),
        catalog_removed_slots=[
            dict(
                operator_id=uid,
                name=units[uid]["name"],
                skill=slot,
                reason="装载目录 REMOVED_SKILL_SLOTS 明确移除，未纳入伤害基准和默认候选",
            )
            for uid, slots in REMOVED_SKILL_SLOTS.items()
            for slot in slots
        ],
        rows=rows,
    )


def describe(c):
    lines = [
        f"内置基准按本关入口登记。可接受条件输入的干员 {c['enabled_operators']}/{c['operators']}，"
        f"技能或无技能项 {c['enabled_skills']}/{c['skills']}，含模组的配置 {c['enabled_configurations']}/{c['configurations']}。",
        "下表在禁用、锁格、编队人数与候选预算之前统计。专项入口可能还有场景限制，实际出手以回放为准。",
    ]
    for status, label in LABELS.items():
        names = {}
        for row in c["rows"]:
            if row["status"] == status:
                names.setdefault(row["name"], []).append(
                    "S" + str(row["skill"]) if row["skill"] else "无技能"
                )
        if names:
            lines.append(
                "- "
                + label
                + "，"
                + "、".join(n + " " + "/".join(slots) for n, slots in names.items())
                + "。"
            )
    removed = c.get("catalog_removed_slots", ())
    if removed:
        excluded = {}
        for item in removed:
            excluded.setdefault(item["name"], []).append(f"S{item['skill']}")
        lines.append(
            f"- 装载目录另行移除 {len(excluded)} 人的 {len(removed)} 个技能槽，未计入上表。"
            + "、".join(name + " " + "/".join(slots) for name, slots in excluded.items())
            + "。"
        )
    return lines


def main():
    parser = argparse.ArgumentParser(description="核对指定关卡各技能的条件输入和同场能力")
    parser.add_argument("stage", help="关卡内部 ID")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = coverage(args.stage)
    print("\n".join(describe(data)))
    if args.output:
        write_json(args.output, data)


if __name__ == "__main__":
    main()
