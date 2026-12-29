"""从一份同局实验选择反例，从 F0 复跑两轴并输出原始证据和交接诊断。"""
import argparse
import gzip
import json
from functools import partial
from pathlib import Path

from arkengine.attack_range import cached_box_contact
from arkengine.caster_prefabs import _json_values
from arkengine.recal_battle import RecalBattle
from arkengine.report_time import annotate_stage_times
from tools.axis_batch import map_fingerprint, with_legacy_seed
from tools.axis_compare import (
    LABELS,
    compare,
    pair,
    pending_reason,
    read_report,
    settled,
)
from tools.axis_experiment import BASE, FORMAT
from tools.axis_milestones import StudyRunner
from tools.diagnose_replay import diagnose, markdown
from tools.eval_seeds import fingerprint, write_json
from tools.rolling_checkpoints import engine_revision
from tools.seed_simulation import Monitor


class _Probe(Monitor):
    """只读帧末已存在的范围与敌人碰撞体。永远不调用试按、选靶抽签或下一帧。"""

    def __init__(self, *args, probe, record):
        super().__init__(*args)
        self.actor, self.target = probe
        self.record = record

    def new_battle(self, cls, tables, request, args):
        self.record.update(windows=[], through=None, seen=False, supported=False)
        return super().new_battle(cls, tables, request, args)

    def after_frame(self, battle, frame):
        super().after_frame(battle, frame)
        if not isinstance(battle, RecalBattle):
            return
        r = self.record
        r["through"] = frame
        actor = battle.operators.get(self.actor)
        enemy = battle.live.get(self.target)
        if enemy is not None and not enemy.cursor.hidden:
            r["seen"] = True
        cells = getattr(actor.handler, "skill_cells", None) if actor is not None else None
        if not cells:
            return
        r["supported"] = True
        if enemy is None or enemy.cursor.hidden:
            return
        inside = cached_box_contact(enemy.row, enemy.col, enemy.radius, frozenset(cells))
        status = "范围外" if not inside else "可选" if battle.targetable(actor, enemy) else "范围内不可选"
        windows = r["windows"]
        if windows and windows[-1]["end"] + 1 == frame and windows[-1]["status"] == status:
            windows[-1]["end"] = frame
        else:
            windows.append(dict(start=frame, end=frame, status=status))


class ReplayRunner(StudyRunner):
    def details(self, row, report, battle, scope):
        # 先保留计算器原文，面板随后会给条件操作附上面向玩家的回执。
        self.report = _json_values(dict(report, combat_scope=scope))
        annotate_stage_times(self.report)
        return super().details(row, report, battle, scope)


def select(study, name, *, case=None, index=None):
    if (study.get("format") != FORMAT or study.get("engine_revision") != engine_revision()
            or name == BASE or name not in study["completed"]):
        raise ValueError("请使用当前引擎已跑完整个种子池的候选")
    a, b = (study["batches"][key] for key in (BASE, name))
    for batch in (a, b):
        if (batch.get("engine_revision") != study["engine_revision"] or batch["milestones"] != study["milestones"]
                or not batch.get("request_sha256") or batch.get("pairs") != study["pairs"]):
            raise ValueError("原实验缺少对应的请求、种子或引擎记录")
    result = compare(a, b)
    if index is not None:
        if case or type(index) is not int or not 1 <= index <= len(study["pairs"]):
            raise ValueError("用原池从 1 开始的序号单独指定一对")
        key = tuple(study["pairs"][index-1])
        choice = dict(case="manual", question="指定样本", sample=list(key))
    else:
        cases = result["review_cases"]
        choice = next((r for r in cases if case is None or r["case"] == case), None)
        if not choice:
            labels = "、".join(x["case"] for x in cases) or "无"
            raise ValueError(f"未找到该类型，可用 {labels}，也可使用 --index")
        key = tuple(choice["sample"])
    match = next(x for x in result["matched"] if pair(x) == key)
    return choice, match


def reproduce(batch, key, probe=None, *, pack=None):
    if batch.get("map_sha256") != map_fingerprint(pack):
        raise ValueError("复盘的地图数据须与原报告一致，独立地图包请用 --map 指定")
    original = next(r for r in batch["runs"] if pair(r) == key)
    request = dict(with_legacy_seed(batch["request"], key[0]), battle_random_seed=key[0], map_random_seed=key[1])
    runner = ReplayRunner(request, batch["milestones"], digest=True, pack=pack)
    record = dict(actor=probe[0], target=probe[1], windows=[], through=None, seen=False, supported=False) if probe else None
    factory = partial(_Probe, probe=probe, record=record) if probe else Monitor
    row = runner.run(original["index"], key, monitor_factory=factory)
    if row["outcome"] == "error":
        raise ValueError("从 F0 回放失败，" + row.get("reason", "检查原始请求"))
    if fingerprint(runner.report) != row["replay_sha256"]:
        raise ValueError("重建的回放与正式入口记录不一致")
    fields = ("outcome", "through_frame", "first_leak", "leaks", "axis_decisions", "gates", "rejected",
              "scope_status", "combat_unresolved", "support_only", "unconfirmed", "applied_rules", "killed_at")
    changes = [k for k in fields if original.get(k) != row.get(k)]
    if original.get("replay_sha256") and original["replay_sha256"] != row["replay_sha256"]:
        changes.append("replay_sha256")
    if changes:
        raise ValueError("该局复跑未重现原记录，差异字段为 " + "、".join(changes))
    report = runner.report
    if row["first_leak"] and report.get("events"):
        diagnostic = diagnose(report, request=request, pack=pack)
    else:
        diagnostic = diagnose(report)
    if probe:
        record["locks"] = [dict(frame=e["frame"], hit_frame=e["hit_frame"]) for e in report.get("events", [])
                           if e["kind"] == "lock_attack_start" and e.get("operator_id") == probe[0]
                           and e.get("target") == probe[1]]
    return dict(request=request, replay=report, row=row, diagnosis=diagnostic, probe=record,
                digest_matched=bool(original.get("replay_sha256")))


def summary(name, choice, match, runs):
    key = choice["sample"]
    lines = [f"# 原轴与 {name} 的同局复盘", "", f"战斗种子 {key[0]}，地图种子 {key[1]}。"
             f"整局净胜对照为{LABELS[match['label']]}。", "", choice["question"] + "。"]
    change = match["first_difference"]
    if change:
        lines.append("编队已改变，须从开局比较。" if change["kind"] == "squad" else
                     f"第一次实际输入分歧在 F{change['frame']}。这一步还需核对生效事件。")
    elif match["label"] == "unverified":
        lines.append("至少一侧待核，暂停战术归因。")
    else:
        lines.append("两侧共同到达的时段内没有实际输入差异。")
    for gate, label in match["changed_gates"].items():
        lines.append(f"- {gate} · {LABELS[label]}")
    for title, data in zip(("原轴", name), runs, strict=True):
        row = data["row"]
        proof = "完整回放摘要一致" if data["digest_matched"] else "原报告无回放摘要，终局和观察点已复核"
        lines.extend(["", "## " + title, "", f"从 F0 到 F{row['through_frame']}，{proof}。"])
        if not settled(row):
            lines.append("待核对象或规则为 " + pending_reason(row) + "。")
        if row["first_leak"]:
            leak = row["first_leak"]
            hp = "未知" if leak.get("hp") is None else f"{leak['hp']:,.1f}"
            lines.append(f"首漏 F{leak['frame']} {leak['name']} {leak['instance']}，剩余血量 {hp}。")
        else:
            lines.append(f"未记录漏怪，输入拒绝 {len(row['rejected'])} 次。")
        if p := data.get("probe"):
            lines.append(f"核对 {p['actor']} 的技能范围与 {p['target']}，帧末接触仅表示入围可能性。")
            if not p["supported"]:
                lines.append("该局未观测到该干员的原生技能范围。")
            elif not p["windows"]:
                lines.append("未观察到干员技能范围与可见实例同时存在。")
            else:
                for w in p["windows"]:
                    lines.append(f"- F{w['start']}–{w['end']} · {w['status']}")
                for lock in p["locks"]:
                    lines.append(f"- F{lock['frame']} 实际锁定，计划 F{lock['hit_frame']} 命中。")
        for rec in row["axis_decisions"]:
            f = rec.get("frame")
            receipt = rec.get("receipt") or ("未到达" if f is not None and f > row["through_frame"] else "未送达")
            status = {"skipped":"跳过", "waiting":"等待", "fallback":"超时回原帧", "triggered":"已触发"}
            lines.append(f"- 第 {rec['index']+1} 手 · {status[rec['status']]} · 观察 {rec.get('observed','—')} · "
                         f"安排 {f if f is not None else '—'} · {receipt}")
    return "\n".join(lines) + "\n"


def review(study, name, folder, *, probe=None, pack=None, **selection):
    if folder.exists():
        raise ValueError("请另选未使用的复盘输出目录")
    choice, match = select(study, name, **selection)
    key = pair(match)
    runs = [reproduce(study["batches"][n], key, probe, pack=pack) for n in (BASE, name)]
    text = summary(name, choice, match, runs)
    folder.mkdir(parents=True, exist_ok=False)
    for label, data in zip(("baseline", "candidate"), runs, strict=True):
        write_json(folder / f"{label}.json", data["request"])
        raw = json.dumps(data["replay"], ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
        (folder / f"{label}.replay.json.gz").write_bytes(gzip.compress(raw, mtime=0))
        (folder / f"{label}.md").write_text(markdown(data["diagnosis"]), encoding="utf-8")
    write_json(folder/"comparison.json", dict(study_sha256=fingerprint(study), candidate=name,
               choice=choice, match=match, runs=[dict(row=r["row"], digest_matched=r["digest_matched"],
                                                     probe=r["probe"]) for r in runs]))
    (folder/"README.md").write_text(text, encoding="utf-8")
    return text


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", type=Path)
    p.add_argument("--candidate", required=True)
    p.add_argument("--map", type=Path, help="复盘时加载与原报告相同参数的独立地图包")
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--probe", nargs=2, metavar=("干员ID", "敌人实例"), help="另记同场执行器提供的技能范围接触窗口")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--case", help="原报告 review_cases 里的复盘类型，默认取首项")
    group.add_argument("--index", type=int, help="原种子池中的局号，从 1 开始")
    a = p.parse_args()
    try:
        print(review(read_report(a.study), a.candidate, a.output_dir, case=a.case, index=a.index, probe=a.probe, pack=a.map))
    except (ValueError, KeyError, EOFError, OSError, TypeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
