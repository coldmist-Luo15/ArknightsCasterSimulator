"""Run with python -m tools.caster_damage_benchmark to regenerate the roster's single-target figures."""
import argparse
import json
import os
import random
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import asdict, dataclass
from math import ceil, sqrt
from pathlib import Path
from statistics import fmean, stdev

from arkengine.caster_catalog import MORPHEUS, caster_catalog, resolve_caster_loadout
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.v080_tables import V080Tables


STAGE = "sub_03-3-1"
ENEMY = "enemy_1007_slime_3"
TARGET = "w0-f0-a0-n0"
HP = 1_000_000
FPS = 30
SEED = 20261204
RESULT = Path(__file__).resolve().parents[1] / "mechanics/caster-damage-baseline.json"
STATIONARY = {
    ("char_501_durin", None), ("char_4229_aphris", 1), ("char_344_beewax", 1), ("char_344_beewax", 2),
    ("char_297_hamoni", 1), ("char_4141_marcil", 2), ("char_4027_heyak", 2),
    *(("char_2015_dusk", skill) for skill in (1, 2, 3)),
}


@dataclass(frozen=True)
class Configuration:
    operator: str
    skill: int | None
    module: str | None
    branch: str


def configurations():
    for tables, is_new in ((PinnedTables(), False), (V080Tables(), True)):
        for op in caster_catalog(tables)["operators"]:
            if (op["id"] == MORPHEUS) != is_new:
                continue
            for skill in [s["slot"] for s in op["skills"]] or [None]:
                for mod in op["modules"] or [{"id": None, "branch": "无"}]:
                    yield Configuration(op["id"], skill, mod["id"], mod["branch"])


def target_tables(version, defense, resistance):
    # ModelData.read caches decoded objects per instance. The fixture owns its tables
    # and never changes shipped files or the tables used by an ordinary stage replay.
    tables = V080Tables() if version == "V080" else PinnedTables()
    scene = load_opening_scene(tables=tables, stage_id=STAGE)
    level = scene.level
    wave = level["waves"][0]
    frag = wave["fragments"][0]
    action = deepcopy(frag["actions"][0])
    action.update(key=ENEMY, routeIndex=0, count=1, preDelay=0., autoPreviewRoute=False)
    wave["fragments"] = [dict(frag, preDelay=0., actions=[action])]
    level["waves"] = [wave]
    level["options"]["initialCost"] = 99
    route = deepcopy(level["routes"][0])
    point = dict(row=3, col=4)
    wait = dict(route["checkpoints"][0], type="WAIT_FOR_SECONDS", time=180., position=dict(row=0, col=0))
    # The first MOVE initializes the route's native movement controller. The following
    # wait holds the target in the waiting cell even in paths that precompute the first leg.
    route.update(startPosition=dict(row=4, col=4), endPosition=dict(row=1, col=4),
                 checkpoints=[dict(wait, type="MOVE", time=0., position=point), wait])
    level["routes"] = [route]
    unit = scene.enemies[ENEMY]
    unit["levelType"].update(m_defined=True, m_value="ELITE")
    for key, value in (("maxHp", HP), ("def", defense), ("magicResistance", resistance), ("atk", 0)):
        unit["attributes"][key].update(m_defined=True, m_value=value)
    return tables


def loadout(tables, cfg):
    return resolve_caster_loadout(tables, cfg.operator, cfg.skill, cfg.module)


def scenario(card, seed):
    uid = card["operator_id"]
    row = card["skill_row"] or {}
    sp = row.get("spData", {})
    # Precharge Carnelian to overcharge and other operators to one available use.
    maximum = sp.get("spCost", 0) * (2 if uid == "char_426_billro" else 1)
    start = max(180, ceil((maximum - sp.get("initSp", 0)) * FPS) + 120)
    duration = row.get("duration", -1)
    seconds = duration if duration > 0 else 30
    actions = [dict(operator_id=uid, frame=1, row=3, col=3, direction="RIGHT")]
    if row.get("skillType") == "MANUAL":
        actions.append(dict(kind="skill", operator_id=uid, frame=start, phase="after_tick"))
    return dict(stage_id=STAGE, scene_model="caster_combat", squad=[dict(operator=uid, skill=card["skill"],
                module=card["module"], module_level=card["module_level"])], actions=actions,
                clock=dict(fragment_start_frame=start-120, cost_input_order="cost_before_input", spawn_schedule="native_wave"),
                movement=dict(first_born_tick_delay_frames=1), battle_random_seed=seed,
                end_frame=start+round(max(30, seconds)*FPS)-1), start, seconds


def replay(tables, cfg, seed=0):
    tables.begin_scene()
    card = loadout(tables, cfg)
    request, start, seconds = scenario(card, seed)
    report = run_caster_stage(tables, request)
    return request, start, seconds, report


def health_points(report):
    """Use post-impact receiver HP, including area callbacks and delayed elemental ticks."""
    current = {}
    def record(frame, event):
        for field in ("hp_after_q32", "hp_q32", "remaining_hp_q32"):
            value = event.get(field)
            if type(value) is int:
                current[frame] = min(value, current.get(frame, HP * ONE))
                break
    for event in report["events"]:
        frame = event.get("frame")
        if not isinstance(frame, int):
            continue
        if any(event.get(k) == TARGET for k in ("target", "receiver", "id", "instance", "instance_id", "enemy")):
            record(frame, event)
        hits = event.get("hits")
        if isinstance(hits, dict) and isinstance(hits.get(TARGET), dict):
            record(frame, hits[TARGET])
    return sorted(current.items())


def window_damage(report, start, seconds, end):
    reason = report.get("combat_unresolved")
    if reason or report.get("through_frame", -1) < end or report.get("escapes"):
        raise ValueError(str(reason or report.get("boundary") or report.get("stop") or "未运行到窗口末帧"))
    points = health_points(report)
    if not points:
        raise ValueError("缺目标生命事件")
    def hp_at(frame):
        return min((value for tick, value in points if tick <= frame), default=HP * ONE)
    final = hp_at(end)
    for key in ("remaining_hp_q32", "hp_q32", "enemy_hp_q32"):
        totals = report.get(key)
        if isinstance(totals, dict) and type(totals.get(TARGET)) is int and totals[TARGET] != final:
            raise ValueError(f"末帧目标生命与命中记录有差额 {(final - totals[TARGET])/ONE:g}")
    if final <= 0:
        raise ValueError("靶在观测期间死亡")
    before = hp_at(start-1)
    return tuple((before - hp_at(start + round(t*FPS) - 1)) / ONE for t in (10, 30, seconds))


def sample_seeds(n):
    return random.Random(SEED).sample(range(2**31), n)


_fixtures = {}


def measure(job):
    cfg, defense, resistance, seeds = job
    version = "V080" if cfg.operator == MORPHEUS else "V079"
    key = (version, defense, resistance)
    if key not in _fixtures:
        _fixtures[key] = target_tables(*key)
    tables = _fixtures[key]
    row = dict(**asdict(cfg), version=version)
    fields = ("damage10","damage30","damage_skill")
    if (cfg.operator, cfg.skill) in STATIONARY:
        from tools.caster_damage_stationary import evaluate
        card = loadout(tables,cfg)
        _,start,seconds = scenario(card,seeds[0])
        method,note,values = evaluate(tables,card,start,seconds,resistance)
        return dict(row, start=start, seconds=seconds, method=method, note=note, samples=0,
                    **{key:dict(mean=round(value,4),se=None) for key,value in zip(fields,values)})
    samples = []
    for seed in seeds:
        try:
            request, start, seconds, report = replay(tables, cfg, seed)
            if len(request["actions"]) > 1:
                commits = {"cast_commit","skill_commit","skill_cast","channel_start","volcano_cast",
                           "morphs_skill_start","mode_changed","owner_toggle_skill_start"}
                if not any(e["kind"] in commits and e["frame"]>=start for e in report.get("events",())):
                    raise ValueError("未观察到该次手动技能生效")
            samples.append(window_damage(report, start, seconds, request["end_frame"]))
        except (ValueError, KeyError, TypeError, StopIteration, NotImplementedError) as exc:
            return dict(row, error=str(exc) or type(exc).__name__, failed_seed=seed)
    def summary(values):
        return dict(mean=round(fmean(values), 4), se=round(stdev(values)/sqrt(len(values)), 4) if len(values)>1 else None)
    return dict(row, start=start, seconds=seconds, method="stage", samples=len(samples),
                **{field:summary(values) for field,values in zip(fields,zip(*samples))})


def rank(rows, seconds):
    """Keep the best skill and equipment per operator for this deadline."""
    ordered = sorted(rows,key=lambda row:row[f"damage{seconds}"]["mean"],reverse=True)
    best = {}
    for row in ordered:
        best.setdefault(row["operator"],row)
    return list(best.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--workers", type=int, default=min(10, os.cpu_count() or 1))
    parser.add_argument("--defense", type=int, default=1000)
    parser.add_argument("--resistance", type=int, default=50)
    parser.add_argument("--output", type=Path, default=RESULT)
    parser.add_argument("--rank", type=int, choices=(10,30), help="读取结果，按对应截止秒数列出各干员最佳配置")
    parser.add_argument("--required-damage", type=float, help="在排名中显示相对于所需伤害的余量")
    args = parser.parse_args()
    if args.required_damage is not None and (not args.rank or args.required_damage<0):
        parser.error("--required-damage 需要非负值和 --rank")
    if args.rank:
        saved=json.loads(args.output.read_text(encoding="utf8"))
        names={r["id"]:r["name"] for r in caster_catalog(V080Tables())["operators"]}
        print(f'{args.rank} 秒，地面精英，防御 {saved["defense"]}，法抗 {saved["resistance"]}')
        for row in rank(saved["rows"],args.rank):
            total=row[f"damage{args.rank}"]["mean"]
            label=f'S{row["skill"]}' if row["skill"] else "普攻"
            margin=f'，余量 {total-args.required_damage:+,.0f}' if args.required_damage is not None else ""
            print(f'{names[row["operator"]]} {label} {row["branch"]}  {total:,.0f}{margin}' +
                  ("（估算）" if row["method"]=="estimate" else ""))
        return
    if args.samples < 1 or args.workers < 1 or args.defense < 0 or not 0 <= args.resistance <= 100:
        parser.error("请检查样本数、工作进程和靶面板")
    seeds = sample_seeds(args.samples)
    jobs = [(cfg, args.defense, args.resistance, seeds) for cfg in configurations()]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(measure, jobs))
    failures=[r for r in rows if "error" in r]
    if failures:
        raise SystemExit("\n".join(f'{r["operator"]} S{r["skill"]} {r["branch"]} 种子 {r["failed_seed"]}: {r["error"]}' for r in failures))
    result = dict(fps=FPS, hp=HP, defense=args.defense, resistance=args.resistance, seeds=seeds,
                  stage=STAGE, enemy=ENEMY, level_type="ELITE", deploy_frame=1, operator_tile=[3,3],
                  direction="RIGHT", target_wait_tile=[3,4], spawn_lead_frames=120,
                  windows_seconds=[10,30], rows=rows)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(f'{len(rows)} configurations')


if __name__ == "__main__":
    main()
