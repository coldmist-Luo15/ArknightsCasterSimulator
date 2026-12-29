"""Check the separation between operator parameters, stage imports and flight calculations."""
import json
import os
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from arkengine import model_data
from arkengine.caster_catalog import MORPHEUS, target_casters
from arkengine.caster_flight import simulate_flight
from arkengine.caster_prefabs import _prefab
from arkengine.opening_scene import PinnedTables
from arkengine.unity_box_contact import box_touches_circle
from arkengine.v080_tables import V080Tables
from tools.build_simulator import build


class StandaloneModels(unittest.TestCase):
    def test_handoff_keeps_project_rules_and_excludes_campaign_archives(self):
        root = Path(__file__).resolve().parents[1]
        required = {root / name for name in ("AGENTS.md", "协议.md", "进一步开发指示.md", "轻量模仿模型.md",
                                              "术师指点.md", "mechanics/caster_playbook.md")}
        required.update((root / "skills").rglob("*.md"))
        required.update(root / "docs" / name for name in ("跨机接续.md", "机制与版本.md", "复盘来源.md"))
        required.add(root / "mechanics/caster-damage-baseline.json")
        required.update(root / "tools/fixtures/recal" / name for name in ("skill-timing.json", "seed-replay.json"))
        required.update(root / "tools/fixtures/arclight" / name for name in (
            "825-opening-request.json", "base_request.json", "winning_request.json",
            "selection-775.json", "contract-routes.json"))
        required.update(root / "tools/fixtures/dimo" / name for name in (
            "contracts-825.json", "contracts-835.json", "requests/A01.json", "requests/A05.json", "requests/H01.json"))
        with TemporaryDirectory() as temp:
            bundle = Path(temp) / "handoff.zip"
            build(bundle, handoff=True)
            with ZipFile(bundle) as archive:
                names = archive.namelist()
                self.assertEqual(len(names), len(set(names)))
                self.assertFalse(any(n.startswith(("runs/", "guides/", "workbench/")) for n in names))
                for path in required:
                    name = path.relative_to(root).as_posix()
                    with self.subTest(name=name):
                        self.assertEqual(archive.read(name), path.read_bytes())

    def test_packaged_v079_stage_uses_the_attack_clock(self):
        with TemporaryDirectory() as temp:
            work = Path(temp)
            bundle = work / "simulator.zip"
            build(bundle)
            with ZipFile(bundle) as archive:
                archive.extractall(work, members=[name for name in archive.namelist() if not name.endswith("V080.zip")])
            request = json.loads((work / "examples/1-9-eyja-s3.json").read_bytes())
            request.update(actions=request["actions"][:1], end_frame=625)
            (work / "request.json").write_text(json.dumps(request), encoding="utf-8")
            subprocess.run([sys.executable, "-I", "-S", "-B", "tools/run_caster_model.py", "--version", "V079",
                            "--request", "request.json", "--output", "result.json"], cwd=work, check=True,
                           env=dict(os.environ, ARKNIGHTS_STAGE_DATA=""))
            events = json.loads((work / "result.json").read_bytes())["events"]
            self.assertEqual([e["frame"] for e in events if e["kind"] == "ordinary_attack"], [555, 604])
            self.assertEqual([e["frame"] for e in events if e["kind"] == "projectile_release"], [576, 625])

    def test_operator_and_flight_without_any_stage_files(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("models-V079.zip", "models-V080.zip"):
                copyfile(model_data.MODEL_DIR / name, root / name)
            with patch.object(model_data, "MODEL_DIR", root), patch.dict(os.environ, ARKNIGHTS_STAGE_DATA=""):
                tables = V080Tables()
                self.assertIn(MORPHEUS, target_casters(tables))
                key = "projectile_amgoat"
                flight = dict(tables.flight_model(key), speed=2.)
                with patch.object(tables, "flight_model", return_value=flight):
                    parts = _prefab(tables, "[uc]projectiles", key)["components"]
                movement = next(c for c in parts if c["script"] == flight["movement"])
                self.assertEqual(movement["fields"]["_speed"], 2.)
                shot = dict(projectile=key, frame=42, origin=[0,0,0], round_position=False,
                            target_mounts=[[1,0,0]] * 60)
                slow = simulate_flight(flight, shot, tables.fixed_timestep())
                fast = simulate_flight(tables.flight_model(key), shot, tables.fixed_timestep())
                self.assertGreater(slow["reach_frame"], fast["reach_frame"])
                self.assertIsNone(tables._stages)

    def test_override_stays_with_its_stage(self):
        stage_id = "main_01-09"
        level = "levels/obt/main/level_main_01-09.json"
        enemies = "levels/enemydata/enemy_database.json"
        units = "excel/character_table.json"
        with TemporaryDirectory() as temp:
            path = Path(temp) / "alternate.zip"
            metadata = dict(sha256="test", bytes=1)
            index = dict(format=1, kind="stage", version="test", stages={stage_id: level},
                         tables={level: metadata, enemies: metadata}, device_tables={units: metadata})
            with ZipFile(path, "w") as archive:
                for name, data in (("index.json", index), ("scripts.json", {}), (level, {"override": True}),
                                   (enemies, {"enemies": []}), ("devices/" + units, {"trap_example": {}})):
                    archive.writestr(name, json.dumps(data))
            with patch.dict(os.environ, ARKNIGHTS_STAGE_DATA=str(path)):
                tables = PinnedTables()
                for stage in (stage_id, "main_04-02", stage_id):
                    tables.begin_scene()
                    tables.select_stage(stage)
                    override = stage == stage_id
                    self.assertEqual(not tables.read(enemies)["enemies"], override)
                    self.assertEqual("trap_example" in tables.device_table(units), override)
                    self.assertNotIn("trap_example", tables.read(units))
                    self.assertEqual("stage_parameters" in tables.source, override)
                    if override:
                        self.assertEqual(tables.read(level), {"override": True})
                tables.read("levels/obt/main/level_main_04-02.json")
                self.assertNotIn("stage_parameters", tables.source)
                self.assertEqual(tables.read(level), {"override": True})
                self.assertEqual(tables.read(enemies)["enemies"], [])

    def test_circle_at_the_rounded_range_boundary(self):
        rect = (6, 10, 5, 5)
        self.assertFalse(box_touches_circle((4.131625855885029, 7.239999453693834), .25, rect))
        self.assertTrue(box_touches_circle((4.131626, 7.240003), .25, rect))
