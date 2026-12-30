"""Cross-check live buttons, stored volleys and snapshots against the 4-2 timing case."""

import json
import unittest
from pathlib import Path

from arkengine.battle_random import battle_observer
from arkengine.caster_stage import run_caster_stage
from arkengine.lin_interactions import EBENHOLZ
from tools.placement_prior import load_tables


def request(module="X", stop=False):
    q = json.loads((Path(__file__).resolve().parents[1] / "examples/4-2-ebenholz-s3-x.json").read_bytes())
    q["squad"][0]["module"] = module
    a = q["actions"][1]
    a["frame"] = 405
    a["when"] = dict(start=730, delay=0, all=[dict(type="sp_ready", actor=EBENHOLZ)])
    if stop:
        q["actions"].append(
            dict(
                kind="skill",
                operator_id=EBENHOLZ,
                frame=1073,
                when=dict(start=1073, delay=0, all=[dict(type="deployed", actor=EBENHOLZ)]),
            )
        )
    q["end_frame"] = 1820
    return q


class SnapshotCheck:
    def run_battle(self, cls, tables, request, args):
        token = battle_observer.set(None)
        try:
            battle = cls(tables, request, *args)
            snapshots = []
            for frame in (729, 730, 731, 1072, 1073):
                battle.advance(frame)
                snapshots.append(battle.snapshot())
            result = battle.run()
            self.replays = [s.restore(tables).run() for s in snapshots]
            return result
        finally:
            battle_observer.reset(token)


class SquadEbenholzTests(unittest.TestCase):
    def test_all_storage_modes_and_natural_end(self):
        for module, frame, stored in (("X", 1072, 5), ("Y", 1071, 4), ("D", 1072, 4), (None, 1072, 4)):
            with self.subTest(module=module):
                out = run_caster_stage(load_tables("V079"), request(module))
                events = out["events"]
                self.assertEqual([e["frame"] for e in events if e["kind"] == "skill_pressed"], [730])
                self.assertEqual(
                    [(e["frame"], e["mode"]) for e in events if e["kind"] == "mode_changed"],
                    [(731, "S3"), (1630, "Default")],
                )
                first = next(e for e in events if e["kind"] == "volley_released")
                self.assertEqual(
                    (first["frame"], first["main_fired"], first["extra_fired"]), (frame, 1, stored)
                )
                self.assertTrue(
                    any(e["kind"] == "volley_released" and e["mode"] == "Default" for e in events)
                )
                self.assertEqual((out["through_frame"], out["remaining_life"]), (1803, 0))

    def test_switch_off_between_launch_and_hit_and_resume(self):
        check = SnapshotCheck()
        token = battle_observer.set(check)
        try:
            out = run_caster_stage(load_tables("V079"), request(stop=True))
        finally:
            battle_observer.reset(token)
        for result in check.replays:
            self.assertEqual(result["events"], out["events"])
            self.assertEqual(result["through_frame"], out["through_frame"])
        self.assertEqual(
            [e["outcome"] for e in out["events"] if e["kind"] == "skill_pressed"], ["activated", "stopped"]
        )
        impacts = [e for e in out["events"] if e["kind"] == "projectile_impact" and e["launch_frame"] == 1072]
        self.assertGreater(len(impacts), 1)
        self.assertEqual(
            {(e["frame"], e["launch_mode"], e["source_mode"]) for e in impacts}, {(1075, "S3", "Default")}
        )
