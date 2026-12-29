"""从赛季主图数据与 PRTS 指标面板交叉导出离线计算所需的节点和载荷。"""
import argparse
import json
import re
from collections import Counter
from html import unescape
from pathlib import Path
from urllib.parse import unquote

DIMS = ("战略", "技巧", "调遣", "应变", "洞察", "筹划")


def import_tree(raw, widget):
    data = raw["data"]
    stage = data["mapId"]
    sizes = {"crisis_v2_04-01": (62, 7), "crisis_v2_05-01": (64, 8)}
    if stage not in sizes:
        raise ValueError("输入必须是弧光或涤墨主图")
    blocks = re.split(r'(?=<div style="position:absolute;left:)', unquote(widget))
    numbered = []
    for block in blocks:
        match = re.match(r'<div style="position:absolute;left:(\d+)px;top:(\d+)px;', block)
        if match:
            numbered.append((int(match[1]), int(match[2]), block))
    runes = {r["runeId"]: r for r in data["runes"]}
    nodes = []
    for row in data["nodes"]:
        x, y = row["position"]["x"], -row["position"]["y"]
        node = dict(id=row["id"], type=row["nodeType"], position=[x, -y])
        if row["slotPackId"]:
            node["pack"] = row["slotPackId"]
        if row["mutualExclusionGroup"]:
            node["mutex"] = row["mutualExclusionGroup"]
        if row["runeId"]:
            rune = runes[row["runeId"]]
            block, = (b for xx, yy, b in numbered if abs(x-xx)<=1 and abs(y-yy)<=1 and "评分图标_" in b)
            dim = re.search(r'评分图标_(.+?)\.png"[^>]+/>\s*(\d+)&nbsp;', block)
            icon = re.search(r"background-image:url\([^)]*/([^/)]+)\.png\)", block)[1].lower()
            # 涤墨 PRTS 406600 的重装落地晕眩使用了不带等级后缀的同名图标。
            if (stage, row["id"], icon) == ("crisis_v2_05-01", "node_40", "g_char_deploy_stun"):
                icon += "_1"
            if (not dim or int(dim[2])!=rune["score"] or dim[1] not in DIMS
                    or rune["runeName"] not in block or icon.removesuffix("_ver2") != rune["runeIcon"]):
                raise ValueError(f"节点 {node['id']} 的交叉核对失败")
            effects = []
            for effect in rune["packedRune"]["runes"]:
                board = {v["key"]:v.get("valueStr", v.get("value")) for v in effect["blackboard"]}
                effects.append(dict(key=effect["key"], board=board))
            node.update(rune=rune["runeId"], name=rune["runeName"], dimension=dim[1], score=rune["score"],
                        description=unescape(re.sub(r"</?span\b[^>]*>", "", "".join(rune["description"]))), effects=effects)
        elif node["type"] in ("KEYPOINT", "TREASURE"):
            block, = (b for xx, yy, b in numbered if abs(x-xx)<=1 and abs(y-yy)<=1)
            title = re.search(r'<b>((?:阵眼任务|晶块陈列室).+?)</b>', block)[1]
            node["name"] = title
            if node["type"] == "KEYPOINT":
                node["unlock_at"] = int(re.search(r'大于等于(\d+)分', block)[1])
            else:
                node["reward_requires"] = re.findall(r'【指标集：([^】]+)】', block)
        nodes.append(node)
    packs = []
    for row in data["packs"]:
        name = row["slotPackName"]
        block, = (b for b in blocks if f'class="bag_name">{name}<' in b)
        dim = re.search(r'Cc_battleplan_dim_(\d)', block)
        packs.append(dict(id=row["id"], name=name, bonus=row["rewardScore"],
                          dimension=DIMS[int(dim[1])] if dim else None, daily=row["isDaily"]))
    roads = [[r["startId"], r["endId"]] for r in data["roads"]]
    normal, starts = sizes[stage]
    if Counter(n["type"] for n in nodes) != dict(NORMAL=normal, START=starts, KEYPOINT=3, TREASURE=3):
        raise ValueError("主图结构改变，需复核")
    return dict(stage=data["mapId"], dimensions=list(DIMS), packs=packs, nodes=nodes, roads=roads)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("map", "widget", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args=parser.parse_args()
    tree=import_tree(json.loads(args.map.read_text("utf8")),args.widget.read_text("utf8"))
    args.output.write_text(json.dumps(tree, ensure_ascii=False, indent=2)+"\n", "utf8")


if __name__ == "__main__":
    main()
