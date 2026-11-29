"""Build a deterministic source navigation index for the 41 audited V079 caster skills."""
import argparse
from collections import deque
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import struct

from arkengine.opening_scene import PinnedTables


ROOT = Path(__file__).resolve().parents[1]
PREFABS = ROOT / "runs/2026-11-20-caster-prefabs/caster-prefabs.json.gz"
BASE = ROOT / "runs/2026-11-18-cn2791-base-index"
LIB = BASE / "extracted/lib/arm64-v8a/libil2cpp.so"
LIB_HASH = "8cc0ab1328afd3c9d0d5674f4be300c5f2368a8a36d02fc293e9345e153b973e"
OUTPUT = ROOT / "runs/2026-11-23-cost-audit/41技能底层索引.json.gz"
SKILLS = {
    "黑键": (2, 3), "林": (1, 2, 3), "伊芙利特": (1, 2, 3), "艾雅法拉": (1, 2, 3),
    "莫斯提马": (2, 3), "异客": (1, 2, 3), "刻俄柏": (1, 2, 3), "霍尔海雅": (1, 2, 3),
    "卡涅利安": (1, 2, 3), "圣聆初雪": (1, 2, 3), "谬因": (2, 3), "真言": (1, 2),
    "维伊": (2, 3), "逻各斯": (2,), "妮芙": (2, 3), "玛露西尔": (3,), "和弦": (2,), "雪绒": (1, 2),
}


def walk(obj, path=""):
    yield path, obj
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from walk(value, f"{path}/{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from walk(value, f"{path}/{i}")
    elif isinstance(obj, str) and path.endswith("/SerializedState") and obj.startswith(("[", "{")):
        yield from walk(json.loads(obj), path + "/$decoded")


def references(node):
    edges = []
    for path, value in walk(node):
        if not isinstance(value, dict):
            continue
        if value.get("loadFromDB") and value.get("buffKey"):
            edges.append((path + "/buffKey", "buffs", value["buffKey"]))
        if value.get("templateKey"):
            edges.append((path + "/templateKey", "templates", value["templateKey"]))
        if value.get("$type", "").split(",")[0].endswith("+CreateBuffById") and value.get("_buffKey"):
            group = "dynamic_buff_keys" if value.get("_loadFromBlackboard") else "buffs"
            edges.append((path + "/_buffKey", group, value["_buffKey"]))
        for attr in ("_projectileKey", "_mergeProjectileKey", "_tokenKey", "tokenKey"):
            if isinstance(value.get(attr), str) and value[attr]:
                edges.append((path + "/" + attr, "tokens" if "token" in attr.lower() else "projectiles", value[attr]))
    return edges


class SourceIndex:
    def __init__(self, snapshot, tables):
        self.snapshot = snapshot
        self.tables = tables
        self.assets = snapshot["assets"]
        self.buff_data = tables.read("buff_table.json")
        self.graph_data = tables.read("battle/buff_template_data.json")
        self.prefabs = {}
        self.graphs = {}
        self.buff_refs = {}
        self.dependency_assets = {}
        self.scripts = set()

    def graphs_for(self, edges):
        queue = deque((group, key) for _, group, key in edges)
        found = set()
        unresolved = set()
        while queue:
            group, key = queue.popleft()
            if (group, key) in found:
                continue
            found.add((group, key))
            if group == "templates" and key in self.graph_data:
                if key not in self.graphs:
                    cfg = self.graph_data[key]
                    events = {}
                    for event, actions in cfg["eventToActions"].items():
                        nodes = []
                        for p, v in walk(actions):
                            if isinstance(v, dict) and "$type" in v:
                                name = v["$type"].split(",")[0]
                                row = dict(path=p, node=name)
                                if name.endswith("+SwitchMode"):
                                    row["switch"] = {k: val for k, val in v.items() if k != "$type"}
                                nodes.append(row)
                        events[event] = nodes
                    self.graphs[key] = dict(events=events, references=references(cfg))
                queue.extend((g, k) for _, g, k in self.graphs[key]["references"])
            elif group == "buffs" and key in self.buff_data:
                if key not in self.buff_refs:
                    d = self.buff_data[key]
                    self.buff_refs[key] = {k: d.get(k) for k in ("buffKey", "templateKey", "durationKey", "overrideType",
                                                                  "triggerInterval", "firstTriggerInterval", "triggerCnt")}
                if self.buff_refs[key]["templateKey"]:
                    queue.append(("templates", self.buff_refs[key]["templateKey"]))
            elif group in ("projectiles", "tokens") and key in self.assets[group]:
                dep = self.assets[group][key]
                self.dependency_assets[f"{group}/{key}"] = (
                    {k: v["source"] for k, v in dep.items()} if group == "projectiles" else dep["source"])
            else:
                unresolved.add(f"{group}/{key}")
        return dict(templates=sorted(k for g, k in found if g == "templates" and k in self.graphs),
                    unresolved=sorted(unresolved))

    def prefab(self, group, key):
        pointer = f"{group}/{key}"
        if pointer in self.prefabs:
            return self.prefabs[pointer]
        asset = self.assets[group][key]
        rows = []
        for c in asset["components"]:
            if c["type"] != "MonoBehaviour":
                continue
            fields = c["fields"]
            refs = references(fields)
            modes = {k: v for k, v in fields.items() if ("mode" in k.lower() and "index" in k.lower())
                     or k in ("_switchToMode", "_switchToModeDown", "_downMode")}
            ids = [(p, v["m_FileID"], v["m_PathID"]) for p, v in walk(fields)
                   if isinstance(v, dict) and v.get("m_PathID") and "m_FileID" in v]
            candidates = c.get("script_candidates", [])
            self.scripts.update((b["assembly"], b["namespace"], b["name"]) for b in candidates)
            buff_boards = [dict(path=p, template=v["templateKey"], blackboard=v["blackboard"])
                           for p, v in walk(fields) if isinstance(v, dict) and v.get("templateKey") and v.get("blackboard")]
            rows.append(dict(path=c["path"], id=c["id"], game_object=c["game_object"], script=c["script"],
                             script_candidates=candidates, active=c["active"], enabled=c["enabled"],
                             mode_fields=modes, object_refs=ids, asset_refs=refs, buff_boards=buff_boards,
                             **self.graphs_for(refs)))
        record = dict(source=asset["source"], components=rows)
        self.prefabs[pointer] = record
        return record

    def operator(self, uid, slots):
        raw = self.assets["characters"][uid]["components"]
        unit = self.tables.read("excel/character_table.json")[uid]
        summary = self.snapshot["operators"][uid]
        character = self.prefab("characters", uid)
        by_id = {c["id"]: c for c in raw}
        owner, = (c for c in raw if c["path"] == "" and "_modes" in c["fields"])
        modes = []
        for i, p in enumerate(owner["fields"]["_modes"]):
            mode = by_id[p["m_PathID"]]
            bound = {}
            for key in ("_attack", "_combat", "_attackTrigger", "_generalAbilities"):
                bound[key] = [(v["m_PathID"], by_id[v["m_PathID"]]["path"], by_id[v["m_PathID"]]["script"])
                              for _, v in walk(mode["fields"][key])
                              if isinstance(v, dict) and v.get("m_PathID") in by_id]
            modes.append(dict(index=i, path=mode["path"], id=mode["id"], bound=bound))
        skills = []
        for slot in slots:
            binding = unit["skills"][slot - 1]
            sid = binding["skillId"]
            level = self.tables.read("excel/skill_table.json")[sid]["levels"][-1]
            sk = summary["skills"][sid]
            assert sk["slot"] == slot and sk["prefab"] == (binding["overridePrefabKey"] or level["prefabId"])
            skill = self.prefab("skills", sk["prefab"])
            root_components = [c for c in skill["components"] if c["path"] == ""]
            switches = []
            for c in skill["components"]:
                for field in ("_switchToMode", "_downMode"):
                    dest = c["mode_fields"].get(field)
                    if type(dest) is int and 0 <= dest < len(modes):
                        switches.append(dict(component=c["id"], field=field, destination=modes[dest]["path"],
                                             condition="controller_field"))
                for tmpl in c["templates"]:
                    for ev, actions in self.graphs[tmpl]["events"].items():
                        for n in actions:
                            if "switch" not in n:
                                continue
                            sw = n["switch"]
                            index = sw["_modeIndex"]
                            direct = not sw["_loadModeFromBlackboard"] and not sw["_restoreDefault"]
                            dest = modes[index]["path"] if direct and 0 <= index < len(modes) else None
                            condition = "template_branch" if direct else "runtime_blackboard_or_default"
                            graph = self.graph_data[tmpl]["eventToActions"][ev]
                            assignments = [x for _, x in walk(graph) if isinstance(x, dict)
                                           and x.get("_outputKey") == "mode"]
                            candidates = []
                            if sw["_loadModeFromBlackboard"] and not sw["_restoreDefault"]:
                                for attached in c["buff_boards"]:
                                    if attached["template"] != tmpl:
                                        continue
                                    board = {b["key"]: b["value"] for b in attached["blackboard"]}
                                    names = [n.get("_inputKey") for n in assignments] if assignments else ["mode"]
                                    for field in names:
                                        idx = board.get(field)
                                        if idx is not None and int(idx) == idx and 0 <= idx < len(modes):
                                            candidates.append(dict(field=field, board=attached["path"], index=int(idx),
                                                                   destination=modes[int(idx)]["path"]))
                                if len(candidates) == 1 and not assignments:
                                    dest, condition = candidates[0]["destination"], "attached_buff_mode"
                                if not candidates and not assignments:
                                    level_mode = next((b["value"] for b in level["blackboard"] if b["key"] == "mode"), None)
                                    if level_mode is not None and int(level_mode) == level_mode and 0 <= level_mode < len(modes):
                                        candidates.append(dict(field="mode", board="skill_table/levels[-1]",
                                                               index=int(level_mode), destination=modes[int(level_mode)]["path"]))
                                    if 0 <= index < len(modes):
                                        candidates.append(dict(field="_modeIndex", board="node_serialized_default",
                                                               index=index, destination=modes[index]["path"]))
                            switches.append(dict(component=c["id"], template=tmpl, event=ev, action_path=n["path"],
                                                 switch=sw, destination=dest, board_candidates=candidates,
                                                 condition=condition))
            skills.append(dict(slot=slot, name=level["name"], id=sid, prefab=f"skills/{sk['prefab']}",
                               controllers=sk["controllers"], root_components=[r["id"] for r in root_components],
                               mode_switches=switches, blackboard=level["blackboard"],
                               shared_default_mode=modes[0]["path"],
                               snapshot_dependencies_shared_with_character=sk["dependencies"]))
        # A hierarchy path can repeat on different Unity GameObjects. Trace Transform.m_Children.
        by_transform = {c["id"]: c for c in raw if c["type"] == "Transform"}
        transform_for_go = {c["game_object"]: c for c in by_transform.values()}
        def descendants(go):
            children = [go]
            for g in children:
                t = transform_for_go[g]
                children.extend(by_transform[p["m_PathID"]]["game_object"] for p in t["fields"]["m_Children"])
            return set(children)
        talents = []
        for i, t in enumerate(unit["talents"]):
            keys = {c["prefabKey"] for c in t["candidates"]}
            roots = []
            for comp in raw:
                if comp["script"] not in ("Talent", "DeckBuffTalent"):
                    continue
                key = comp["fields"].get("_overwriteTalentKey") or comp["path"].split("/")[-1]
                if key in keys:
                    gos = descendants(comp["game_object"])
                    rows = [c for c in character["components"] if c["game_object"] in gos]
                    roots.append(dict(path=comp["path"], component=comp["id"], game_object=comp["game_object"],
                                      script=comp["script"], key=key, components=[r["id"] for r in rows],
                                      templates=sorted({k for r in rows for k in r["templates"]})))
            talents.append(dict(index=i, name=t["candidates"][-1]["name"], prefab_keys=sorted(keys), roots=roots,
                                candidates=t["candidates"]))
        modules = []
        for mid, snapshot_phases in summary["modules"].items():
            equip = self.tables.read("excel/uniequip_table.json")["equipDict"][mid]
            if equip["isSpecialEquip"] or equip["type"] != "ADVANCED":
                continue
            phases = []
            for p in self.tables.read("excel/battle_equip_table.json")[mid]["phases"]:
                parts = p["parts"]
                keys = [part["resKey"] for part in parts if part["resKey"]]
                assert set(keys) == set(snapshot_phases[str(p["equipLevel"])])
                for key in keys:
                    self.prefab("equipment", key)
                phases.append(dict(level=p["equipLevel"], parts=parts, attributeBlackboard=p["attributeBlackboard"],
                                   tokenAttributeBlackboard=p.get("tokenAttributeBlackboard")))
            modules.append(dict(id=mid, name=equip["uniEquipName"], type=equip["typeIcon"], phases=phases))
        return dict(id=uid, name=unit["name"], character_prefab=f"characters/{uid}", unit_modes=modes,
                    skills=skills, talents=talents, modules=modules)


def native_methods(scripts):
    image = LIB.read_bytes()
    if hashlib.sha256(image).hexdigest() != LIB_HASH:
        raise ValueError("2.7.91 libil2cpp.so 哈希不匹配")
    db_path = BASE / "native-index/symbols.sqlite"
    methods = {}
    with sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for assembly, namespace, name in sorted(scripts):
            if assembly != "Assembly-CSharp.dll":
                continue
            rows = db.execute("select t.id, m.name, m.token from types t join methods m on m.type_id=t.id "
                              "where t.image_id=0 and t.namespace=? and t.name=? order by m.token", (namespace, name))
            items = []
            for tid, method, token in rows:
                offset = 0xccd2db8 + 8*((token & 0xffffff) - 1)
                address, = struct.unpack_from("<Q", image, offset)
                items.append([tid, method, hex(token), hex(address) if address else None])
            methods[f"{namespace}.{name}"] = items
    return methods


def build():
    tables = PinnedTables()
    snapshot = json.loads(gzip.decompress(PREFABS.read_bytes()))
    index = SourceIndex(snapshot, tables)
    by_name = {entry["name"]: uid for uid, entry in snapshot["operators"].items()}
    operators = [index.operator(by_name[name], slots) for name, slots in SKILLS.items()]
    counts = dict(operators=len(operators), skills=sum(len(o["skills"]) for o in operators),
                  talents=sum(len(o["talents"]) for o in operators), modules=sum(len(o["modules"]) for o in operators))
    assert (counts["operators"], counts["skills"], counts["talents"]) == (18, 41, 34)
    assert all(t["roots"] for o in operators for t in o["talents"])
    action_names = {n["node"] for graph in index.graphs.values() for nodes in graph["events"].values() for n in nodes}
    simple_nodes = {name: name.split("+")[-1] for name in action_names if "+" in name}
    declared = native_methods(index.scripts | {("Assembly-CSharp.dll", "", name) for name in simple_nodes.values()})
    return dict(version=snapshot["version"], pinned_commit=snapshot["source"]["commit"],
                source_snapshot=str(PREFABS.relative_to(ROOT).as_posix()),
                snapshot_sha256=hashlib.sha256(PREFABS.read_bytes()).hexdigest(), libil2cpp_sha256=LIB_HASH,
                counts=counts, operators=operators, prefabs=index.prefabs, buffs=index.buff_refs,
                templates=index.graphs, dependency_asset_sources=index.dependency_assets,
                native_script_methods={k:v for k,v in declared.items() if not k.startswith(".")},
                native_action_method_candidates={name:declared.get("." + short, []) for name,short in simple_nodes.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    data = build()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(gzip.compress(payload, mtime=0))
    print(json.dumps(data["counts"], ensure_ascii=False))
