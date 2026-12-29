"""把先前阵亡和战线空档转成撤退、换位及返场的可回放对照。"""

from collections import Counter
from copy import deepcopy

from arkengine.attack_range import cached_box_contact, range_cells
from tools.axis_document import coord


def _added(q, action):
    copy = deepcopy(q)
    copy["actions"].append(action)
    copy["actions"].sort(key=lambda a: a["frame"])
    return copy


def predecessor(a):
    """识别求解器生成的等费顺序，遇到其他条件、兜底与延迟时保留用户原有语义。"""
    if a.get("kind", "deploy") != "deploy" or a.get("phase", "after_tick") != "after_tick":
        return None
    rule = a.get("when", {})
    if set(rule) != {"start", "delay", "all"} or rule["start"] != 0 or rule["delay"] != 1:
        return None
    tests = rule["all"]
    if len(tests) != 2 or tests[0] != dict(
        type="deployable", actor=a["operator_id"], row=a["row"], col=a["col"]
    ):
        return None
    if tests[1].get("type") == "deployed":
        return tests[1].get("actor")


def handoff(q, i, observed, *, withdraw=None, chain=False):
    """放开要求前手仍在场的限制。费用、占位、禁格和可用卡继续由部署信号核对。"""
    v = deepcopy(q)
    if withdraw:
        v["actions"].append(withdraw)
    a = v["actions"][i]
    rule = a["when"]
    rule["all"] = rule["all"][:1]
    rule["start"] = observed
    a["frame"] = observed + 1
    if chain:
        # 后续不抢前一人的预定费用。即使链中另一人离场，也能在各自的原定时刻等现场可部署。
        prior = a["operator_id"]
        start = observed
        for later in v["actions"][i + 1 :]:
            if predecessor(later) != prior:
                continue
            start = max(start + 1, later["frame"] - 1)
            later["when"]["all"] = later["when"]["all"][:1]
            later["when"]["start"] = start
            later["frame"] = start + 1
            prior = later["operator_id"]
    v["actions"].sort(key=lambda a: a["frame"])
    return v


def unlock(q, board, trace):
    for i, when in trace.get("blocked", {}).items():
        a = q["actions"][i]
        previous = predecessor(a)
        if not previous or trace["presence"].get(i):
            continue
        label = board.names[a["operator_id"]]
        why = f"{board.names[previous]}已经离场，{label} F{when} 在原格可下却仍等前手在场。到该时刻仅等可部署，核对卡费和后段接手。"
        single = handoff(q, i, when)
        yield f"unlock_{i}", single, why
        whole = handoff(q, i, when, chain=True)
        if whole != single:
            yield f"chain_{i}", whole, why + "余下同类接力不再要求前手一直存活，最早仍按各自原定时刻等费。"


def lethal_lock(incident, death):
    uid = death["actor"]

    def aimed(e):
        return e["target"] == uid or uid in (e.get("targets") or ())

    # 同帧多次受击只采信唯一有归零记录的那发。若生命记录缺失，必须仅有一次可能的受击。
    hits = [
        e
        for e in incident["incoming"]
        if e["frame"] == death["frame"] and aimed(e) and e["kind"].endswith("_hit")
    ]
    lethal = [e for e in hits if e.get("hp_after") == 0]
    if not lethal and len(hits) == 1 and hits[0].get("hp_after") is None:
        lethal = hits
    if len(lethal) != 1 or not lethal[0].get("source"):
        return
    hit = lethal[0]
    expected = {
        "enemy_spell_hit": "enemy_spell_release",
        "artillery_hit": "artillery_mark",
        "enemy_melee_hit": "enemy_melee_hit",
        "crossbow_hit": "crossbow_release",
        "cocktail_hit": "cocktail_release",
        "egun_hit": "egun_release",
        "bombardier_hit": "bombardier_release",
        "cliff_hit": "cliff_release",
    }.get(hit["kind"])
    proven = [
        c
        for c in incident.get("chains", ())
        if c["source"] == hit["source"] and uid in c["targets"]
        for s in c["releases"]
        if (s["kind"] == expected or hit["kind"] == "cliff_hit" and s["kind"] == "cliff_skill_release")
        and s["target"] == uid
        and s.get("hit", {}).get("frame") == death["frame"]
        and s["hit"].get("hp_after") in (None, 0)
    ]
    if len(proven) == 1 and death["frame"] - proven[0]["frame"] >= 2:
        return proven[0]


def relief(q, board, focus, trace, shapes, journey, vacancies):
    from .axis_tactics import _move

    yield from unlock(q, board, trace)
    incident = trace["exchange"]
    defeats = {e["actor"]: e for e in incident["defeated"] if e["frame"] < focus["until"]}
    if not defeats:
        return
    hits = Counter(e["actor"] for e in incident["hits"] if e["frame"] < focus["until"])
    busy = {a.get("operator_id") for a in q["actions"] if a.get("kind") == "withdraw"}
    field = board.scene.level["mapData"]["map"]
    choices = []
    for i, shape in shapes.items():
        action = q["actions"][i]
        uid = action["operator_id"]
        if uid in busy or uid not in defeats or not trace["presence"].get(i):
            continue
        death = defeats[uid]
        choices.append((hits[uid], death["frame"], i, action, death))
    options = []
    for count, f, i, action, death in sorted(choices):
        uid = action["operator_id"]
        who = board.names[uid]
        lock = lethal_lock(incident, death)
        if lock and not any(k == "evacuate" for k, _, _ in options):
            observed = lock["frame"]
            # Use a visible targeting event. Withdrawing on the preceding frame
            # leaves a chance for a pending projectile to resolve or redirect.
            delay = f - observed - 1
            cmd = dict(
                kind="withdraw",
                operator_id=uid,
                frame=f - 1,
                when=dict(
                    start=observed,
                    end=observed,
                    delay=delay,
                    all=[dict(type="targeted", actor=uid), dict(type="deployed", actor=uid)],
                ),
            )
            options.append(
                (
                    "evacuate",
                    _added(q, cmd),
                    f"{who}原局 F{observed} 被 {lock['source']} 锁定，F{f} 阵亡。"
                    f"若该时刻仍被锁定，延后 {delay} 帧撤，核对离手、下一发改靶、返费和再部署。",
                )
            )
            for j, a in enumerate(q["actions"]):
                if predecessor(a) != uid or j not in shapes:
                    continue
                following = trace["presence"].get(j)
                if following and following[0][0] <= f:
                    continue
                replacement = board.names[a["operator_id"]]
                options.append(
                    (
                        "handoff",
                        handoff(q, j, f - 1, withdraw=cmd, chain=True),
                        f"{who} F{observed} 受锁时才执行 F{f - 1} 撤退。{replacement}在原撤退时点后只等足费与空位，"
                        "后续同类接力守原定下限。核实退费是否提前了接手、这发是否转移、下一发由谁承受。",
                    )
                )
                break
        if i in trace["return_ready"] and not any(k == "return" for k, _, _ in options):
            available = trace["return_ready"][i]
            signal = dict(type="deployable", actor=uid, row=action["row"], col=action["col"])
            at = available["frame"] + 1
            cmd = dict(action, frame=at, when=dict(all=[signal], start=at - 1, delay=1))
            options.append(
                (
                    "return",
                    _added(q, cmd),
                    f"{who}原局 F{f} 阵亡，原格可再部署至迟 F{at - 1}，需 {available['cost']} 费。"
                    "过原阵亡时点且现场再次可部署才返场，核对接手和后续卡费。",
                )
            )
        if not vacancies.get(i) or any(k == "shelter" for k, _, _ in options):
            continue
        path = [pos for tick, pos in journey if tick > f]
        if not path:
            continue
        data = board.t.read("excel/range_table.json")[shapes[i][1]]
        r, c = action["row"], action["col"]
        best = None
        for tile in vacancies[i]:
            for d in shapes[i][0]:
                candidate = _move(action, tile, d)
                cells = frozenset(range_cells(data, candidate, len(field), len(field[0])))
                frames = sum(cached_box_contact(*pos, cells) for pos in path)
                distance = abs(r - tile[0]) + abs(c - tile[1])
                rank = (frames, -distance, int(d == action["direction"]))
                if frames and (not best or rank > best[0]):
                    best = rank, candidate
        if best:
            rank, new = best
            changed = deepcopy(q)
            changed["actions"][i] = new
            options.append(
                (
                    "shelter",
                    changed,
                    f"{who} F{f} 阵亡，改到原部署时可用的 {coord(new['row'], new['col'])}。"
                    f"假如存活，原局后续路径可接触 {rank[0]} 帧。验证能否避开致命弹并接住漏敌。",
                )
            )
    yield from options
