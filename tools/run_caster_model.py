"""Run a selected max-potential caster loadout from a UTF-8 JSON request."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine import __version__
from arkengine.caster_catalog import MORPHEUS_NAMES, caster_catalog, caster_loadout_options
from arkengine.caster_model import run_caster
from arkengine.caster_prefabs import _json_values
from arkengine.opening_scene import PinnedTables
from arkengine.caster_stage import run_caster_stage
from arkengine.caster_start import trace_manual_inputs
from arkengine.report_time import annotate_caster_samples, annotate_stage_times
from arkengine.replay_scope import combat_scope
from arkengine.v080_tables import V080Tables
from tools.axis_map import read_document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulator-version", action="version", version=f"arkskill {__version__}",
                        help="显示模拟器项目版本")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--catalog", action="store_true", help="列出所有选定术师、技能与模组")
    source.add_argument("--loadout-options", action="store_true", help="组队前查看逐干员的技能、常规模组分支、完整 ID 和等级")
    source.add_argument("--request",type=Path,nargs="+",help="正式请求 JSON 或 .arkmap 地图包，多个输入依次独立运行")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--trace-inputs", action="store_true", help="记录手动按键证据和原请求摘要，供同轴交接诊断")
    parser.add_argument("--version", choices=("V079", "V080"), help="指定国服数据版本，含莫菲丝的请求自动选择 V080")
    parser.add_argument("--cost-model", choices=("native_q32", "uniform_frames"),
                        help="仅覆盖已有 clock 的关卡输入的费用时钟，原始请求文件保留")
    args = parser.parse_args()
    try:
        if args.catalog or args.loadout_options:
            current = args.version or "V080"
            tables = V080Tables() if current == "V080" else PinnedTables()
            data = caster_catalog(tables) if args.catalog else caster_loadout_options(tables)
        else:
            results=[]
            editions={}
            for path in args.request:
                request=read_document(path)
                picks = request.get("squad", [request.get("loadout", {})]) if "squad_state" not in request else [
                    entry["loadout"] for entry in request["squad_state"]]
                has_morpheus = any(str(p.get("operator", p.get("operator_id"))).strip().casefold() in MORPHEUS_NAMES for p in picks)
                current = args.version or ("V080" if has_morpheus else request.get("version", "V079"))
                if has_morpheus and current == "V079":
                    raise ValueError("莫菲丝在 V080 实装")
                pack = path.resolve() if path.suffix.lower() == ".arkmap" else None
                if (current, pack) not in editions:
                    tables = V080Tables() if current == "V080" else PinnedTables()
                    if pack:
                        tables.mount_stage(pack, request["stage_id"])
                    editions[current, pack] = tables
                tables = editions[current, pack]
                tables.begin_scene()
                if "stage_id" in request:
                    if args.cost_model and isinstance(request.get("clock"), dict):
                        request["clock"]["cost_model"] = args.cost_model
                    with trace_manual_inputs.set(args.trace_inputs):
                        report=run_caster_stage(tables,request)
                    if args.trace_inputs:
                        from tools.eval_seeds import fingerprint
                        report.setdefault("stage_id", request["stage_id"])
                        report["input_request_sha256"] = fingerprint(request)
                    report["combat_scope"] = combat_scope(tables, request, report)
                    annotate_stage_times(report)
                else:
                    report=run_caster(tables,request)
                    annotate_caster_samples(report)
                results.append(dict(request=str(path),result=report))
            data=results[0]["result"] if len(results)==1 else results
        payload = json.dumps(_json_values(data), ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"输入或配置未获支持：{exc}\n")
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
