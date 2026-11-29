"""Offline, configuration-only CASTER inventory from a hash-verified snapshot.

Run with Python -I. Never imports or executes anything from the snapshot.
References use table-name + '#' + RFC 6901 JSON Pointer, resolved through provenance.
"""
from __future__ import annotations

import argparse
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

TABLES = ("character", "skill", "uniequip", "battle_equip", "range")
COMMIT_RE = re.compile(r"[0-9a-f]{40}")
UNIT_RE = re.compile(r"(?:char|token|trap)_\d+_[A-Za-z0-9_]+")
GLOBAL_GAPS = [
    {"code": "not_activity_baseline", "detail": "仅既有仓库 commit 快照；未核对当前客户端、活动版本、热更新或资源适配，不能代表弹雨活动基线。"},
    {"code": "availability_not_audited", "detail": "干员/技能/模组解锁、日期、正式实装及活动可用性均未核对；isNotObtainable=false 不证明正式可用。"},
    {"code": "semantics_code_live_not_audited", "detail": "只取得配置；语义、模型代码支持与实机状态均未审计。字段存在不等于理解、实现或验证。"},
    {"code": "runtime_dependencies_not_closed", "detail": "仅追踪所选五表中的显式单位/技能/范围/模组引用；动作、弹体、状态、资源、脚本及隐式生成单位未闭包。无显式派生引用不证明无派生行为。"},
    {"code": "progression_mapping_not_audited", "detail": "技能 levels 与 allSkillLvlup/levelUpCostCond 分别按原始索引列出；不按稀有度裁剪，不推断训练项到等级的运行映射或最高可用专精。"},
    {"code": "no_loadout_selected", "detail": "列出所有配置候选，未选择技能或模组、未叠加候选天赋/模组；未证明任一配置在目标场景合法。"},
]


class InventoryError(ValueError):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse_json(raw, label):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise InventoryError(f"Duplicate JSON key in {label}: {key}")
            result[key] = value
        return result
    try:
        return json.loads(raw, object_pairs_hook=unique_pairs)
    except (ValueError, UnicodeError) as exc:
        raise InventoryError(f"Invalid JSON {label}: {exc}") from exc


def ptr(base, *parts):
    return base + "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def field(obj, key, base):
    return {"ref": ptr(base, key), "status": "missing" if key not in obj else
            "null" if obj[key] is None else "present", "value": obj.get(key)}


def classify(unit_id, obj):
    # Deliberately a configuration classification, not a game availability verdict.
    if unit_id.startswith("token_") or obj.get("profession") == "TOKEN":
        return "derived_token"
    if unit_id.startswith("trap_") or obj.get("profession") == "TRAP":
        return "derived_trap"
    if unit_id.startswith("char_"):
        if obj.get("isNotObtainable") is False:
            return "operator_config"
        if obj.get("isNotObtainable") is True:
            return "unobtainable_char_config"
    return "unclassified_config"


def load_snapshot(snapshot):
    snapshot = Path(snapshot).resolve()
    manifest_path = snapshot / "manifest.json"
    raw = manifest_path.read_bytes()
    manifest = parse_json(raw, str(manifest_path))
    if not isinstance(manifest, dict):
        raise InventoryError("Manifest must be an object")
    commit = manifest.get("commit")
    if not isinstance(commit, str) or not COMMIT_RE.fullmatch(commit):
        raise InventoryError("Manifest must pin a lowercase 40-character commit")
    repo, server = manifest.get("repo"), manifest.get("server")
    if not isinstance(repo, str) or not isinstance(server, str):
        raise InventoryError("Missing repo/server provenance")
    sources = manifest.get("sources")
    if not isinstance(sources, list):
        raise InventoryError("Missing manifest sources")
    by_file = {}
    for source in sources:
        if not isinstance(source, dict) or not isinstance(source.get("file"), str):
            raise InventoryError("Malformed manifest source")
        filename = source["file"]
        if filename in by_file:
            raise InventoryError(f"Duplicate manifest file: {filename}")
        by_file[filename] = source
    tables, verified = {}, {}
    for table in TABLES:
        filename = table + ".json"
        if filename not in by_file:
            raise InventoryError(f"Missing required manifest entry: {filename}")
        source = by_file[filename]
        expected_path = f"/{repo}/{commit}/{server}/gamedata/excel/{table}_table.json"
        for url_key in ("url", "resolved_url"):
            url = source.get(url_key)
            parsed = urlparse(url) if isinstance(url, str) else None
            if (parsed is None or parsed.scheme != "https" or
                    parsed.netloc != "raw.githubusercontent.com" or
                    parsed.path != expected_path or parsed.query or parsed.fragment):
                raise InventoryError(f"Commit/source mismatch: {filename} {url_key}")
        path = (snapshot / filename).resolve()
        if not path.is_relative_to(snapshot):
            raise InventoryError(f"Snapshot path escapes directory: {filename}")
        data = path.read_bytes()
        digest = sha256(data)
        if digest != source.get("sha256"):
            raise InventoryError(f"SHA256 mismatch: {filename}")
        if source.get("bytes") is not None and len(data) != source["bytes"]:
            raise InventoryError(f"Byte count mismatch: {filename}")
        obj = parse_json(data, filename)
        if not isinstance(obj, dict) or not obj:
            raise InventoryError(f"Expected nonempty object table: {filename}")
        tables[table] = obj
        verified[table] = {"path": path.as_posix(), "commit": commit,
                           "sha256": digest, "sha256_verified": True, "bytes": len(data),
                           "source": source}
    commit_response = None
    if "commit.response.json" in by_file:
        source = by_file["commit.response.json"]
        path = (snapshot / "commit.response.json").resolve()
        if not path.is_relative_to(snapshot):
            raise InventoryError("Commit response path escapes snapshot")
        data = path.read_bytes()
        if sha256(data) != source.get("sha256"):
            raise InventoryError("SHA256 mismatch: commit.response.json")
        response = parse_json(data, str(path))
        if not isinstance(response, dict) or response.get("sha") != commit:
            raise InventoryError("Commit response/manifest mismatch")
        commit_response = {"path": path.as_posix(), "sha256": sha256(data),
                           "sha256_verified": True, "commit_matches": True, "source": source}
    for key in ("equipDict", "charEquip"):
        if not isinstance(tables["uniequip"].get(key), dict):
            raise InventoryError(f"Unsupported uniequip schema: {key}")
    return tables, {"snapshot": snapshot.as_posix(), "manifest_path": manifest_path.as_posix(),
                    "manifest_sha256": sha256(raw), "commit": commit, "repo": repo,
                    "server": server, "manifest_status": manifest.get("status"),
                    "tables": verified, "commit_response": commit_response,
                    "activity_baseline_verified": False}


def survey_manifests(root, selected):
    """Read metadata only; never claim unselected files have verified hashes."""
    result = []
    for path in sorted(Path(root).glob("*/gamedata*/manifest.json")):
        raw = path.read_bytes()
        item = {"path": path.resolve().as_posix(), "manifest_sha256": sha256(raw),
                "selected": path.parent.resolve() == selected,
                "table_hashes_verified_by_survey": False}
        try:
            data = parse_json(raw, str(path))
            files = [s.get("file") for s in data.get("sources", []) if isinstance(s, dict)]
            item.update(commit=data.get("commit"), status=data.get("status"),
                        listed_files=files,
                        required_files_listed=all(t + ".json" in files for t in TABLES))
        except (InventoryError, AttributeError) as exc:
            item["error"] = str(exc)
        result.append(item)
    return result


class Inventory:
    def __init__(self, tables):
        self.tables = tables
        self.issues = []
        self.edges = {}
        self.nodes = {}
        self.owner_modules = {}
        for mid, mod in tables["uniequip"]["equipDict"].items():
            if isinstance(mod, dict) and isinstance(mod.get("charId"), str):
                self.owner_modules.setdefault(mod["charId"], []).append(mid)

    def gap(self, owner, code, ref, detail):
        issue = {"owner": owner, "code": code, "ref": ref, "detail": detail}
        if issue not in self.issues:
            self.issues.append(issue)

    def required(self, owner, obj, keys, base):
        for key in keys:
            if key not in obj:
                self.gap(owner, "missing_field", ptr(base, key), "字段不存在；不以 null/0/空列表代替。")

    def array(self, owner, obj, key, base):
        if key not in obj or not isinstance(obj[key], list):
            self.gap(owner, "missing_or_invalid_array", ptr(base, key), "未取得预期列表。")
            return []
        return obj[key]

    def reference(self, owner, source, target_table, target_id, kind):
        if not isinstance(target_id, str) or not target_id:
            self.gap(owner, "invalid_reference", source, f"{kind}: {target_id!r}")
            return
        target = self.tables[target_table].get(target_id)
        resolved = isinstance(target, dict)
        edge = {"owner": owner, "source_ref": source, "kind": kind,
                "target_table": target_table, "target_id": target_id,
                "target_ref": ptr(target_table + "#", target_id),
                "status": "resolved" if resolved else "missing_or_invalid_target"}
        self.edges[(owner, source, target_table, target_id, kind)] = edge
        if not resolved:
            self.gap(owner, "missing_reference", source, f"{target_table}#{target_id} 未找到有效对象。")

    def scan(self, owner, value, base):
        """Follow explicit fields and exact unit-ID strings, not natural-language claims."""
        if isinstance(value, dict):
            for key, child in value.items():
                child_ref = ptr(base, key)
                if key in ("displayTokenDict", "tokenAttributeBlackboard") and child is not None:
                    if isinstance(child, dict):
                        for token in child:
                            self.reference(owner, ptr(child_ref, token), "character", token, key + "_key")
                    else:
                        self.gap(owner, "invalid_reference_container", child_ref, "预期引用键字典。")
                if key in ("tokenKey", "overrideTokenKey") and child is not None:
                    self.reference(owner, child_ref, "character", child, key)
                elif key == "rangeId" and child is not None:
                    self.reference(owner, child_ref, "range", child, key)
                elif (isinstance(child, str) and UNIT_RE.fullmatch(child)
                      and key not in ("characterPrefabKey", "prefabKey", "prefabId", "charId")):
                    kind = "template_unit_id_string" if key == "tmplId" else "exact_unit_id_string"
                    self.reference(owner, child_ref, "character", child, kind)
                self.scan(owner, child, child_ref)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                self.scan(owner, child, ptr(base, index))

    def bundle(self, owner, obj, key, base):
        result = field(obj, key, base)
        value = obj.get(key)
        groups = value if isinstance(value, list) else [value] if isinstance(value, dict) else []
        candidates = []
        for i, group in enumerate(groups):
            ref = ptr(base, key, i) if isinstance(value, list) else ptr(base, key)
            if not isinstance(group, dict):
                self.gap(owner, "invalid_bundle", ref, "预期对象。")
                continue
            for j, candidate in enumerate(self.array(owner, group, "candidates", ref)):
                candidates.append({"ref": ptr(ref, "candidates", j), "config": candidate})
        # Keep null distinct from absent; candidates are never combined.
        result.pop("value")
        result["candidates"] = candidates
        return result

    def skill(self, owner, slot, binding, base):
        if not isinstance(binding, dict):
            self.gap(owner, "invalid_skill_binding", base, "预期技能绑定对象。")
            return {"slot": slot, "binding_ref": base, "levels": [], "training_entries": []}
        self.required(owner, binding, ("skillId", "unlockCond", "levelUpCostCond", "overrideTokenKey"), base)
        sid = binding.get("skillId")
        result = {"slot": slot, "skill_id": sid, "binding_ref": base, "binding_config": binding,
                  "levels": [], "training_entries": []}
        for i, config in enumerate(self.array(owner, binding, "levelUpCostCond", base)):
            result["training_entries"].append({"ordinal": i + 1, "index": i,
                                                "ref": ptr(base, "levelUpCostCond", i), "config": config})
        if sid is None and "skillId" in binding:
            self.gap(owner, "null_skill_id_unresolved", ptr(base, "skillId"),
                     "技能槽 skillId 为 null；保留 overridePrefabKey 等原值，不推断继承、空技能或运行绑定。")
        else:
            self.reference(owner, ptr(base, "skillId"), "skill", sid, "skillId")
        skill = self.tables["skill"].get(sid) if isinstance(sid, str) else None
        if isinstance(skill, dict):
            ref = ptr("skill#", sid)
            result["skill_ref"] = ref
            self.required(owner, skill, ("skillId", "levels"), ref)
            if skill.get("skillId") != sid:
                self.gap(owner, "id_mismatch", ref, "skillId 与表键不一致。")
            for i, level in enumerate(self.array(owner, skill, "levels", ref)):
                level_ref = ptr(ref, "levels", i)
                if not isinstance(level, dict):
                    self.gap(owner, "invalid_skill_level", level_ref, "预期技能等级对象。")
                    continue
                self.required(owner, level, ("name", "rangeId", "blackboard", "spData", "prefabId"), level_ref)
                result["levels"].append({"index": i, "config_ordinal": i + 1,
                                          "ref": level_ref, "name": level.get("name")})
            self.scan(owner, skill, ref)
        return result

    def modules(self, owner):
        uni = self.tables["uniequip"]
        list_ref = ptr("uniequip#/charEquip", owner)
        listed = uni["charEquip"].get(owner, [])
        if not isinstance(listed, list) or any(not isinstance(mid, str) for mid in listed):
            self.gap(owner, "invalid_module_index", list_ref, "预期模组 ID 列表。")
            listed = []
        if len(set(listed)) != len(listed):
            self.gap(owner, "duplicate_module_index", list_ref, "重复模组索引；保留全部来源位置。")
        result = []
        for mid in sorted(set(listed) | set(self.owner_modules.get(owner, []))):
            ref = ptr("uniequip#/equipDict", mid)
            config = uni["equipDict"].get(mid)
            linked = mid in listed
            item = {"id": mid, "ref": ref, "listed_in_charEquip": linked,
                    "index_refs": [ptr(list_ref, i) for i, x in enumerate(listed) if x == mid],
                    "ownership_confirmed": False, "configuration_candidate": False,
                    "availability": "not_audited", "battle_phases": []}
            if not isinstance(config, dict):
                self.gap(owner, "missing_module", ref, "charEquip 引用的模组对象缺失。")
                result.append(item)
                continue
            self.required(owner, config, ("uniEquipId", "charId", "type", "isSpecialEquip",
                                          "unlockEvolvePhase", "unlockLevel", "uniEquipGetTime"), ref)
            item["ownership_confirmed"] = config.get("charId") == owner
            item["configuration_candidate"] = (linked and item["ownership_confirmed"]
                                                 and config.get("uniEquipId") == mid
                                                 and config.get("tmplId") is None)
            item["name"] = config.get("uniEquipName")
            item["type"] = config.get("type")
            item["config_fields"] = {k: field(config, k, ref) for k in (
                "uniEquipId", "charId", "tmplId", "type", "typeName1", "typeName2", "isSpecialEquip",
                "specialEquipDesc", "showEvolvePhase", "showLevel", "unlockEvolvePhase", "unlockLevel",
                "missionList", "hasUnlockMission", "unlockFavors", "itemCost", "uniEquipGetTime", "uniEquipShowEnd")}
            if not item["configuration_candidate"]:
                self.gap(owner, "module_association_unconfirmed", ref,
                         "charEquip/charId/uniEquipId 未全匹配或 tmplId 非空；可能涉及其他模板，未核对其语义。保留记录，不算本条目确认候选。")
            if config.get("isSpecialEquip") is True:
                self.gap(owner, "special_module_scope_not_audited", ref, "特殊模组限制未核对，不能直接当作普通场景合法候选。")
            battle_ref = ptr("battle_equip#", mid)
            battle = self.tables["battle_equip"].get(mid)
            item["battle_ref"] = battle_ref
            item["battle_status"] = "present" if isinstance(battle, dict) else "absent"
            if isinstance(battle, dict):
                for i, phase in enumerate(self.array(owner, battle, "phases", battle_ref)):
                    phase_ref = ptr(battle_ref, "phases", i)
                    if not isinstance(phase, dict):
                        self.gap(owner, "invalid_module_phase", phase_ref, "预期阶段对象。")
                        continue
                    self.required(owner, phase, ("equipLevel", "parts", "attributeBlackboard", "tokenAttributeBlackboard"), phase_ref)
                    item["battle_phases"].append({"index": i, "equipLevel": phase.get("equipLevel"),
                                                   "ref": phase_ref, "parts_ref": ptr(phase_ref, "parts"),
                                                   "restriction_fields": list(self.restrictions(phase, phase_ref))})
                self.scan(owner, battle, battle_ref)
            elif config.get("type") != "INITIAL":
                self.gap(owner, "missing_battle_equip", battle_ref, "非 INITIAL 模组缺 battle_equip；不推断效果。")
            else:
                item["battle_absence_note"] = "INITIAL 配置没有 battle_equip 条目；仅记录事实，不推断运行效果。"
            self.scan(owner, config, ref)
            result.append(item)
        return result

    def restrictions(self, value, base):
        if isinstance(value, dict):
            for key, child in value.items():
                ref = ptr(base, key)
                if key in ("validInGameTag", "validInMapTag", "validModeIndices") and child is not None:
                    yield {"ref": ref, "value": child}
                yield from self.restrictions(child, ref)
        elif isinstance(value, list):
            for i, child in enumerate(value):
                yield from self.restrictions(child, ptr(base, i))

    def unit(self, unit_id):
        obj = self.tables["character"][unit_id]
        base = ptr("character#", unit_id)
        self.required(unit_id, obj, ("name", "profession", "subProfessionId", "rarity", "isNotObtainable",
                                    "phases", "skills", "talents", "trait", "displayTokenDict", "allSkillLvlup"), base)
        group = classify(unit_id, obj)
        if group == "unclassified_config":
            self.gap(unit_id, "classification_unresolved", base, "无法保守判别为干员/派生配置。")
        if group == "unobtainable_char_config":
            self.gap(unit_id, "unobtainable_char_scope_unresolved", base,
                     "char_* 且 isNotObtainable=true；单列，不自动纳入普通编队候选，亦不当作 token。")
        phases = []
        for i, phase in enumerate(self.array(unit_id, obj, "phases", base)):
            ref = ptr(base, "phases", i)
            if not isinstance(phase, dict):
                self.gap(unit_id, "invalid_phase", ref, "预期阶段对象。")
                continue
            self.required(unit_id, phase, ("maxLevel", "rangeId"), ref)
            phases.append({"index": i, "ref": ref, "maxLevel": field(phase, "maxLevel", ref),
                           "rangeId": field(phase, "rangeId", ref)})
        skills = [self.skill(unit_id, i + 1, binding, ptr(base, "skills", i))
                  for i, binding in enumerate(self.array(unit_id, obj, "skills", base))]
        training = self.array(unit_id, obj, "allSkillLvlup", base)
        result = {"id": unit_id, "ref": base, "name": obj.get("name"), "classification": group,
                  "profession": obj.get("profession"), "sub_profession": obj.get("subProfessionId"),
                  "rarity": obj.get("rarity"), "isNotObtainable": field(obj, "isNotObtainable", base),
                  "phases": phases, "highest_phase_config": phases[-1] if phases else None,
                  "highest_phase_basis": "最高数组索引，仅配置阶段；不推断目标版本可解锁性。",
                  "skills": skills,
                  "shared_skill_training": [{"index": i, "ref": ptr(base, "allSkillLvlup", i), "config": x}
                                             for i, x in enumerate(training)],
                  "talents": self.bundle(unit_id, obj, "talents", base),
                  "trait": self.bundle(unit_id, obj, "trait", base),
                  "description": field(obj, "description", base),
                  "displayTokenDict": field(obj, "displayTokenDict", base),
                  "other_growth_refs": {k: field(obj, k, base) for k in
                                        ("maxPotentialLevel", "potentialRanks", "favorKeyFrames")},
                  "modules": self.modules(unit_id),
                  "audit_status": {"configuration": "inventoried_with_gaps",
                                   "semantics": "not_audited", "code": "not_audited", "live": "not_audited"}}
        self.scan(unit_id, obj, base)
        return result

    def build(self):
        seeds = []
        for unit_id, obj in sorted(self.tables["character"].items()):
            if not isinstance(obj, dict):
                self.gap(unit_id, "invalid_character_record", ptr("character#", unit_id), "非对象，profession 无法核对。")
            elif "profession" not in obj:
                self.gap(unit_id, "missing_profession", ptr("character#", unit_id), "profession 缺失，无法判断是否术师。")
            elif obj["profession"] == "CASTER":
                seeds.append(unit_id)
        queue, queued = deque(seeds), set(seeds)
        while queue:
            unit_id = queue.popleft()
            self.nodes[unit_id] = self.unit(unit_id)
            for edge in list(self.edges.values()):
                target = edge["target_id"]
                if (edge["owner"] == unit_id and edge["target_table"] == "character"
                        and edge["status"] == "resolved" and target not in queued):
                    queued.add(target)
                    queue.append(target)
        edges = sorted(self.edges.values(), key=lambda e: (e["owner"], e["source_ref"], e["kind"], e["target_id"]))
        self.issues.sort(key=lambda g: (g["owner"], g["ref"], g["code"]))
        for unit_id, node in self.nodes.items():
            own_edges = [e for e in edges if e["owner"] == unit_id]
            node["derived_references"] = [e for e in own_edges if e["target_table"] == "character"]
            node["range_references"] = [e for e in own_edges if e["target_table"] == "range"]
            node["gaps"] = [g for g in self.issues if g["owner"] == unit_id]
            node["applicable_global_gaps"] = [g["code"] for g in GLOBAL_GAPS]
            # Reachability is bounded to these explicit data references, including cycles.
            seen, todo = {unit_id}, [unit_id]
            while todo:
                current = todo.pop()
                for edge in edges:
                    if edge["owner"] == current and edge["target_table"] == "character" and edge["status"] == "resolved":
                        if edge["target_id"] not in seen:
                            seen.add(edge["target_id"])
                            todo.append(edge["target_id"])
            node["reachable_unit_ids"] = sorted(seen - {unit_id})
            node["explicit_reference_gaps_in_reachable_units"] = [g for g in self.issues if g["owner"] in seen
                                                                      and g["code"] == "missing_reference"]
            node["runtime_dependency_closure_verified"] = False
        caster_nodes = [self.nodes[k] for k in seeds]
        related = [self.nodes[k] for k in sorted(self.nodes) if k not in seeds]
        counts = Counter(n["classification"] for n in caster_nodes)
        modules = [m for n in caster_nodes for m in n["modules"]]
        return {"caster_entries": caster_nodes, "referenced_units": related, "reference_edges": edges,
                "gaps": self.issues, "global_gaps": GLOBAL_GAPS,
                "summary": {"caster_entries": len(caster_nodes), "caster_classifications": dict(sorted(counts.items())),
                            "referenced_non_caster_units": len(related),
                            "caster_skill_bindings": sum(len(n["skills"]) for n in caster_nodes),
                            "caster_skill_level_refs": sum(len(s["levels"]) for n in caster_nodes for s in n["skills"]),
                            "caster_training_refs": sum(len(s["training_entries"]) for n in caster_nodes for s in n["skills"]),
                            "caster_module_records": len(modules),
                            "caster_association_confirmed_module_records": sum(m["configuration_candidate"] for m in modules),
                            "caster_unconfirmed_module_records": sum(not m["configuration_candidate"] for m in modules),
                            "caster_special_module_records": sum(m.get("config_fields", {}).get("isSpecialEquip", {}).get("value") is True for m in modules),
                            "caster_modules_by_type": dict(sorted(Counter(str(m.get("type")) for m in modules).items())),
                            "caster_module_battle_phases": sum(len(m["battle_phases"]) for m in modules),
                            "reference_edges": len(edges), "unresolved_reference_edges": sum(e["status"] != "resolved" for e in edges),
                            "local_gap_count": len(self.issues)}}


def text(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def code(value):
    return "`" + text(value).replace("`", "'") + "`"


def markdown(report):
    p = report["provenance"]
    lines = ["# 全术师配置盘点（仅配置取得）", "",
             "**语义、代码支持、实机状态均未审计；不能代表当前版本或弹雨活动基线。**", "",
             "不选择技能/模组，不计算满配面板或运行行为。候选仅表示表内索引与归属匹配，不是正式实装/场景合法性证明。", "",
             "## 来源及校验", "", f"- commit: {code(p['commit'])}",
             f"- 仓库/服务器: {code(p['repo'])} / {code(p['server'])}",
             f"- manifest: {code(p['manifest_path'])}", f"- manifest SHA256: {code(p['manifest_sha256'])}",
             "- 五表逐文件 SHA256、来源 URL 中 commit 与 manifest 一致性均已检查；本地哈希不能证明源站和客户端一致。",
             "- JSON 引用格式为 `表名#/JSON/Pointer`（RFC 6901）；表名对应以下文件，不执行下载内容。", ""]
    for table, source in p["tables"].items():
        lines.extend([f"- **{table}**: {code(source['path'])}",
                      f"  - SHA256: {code(source['sha256'])}",
                      f"  - 来源: {source['source']['url']}"])
    if p["commit_response"]:
        lines.append(f"- commit.response.json 哈希与 sha 字段已验证: {code(p['commit_response']['sha256'])}")
    lines.extend(["", "### 已有 manifest 选择记录", ""])
    for m in report["snapshot_survey"]:
        lines.append(f"- {code(m['path'])}: commit={code(m.get('commit'))}；status={code(m.get('status'))}；"
                     f"列有所需五表={m.get('required_files_listed')}；选中={m['selected']}。未选快照不宣称文件哈希已校验。")
    lines.extend(["", "## 数量", "", "```json", json.dumps(report["summary"], ensure_ascii=False, indent=2), "```", "",
                  "## 全局缺口（适用于每行）", ""])
    for gap in report["global_gaps"]:
        lines.append(f"- {code(gap['code'])}: {gap['detail']}")
    lines.extend(["", "分类仅采用 ID 前缀、profession、isNotObtainable；token/trap 不混入干员，"
                  "char_* 且不可获得的配置单列，未自行决定其课题可用性。最高 phase 只表示 phases 最大数组索引。", "",
                  "## 全 CASTER 条目逐行总表", "",
                  "| ID / 名称 | 配置分类 | 子职业 / rarity | 最高 phase索引 / maxLevel | 技能等级及训练配置 | 模组及 battle阶段 | 显式派生目标 | 缺口 |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"])
    for node in report["caster_entries"]:
        high = node["highest_phase_config"]
        skill_text = "; ".join(f"S{s['slot']} {s.get('skill_id')}: levels={len(s['levels'])},训练项={len(s['training_entries'])}"
                               for s in node["skills"]) or "skills=[]（无技能绑定）"
        module_text = "; ".join(f"{m['id']} [{m.get('type')}] stages={[x['equipLevel'] for x in m['battle_phases']]}"
                                for m in node["modules"]) or "无显式关联"
        targets = sorted({e["target_id"] for e in node["derived_references"]})
        gap_codes = sorted({g["code"] for g in node["gaps"]})
        row = [node["id"] + " / " + str(node["name"]), node["classification"],
               f"{node['sub_profession']} / {node['rarity']}",
               f"{high['index']} / {high['maxLevel']['value']}" if high else "未知",
               skill_text, module_text, "; ".join(targets) or "未见（不代表无派生行为）",
               "全局6项" + ("; " + "; ".join(gap_codes) if gap_codes else "；无额外表内缺口")]
        lines.append("| " + " | ".join(text(x) for x in row) + " |")
    for title, nodes in (("逐单位可追溯配置引用", report["caster_entries"]),
                         ("递归取得的非 CASTER 关联单位（不作为术师干员计数）", report["referenced_units"])):
        lines.extend(["", "## " + title, ""])
        for node in nodes:
            lines.extend([f"### {node['name']} — {code(node['id'])}", "",
                          f"- 配置: {code(node['ref'])}；分类={code(node['classification'])}；profession={code(node['profession'])}；"
                          f"子职业={code(node['sub_profession'])}；rarity={code(node['rarity'])}",
                          "- 语义/代码/实机: **均未审计**；全局6项缺口全部适用。",
                          "- 阶段: " + "; ".join(f"index={x['index']} maxLevel={x['maxLevel']['value']} {code(x['ref'])}" for x in node["phases"]),
                          f"- displayTokenDict: {code(node['displayTokenDict']['ref'])} = {code(node['displayTokenDict']['value'])}",
                          "- 共用技能升级项: " + (", ".join(code(x["ref"]) for x in node["shared_skill_training"]) or "空列表/缺失见缺口")])
            if not node["skills"]:
                lines.append("- 技能绑定: 无；不补造技能或专精。")
            for skill in node["skills"]:
                lines.append(f"- **S{skill['slot']} {code(skill.get('skill_id'))}** 绑定 {code(skill['binding_ref'])}")
                lines.append("  - 所有实际 levels: " + ("; ".join(f"#{x['config_ordinal']} {code(x['ref'])}" for x in skill["levels"]) or "未取得"))
                lines.append("  - levelUpCostCond 训练/专精配置项（不推断等级映射）: " +
                             ("; ".join(f"#{x['ordinal']} {code(x['ref'])}" for x in skill["training_entries"]) or "空列表/缺失见缺口"))
            if not node["modules"]:
                lines.append("- 模组: 未见 charEquip/equipDict 归属关联；不自行补造候选。")
            for mod in node["modules"]:
                lines.append(f"- **模组 {code(mod['id'])} {text(mod.get('name'))}** type={code(mod.get('type'))}；"
                             f"索引归属确认候选={mod['configuration_candidate']}；可用性未审计；{code(mod['ref'])}")
                lines.append("  - 索引来源: " + (", ".join(code(x) for x in mod["index_refs"]) or "未列入 charEquip"))
                lines.append(f"  - battle_equip={mod.get('battle_status', '未知')}；" +
                             ("; ".join(f"阶段 {x['equipLevel']}: {code(x['ref'])}" for x in mod["battle_phases"]) or "没有阶段记录（不推断效果）"))
                if "config_fields" in mod:
                    lines.append("  - 解锁/日期/限制字段（仅配置值）: " + "; ".join(
                        f"{key}={code(mod['config_fields'][key]['value'])}" for key in
                        ("unlockEvolvePhase", "unlockLevel", "uniEquipGetTime", "uniEquipShowEnd", "isSpecialEquip", "specialEquipDesc")))
                for phase in mod["battle_phases"]:
                    for restriction in phase["restriction_fields"]:
                        lines.append(f"  - 未解释限制: {code(restriction['ref'])}={code(restriction['value'])}")
            for key in ("talents", "trait"):
                bundle = node[key]
                lines.append(f"- {key}: {code(bundle['ref'])} status={bundle['status']}；候选分别引用、不合并: " +
                             (", ".join(code(x["ref"]) for x in bundle["candidates"]) or "无 candidates"))
            lines.append(f"- 描述/trait 文本入口: {code(node['description']['ref'])}")
            for edge in node["derived_references"]:
                lines.append(f"- 派生/单位引用 [{edge['kind']}]: {code(edge['source_ref'])} → {code(edge['target_ref'])} [{edge['status']}]")
            if not node["derived_references"]:
                lines.append("- 未见可识别的显式单位引用；隐式行为与资源依赖仍未闭包。")
            lines.append("- 递归可达单位: " + (", ".join(code(x) for x in node["reachable_unit_ids"]) or "无") + "；不声明运行依赖闭包。")
            lines.append(f"- 范围引用 {len(node['range_references'])} 条，逐条来源和解析状态见 inventory.json 的 range_references。")
            for gap in node["gaps"]:
                lines.append(f"- 缺口 {code(gap['code'])}: {code(gap['ref'])} — {gap['detail']}")
            lines.append("")
    lines.extend(["## 完整局部缺口", ""])
    for gap in report["gaps"]:
        lines.append(f"- {code(gap['owner'])} {code(gap['code'])} {code(gap['ref'])}: {gap['detail']}")
    lines.extend(["", "## 复现", "", "同一脚本与同一输入产生确定性 JSON/Markdown（不嵌入当前时间或输出路径）。必须指定新的不存在的输出目录；即使已有空目录也拒绝。", "",
                  "```text", report["reproduction_command"], "```", "",
                  "后续快照通过 --snapshot 显式指定；必须仍提供同 commit、同 repo/server 的五表 manifest 和匹配 SHA256。"
                  "来源格式不兼容或校验失败时停止，不下载、不跨提交拼接、不修改原始文件。", ""])
    return "\n".join(lines)


def generate(snapshot, out, survey_root=None):
    out = Path(out).resolve()
    if out.exists():
        raise InventoryError(f"Refusing to overwrite existing output directory: {out}")
    tables, provenance = load_snapshot(snapshot)
    snapshot = Path(provenance["snapshot"])
    if out.is_relative_to(snapshot):
        raise InventoryError("Output must not be inside the source snapshot")
    report = Inventory(tables).build()
    report.update(schema_version=1, evidence_level="configuration_only_not_semantics_implementation_or_validation",
                  provenance=provenance,
                  snapshot_survey=survey_manifests(survey_root, snapshot) if survey_root else [],
                  generator={"path": Path(__file__).resolve().as_posix(), "sha256": sha256(Path(__file__).read_bytes())})
    command = f'"{sys.executable}" -I "{Path(__file__).resolve().as_posix()}" --snapshot "{snapshot.as_posix()}" --out "<NEW_OUTPUT_DIRECTORY>"'
    if survey_root:
        command += f' --survey-root "{Path(survey_root).resolve().as_posix()}"'
    report["reproduction_command"] = command
    json_text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    md_text = markdown(report)
    out.mkdir(parents=True, exist_ok=False)
    (out / "inventory.json").write_text(json_text, encoding="utf-8", newline="\n")
    (out / "inventory.md").write_text(md_text, encoding="utf-8", newline="\n")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path, help="Existing snapshot containing manifest.json and five tables")
    parser.add_argument("--out", required=True, type=Path, help="New directory only; existing paths are refused")
    parser.add_argument("--survey-root", type=Path, help="Optionally list */gamedata*/manifest.json metadata under runs")
    args = parser.parse_args(argv)
    try:
        report = generate(args.snapshot, args.out, args.survey_root)
    except (InventoryError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps({"output": args.out.resolve().as_posix(), "commit": report["provenance"]["commit"],
                      "summary": report["summary"], "evidence_level": report["evidence_level"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
