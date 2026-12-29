"""将正式回放、单种子或整批失败摘要压缩成攻略可读的战局尸检。"""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import re

from arkengine.fixed import ONE
from arkengine.replay_scope import DEPLOY
from .eval_seeds import write_json
from . import threat_audit


def archival_stats(report,scope):
    health=report.get("remaining_hp_q32")
    if not isinstance(health,dict):
        return {}
    stats={k:dict(hp=v/ONE) for k,v in health.items() if isinstance(v,(int,float))}
    if scope.get("scenario_inputs") or report.get("rune_ids") or not isinstance(report.get("stage"),str):
        return stats
    from arkengine.opening_scene import PinnedTables,load_opening_scene
    from arkengine.v080_tables import V080Tables
    tables=V080Tables() if scope.get("model_version")=="V080" else PinnedTables()
    entries=tables.read("excel/stage_table.json")["stages"]
    ids=[k for k,v in entries.items() if v.get("difficulty")=="NORMAL" and report["stage"] in (k,v.get("code"))]
    if len(ids)!=1:
        return stats
    try:
        scene=load_opening_scene(stage_id=ids[0],tables=tables)
    except (KeyError,ValueError,FileNotFoundError):
        return stats
    for key,entry in stats.items():
        match=re.fullmatch(r"w(\d+)-f(\d+)-a(\d+)-n(\d+)",key)
        if match:
            w,f,a,n=map(int,match.groups())
            try:
                spawn=scene.level["waves"][w]["fragments"][f]["actions"][a]
                if spawn["actionType"]=="SPAWN" and 0<=n<spawn["count"]:
                    entry.update(enemy=spawn["key"],max_hp=scene.enemies[spawn["key"]]["attributes"]["maxHp"]["m_value"])
            except (IndexError,KeyError):
                continue
    return stats


def amount(row, name):
    if isinstance(row.get(name), (int, float)):
        return row[name]
    raw = row.get(name+"_q32")
    return raw / ONE if isinstance(raw, (int, float)) else None


def ident(row):
    return next((row[k] for k in ("instance", "instance_id", "receiver", "target", "id")
                 if isinstance(row.get(k), str)), None)


def coverage(changes, birth, end):
    if birth is None or end is None or not changes or changes[0][0] > birth or end < birth:
        return None
    total = 0
    for i, (start, active) in enumerate(changes):
        until = changes[i+1][0] if i+1 < len(changes) else end+1
        if active:
            total += max(0, min(end+1, until)-max(birth, start))
    return total/(end+1-birth)


def select_report(data, seed=None, map_seed=None):
    if isinstance(data, list):
        if len(data) != 1:
            raise ValueError("请提供一份单局回放，或含 runs 的跑批报告")
        data = data[0]
    data = data.get("result", data)
    if "runs" in data:
        rows = [r for r in data["runs"] if (seed is None or r.get("battle_random_seed")==seed)
                and (map_seed is None or r.get("map_random_seed")==map_seed)]
        if len(rows)==1:
            return rows[0]
        if seed is not None or map_seed is not None:
            raise ValueError("种子对没有唯一对应的单局，请核对 --seed 与 --map-seed")
        return dict(data.get("failure_summary", {}), aggregate=True,
                    combat_unresolved=data.get("combat_unresolved_detected"), support_only=data.get("support_only_operators", []))
    return data


def diagnose(data, seed=None, map_seed=None, *, idle_frames=300, target=None, request=None, pack=None):
    if idle_frames<1:
        raise ValueError("空窗阈值需要为正帧数")
    r = select_report(data, seed, map_seed)
    scope = r.get("combat_scope") or {}
    scope = scope if isinstance(scope, dict) else {}
    participations = scope.get("operators", [])
    supporters = r.get("support_only") or [a["operator_id"] for a in participations if a.get("participation")=="support_only"]
    raw = r.get("events")
    has_events = isinstance(raw, list)
    events = [e for e in raw or [] if isinstance(e, dict) and isinstance(e.get("frame"), int)]
    if (request is not None or target is not None) and not events:
        raise ValueError("交接诊断需要逐帧事件，请用该局双种子和请求重放")
    events.sort(key=lambda e: e["frame"])
    packets = []
    end = r.get("through_frame")
    outcome = r.get("outcome")
    stop = r.get("stop", r.get("status"))
    won = r.get("stage_victory_projected")
    if won is None:
        won = {"stage_victory_projected": True, "victory_projected": True, "stage_defeat": False,
               "defeat": False}.get(stop, {"win": True, "loss": False}.get(outcome))
    obs = r.get("combat_unresolved", scope.get("combat_unresolved"))
    aggregate = bool(r.get("aggregate") or "failed_seeds" in r and not has_events)
    result = dict(stage_id=r.get("stage_id",r.get("stage")), stop=stop, outcome=outcome, through_frame=end,
        remaining_life=r.get("remaining_life"), stage_victory_projected=won, combat_unresolved=obs,
        support_only=supporters, scope_status=scope.get("status",r.get("scope_status")),
        operator_names={a["operator_id"]:a["name"] for a in participations if a.get("name")},
        detail_source="batch_summary" if aggregate else "events" if has_events else "seed_summary",
        battle_seed=r.get("battle_random_seed"), map_seed=r.get("map_random_seed"), idle_threshold_frames=idle_frames)
    enemies = {}
    last_hp = {}
    changes = defaultdict(lambda: defaultdict(list))
    owners = {a["operator_id"]:a["operator_id"] for a in participations}
    players = set()
    damage = defaultdict(float)
    unmeasured = set()
    periods = defaultdict(list)
    hits = defaultdict(list)
    last_incoming = {}
    deaths, rejected, grants = [], [], []
    unattributed = 0.

    def enemy(key):
        return enemies.setdefault(key,dict(instance=key, enemy=None, birth=None, frame=None, hp=None, max_hp=None,
            hp_ratio=None, first_hit=None, last_hit=None, effective_damage=None, escaped=False, counted=True))

    for key, stats in (r.get("enemy_stats") or archival_stats(r,scope)).items():
        x = enemy(key)
        x.update({k:stats[k] for k in ("enemy","birth","hp","max_hp","counted") if k in stats})
        if x["max_hp"] is not None:
            last_hp[key]=x["max_hp"]
            x["effective_damage"]=0. if has_events else None
    for key, stats in (r.get("remaining") or {}).items() if isinstance(r.get("remaining"), dict) else ():
        if isinstance(stats,dict):
            x=enemy(key)
            x["hp"]=amount(stats,"hp")
            x["enemy"]=stats.get("enemy",x["enemy"])
    for e in (r.get("escapes") or r.get("leaks") or []):
        if isinstance(e,dict) and (key:=ident(e)):
            enemy(key).update(escaped=True,frame=e.get("frame"),enemy=e.get("enemy"),hp_ratio=e.get("hp_ratio"))
    for a in participations:
        if a.get("first_deploy"):
            players.add(a["operator_id"])
    for e in events:
        f, kind = e["frame"], e.get("kind","")
        key, uid, source = ident(e), e.get("operator_id"), e.get("source")
        if not isinstance(source,str):
            source=None
        if kind in DEPLOY and (unit:=uid or source):
            players.add(unit)
            owners[unit]=unit
            periods[unit].append([f,None])
        if kind=="kalton_spawn" and isinstance(e.get("servant"),str):
            owners[e["servant"]]="char_4152_morphs"
        if kind in ("withdraw","operator_defeated","ally_defeated","operator_retreat","operator_withdrawn"):
            unit=uid or key
            if periods[unit] and periods[unit][-1][1] is None:
                periods[unit][-1][1]=f
            if kind.endswith("defeated"):
                killer=last_incoming.get((unit,f))
                deaths.append(dict(frame=f,operator=unit,killer=e.get("killer",source or killer),taunt_order=e.get("taunt_order")))
        if kind=="spawn" and key:
            x=enemy(key)
            x.update(enemy=e.get("enemy",e.get("enemy_key",x["enemy"])),birth=f)
            if (maximum:=amount(e,"max_hp")) is not None:
                x["max_hp"]=last_hp[key]=maximum
        if kind=="enemy_escaped" and key:
            x=enemy(key)
            x.update(escaped=True,frame=f,enemy=e.get("enemy",x["enemy"]),hp=amount(e,"hp"))
        if kind=="enemy_killed" and key:
            enemy(key).update(frame=f,hp=0)
        if kind in ("enemy_res_state","enemy_control_state") and key:
            active=e.get("reduced") if kind=="enemy_res_state" else any(e.get(k) for k in
                ("stunned","frozen","feared","slow_ratio","asleep","bound","attracted","levitated","disarmed","palsy","forced"))
            changes[key][kind].append((f,bool(active)))
        if kind.endswith("_rejected") or (kind=="skill_button" and e.get("outcome") and
                not (e["outcome"].startswith("cast_and_") or e["outcome"] in ("cast_reached_ability_specific_spell","discarded"))):
            reason=e.get("reason",e.get("outcome"))
            dp=e.get("dp",e.get("dp_before",e.get("cost_before",e.get("cost_after"))))
            sp=e.get("sp_before",e.get("sp"))
            needs_dp=reason in ("insufficient_dp","insufficient_cost")
            missing_sp=None
            if kind.startswith(("skill", "cast")) and reason in (None, "insufficient_sp", "sp_not_ready"):
                if sp is not None and e.get("sp_cost") is not None and sp < e["sp_cost"]:
                    missing_sp=e["sp_cost"]-sp
                    reason=reason or "insufficient_sp"
            rejected.append(dict(frame=f,operator=uid or source,action=kind,reason=reason,
                missing_dp=max(0,e["cost"]-dp) if needs_dp and dp is not None and e.get("cost") is not None else None,
                missing_sp=missing_sp))
        if kind=="purgatory_sp" and e.get("granted",0)>0:
            grants.append({k:e.get(k) for k in ("frame","source","target","granted")})
        packet=amount(e,"damage")
        if packet is None or packet<=0:
            continue
        if uid and source and key not in enemies and not (isinstance(key,str) and key.startswith("w")):
            if amount(e,"hp_after")==0:
                last_incoming[uid,f]=source
            continue
        if not key or not (key in enemies or key.startswith("w") and "-f" in key):
            continue
        x=enemy(key)
        x["first_hit"]=f if x["first_hit"] is None else x["first_hit"]
        x["last_hit"]=f
        before=amount(e,"hp_before")
        if before is None:
            before=last_hp.get(key)
        after=amount(e,"hp_after")
        effective=amount(e,"effective_damage")
        if effective is None:
            if before is not None:
                effective=min(max(0,before),packet)
            elif after is not None and after>0:
                effective=packet
        if after is not None:
            last_hp[key]=after
            if after == 0:
                x["hp_zero_frame"] = f
            else:
                x.pop("hp_zero_frame", None)
        elif before is not None and effective is not None:
            last_hp[key]=before-effective
        actor=owners.get(uid) or owners.get(source)
        if actor is None and source:
            actor=next((a for a in owners.values() if source.startswith(a.split("_")[-1]+"_")),None)
        packets.append((f, key, actor or uid or source, kind, effective))
        if effective is None:
            unmeasured.add(actor or key)
            unmeasured.add(key)
        else:
            x["effective_damage"]=(x["effective_damage"] or 0.)+effective
            if actor:
                players.add(actor)
                damage[actor]+=effective
                if effective>0:
                    hits[actor].append(f)
            else:
                unattributed+=effective
    for key,x in enemies.items():
        if key in unmeasured:
            x["effective_damage"]=None
        if x["frame"] is None:
            x["frame"]=end
        if x["hp"] is None:
            x["hp"]=last_hp.get(key)
        if x["max_hp"] and x["hp"] is not None:
            x["hp_ratio"]=x["hp"]/x["max_hp"]
        for kind,out in (("enemy_res_state","res_reduction_fraction"),("enemy_control_state","control_fraction")):
            x[out]=coverage(changes[key][kind],x["birth"],x["frame"])
    live=[e for e in enemies.values() if e["counted"] and e["hp"] is not None and e["hp"]>0]
    total=sum(damage.values())+unattributed
    efficiencies=[]
    for uid in sorted(players):
        longest=None
        for lo,hi in periods[uid]:
            hi=end if hi is None else hi
            if hi is None:
                continue
            times=[lo,*[f for f in hits[uid] if lo<=f<=hi],hi]
            pair=max(zip(times,times[1:]),key=lambda v:v[1]-v[0])
            if longest is None or pair[1]-pair[0]>longest[1]-longest[0]:
                longest=pair
        measured=uid not in unmeasured and has_events
        efficiencies.append(dict(operator=uid,damage=damage[uid] if measured else None,
            share=damage[uid]/total if measured and total and not unmeasured else None,longest_gap=longest,
            long_idle=bool(longest and longest[1]-longest[0]>=idle_frames)))
    result.update(leaks=sorted((e for e in enemies.values() if e["escaped"]),key=lambda x:x["frame"] or 0),
        top_remaining=sorted(live,key=lambda x:(-x["hp"],x["instance"]))[:3],rejected=rejected,purgatory_sp=grants,
        deaths=deaths,operators=efficiencies,unattributed_damage=unattributed if has_events else None,
        aggregate={k:r[k] for k in ("failed_seeds","first_leak_frames","frequent_leaked_enemies","mean_leaks_on_fail") if k in r})
    if target is None and has_events and result["leaks"]:
        first = result["leaks"][0]
        if first["frame"] is not None:
            target = first["instance"]
    if target is not None:
        result["handoff"] = threat_audit.describe(r, events, enemies, packets, target, request, pack=pack)
    elif request is not None:
        raise ValueError("本局没有带时间的漏怪记录，请指定 --target 敌人实例")
    return result


def markdown(d):
    def v(x):
        return "未知" if x is None else str(x)
    def pct(x):
        return "未知" if x is None else f"{x:.1%}"
    def num(x):
        return "未知" if x is None else f"{x:,.0f}"
    def items(rows):
        return "；".join(rows) or ("无" if d["detail_source"]=="events" else "未记录")
    def op(uid):
        return d["operator_names"].get(uid, v(uid))
    def rejection(x):
        costs = []
        if x["reason"] in ("insufficient_dp","insufficient_cost") or x["missing_dp"] is not None:
            costs.append("差费 "+v(x["missing_dp"]))
        if x["reason"] in ("insufficient_sp","sp_not_ready") or x["missing_sp"] is not None:
            costs.append("差技力 "+v(x["missing_sp"]))
        return " ".join([f"F{x['frame']}", op(x["operator"]), x["action"], v(x["reason"]), *costs])
    def foe(x):
        span = f"首末击 {v(x['first_hit'])}/{v(x['last_hit'])}"
        if x["first_hit"] is None and x["effective_damage"] == 0 and d["detail_source"]=="events":
            span = "未记录到有效命中"
        return (f"{x['instance']}({v(x['enemy'])}) F{v(x['frame'])}，{span}，"
                f"承伤 {num(x['effective_damage'])}，残血 {pct(x['hp_ratio'])}，减抗/控制 {pct(x['res_reduction_fraction'])}/{pct(x['control_fraction'])}")
    gaps=d["combat_unresolved"]
    lines=["# 战局尸检", "**机制告警** "+(json.dumps(gaps,ensure_ascii=False) if gaps else
        ("未见已记录缺口" if d["scope_status"]=="observed" else "作战范围待确认")),
        "**支援占位** "+items(op(uid) for uid in d["support_only"]), "", "## 终局",
        f"- {v(d['stage_id'])} · {v(d['stop'] or d['outcome'])} · F{v(d['through_frame'])} · 剩余生命 {v(d['remaining_life'])}",
        f"- 胜利投影 {v(d['stage_victory_projected'])}，范围 {v(d['scope_status'])}，输入 {d['detail_source']}",
        "", "## 漏怪与高压目标", "- 全部漏怪　"+items(foe(x) for x in d['leaks']),
        "- 终局残血最高三名（按绝对血量）　"+items(foe(x) for x in d['top_remaining']),
        "- 批次统计　"+(json.dumps(d['aggregate'],ensure_ascii=False) if d['aggregate'] else "单局"),
        "", "## 操作与技力", "- 被拒操作　"+items(rejection(x) for x in d['rejected']),
        "- 炎狱炎熔实补　"+items(f"F{x['frame']} {op(x['target'])} +{x['granted']}" for x in d['purgatory_sp']),
        "", "## 生存与仇恨", "- 非主动退场　"+items(f"F{x['frame']} {op(x['operator'])} ← {v(x['killer'])}，仇恨序 {v(' > '.join(map(op,x['taunt_order'])) if x['taunt_order'] else None)}" for x in d['deaths']),
        "", "## 有效伤害与空窗", "- 在场干员　"+items(f"{op(x['operator'])} {num(x['damage'])}（{pct(x['share'])}）" for x in d['operators']),
        f"- ≥{d['idle_threshold_frames']} 帧未造成有效伤害　"+items(f"{op(x['operator'])} F{x['longest_gap'][0]}–{x['longest_gap'][1]}" for x in d['operators'] if x['long_idle']),
        "- 环境及未归属有效伤害　"+num(d['unattributed_damage'])]
    if "handoff" in d:
        lines.extend(threat_audit.render(d["handoff"], d["operator_names"]))
    return "\n".join(lines)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replay",type=Path,required=True)
    p.add_argument("--format",choices=("markdown","json"),default="markdown")
    p.add_argument("--output",type=Path,help="写入结构化 JSON，同时按 --format 输出终端报告")
    p.add_argument("--seed",type=int)
    p.add_argument("--map-seed",type=int)
    p.add_argument("--target",help="交接诊断的敌人实例 ID，默认取首漏")
    p.add_argument("--request",type=Path,help="同版本同种子的请求，核对动作回执及后续安排")
    p.add_argument("--idle-frames",type=int,default=300)
    a=p.parse_args()
    try:
        buf=a.replay.read_bytes()
        data=json.loads(gzip.decompress(buf) if buf.startswith(b"\x1f\x8b") else buf)
        if a.output and a.output.resolve() in {f.resolve() for f in (a.request, a.replay) if f}:
            raise ValueError("输出路径不能覆盖请求或回放")
        request = json.loads(a.request.read_bytes()) if a.request else None
        result=diagnose(data,a.seed,a.map_seed,idle_frames=a.idle_frames,request=request,target=a.target)
        if a.output:
            write_json(a.output,result)
        print(markdown(result) if a.format=="markdown" else json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError,KeyError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
