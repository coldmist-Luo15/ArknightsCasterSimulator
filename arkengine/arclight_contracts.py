"""滞空焦点主图指标通路、互斥、六维评分与指标集奖励。"""
from collections import Counter, defaultdict
from functools import cache
import json
from pathlib import Path

TREE_FILE = Path(__file__).resolve().parents[1] / "mechanics" / "arclight-contracts-V079.json"


@cache
def tree():
    return json.loads(TREE_FILE.read_text("utf8"))


def selection(request):
    return select_tree(request, tree(), "弧光")


def select_tree(request, data, label):
    """两期主图使用各自的指标、起点与奖励，共用连通性和互斥检查。"""
    fields = [k for k in ("crisis_rune_ids", "contract_ids", "rune_ids") if k in request]
    if len(fields)>1 or "recal_rune_ids" in request:
        raise ValueError(f"{label}请用一份 crisis_rune_ids 指标列表")
    ids = request[fields[0]] if fields else []
    if not isinstance(ids,(list,tuple)) or any(not isinstance(i,str) for i in ids) or len(set(ids)) != len(ids):
        raise ValueError(f"{label}指标必须为不重复的 ID 列表")
    nodes = [n for n in data["nodes"] if n["type"]=="NORMAL"]
    chosen = [n for n in nodes if n["rune"] in ids]
    if len(chosen)!=len(ids):
        raise ValueError(f"未知{label}指标 {sorted(set(ids)-{n['rune'] for n in chosen})}")
    mutex = Counter(n["mutex"] for n in chosen if "mutex" in n)
    if any(v>1 for v in mutex.values()):
        raise ValueError(f"不能同时选择互斥指标 {[n['rune'] for n in chosen if mutex[n.get('mutex')]>1]}")
    keypoints = {n["id"] for n in data["nodes"] if n["type"]=="KEYPOINT"}
    # The late-season benchmark uses all three already claimed keypoints as new roots.
    unlocked = request.get("crisis_unlocked_keypoints", sorted(keypoints))
    if not isinstance(unlocked,(list,tuple)) or any(k not in keypoints for k in unlocked):
        raise ValueError(f"未知的{label}阵眼 ID")
    reached = {n["id"] for n in data["nodes"] if n["type"]=="START"} | set(unlocked)
    allowed = reached | {n["id"] for n in chosen}
    neighbors = defaultdict(list)
    for a,b in data["roads"]:
        neighbors[a].append(b)
        neighbors[b].append(a)
    todo = list(reached)
    while todo:
        for n in neighbors[todo.pop()]:
            if n in allowed and n not in reached:
                reached.add(n)
                todo.append(n)
    missing = [n["rune"] for n in chosen if n["id"] not in reached]
    if missing:
        raise ValueError(f"指标没有通路连接可用起点 {missing}")
    dimensions = dict.fromkeys(data["dimensions"],0)
    for n in chosen:
        dimensions[n["dimension"]] += n["score"]
    packs = []
    for pack in data["packs"]:
        maximum = {}
        for n in nodes:
            if n["pack"]==pack["id"]:
                key = n.get("mutex",n["id"])
                maximum[key] = max(maximum.get(key,0),n["score"])
        full = sum(maximum.values())
        points = sum(n["score"] for n in chosen if n["pack"]==pack["id"])
        bonus = pack["bonus"] if points==full else 0
        if bonus:
            dimensions[pack["dimension"]] += bonus
        packs.append(dict(id=pack["id"],name=pack["name"],points=points,maximum=full,bonus=bonus))
    return chosen, dict(score=sum(dimensions.values()), dimensions=dimensions, packs=packs,
                        node_points=sum(n["score"] for n in chosen), bonus=sum(p["bonus"] for p in packs))


def contract_selection(request):
    chosen, _ = selection(request)
    rows = []
    for n in chosen:
        row = dict(id=n["rune"], node=n["id"], pack=n["pack"], name=n["name"],
                   score=n["score"], dimension=n["dimension"], description=n["description"])
        # Preserve the original three start-node report fields for existing callers.
        first = n["effects"][0]["board"]
        if n["rune"]=="enemy_atk_1":
            row.update(effect="enemy_atk",value=first["atk"])
        elif n["rune"] in ("enemy_physical_reduction_1","enemy_magical_reduction_1"):
            row.update(effect="physical_reduction" if "[phy]" in first["key"] else "arts_reduction",
                       value=-first["damage_scale"])
        rows.append(row)
    return rows
