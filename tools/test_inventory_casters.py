"""Run: .venv/Scripts/python.exe -I tools/test_inventory_casters.py

Synthetic fixtures are created in temporary directories, never in raw snapshots.
The real-snapshot checks are read-only and skipped only if that snapshot is absent.
"""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("inventory_casters.py")
SPEC = importlib.util.spec_from_file_location("trusted_inventory_casters", SCRIPT)
inv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(inv)
ROOT = SCRIPT.parent.parent
REAL = ROOT / "runs/2026-10-30-source-validation/gamedata"
COMMIT = "a" * 40


def unit(name="Synthetic", profession="CASTER", obtainable=True):
    return {"name": name, "profession": profession, "subProfessionId": "test_branch", "rarity": "TIER_1",
            "isNotObtainable": not obtainable, "phases": [{"maxLevel": 17, "rangeId": "r1"},
                                                           {"maxLevel": 29, "rangeId": "r1"}],
            "skills": [], "allSkillLvlup": [], "trait": None, "talents": [], "displayTokenDict": None,
            "description": "synthetic only", "maxPotentialLevel": 5, "potentialRanks": [], "favorKeyFrames": []}


def binding(sid="skill_a", training=2):
    return {"skillId": sid, "unlockCond": {"phase": "PHASE_0", "level": 1}, "overrideTokenKey": None,
            "levelUpCostCond": [{"unlockCond": {"phase": "PHASE_1", "level": i + 1}} for i in range(training)]}


def module(mid, owner="char_001_a", kind="ADVANCED"):
    return {"uniEquipId": mid, "uniEquipName": mid, "charId": owner, "type": kind,
            "unlockEvolvePhase": "PHASE_1", "unlockLevel": 11, "uniEquipGetTime": 123,
            "isSpecialEquip": False}


def fixtures():
    caster = unit()
    caster["skills"] = [binding()]
    caster["allSkillLvlup"] = [{"unlockCond": {"phase": "PHASE_0", "level": 1}}]
    caster["displayTokenDict"] = {"token_002_a": False}  # False is still an explicit key.
    token = unit("Token", "TOKEN", False)
    token["displayTokenDict"] = {"trap_003_a": True}
    trap = unit("Trap", "TRAP", False)
    trap["displayTokenDict"] = {"token_002_a": True}  # Recursive cycle.
    mods = {mid: module(mid, kind=kind) for mid, kind in (("base", "INITIAL"), ("advanced", "ADVANCED"))}
    return {"character": {"char_001_a": caster, "token_002_a": token, "trap_003_a": trap,
                          "char_004_guest": unit("Guest", obtainable=False),
                          "token_005_caster": unit("Caster token")},
            "skill": {"skill_a": {"skillId": "skill_a", "levels": [
                {"name": "Synthetic skill", "rangeId": "r1", "blackboard": [], "spData": {}, "prefabId": "p"}
                for _ in range(4)]}},
            "uniequip": {"charEquip": {"char_001_a": ["base", "advanced"]}, "equipDict": mods},
            "battle_equip": {"advanced": {"phases": [
                {"equipLevel": i, "parts": [], "attributeBlackboard": [], "tokenAttributeBlackboard": {}}
                for i in (1, 4)]}},
            "range": {"r1": {"id": "r1", "grids": []}}}


def write_snapshot(path, tables=None):
    path.mkdir()
    tables = fixtures() if tables is None else tables
    manifest = {"repo": "Test/Fixture", "server": "zh_CN", "commit": COMMIT,
                "status": "retrieved_not_simulated", "sources": []}
    for table in inv.TABLES:
        raw = json.dumps(tables[table], ensure_ascii=False).encode("utf-8")
        (path / (table + ".json")).write_bytes(raw)
        url = f"https://raw.githubusercontent.com/Test/Fixture/{COMMIT}/zh_CN/gamedata/excel/{table}_table.json"
        manifest["sources"].append({"file": table + ".json", "sha256": inv.sha256(raw), "bytes": len(raw),
                                     "url": url, "resolved_url": url})
    (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return manifest


class SyntheticTests(unittest.TestCase):
    def test_full_inventory_no_rarity_shortcut(self):
        report = inv.Inventory(fixtures()).build()
        summary = report["summary"]
        self.assertEqual(summary["caster_entries"], 3)
        self.assertEqual(summary["caster_classifications"], {"operator_config": 1, "unobtainable_char_config": 1, "derived_token": 1})
        self.assertEqual(summary["referenced_non_caster_units"], 2)
        caster = next(n for n in report["caster_entries"] if n["id"] == "char_001_a")
        self.assertEqual(caster["highest_phase_config"]["index"], 1)
        self.assertEqual(caster["highest_phase_config"]["maxLevel"]["value"], 29)
        self.assertEqual(len(caster["skills"][0]["levels"]), 4)
        self.assertEqual(len(caster["skills"][0]["training_entries"]), 2)
        self.assertEqual(caster["rarity"], "TIER_1")
        advanced = next(m for m in caster["modules"] if m["id"] == "advanced")
        self.assertEqual([p["equipLevel"] for p in advanced["battle_phases"]], [1, 4])
        self.assertTrue(advanced["configuration_candidate"])
        self.assertFalse(any(g["code"] == "missing_battle_equip" for g in caster["gaps"]))
        self.assertFalse(caster["runtime_dependency_closure_verified"])

    def test_recursive_units_cycles_and_false_display_key(self):
        report = inv.Inventory(fixtures()).build()
        caster = next(n for n in report["caster_entries"] if n["id"] == "char_001_a")
        self.assertEqual(caster["reachable_unit_ids"], ["token_002_a", "trap_003_a"])
        self.assertEqual(len(report["referenced_units"]), 2)
        self.assertEqual(caster["derived_references"][0]["kind"], "displayTokenDict_key")

    def test_missing_references_are_visible_not_silently_dropped(self):
        data = fixtures()
        data["character"]["char_001_a"]["skills"].append(binding("missing_skill"))
        data["character"]["token_002_a"]["displayTokenDict"]["token_999_missing"] = True
        data["skill"]["skill_a"]["levels"][0]["rangeId"] = "missing_range"
        data["uniequip"]["charEquip"]["char_001_a"].append("missing_module")
        report = inv.Inventory(data).build()
        missing = {e["target_id"] for e in report["reference_edges"] if e["status"] != "resolved"}
        self.assertEqual(missing, {"missing_skill", "missing_range", "token_999_missing"})
        caster = next(n for n in report["caster_entries"] if n["id"] == "char_001_a")
        self.assertTrue(caster["explicit_reference_gaps_in_reachable_units"])
        self.assertTrue(any(g["code"] == "missing_module" for g in caster["gaps"]))
        self.assertEqual(len(caster["skills"]), 2)

    def test_blackboard_and_module_token_fields(self):
        data = fixtures()
        data["skill"]["skill_a"]["levels"][0]["blackboard"] = [
            {"key": "token_recharge_cnt", "valueStr": "token_002_a", "value": 1}]
        phase = data["battle_equip"]["advanced"]["phases"][0]
        phase["tokenAttributeBlackboard"] = {"trap_003_a": []}
        phase["parts"] = [{"validInGameTag": "roguelike", "talent": {"tokenKey": "token_002_a"}}]
        report = inv.Inventory(data).build()
        edges = report["reference_edges"]
        self.assertTrue(any(e["source_ref"].endswith("/valueStr") for e in edges))
        self.assertTrue(any(e["kind"] == "tokenAttributeBlackboard_key" for e in edges))
        self.assertTrue(any(e["kind"] == "tokenKey" for e in edges))
        self.assertFalse(any(e["target_id"] == "token_recharge_cnt" for e in edges))

    def test_modules_all_candidates_and_association_mismatch(self):
        data = fixtures()
        data["uniequip"]["equipDict"]["unlisted"] = module("unlisted")
        data["uniequip"]["equipDict"]["advanced"]["charId"] = "char_004_guest"
        report = inv.Inventory(data).build()
        caster = next(n for n in report["caster_entries"] if n["id"] == "char_001_a")
        mods = {m["id"]: m for m in caster["modules"]}
        self.assertEqual(set(mods), {"base", "advanced", "unlisted"})
        self.assertFalse(mods["advanced"]["configuration_candidate"])
        self.assertFalse(mods["unlisted"]["configuration_candidate"])
        self.assertTrue(any(g["code"] == "missing_battle_equip" for g in caster["gaps"]))

    def test_missing_fields_nulls_and_unknown_classification(self):
        data = fixtures()
        c = data["character"]["char_001_a"]
        del c["isNotObtainable"]
        del c["trait"]
        c["talents"] = None
        report = inv.Inventory(data).build()
        c = next(n for n in report["caster_entries"] if n["id"] == "char_001_a")
        self.assertEqual(c["classification"], "unclassified_config")
        self.assertEqual(c["trait"]["status"], "missing")
        self.assertEqual(c["talents"]["status"], "null")
        self.assertIn("missing_field", {g["code"] for g in c["gaps"]})

    def test_pointer_escaping(self):
        self.assertEqual(inv.ptr("skill#", "a/b~c", "levels", 0), "skill#/a~1b~0c/levels/0")


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.snapshot = self.root / "snapshot"
        self.manifest = write_snapshot(self.snapshot)

    def save_manifest(self):
        (self.snapshot / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")

    def test_hash_mismatch_stops_before_creating_output(self):
        with (self.snapshot / "character.json").open("ab") as stream:
            stream.write(b" ")
        with self.assertRaisesRegex(inv.InventoryError, "SHA256 mismatch"):
            inv.generate(self.snapshot, self.root / "out")
        self.assertFalse((self.root / "out").exists())

    def test_cross_commit_source_rejected(self):
        self.manifest["sources"][1]["url"] = self.manifest["sources"][1]["url"].replace(COMMIT, "b" * 40)
        self.save_manifest()
        with self.assertRaisesRegex(inv.InventoryError, "Commit/source mismatch"):
            inv.load_snapshot(self.snapshot)

    def test_resolved_url_mismatch_rejected(self):
        self.manifest["sources"][1]["resolved_url"] = self.manifest["sources"][1]["resolved_url"].replace(COMMIT, "b" * 40)
        self.save_manifest()
        with self.assertRaisesRegex(inv.InventoryError, "Commit/source mismatch"):
            inv.load_snapshot(self.snapshot)

    def test_manifest_commit_mismatch_rejected(self):
        self.manifest["commit"] = "b" * 40
        self.save_manifest()
        with self.assertRaisesRegex(inv.InventoryError, "Commit/source mismatch"):
            inv.load_snapshot(self.snapshot)

    def test_commit_response_hash_and_sha(self):
        raw = json.dumps({"sha": "b" * 40}).encode()
        (self.snapshot / "commit.response.json").write_bytes(raw)
        self.manifest["sources"].append({"file": "commit.response.json", "sha256": inv.sha256(raw)})
        self.save_manifest()
        with self.assertRaisesRegex(inv.InventoryError, "Commit response/manifest mismatch"):
            inv.load_snapshot(self.snapshot)
        self.manifest["sources"][-1]["sha256"] = "0" * 64
        self.save_manifest()
        with self.assertRaisesRegex(inv.InventoryError, "SHA256 mismatch: commit.response"):
            inv.load_snapshot(self.snapshot)

    def test_missing_and_duplicate_manifest_entries(self):
        last = self.manifest["sources"].pop()
        self.save_manifest()
        with self.assertRaisesRegex(inv.InventoryError, "Missing required manifest entry"):
            inv.load_snapshot(self.snapshot)
        self.manifest["sources"].extend([last, deepcopy(last)])
        self.save_manifest()
        with self.assertRaisesRegex(inv.InventoryError, "Duplicate manifest file"):
            inv.load_snapshot(self.snapshot)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(inv.InventoryError, "Duplicate JSON key"):
            inv.parse_json(b'{"CASTER": 1, "CASTER": 2}', "test")

    def test_output_determinism_and_raw_unchanged(self):
        before = {p.name: inv.sha256(p.read_bytes()) for p in self.snapshot.iterdir()}
        first, second = self.root / "out1", self.root / "out2"
        inv.generate(self.snapshot, first)
        inv.generate(self.snapshot, second)
        for filename in ("inventory.json", "inventory.md"):
            self.assertEqual((first / filename).read_bytes(), (second / filename).read_bytes())
        after = {p.name: inv.sha256(p.read_bytes()) for p in self.snapshot.iterdir()}
        self.assertEqual(before, after)
        with self.assertRaisesRegex(inv.InventoryError, "Refusing to overwrite"):
            inv.generate(self.snapshot, first)
        empty = self.root / "empty"
        empty.mkdir()
        with self.assertRaisesRegex(inv.InventoryError, "Refusing to overwrite"):
            inv.generate(self.snapshot, empty)

    def test_output_inside_source_rejected(self):
        with self.assertRaisesRegex(inv.InventoryError, "inside the source"):
            inv.generate(self.snapshot, self.snapshot / "analysis")
        self.assertFalse((self.snapshot / "analysis").exists())


@unittest.skipUnless((REAL / "manifest.json").exists(), "Existing real snapshot is unavailable")
class RealSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables, cls.provenance = inv.load_snapshot(REAL)
        cls.report = inv.Inventory(cls.tables).build()
        cls.nodes = {n["id"]: n for n in cls.report["caster_entries"]}

    def test_real_counts_and_exact_scope(self):
        expected = {k for k, v in self.tables["character"].items() if v.get("profession") == "CASTER"}
        self.assertEqual(set(self.nodes), expected)
        self.assertEqual(len(expected), 64)
        self.assertEqual(self.report["summary"]["caster_classifications"], {"operator_config": 60, "unobtainable_char_config": 4})
        self.assertEqual(self.provenance["commit"], "fe7d8d05edc36cf5678a24bfe9e84e891f6cf7ad")
        self.assertTrue(all(v["sha256_verified"] for v in self.provenance["tables"].values()))
        self.assertTrue(self.provenance["commit_response"]["commit_matches"])

    def test_real_low_rarity_and_shared_skills_preserved(self):
        self.assertEqual(self.nodes["char_501_durin"]["skills"], [])
        lava = self.nodes["char_121_lava"]["skills"][0]
        self.assertEqual(len(lava["levels"]), 7)
        self.assertEqual(len(lava["training_entries"]), 0)
        amiya = self.nodes["char_002_amiya"]["skills"]
        self.assertEqual(len(amiya), 3)
        self.assertTrue(all(len(s["levels"]) == 10 for s in amiya))
        self.assertTrue(all(len(s["training_entries"]) == 3 for s in amiya))
        self.assertTrue(amiya[0]["skill_id"].startswith("skcom_"))

    def test_real_module_and_derived_references(self):
        self.assertEqual(len(self.nodes["char_2015_dusk"]["modules"]), 4)
        tecno = self.nodes["char_4164_tecno"]
        self.assertIn("token_10042_tecno_puppet", tecno["reachable_unit_ids"])
        self.assertTrue(any(e["kind"] == "tokenAttributeBlackboard_key" for e in tecno["derived_references"]))
        sbell = self.nodes["char_1046_sbell2"]
        self.assertTrue(any(e["source_ref"].endswith("/valueStr") for e in sbell["derived_references"]))
        missing = [e for e in self.report["reference_edges"] if e["status"] != "resolved"]
        self.assertEqual(len(missing), 4)
        self.assertEqual({e["target_id"] for e in missing}, {"char_1001_amiya2", "char_1037_amiya3"})
        self.assertTrue(all(e["kind"] == "template_unit_id_string" for e in missing))
        amiya_modules = self.nodes["char_002_amiya"]["modules"]
        self.assertEqual(len(amiya_modules), 6)
        self.assertEqual(sum(m["configuration_candidate"] for m in amiya_modules), 2)

    def test_real_every_present_ref_resolves(self):
        def resolve(ref):
            table, pointer = ref.split("#", 1)
            value = self.tables[table]
            for segment in pointer.split("/")[1:]:
                segment = segment.replace("~1", "/").replace("~0", "~")
                value = value[int(segment)] if isinstance(value, list) else value[segment]
            return value
        for edge in self.report["reference_edges"]:
            resolve(edge["source_ref"])
            if edge["status"] == "resolved":
                resolve(edge["target_ref"])
        for node in self.report["caster_entries"] + self.report["referenced_units"]:
            resolve(node["ref"])
            for skill in node["skills"]:
                for level in skill["levels"] + skill["training_entries"]:
                    resolve(level["ref"])
            for mod in node["modules"]:
                resolve(mod["ref"])
                for phase in mod["battle_phases"]:
                    resolve(phase["ref"])

    def test_survey_all_existing_gamedata_manifests(self):
        survey = inv.survey_manifests(ROOT / "runs", REAL.resolve())
        self.assertEqual(sum(m["selected"] for m in survey), 1)
        self.assertGreaterEqual(len(survey), 3)
        self.assertTrue(next(m for m in survey if m["selected"])["required_files_listed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
