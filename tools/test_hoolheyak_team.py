"""霍尔海雅从部署前开始走正式的定帧和条件入口，包含出生偏移随机数。"""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables

CASE = Path(__file__).resolve().parents[1] / "examples/S3-6-hoolheyak-s2-x.json"


def scenario(skill=2, module="002", end=1890, conditional=True):
    request = json.loads(CASE.read_bytes())
    request["squad"][0].update(skill=skill, module=f"uniequip_{module}_heyak")
    request["end_frame"] = end
    button = request["actions"][1]
    if conditional:
        button["when"] = dict(start=1200, delay=0, all=[dict(type="sp_ready", actor=button["operator_id"])])
    return request


def events(report, kind):
    return [e for e in report["events"] if e["kind"] == kind]


def signature(report):
    kinds = {
        "impact",
        "landed",
        "tornado_hit",
        "tornado_emit",
        "release",
        "ordinary_hit",
        "cast_commit",
        "barrage_start",
        "no_target_at_spell",
        "skill_mode_ended",
    }
    return [
        {k: v for k, v in e.items() if k != "operator_id"} for e in report["events"] if e["kind"] in kinds
    ]


class Simultaneous(PinnedTables):
    """只改首队到达间隔和数量，出生及选中仍走全场时钟。"""

    def read(self, relative):
        level = super().read(relative)
        if relative == "levels/obt/main/level_sub_03-3-1.json":
            level = deepcopy(level)
            level["waves"][0]["fragments"][0]["actions"][0].update(count=3, interval=0.0)
        return level


class HoolheyakTeamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_spawn_offsets_before_tornadoes_and_salvo(self):
        for skill in (2, 3):
            for mod in ("002", "003"):
                with self.subTest(skill=skill, module=mod):
                    fixed = run_caster_stage(self.tables, scenario(skill, mod, conditional=False))
                    dynamic = run_caster_stage(self.tables, scenario(skill, mod))
                    self.assertEqual(dynamic["rng"], fixed["rng"])
                    self.assertEqual(signature(dynamic), signature(fixed))
                    self.assertEqual(len(events(dynamic, "cast_commit")), 1)
                    if skill == 3:
                        self.assertEqual(
                            [e["born_frame"] for e in events(dynamic, "tornado_emit") if e["frame"] == 1588],
                            [1593, 1594, 1597],
                        )
                        self.assertIn(1595, [e["frame"] for e in events(dynamic, "tornado_hit")])
                    else:
                        self.assertEqual(events(dynamic, "skill_mode_ended")[0]["frame"], 1681)
                        self.assertEqual(events(dynamic, "barrage_start")[0]["draws"], [14, 14])
                        self.assertEqual(events(dynamic, "release")[0]["draws"], [16, 16])

    def test_first_impacts_and_lost_receiver(self):
        result = run_caster_stage(self.tables, scenario(end=1370))
        hits = events(result, "impact")
        self.assertEqual(hits[0]["draws"], [16, 17])
        self.assertEqual(
            [
                (e["frame"], e["levitate_applied"], e["talent_applies"], e["silence_accepted"])
                for e in hits[:4]
            ],
            [
                (1291, False, False, False),
                (1293, True, True, True),
                (1295, False, True, True),
                (1296, False, True, True),
            ],
        )
        self.assertEqual([e["damage_q32"] for e in hits[:4]], [1575179178872] + [2173747259331] * 3)
        self.assertEqual([e["frame"] for e in hits[4:]], [1354, 1356, 1358, 1360, 1362])
        stop = events(result, "no_target_at_spell")[0]
        self.assertEqual((stop["frame"], stop["round"], stop["cancelled_later_rounds"]), (1297, 7, 2))

    def test_nine_reselections_interleave_impacts_in_shared_stream(self):
        result = run_caster_stage(Simultaneous(), scenario(end=1309))
        shots = events(result, "release")
        self.assertEqual([e["candidates"] for e in shots], [3] * 9)
        self.assertEqual("".join(e["target"][-1] for e in shots), "201001022")
        self.assertEqual([e["draws"][1] for e in shots], [19, 20, 21, 23, 25, 27, 29, 31, 33])
        self.assertEqual(
            [e["draws"][1] for e in events(result, "impact")], [22, 24, 26, 28, 30, 32, 34, 35, 36]
        )

    def test_y_aura_updates_for_allies_after_threshold(self):
        q = scenario(module="003", end=1296)
        q["ally_arts_hits"] = [
            dict(frame=f, attack=10, source="caster", target="w0-f0-a0-n0") for f in (1293, 1294, 1295)
        ]
        result = run_caster_stage(self.tables, q)
        self.assertEqual(
            [e["damage_q32"] for e in events(result, "ally_arts_impact")],
            [42949672000, 42949672000, 51539608447],
        )
