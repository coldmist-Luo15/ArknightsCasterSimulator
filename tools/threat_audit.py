"""把一次漏怪拆到具体实例、可见窗口、实扣血量与动作回执。只读已生成的回放。"""
from collections import Counter, defaultdict

from arkengine.action_timeline import LOCKS, resolved_actions
from arkengine.fixed import ONE

TRANSITIONS = {"spawn", "carp_dive", "carp_jump", "carp_surface", "carp_exposed",
               "soldier_absorbed", "burst_start", "enemy_killed", "enemy_escaped"}


def _inputs(report, events, request, *, pack=None):
    """用实际执行序列核对请求。结算后的动作只能称为计划，不能声称就绪。"""
    from tools.axis_native import NativeMap
    from tools.eval_seeds import fingerprint

    if not isinstance(request, dict) or not isinstance(request.get("actions"), list):
        raise ValueError("交接诊断需要含 actions 的正式请求")
    if report.get("input_request_sha256") and report["input_request_sha256"] != fingerprint(request):
        raise ValueError("原请求与回放的摘要不同，请核对编队、操作、种子和时钟")
    stage = report.get("stage_id", report.get("stage"))
    if stage and stage != request.get("stage_id"):
        # 旧普通图回放只写关卡展示编号，例如 0-4。若有正式 ID，绝不以展示编号覆盖。
        from tools.axis_document import load_document
        if "stage_id" in report or load_document(request, pack).scene.stage.get("code") != stage:
            raise ValueError("请求与回放的关卡不一致")
    for field in ("battle_random_seed", "map_random_seed"):
        if field in report and field in request and request[field] != report[field]:
            raise ValueError(f"请求与回放的 {field} 不一致")
    selected = next((request[k] for k in ("crisis_rune_ids", "contract_ids", "rune_ids", "recal_rune_ids")
                     if k in request), ())
    if "rune_ids" in report and set(report["rune_ids"] or ()) != set(selected or ()):
        raise ValueError("请求与回放的词条不一致")
    through = report.get("through_frame")
    if not isinstance(through, int):
        raise ValueError("缺少 through_frame，不能核对请求")
    actions = request["actions"]
    choices = {r["index"]: r for r in report.get("axis_decisions", ())}
    if set(choices) != {i for i, a in enumerate(actions) if "when" in a} or any(
            actions[i]["frame"] != r["planned"] for i, r in choices.items()):
        raise ValueError("请求与回放的条件轴回执不一致")
    indexed = resolved_actions(actions, choices.values(), through)
    markers = [e for e in events if e.get("kind") == "player_input"]
    if markers and [e.get("action") for e in markers] != [a for _, a in indexed]:
        raise ValueError("请求的已到达动作与实际输入不一致，请核对轴版本和种子")
    receipts = NativeMap._receipts(indexed, events, through)
    actual = {i: e for (i, _), e in zip(indexed, markers)}
    rows = []
    for i, a in enumerate(actions):
        decision = choices.get(i, {})
        frame = decision.get("frame") if "when" in a else a["frame"]
        row = dict(index=i, operator_id=a.get("operator_id"), kind=a.get("kind", "deploy"),
                   planned=a["frame"], frame=frame, decision=decision.get("status", "fixed"),
                   observed=decision.get("observed"), receipt=receipts.get(i))
        if frame is None:
            row["status"] = row["decision"]
        elif frame > through:
            row["status"] = "not_reached"
        else:
            label = row["receipt"] or ""
            row["status"] = ("rejected" if label.startswith("拒绝") else "skipped" if label.startswith("跳过")
                             else "unconfirmed" if not label or label == "未确认" else "accepted")
        if i in actual:
            row.update(dp_before=actual[i].get("dp_before"), dp_after=actual[i].get("dp_after"))
        rows.append(row)
    return rows, bool(markers)


def _summarize_hits(packets, instance, start, until):
    # 同技能同来源在同一时窗的实际扣血次数。多目标攻击可以同时命中多只，不能视作抢靶。
    hits = defaultdict(list)
    totals = Counter()
    for frame, target, owner, kind, damage in packets:
        if start <= frame <= until and damage is not None and damage > 0:
            totals[owner, kind] += 1
            if target == instance:
                hits[owner, kind].append((frame, damage))
    return sorted((dict(source=owner, kind=kind, hits=len(rows), all_hits=totals[owner, kind],
                        first=rows[0][0], last=rows[-1][0], damage=sum(v for _, v in rows))
                   for (owner, kind), rows in hits.items()), key=lambda x: -x["damage"])


def hit_points(event):
    """普通图定点数与同场十进制事件都按实际生命读取。"""
    if isinstance(event.get("hp_after_q32"), (int, float)):
        return event["hp_after_q32"] / ONE
    return event.get("hp_after")


RELEASE_LABELS = {"enemy_spell_release": "发弹", "artillery_mark": "标地", "enemy_melee_hit": "近战",
                  "crossbow_release": "发箭", "cocktail_release": "投掷", "egun_release": "射击",
                  "bombardier_release": "发炮", "cliff_release": "射击", "cliff_skill_release": "连射"}
DIRECT_HITS = frozenset(("enemy_spell_hit","crossbow_hit","cocktail_hit","egun_hit","cliff_hit"))


def attacks(events):
    """按事件原序追一次抬手。只用实发和实际受击归因，多个在途同源弹不猜对应关系。"""
    chains, pending, flights = [], {}, defaultdict(list)
    marks, detonations, impacts = defaultdict(list), defaultdict(list), defaultdict(list)
    shell_hits = defaultdict(list)
    for e in events:
        kind, f, src = e.get("kind"), e["frame"], e.get("source")
        holder = e.get("holder") or e.get("target")
        if kind == "heat_vent_hit":
            kind = e.get("incoming_kind",kind)
        if kind in LOCKS and src:
            targets = list(e.get("targets") or ([holder] if holder else []))
            row = dict(source=src, frame=f, targets=targets, planned=e.get("release_frame"),
                       attack=e.get("attack"), releases=[])
            if src in pending:
                pending[src]["next_lock"] = dict(frame=f, targets=targets)
            pending[src] = row
            chains.append(row)
        elif kind in ("enemy_attack_interrupted", "mantra_attack_interrupted"):
            row = pending.get(src or e.get("target"))
            if (row and not row["releases"] and not row.get("interrupted")
                    and (row["planned"] is None or f <= row["planned"])):
                row["interrupted"] = dict(frame=f, kind=kind, stacks=e.get("stacks"))
        elif kind in RELEASE_LABELS:
            row = pending.get(src)
            if not row or row.get("interrupted") or row["planned"] not in (None, f):
                continue
            # 结算瞬间重新选靶的敌人会改变目标，不能直接假设朝抬手对象发射。
            uid = e.get("operator_id") if kind == "enemy_melee_hit" else holder
            item = dict(frame=f, target=uid, kind=kind)
            row["releases"].append(item)
            if kind.endswith("_release"):
                if e.get("impact_frame") is not None:
                    item["impact_frame"] = e["impact_frame"]
                if uid:
                    family = "cliff" if kind=="cliff_skill_release" else kind.removesuffix("_release")
                    flights[src,uid,family].append(item)
            elif kind == "enemy_melee_hit":
                item["hit"] = dict(frame=f, hp_after=hit_points(e))
            elif e.get("impact_frame") is not None:
                item.update(row=e.get("row"), col=e.get("col"), impact_frame=e["impact_frame"])
                marks[src,e["impact_frame"],e.get("row"),e.get("col")].append(item)
        elif kind == "bombardier_impact":
            # A shell can hit a replacement on the same tile. Its original target never changes.
            live = flights.get((src,holder,"bombardier"),[])
            matched = [shot for shot in live if shot["frame"] == e.get("release_frame",shot["frame"])]
            if len(matched)==1:
                shot = matched[0]
                live.remove(shot)
                shot["impact_frame"]=f
                shot["blast"]=dict(frame=f,targets=list(e["holders"]))
                shell_hits[src,f].append(shot)
            else:
                for shot in matched:
                    shot.setdefault("ambiguous",[]).append(f)
        elif kind == "bombardier_hit":
            matches = [s for s in shell_hits.get((src,f),()) if holder in s["blast"]["targets"]]
            if len(matches)==1:
                shot=matches[0]
                shot["blast"].setdefault("hits",{})[holder]=dict(frame=f,hp_after=hit_points(e))
                if holder == shot["target"] and "left" not in shot:
                    shot["hit"]=shot["blast"]["hits"][holder]
            elif matches:
                for shot in matches:
                    shot.setdefault("ambiguous",[]).append(f)
        elif kind == "artillery_detonation":
            detonations[src,f,e.get("row"),e.get("col")].append(e)
        elif kind == "artillery_hit":
            impacts[src,f,e.get("operator_id")].append(e)
        elif kind in DIRECT_HITS:
            key = src, e.get("holder") or e.get("operator_id") or e.get("target"), kind.removesuffix("_hit")
            live = flights.get(key, [])
            group = [s for s in live if s.get("impact_frame", f) == f]
            if len(group) == 1 and "ambiguous" not in group[0]:
                group[0]["hit"] = dict(frame=f, hp_after=hit_points(e))
                live.remove(group[0])
                if not live:
                    del flights[key]
            elif group:
                for item in group:
                    item.setdefault("ambiguous", []).append(f)
        elif kind in ("withdraw", "operator_defeated"):
            for key in [k for k in flights if k[1] == e.get("operator_id")]:
                for item in flights[key] if key[2]=="bombardier" else flights.pop(key):
                    item["left"] = dict(frame=f, kind=kind)
    # 炮击按标记格结算。标记目标离场后仍可能伤到其他人，不用最初锁定替代实际命中名单。
    actual = Counter((src,f,uid) for (src,f,_,_),rows in detonations.items()
                     for e in rows for uid in e.get("targets",()))
    for key, shots in marks.items():
        src, f, _, _ = key
        explosions = detonations.get(key, [])
        if len(shots) != 1 or len(explosions) != 1:
            if explosions:
                for shot in shots:
                    shot["ambiguous"] = [f]
            continue
        shot = shots[0]
        targets = list(explosions[0].get("targets", ()))
        shot["blast"] = dict(frame=f,targets=targets)
        uid = shot["target"]
        matches = impacts.get((src,f,uid), [])
        if uid in targets and actual[src,f,uid] == 1 and len(matches) == 1:
            shot["hit"] = dict(frame=f,hp_after=hit_points(matches[0]))
    return chains


def _attack_lines(rows, names):
    def label(uid):
        return names.get(uid) or uid or "未记录"

    for r in rows:
        s = f"- F{r['frame']} {r['source']} 锁定 " + "、".join(map(label, r["targets"]))
        if r.get("interrupted"):
            event = r["interrupted"]
            s += f"，F{event['frame']} " + ("真言打断" if event["kind"].startswith("mantra") else "被打断")
        elif not r["releases"]:
            s += f"，原定 F{r['planned']}" if r["planned"] is not None else ""
            s += "，未见实发记录"
        for shot in r["releases"]:
            action = RELEASE_LABELS[shot["kind"]]
            s += f"，F{shot['frame']} {action} → {label(shot['target'])}"
            if "blast" in shot:
                blast = shot["blast"]
                victims = "、".join(map(label,blast["targets"])) or "无人"
                s += f"，F{blast['frame']} 爆炸波及 {victims}"
            if "hit" in shot:
                s += f"，F{shot['hit']['frame']} 命中"
                if shot["hit"].get("hp_after") == 0:
                    s += "，生命归零"
            elif "ambiguous" in shot:
                s += "，多弹重叠，命中归属待核"
            elif "left" in shot:
                leave = shot["left"]
                s += f"，F{leave['frame']} " + ("撤退" if leave["kind"] == "withdraw" else "阵亡")
                s += "，未见这发命中"
        if "next_lock" in r:
            nxt = r["next_lock"]
            s += f"。下次 F{nxt['frame']} 锁定 " + "、".join(map(label, nxt["targets"]))
        yield s


def describe(report, events, enemies, packets, target, request=None, *, pack=None):
    if target not in enemies:
        raise ValueError(f"该回放没有敌人实例 {target}")
    foe = enemies[target]
    end = foe["frame"]
    if end is None:
        raise ValueError("缺少实例的终止帧")
    # 普通图可能只报告末击归零，没有独立离场事件。不能把剩余整局算成此目标的伤害空窗。
    zero = foe.get("hp_zero_frame")
    zero_only = (not foe["escaped"] and foe.get("hp") == 0 and zero is not None and zero < end
                 and not any(e.get("kind") == "enemy_killed" and e.get("target") == target for e in events))
    if zero_only:
        end = zero
    history = [{k: e[k] for k in ("frame", "kind", "cell", "printed", "route", "source") if k in e}
               for e in events if e.get("target", e.get("instance_id")) == target
               and e.get("kind") in TRANSITIONS and e["frame"] <= end]
    start = foe["birth"] if foe["birth"] is not None else 0
    exposed = [e["frame"] for e in history if e["kind"] == "carp_exposed"]
    window = exposed[-1] if exposed else start
    amounts = _summarize_hits(packets, target, start, end)
    recent = _summarize_hits(packets, target, window, end) if exposed else amounts
    last = max((x["last"] for x in recent), default=None)
    related = [dict(instance=k, enemy=x["enemy"], escaped=x["escaped"], hp=x["hp"], frame=x["frame"])
               for k, x in enemies.items() if k.startswith(target + "/") and x["birth"] is not None]
    first_leak = min((x for x in enemies.values() if x["escaped"] and x["frame"] is not None),
                     key=lambda x: x["frame"], default=None)
    result = dict(foe=foe, transitions=history, related_instances=related, window_end=end, hp_zero_only=zero_only,
                  first_leak=first_leak, enemy_attacks=attacks(events),
                  damage_sources=amounts, last_exposure=exposed[-1] if exposed else None,
                  window_start=window, window_sources=recent, last_damage=last,
                  frames_after_last_damage=end-last if last is not None else None)
    if request is not None:
        actions, verified = _inputs(report, events, request, pack=pack)
        result.update(actions=actions, input_sequence_matched=verified)
        # 仅固定帧或已触发的动作有确定时间。条件轴的“原定帧”不是预约帧。
        future = [r for r in actions if r["frame"] is not None and r["frame"] > end]
        if future:
            next_frame = min(r["frame"] for r in future)
            result.update(next_actions=[r for r in future if r["frame"] == next_frame],
                          frames_to_next_input=next_frame-end)
    return result


def render(audit, names):
    foe = audit["foe"]
    end_kind = ("漏怪" if foe["escaped"] else "末击血量归零，未记录离场" if audit.get("hp_zero_only")
                else "已击杀" if any(x["kind"] == "enemy_killed" for x in audit["transitions"]) else "记录截止")
    rows = ["", "## 目标交接", f"- {foe['instance']} · {end_kind} F{audit.get('window_end', foe['frame'])}"]
    if foe["hp"] is not None:
        rows[-1] += f"，剩余 {foe['hp']:,.1f} HP"
    if audit["transitions"]:
        rows.append("- " + " → ".join(f"F{e['frame']} {e['kind']}" for e in audit["transitions"]))
    leak = audit.get("first_leak")
    if leak and leak["instance"] != foe["instance"]:
        rows.append(f"- 全局首漏为 F{leak['frame']} {leak['instance']}。本目标的结果与整局分开判断。")
    if audit["last_damage"] is not None:
        rows.append(f"- 窗口从 F{audit['window_start']} 起，末次实扣 F{audit['last_damage']}，"
                    f"到窗口结束相差 {audit['frames_after_last_damage']} 帧")
    for h in audit["window_sources"]:
        who = names.get(h["source"], h["source"] or "未归属")
        rows.append(f"- {who} · {h['kind']} · F{h['first']}–{h['last']} · "
                    f"目标扣血 {h['damage']:,.1f}，该目标 / 全场同来源同类型 {h['hits']}/{h['all_hits']} 次")
    if audit.get("input_sequence_matched") is False:
        rows.append("- 回放缺少逐手输入标记，未核实原轴与实际输入的一致性")
    for r in audit.get("next_actions", ()):
        label = names.get(r["operator_id"], r["operator_id"])
        rows.append(f"- 后续排定 F{r['frame']} {label} {r['kind']}，晚 {audit['frames_to_next_input']} 帧。"
                    "排定时间不代表可执行或生效时间。")
    for r in audit.get("actions", ()):
        if r["status"] in ("skipped", "rejected", "waiting", "unconfirmed") or r["decision"] == "fallback":
            label = names.get(r["operator_id"], r["operator_id"])
            rows.append(f"- 第 {r['index']+1} 手 {label} {r['kind']} · {r['decision']} · "
                        f"{r['receipt'] or r['status']}")
    chains = audit.get("enemy_attacks", [])
    if chains:
        own = [r for r in chains if r["source"] == foe["instance"]]
        rows.extend(["", "## 敌方抬手与实际受击", "该实例末六次出手" if own else "全场末六次出手"])
        rows.extend(_attack_lines((own or chains)[-6:], names))
    return rows
