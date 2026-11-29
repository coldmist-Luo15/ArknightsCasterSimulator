"""Export the requested caster skill and module component graphs once per asset."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.caster_catalog import target_casters
from arkengine.opening_scene import PinnedTables


def export(tables):
    database = target_casters(tables)
    equipment = tables.read("excel/uniequip_table.json")
    upgrades = tables.read("excel/battle_equip_table.json")
    operators, pool = {}, {g:{} for g in ("characters","skills","tokens","projectiles","templates","buffs","equipment")}
    unresolved = set()
    controller_counts = Counter()
    counts = Counter()
    for uid, unit in database.items():
        row = operators[uid] = dict(name=unit["name"],skills={},modules={})

        def add(selection):
            for category in ("tokens","projectiles","templates","buffs","equipment"):
                pool[category].update(selection[category])
            unresolved.update(tuple(u) for u in selection["unresolved"])
            return {cat:sorted(selection[cat]) for cat in ("equipment","tokens","projectiles","buffs","templates")}

        for index,binding in enumerate(unit["skills"], 1):
            spec = caster_prefab_evidence(tables, uid, index)
            pool["characters"][uid] = spec["character"]
            asset = spec["skill"]["key"]
            pool["skills"][asset] = spec["skill"]
            controllers = [c for c in spec["skill"]["components"] if "_allowSpRecoveryWhenAffecting" in c["fields"]]
            controller_counts.update(c["script"] or "unidentified" for c in controllers)
            row["skills"][binding["skillId"]] = dict(slot=index, prefab=asset, controllers=[
                dict(id=c["id"], script=c["script"], allow_sp_while_affecting=bool(c["fields"]["_allowSpRecoveryWhenAffecting"]))
                for c in controllers], dependencies=add(spec))
            row["animations"] = spec["animations"]
            counts["skill_slots"] += 1
        for mid in equipment["charEquip"].get(uid, []):
            if equipment["equipDict"][mid]["type"] != "ADVANCED" or equipment["equipDict"][mid]["isSpecialEquip"]:
                continue
            phases = {}
            for p in upgrades[mid]["phases"]:
                lv = p["equipLevel"]
                spec = caster_prefab_evidence(tables,uid,1,module_id=mid,module_level=lv)
                dependencies = add(spec)
                phases[lv] = dependencies["equipment"]
                counts["module_phases"] += 1
            row["modules"][mid] = phases
            counts["modules"] += 1
    summary = dict(operators=len(operators), **counts, assets={k:len(v) for k,v in pool.items()},
                   controller_classes=dict(sorted(controller_counts.items())), unresolved=sorted(unresolved))
    return dict(version=tables.source["version_label"], source=tables.source, summary=summary,
                operators=operators, assets=pool)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="UTF-8 JSON, compressed if ending in .gz")
    args = parser.parse_args()
    data = export(PinnedTables())
    raw = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    output = gzip.compress(raw,mtime=0) if args.output.suffix == ".gz" else raw
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_bytes(output)
    print(json.dumps(dict(data["summary"], sha256=sha256(output).hexdigest()),ensure_ascii=False))


if __name__ == "__main__":
    main()
