"""Run with .venv/Scripts/python.exe -I -X utf8 tools/test_audit_caster_scope.py."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_caster_scope import Inventory, audit, load_patch, load_snapshot
from inventory_casters import sha256

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "runs/2026-11-17-phase1/gamedata-current"
EXTRA = ROOT / "runs/2026-11-17-phase1b/gamedata-extra"


class CasterScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables, cls.provenance = load_snapshot(CORE)
        cls.patch, cls.source = load_patch(EXTRA, cls.provenance)
        cls.edges = Inventory(cls.tables).build()["reference_edges"]
        cls.report = audit(cls.tables, cls.patch, cls.edges)

    def test_real_templates_reference_both_records(self):
        resolutions = self.report["reference_resolutions"]
        self.assertEqual(len(resolutions), 4)
        self.assertCountEqual([r["profession"] for r in resolutions], ["WARRIOR", "MEDIC"] * 2)
        modules = {row["module_id"]: row for row in self.report["template_module_scope"]}
        self.assertEqual(len(modules), 4)
        for row in resolutions:
            edge = row["original_edge"]
            self.assertEqual(row["status"], "patch_configuration_found")
            self.assertEqual(row["template_owners"], [edge["owner"]])
            self.assertFalse(row["caster_profession"])
            module = modules[edge["source_ref"].split("/")[2]]
            self.assertEqual(module["caster_loadout_scope"], "outside_caster_profession")
            self.assertTrue(module["template_link_confirmed"])
            self.assertEqual(module["template_ref"], row["target_ref"])
            self.assertIn(edge["target_id"], self.patch["infos"][module["owner"]]["tmplIds"])

    def test_all_real_phase_and_part_conditions_survive(self):
        modules = self.report["special_module_part_gates"]
        tags = {"uniequip_004_dusk": "roguelike", "uniequip_004_heyak": "roguelike",
                "uniequip_004_pasngr": "sandbox"}
        self.assertCountEqual([module["module_id"] for module in modules], tags)
        for module in modules:
            mid = module["module_id"]
            phases = module["phases"]
            self.assertEqual([p["equipLevel"] for p in phases], [1, 2, 3])
            for index, phase in enumerate(phases):
                original = self.tables["battle_equip"][mid]["phases"][index]
                self.assertEqual(phase["attribute_blackboard"], original["attributeBlackboard"])
                self.assertEqual(phase["token_attribute_blackboard"], original["tokenAttributeBlackboard"])
                self.assertEqual(len(phase["parts"]), len(original["parts"]))
                for j, part in enumerate(phase["parts"]):
                    self.assertEqual(part["ref"], f"battle_equip#/{mid}/phases/{index}/parts/{j}")
                    self.assertEqual({k: v for k, v in part.items() if k != "ref"}, original["parts"][j])
                self.assertEqual({part["validInGameTag"] for part in phase["parts"]}, {None, tags[mid]})
            self.assertTrue(all(module[name] == "not_verified" for name in
                                ("outside_mode_equippability", "outside_mode_attribute_application",
                                 "outside_mode_data_only_application")))
        self.assertFalse(self.report["strict_battle_ready"])

    def test_core_template_and_unconfirmed_owner(self):
        owner = "char_002_amiya"
        tables = {**self.tables, "uniequip": {"charEquip": {owner: ["core_template"]}, "equipDict": {
            "core_template": {"uniEquipId": "core_template", "charId": owner, "tmplId": owner},
            "unlinked": {"uniEquipId": "unlinked", "charId": owner, "tmplId": "unknown"}}}}
        rows = audit(tables, self.patch, [])["template_module_scope"]
        self.assertEqual(rows[0]["caster_loadout_scope"], "caster_profession")
        self.assertEqual(rows[0]["template_ref"], "character#/" + owner)
        self.assertEqual(rows[1]["caster_loadout_scope"], "unresolved")
        self.assertIsNone(rows[1]["template_ref"])

    def test_other_missing_reference_is_not_resolved_as_template(self):
        key = next(iter(self.patch["patchChars"]))
        edge = {"target_table": "skill", "status": "missing_or_invalid_target", "target_id": key}
        report = audit(self.tables, self.patch, [edge])
        self.assertEqual(report["summary"]["unresolved_reference_records"], 1)
        self.assertEqual(report["reference_resolutions"], [{"original_edge": edge, "status": "still_unresolved"}])

    def test_template_index_listed_under_wrong_form_is_unresolved(self):
        equipment = self.tables["uniequip"]
        row = self.report["template_module_scope"][0]
        module_id = row["module_id"]
        index = {key: list(ids) for key, ids in equipment["charEquip"].items()}
        index[row["template_id"]].remove(module_id)
        index[row["owner"]].append(module_id)
        tables = {**self.tables, "uniequip": {**equipment, "charEquip": index}}
        audited = audit(tables, self.patch, self.edges)
        changed = next(r for r in audited["template_module_scope"] if r["module_id"] == module_id)
        self.assertEqual(changed["caster_loadout_scope"], "unresolved")

    def test_overlapping_conflicting_sources_fail_even_with_resolved_edge(self):
        key = next(iter(self.patch["patchChars"]))
        chars = {**self.tables["character"], key: {"profession": "CASTER"}}
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            audit({**self.tables, "character": chars}, self.patch, [])

    def test_absent_special_phases_cannot_be_silently_catalogued(self):
        with self.assertRaisesRegex(ValueError, "Missing special module phases"):
            audit({**self.tables, "battle_equip": {}}, self.patch, [])

    def test_patch_rejects_wrong_provenance_hash_length_or_duplicate_keys(self):
        original = json.loads((EXTRA / "manifest.json").read_bytes())
        table = "char_patch_table.json"
        raw = (EXTRA / table).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for problem in ("commit", "url", "digest", "bytes", "duplicate_source", "duplicate_key"):
                with self.subTest(problem=problem):
                    manifest = deepcopy(original)
                    record = next(r for r in manifest["sources"] if r["file"] == table)
                    data = raw
                    if problem == "commit":
                        manifest["commit"] = "0" * 40
                    elif problem == "url":
                        record["resolved_url"] += "?mutable"
                    elif problem == "digest":
                        record["sha256"] = "0" * 64
                    elif problem == "bytes":
                        record["bytes"] += 1
                    elif problem == "duplicate_source":
                        manifest["sources"].append(record)
                    else:
                        data = b'{"infos": {}, "infos": {}}'
                        record.update(bytes=len(data), sha256=sha256(data))
                    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
                    (directory / table).write_bytes(data)
                    with self.assertRaises(ValueError):
                        load_patch(directory, self.provenance)

    def test_cli_outputs_are_reproducible_and_protected(self):
        with tempfile.TemporaryDirectory() as tmp:
            command = [sys.executable, "-I", "-X", "utf8", str(ROOT / "tools/audit_caster_scope.py"),
                       "--snapshot", str(CORE), "--supplement", str(EXTRA), "--out"]
            a, b = (Path(tmp) / name for name in ("first", "second"))
            for target in (a, b):
                subprocess.run([*command, str(target)], capture_output=True, check=True)
            refused = subprocess.run([*command, str(a)], capture_output=True)
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn(b"Output already exists", refused.stderr)
            for name in ("scope.json", "scope.md"):
                self.assertEqual((a / name).read_bytes(), (b / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
