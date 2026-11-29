"""Resolve patch-template references and report per-part module gates.

Configuration evidence only: a special module is not treated as one boolean.
Run with python -I; trusted sibling tools are imported explicitly.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory_casters import Inventory, load_snapshot, parse_json, ptr, sha256


def load_patch(directory, provenance):
    directory = directory.resolve()
    manifest_path = directory / "manifest.json"
    manifest_raw = manifest_path.read_bytes()
    manifest = parse_json(manifest_raw, str(manifest_path))
    for key in ("repo", "server", "commit"):
        if manifest.get(key) != provenance[key]:
            raise ValueError("Patch/core provenance mismatch: " + key)
    matches = [s for s in manifest["sources"] if s["file"] == "char_patch_table.json"]
    if len(matches) != 1:
        raise ValueError("Missing/duplicate patch source")
    record = matches[0]
    url = (f"https://raw.githubusercontent.com/{provenance['repo']}/{provenance['commit']}/"
           f"{provenance['server']}/gamedata/excel/char_patch_table.json")
    if record["url"] != url or record["resolved_url"] != url:
        raise ValueError("Patch URL/commit mismatch")
    path = (directory / record["file"]).resolve()
    if not path.is_relative_to(directory):
        raise ValueError("Patch path escapes snapshot")
    raw = path.read_bytes()
    if sha256(raw) != record["sha256"] or len(raw) != record["bytes"]:
        raise ValueError("Patch hash/length mismatch")
    return parse_json(raw, str(path)), {**record, "path": path.as_posix(), "sha256_verified": True,
                                       "manifest_path": manifest_path.as_posix(), "manifest_sha256": sha256(manifest_raw)}


def owners_by_member(groups):
    owners = {}
    for owner, members in groups.items():
        if not isinstance(members, list):
            raise ValueError("Expected a list of identifiers for " + owner)
        for member in members:
            owners.setdefault(member, []).append(owner)
    return owners


def audit(tables, patch, edges):
    patch_chars = patch["patchChars"]
    core_chars = tables["character"]
    for key in patch_chars.keys() & core_chars.keys():
        if core_chars[key] != patch_chars[key]:
            raise ValueError("Conflicting core and patch unit: " + key)
    template_owners = owners_by_member({owner: info["tmplIds"] for owner, info in patch["infos"].items()})
    equip_index = owners_by_member(tables["uniequip"].get("charEquip", {}))
    resolutions = []
    for edge in edges:
        if edge["status"] == "resolved":
            continue
        key = edge["target_id"]
        if edge["target_table"] == "character" and key in patch_chars:
            char = patch_chars[key]
            owners = template_owners.get(key, [])
            status = "patch_configuration_found"
            if edge.get("kind") == "template_unit_id_string" and owners != [edge["owner"]]:
                status = "still_unresolved"
            resolutions.append({"original_edge": edge, "status": status,
                                "target_ref": ptr("char_patch_table#/patchChars", key),
                                "profession": char["profession"], "template_owners": owners,
                                "caster_profession": char["profession"] == "CASTER"})
        else:
            resolutions.append({"original_edge": edge, "status": "still_unresolved"})
    modules = []
    special = []
    for mid, config in tables["uniequip"]["equipDict"].items():
        owner = config.get("charId")
        template = config.get("tmplId")
        effective_id = template if template is not None else owner
        char = patch_chars.get(effective_id, core_chars.get(effective_id, {}))
        profession = char.get("profession")
        indexed_forms = equip_index.get(mid, [])
        owner_profession = core_chars.get(owner, {}).get("profession")
        if "CASTER" not in (owner_profession, profession) and not any(
                patch_chars.get(form, core_chars.get(form, {})).get("profession") == "CASTER" for form in indexed_forms):
            continue
        indexed = indexed_forms == [effective_id]
        linked = template is None or template_owners.get(template, []) == [owner]
        scope = "unresolved"
        if linked and indexed and config.get("uniEquipId") == mid and profession:
            scope = "caster_profession" if profession == "CASTER" else "outside_caster_profession"
        if template is not None:
            table = "char_patch_table#/patchChars" if template in patch_chars else "character#"
            modules.append({"module_id": mid, "owner": owner, "template_id": template,
                            "name": config.get("uniEquipName"), "type": config.get("type"),
                            "module_id_matches": config.get("uniEquipId") == mid,
                            "template_link_confirmed": linked,
                            "indexed_forms": indexed_forms, "template_index_confirmed": indexed,
                            "index_refs": [ptr("uniequip#/charEquip", form) for form in dict.fromkeys(indexed_forms)],
                            "profession": profession, "caster_loadout_scope": scope,
                            "owner_templates_ref": ptr("char_patch_table#/infos", owner, "tmplIds") if owner in patch["infos"] else None,
                            "module_ref": ptr("uniequip#/equipDict", mid),
                            "template_ref": ptr(table, template) if char else None})
        if config.get("isSpecialEquip") is not True or scope == "outside_caster_profession":
            continue
        phases = []
        raw_phases = tables["battle_equip"].get(mid, {}).get("phases")
        if not isinstance(raw_phases, list) or not raw_phases:
            raise ValueError("Missing special module phases: " + mid)
        for index, phase in enumerate(raw_phases):
            phases.append({"equipLevel": phase["equipLevel"],
                           "attribute_blackboard": phase["attributeBlackboard"],
                           "attribute_ref": ptr("battle_equip#", mid, "phases", index, "attributeBlackboard"),
                           "token_attribute_blackboard": phase["tokenAttributeBlackboard"],
                           "token_attribute_ref": ptr("battle_equip#", mid, "phases", index, "tokenAttributeBlackboard"),
                           "parts": [{**part, "ref": ptr("battle_equip#", mid, "phases", index, "parts", j)}
                                     for j, part in enumerate(phase["parts"])]})
        special.append({"module_id": mid, "owner": owner, "name": config.get("uniEquipName"),
                        "caster_loadout_scope": scope, "module_ref": ptr("uniequip#/equipDict", mid),
                        "specialEquipDesc": config.get("specialEquipDesc"), "phases": phases,
                        "outside_mode_equippability": "not_verified",
                        "outside_mode_attribute_application": "not_verified",
                        "outside_mode_data_only_application": "not_verified"})
    return {"schema_version": 1, "strict_battle_ready": False,
            "reference_resolutions": resolutions, "template_module_scope": modules,
            "special_module_part_gates": special,
            "summary": {"resolved_reference_records": sum(r["status"] == "patch_configuration_found" for r in resolutions),
                        "unresolved_reference_records": sum(r["status"] == "still_unresolved" for r in resolutions),
                        "template_module_records": len(modules), "special_modules": len(special)},
            "limits": ["本次解析的是此前盘点列为缺失的引用。模板职业归属来自配置。活动开放情况、装备解锁和战斗行为仍待验证。",
                       "模式条件位于部件，attributeBlackboard 位于阶段。两者在运行时如何共同应用尚待确认。",
                       "逐部件记录 DISPLAY、TALENT_DATA_ONLY 和资源引用，可按 JSON 中的 ref 回查原表。",
                       "限定模式外的装备资格、阶段属性和无标签部件的生效情况均待验证。"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot", type=Path, required=True)
    p.add_argument("--supplement", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error("Output already exists")
    tables, provenance = load_snapshot(args.snapshot)
    patch, source = load_patch(args.supplement, provenance)
    initial = Inventory(tables).build()
    report = audit(tables, patch, initial["reference_edges"])
    report["core_provenance"] = provenance
    report["patch_source"] = source
    summary = report["summary"]
    lines = ["# 术师范围补充核对", "", f"国服配置提交 `{provenance['commit']}`。",
             f"在角色补充表中找到 {summary['resolved_reference_records']} 条此前缺失引用的目标，"
             f"尚待解析 {summary['unresolved_reference_records']} 条。", "",
             "## 模板模组归属", "",
             "逐项比对模组自身 ID、角色补表中的模板归属，以及模组索引所列的模板。", "",
             "| 名称 | 模组 ID | 模板 ID | 模板职业 | 术师配置范围 |", "| --- | --- | --- | --- | --- |"]
    scopes = {"caster_profession": "术师模板", "outside_caster_profession": "其他职业模板", "unresolved": "待核对"}
    for row in report["template_module_scope"]:
        lines.append(f"| {row['name']} | `{row['module_id']}` | `{row['template_id']}` | "
                     f"{row['profession']} | {scopes[row['caster_loadout_scope']]} |")
    lines += ["", "## 特限模组的逐部分条件", ""]
    for item in report["special_module_part_gates"]:
        lines.extend([f"### {item['name']}（`{item['module_id']}`）", "",
                      "| 等级 | 干员阶段属性 | 游戏标签 / 地图标签 / 部件目标（条数） |", "| --- | --- | --- |"])
        for phase in item["phases"]:
            groups = Counter((part["validInGameTag"], part["validInMapTag"], part["target"]) for part in phase["parts"])
            details = "、".join(f"`{game or '无'} / {stage or '无'} / {target}` ×{count}"
                               for (game, stage, target), count in groups.items())
            attrs = "、".join(f"{entry['key']}={entry['value']}" for entry in phase["attribute_blackboard"])
            lines.append(f"| {phase['equipLevel']} | {attrs} | {details} |")
        lines.append("")
    lines += ["", "## 未解项", ""] + ["- " + x for x in report["limits"]]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temporary:
        staged = Path(temporary) / "report"
        staged.mkdir()
        (staged / "scope.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (staged / "scope.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        staged.rename(args.out)
    print(json.dumps(report["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
