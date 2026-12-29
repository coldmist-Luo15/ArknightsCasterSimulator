"""从正式模拟器的 V079 表定位地图，列出排轴要用的格位、路线和波次。"""
import argparse
import json
from pathlib import Path
import re
import sys


def lookup(tables, query):
    stages = tables.read("excel/stage_table.json")["stages"]
    crisis = tables.read("excel/crisis_v2_table.json")
    seasons = crisis["recalRuneData"]["seasons"]
    matches = []
    for stage_id, row in stages.items():
        if query in (stage_id.casefold(), (row["code"] or "").casefold(), (row["name"] or "").casefold()):
            matches.append((dict(stage_id=stage_id, code=row["code"], name=row["name"],
                                 mode=row["difficulty"], group=row["diffGroup"]), row))
    for season, data in seasons.items():
        for stage_id, row in data["stages"].items():
            if query in (stage_id.casefold(), row["levelCode"].casefold(), row["levelName"].casefold()):
                matches.append((dict(stage_id=stage_id, code=row["levelCode"], name=row["levelName"],
                                     mode="recal", group=season), row))
    by_code = {s["crisisV2SeasonCode"]: s for s in crisis["seasonInfoDataMap"].values()}
    for level_id in crisis["battleCommentRuneData"]:
        filename = level_id.rsplit("/", 1)[-1]
        stage_id = filename.removeprefix("level_")
        match = re.fullmatch(r"crisis_v2_(\d+)-\d+", stage_id)
        if not match:
            continue
        code = f"#{int(match[1])}"
        season = by_code.get(code)
        if season is None:
            continue
        name = season["name"]
        if query in (stage_id, filename, level_id.casefold(), code, name, name.removesuffix("作战")):
            matches.append((dict(stage_id=stage_id, code=code, name=name, mode="crisis_v2",
                                 group=season["seasonId"]), dict(levelId=level_id)))
    return matches


def brief(tables, identity, row):
    path = "levels/" + row["levelId"].lower() + ".json"
    level = tables.read(path)
    grid = level["mapData"]
    options = []
    if identity["mode"] == "recal":
        for rune in sorted(row["runes"].values(), key=lambda r: r["sortId"]):
            packed = rune["packedRune"]
            options.append(dict(id=rune["runeId"], group=rune["exclusiveGroupId"], essential=rune["essential"],
                                score=rune["score"], description=packed["description"], effects=packed["runes"]))
    scope = ("V079 危机合约主图的原始路线和出兵。当前主合约指标与满编同场尚无整局入口。"
             if identity["mode"] == "crisis_v2" and identity["stage_id"] not in ("crisis_v2_04-01","crisis_v2_05-01") else
             "V079 原表，含尚未筛选的波次动作与词条。实际选入、出生时间与结算查正式回放。")
    return dict(stage=identity, version=tables.source["version_label"], level_file=path, scope=scope,
                base_options=level["options"], rows_from_game_row_zero=list(reversed(grid["map"])),
                tiles=grid["tiles"], routes=level["routes"], extra_routes=level.get("extraRoutes"),
                waves=level["waves"], enemies=level["enemyDbRefs"], inline_enemies=level.get("enemies"),
                predefines=level.get("predefines"), tiles_disallow_to_locate=level.get("tilesDisallowToLocate"),
                hard_predefines=level.get("hardPredefines"), branches=level.get("branches"),
                level_runes=level.get("runes"), optional_runes=level.get("optionalRunes"),
                global_buffs=level.get("globalBuffs"), recal_options=options)


def tactical_references(stage_id, topic):
    path = Path(__file__).resolve().parents[1] / "assets" / "tactical_references.json"
    cases = json.loads(path.read_bytes())
    topics = {tag for case in cases for tag in case["topics"]}
    if topic is not None and topic not in topics:
        raise ValueError("可借鉴的战术问题有 " + "、".join(sorted(topics)))
    matches = [dict(same_stage=case["stage_id"] == stage_id, **case) for case in cases
               if (topic in case["topics"] if topic else case["stage_id"] == stage_id)]
    return sorted(matches, key=lambda case: not case["same_stage"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", help="关卡代号、名称或准确的 stage_id")
    parser.add_argument("--output", type=Path, help="保存 UTF-8 JSON，默认输出到终端")
    parser.add_argument("--plan", action="store_true", help="从地图生成交汇格、朝向、分工与整局验收条件")
    parser.add_argument("--entry-target", metavar="敌人", type=str.strip, help="给门前集火指定敌人 ID、已装载的中文名或出兵实例，配合 --plan")
    parser.add_argument("--borrow", metavar="战术问题", help="按问题找其他队伍的原解和可用的纯术分工，例如 控制失手 或 保后手技能")
    parser.add_argument("--request", type=Path, help="沿用请求里的编队、练度、词条和战斗种子")
    parser.add_argument("--max-operators", type=int, help="候选战术最多使用的干员数")
    parser.add_argument("--max-life-loss", type=int, help="允许损失的生命点数，零表示全守")
    parser.add_argument("--verify", action="store_true", help="沿用请求的操作时刻，将各候选首部署放回原图时钟验证至结算")
    args = parser.parse_args()
    if not args.stage.strip():
        parser.error("请指定关卡")
    if not Path("arkengine/opening_scene.py").is_file():
        parser.error("请在 ArknightsCasterSimulator 仓库根目录运行")
    sys.path.insert(0, str(Path.cwd()))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from arkengine.opening_scene import PinnedTables

    try:
        if not args.plan and any(x is not None for x in (args.request, args.max_operators, args.max_life_loss, args.entry_target)):
            parser.error("编队和目标选项须与 --plan 一起使用")
        if args.entry_target == "":
            parser.error("请给门前集火指定敌人 ID 或出兵实例")
        if args.verify and not (args.plan and args.request):
            parser.error("--verify 需要 --plan 和带操作的 --request")
        if args.request and args.output and args.request.resolve() == args.output.resolve():
            parser.error("方案输出路径与输入请求重合")
        constraints = json.loads(args.request.read_bytes()) if args.request else {}
        if not isinstance(constraints, dict):
            raise ValueError("请求须为 JSON 对象")
        tables = PinnedTables()
        if args.plan:
            from arkengine.caster_catalog import MORPHEUS_NAMES
            from arkengine.v080_tables import V080Tables
            from stage_plans import default_picks, plan_stage, verify_plans

            picks = constraints.get("squad")
            if "squad" in constraints and (not isinstance(picks, list) or not picks or
                                           any(not isinstance(p, dict) for p in picks)):
                raise ValueError("指定的 squad 应是非空的编队数组")
            if picks is None or any(str(p.get("operator", p.get("operator_id"))).strip().casefold() in MORPHEUS_NAMES
                                    for p in picks):
                try:
                    tables = V080Tables()
                except FileNotFoundError:
                    if picks is not None:
                        raise ValueError("指定的莫菲丝需要安装 models-V080.zip") from None
            if picks is None:
                picks = default_picks(tables.data_version == "V080")
            if args.max_operators is not None:
                constraints["max_operators"] = args.max_operators
            if args.max_life_loss is not None:
                constraints["max_life_loss"] = args.max_life_loss
        matches = lookup(tables, args.stage.strip().casefold())
        if len(matches) > 1 and constraints.get("stage_id"):
            matches = [pair for pair in matches if pair[0]["stage_id"] == constraints["stage_id"]]
        if not matches:
            parser.error("关卡目录未匹配该地图或模式")
        if len(matches) == 1:
            identity, row = matches[0]
            if args.plan:
                result = plan_stage(tables, identity, row, constraints, picks, args.entry_target)
            elif args.borrow is not None:
                result = dict(stage=identity)
            else:
                result = brief(tables, identity, row)
            if args.plan or args.borrow is not None:
                result["tactical_references"] = tactical_references(identity["stage_id"], args.borrow)
            if args.verify:
                verify_plans(tables, result, constraints)
        else:
            result = dict(candidates=[identity for identity, _ in matches],
                          next_step="按模式和难度选择 stage_id，再用该 ID 读图")
        payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(payload, encoding="utf-8")
        else:
            print(payload, end="")
    except (KeyError, ValueError, OSError) as exc:
        parser.exit(2, f"读取地图失败：{exc}\n")


if __name__ == "__main__":
    main()
