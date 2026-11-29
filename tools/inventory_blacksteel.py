"""Inventory raw configuration candidates; never resolve battle semantics.

Run with python -I. Input directories are preserved, and output must not exist.
The name list comes from the PRTS event category, NOT from the target stage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

CATEGORY_URL = "https://prts.wiki/w/分类:不义之财登场的敌人"
NAMES = (
    "辐能源石虫", "辐能源石虫·α", "匪帮混混", "匪帮混混头目",
    "匪帮窃贼", "匪帮窃贼头目", "护障", "护障·P", "匪帮射手",
    "匪帮射手头目", "匪帮斧手", "匪帮斧手头目", "匪帮防御者",
    "匪帮防御者头目", "匪帮轰击者", "匪帮轰击者头目", "“桥夹”克里夫",
)
# Lexical candidates, deliberately not described as proven dependency edges.
BUFF_PREFIXES = (
    "enemy_eslime_", "enemy_esabr_", "enemy_eghost_", "enemy_mrfly_",
    "enemy_egun_", "enemy_erob_", "enemy_esheld_", "enemy_ekulsr_",
    "enemy_cliff_", "trap_eradio_", "act28side_", "blacksteel_energy",
)


def load_table(directory: Path, name: str):
    manifest_path = directory / "manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    if manifest.get("status") != "retrieved_not_simulated":
        raise ValueError(f"Incomplete source manifest: {manifest_path}")
    commit = manifest.get("commit")
    if not isinstance(commit, str) or len(commit) != 40:
        raise ValueError(f"Missing pinned commit: {manifest_path}")
    records = [r for r in manifest["sources"] if r.get("file") == name + ".json"]
    if len(records) != 1:
        raise ValueError(f"Expected one source record for {name}")
    source = records[0]
    if f"/{commit}/" not in source["url"]:
        raise ValueError(f"Source URL does not bind commit: {name}")
    content = (directory / source["file"]).read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    if digest != source["sha256"] or len(content) != source["bytes"]:
        raise ValueError(f"Source hash or size mismatch: {name}")
    return json.loads(content), {
        "table": name, "path": str((directory / source["file"]).resolve()),
        "manifest": str(manifest_path.resolve()),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "commit": commit, "server": manifest.get("server"),
        "repo": manifest.get("repo"), "url": source["url"],
        "retrieved_at": source.get("retrieved_at"), "sha256": digest,
        "bytes": len(content),
    }


def strings(value, path=""):
    if isinstance(value, dict):
        for key, child in value.items():
            escaped = key.replace("~", "~0").replace("/", "~1")
            yield from strings(child, path + "/" + escaped)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from strings(child, path + "/" + str(index))
    elif isinstance(value, str):
        yield path, value


def inventory(enemies, characters, skills, ranges, buffs):
    selected, seen = [], set()
    for index, row in enumerate(enemies["enemies"]):
        names = {
            v["enemyData"]["name"]["m_value"] for v in row["Value"]
            if v["enemyData"].get("name", {}).get("m_defined") is True
        }
        if names.intersection(NAMES):
            seen.update(names.intersection(NAMES))
            selected.append({
                "id": row["Key"], "names": sorted(names),
                "source_pointer": f"/enemies/{index}",
                "levels": row["Value"],
            })
    missing = sorted(set(NAMES) - seen)
    device_id = "trap_124_eradio"
    device = characters.get(device_id)
    missing_refs = []
    device_skills, device_ranges = {}, {}
    if device is None:
        missing_refs.append({"kind": "character", "id": device_id})
    else:
        for item in device.get("skills", []):
            key = item.get("skillId")
            if key in skills:
                device_skills[key] = skills[key]
            else:
                missing_refs.append({"kind": "skill", "id": key})
        # Includes phase ranges and ranges in all device skill levels.
        for path, key in strings({"character": device, "skills": device_skills}):
            if path.endswith("/rangeId"):
                if key in ranges:
                    device_ranges[key] = ranges[key]
                else:
                    missing_refs.append({"kind": "range", "id": key, "pointer": path})
    seeds = sorted(k for k in buffs if k.startswith(BUFF_PREFIXES))
    included = set(seeds)
    pending = list(seeds)
    edges = []
    while pending:
        key = pending.pop()
        for path, text in strings(buffs[key]):
            if text in buffs and text != key:
                edges.append({"from": key, "pointer": path, "to": text,
                              "evidence": "exact_string_matches_template_key"})
                if text not in included:
                    included.add(text)
                    pending.append(text)
    return {
        "schema_version": 1,
        "scope": "event category plus lexical config candidates; not stage dependency closure",
        "target_stage": None, "activity_version_bound": False,
        "inventory_complete": False, "strict_battle_ready": False,
        "semantics_status": "not_audited", "implementation_status": "not_audited",
        "in_game_verification_status": "not_verified",
        "selection": {"category_url": CATEGORY_URL, "category_names": list(NAMES),
                      "buff_prefixes": list(BUFF_PREFIXES)},
        "enemies": selected, "missing_category_names": missing,
        "device": {"id": device_id, "character": device, "skills": device_skills,
                   "ranges": device_ranges},
        "buff_candidates": {"lexical_seeds": seeds, "string_match_edges": edges,
                            "templates": {k: buffs[k] for k in sorted(included)}},
        "missing_explicit_references": missing_refs,
        "gaps": [
            "未绑定弹雨正式地图、指标、enemyDbRefs、overwrittenData、预置装置或脚本。",
            "原始 level 及 m_defined 保留；没有合成继承、覆盖或最终战斗面板。",
            "分类页不是关卡引用集合；命名候选和字符串相等不是已证实的运行依赖。",
            "能量/过载的部分 mark 与 buff 名称可能只存在于预制体；模板表不是全部状态。",
            "敌人/装置预制体、弹体、动作事件、选择器、原生代码和热更新尚未闭包。",
            "伤害、充能、夺取、死亡与过载切换的同帧顺序未确认；不实现近似规则。",
            "喷口技能表各行仅为配置变体；不得自动选最高行作为关卡使用配置。",
        ],
    }


def render(report):
    lines = ["# 不义之财配置候选盘点", "",
             "仅盘点原始配置，不代表弹雨正式范围、依赖闭合或游戏行为已验证。", "",
             f"快照 commit：`{report['sources'][0]['commit']}`。", "",
             "## 敌人及等级记录", "", "| ID | 名称 | 原始 level |",
             "| --- | --- | --- |"]
    for row in report["enemies"]:
        levels = ", ".join(str(v["level"]) for v in row["levels"])
        lines.append(f"| `{row['id']}` | {' / '.join(row['names'])} | {levels} |")
    lines += ["", "原始包装字段、技能和 blackboard 完整保存在 inventory.json；没有应用继承。",
              "", "## 废热喷口", "", "- ID：`trap_124_eradio`。",
              "- 技能：" + ", ".join(f"`{k}`" for k in report["device"]["skills"]) + "。",
              "- 技能配置变体数量：" + str({k: len(v.get("levels", [])) for k, v in report["device"]["skills"].items()}),
              "- 地图实际技能行、方向、放置和技能覆盖未知，未选择任何默认值。",
              "", "## 状态模板候选", "",
              "下面按名称定位，再递归记录值与模板键完全相等的字段；这不是语义已验证的依赖闭包。", ""]
    for key in report["buff_candidates"]["templates"]:
        lines.append(f"- `{key}`")
    lines += ["", "## 缺口", ""] + ["- " + s for s in report["gaps"]]
    lines += ["", "未找到分类名称：" + repr(report["missing_category_names"]),
              "显式配置引用缺失：" + repr(report["missing_explicit_references"]),
              "", "## 来源", "", f"- [敌人分类]({CATEGORY_URL})。"]
    for src in report["sources"]:
        lines.append(f"- {src['table']}：`{src['path']}`；SHA-256 `{src['sha256']}`。")
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gamedata", type=Path, required=True)
    p.add_argument("--battle", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error("Output directory already exists; refusing to overwrite")
    tables, sources = {}, []
    for directory, names in ((args.gamedata, ("character", "skill", "range")),
                             (args.battle, ("enemy", "buff"))):
        for name in names:
            tables[name], source = load_table(directory, name)
            sources.append(source)
    if len({(s["repo"], s["commit"], s["server"]) for s in sources}) != 1:
        raise ValueError("Mixed repository/commit/server sources")
    report = inventory(tables["enemy"], tables["character"], tables["skill"],
                       tables["range"], tables["buff"])
    report["sources"] = sources
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.out / "inventory.md").write_text(render(report), encoding="utf-8")
    print(json.dumps({"enemies": len(report["enemies"]),
                      "level_records": sum(len(v["levels"]) for v in report["enemies"]),
                      "buff_candidates": len(report["buff_candidates"]["templates"]),
                      "missing_names": report["missing_category_names"],
                      "missing_refs": report["missing_explicit_references"],
                      "strict_battle_ready": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
