"""夜魔的治疗、闪避和移动创伤在公共关卡入口中按同一个战斗状态结算。"""

import json
import unittest
from pathlib import Path

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables

from .test_caster_five_skills import NIGHTM, events, request


def ncase(n, cond=True, end=2400):
    q = request(NIGHTM, n, "Y")
    q["scene_model"] = "caster_combat"
    q["battle_random_seed"] = 42
    q["actions"] = [a for a in q["actions"] if a["frame"] <= end]
    q["end_frame"] = end
    if cond:
        p = q["actions"][0]
        p["when"] = dict(
            start=499, delay=1, all=[dict(type="deployable", actor=NIGHTM, row=p["row"], col=p["col"])]
        )
        for a in q["actions"][1:]:
            a["when"] = dict(start=a["frame"], delay=0, all=[dict(type="sp_ready", actor=NIGHTM)])
    return q


def nsign(r):
    return [
        {k: v for k, v in e.items() if k not in ("operator_id",)}
        for e in r["events"]
        if e["kind"]
        in (
            "attack_start",
            "attack_hit",
            "cast_commit",
            "healing_mode",
            "rupture_apply",
            "rupture_damage",
            "rupture_finish",
            "heal_projectile_release",
            "heal_projectile_hit",
            "skill_end",
            "dodge",
        )
    ]


def nh(withdraw=None, two=True):
    q = ncase(1, end=2510)
    if two:
        q["squad"].append(dict(operator="杜林", skill=None, module=None))
        q["actions"].insert(
            1, dict(operator_id="char_501_durin", frame=1300, row=1, col=6, direction="RIGHT")
        )
        q["incoming_hits"] = [
            dict(
                frame=2061,
                source="w0-f0-a1-n0",
                holder="char_501_durin",
                damage_type="PHYSICAL",
                incoming_after_defense=800,
            )
        ]
    if withdraw:
        q["actions"].append(dict(kind="withdraw", operator_id=NIGHTM, frame=withdraw, phase="after_tick"))
    return q


class NightmareTeamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def test_same_hits_and_dodges_through_defeat(self):
        for slot, frame in ((1, 5361), (2, 5570)):
            with self.subTest(slot=slot):
                fixed, dynamic = [
                    run_caster_stage(self.tables, ncase(slot, mode, 5800)) for mode in (False, True)
                ]
                self.assertEqual(dynamic["through_frame"], frame)
                self.assertEqual(dynamic["rng"], fixed["rng"])
                self.assertEqual(nsign(dynamic), nsign(fixed))
                self.assertEqual(events(dynamic, "skill_rejected"), [])
                if slot == 1:
                    self.assertEqual(len(events(dynamic, "dodge")), 24)
                    self.assertEqual(events(dynamic, "heal_projectile_hit")[0]["frame"], 2063)
                else:
                    self.assertEqual(events(dynamic, "rupture_damage")[0]["frame"], 2069)

    def test_explicit_health_probe_versus_active_amiya(self):
        q = json.loads(
            (Path(__file__).resolve().parents[1] / "examples/1-9-nightmare-s1-y.json").read_bytes()
        )
        q["end_frame"] = 2500
        old = run_caster_stage(self.tables, q)
        self.assertEqual(old["support_only_allies"], ["char_002_amiya"])
        q["actions"][2]["when"] = dict(start=1600, delay=0, all=[dict(type="sp_ready", actor=NIGHTM)])
        with self.assertRaises(ValueError):
            run_caster_stage(self.tables, q)
        q["squad"][1]["skill"] = 3
        result = run_caster_stage(self.tables, q)
        self.assertFalse(result.get("support_only_allies"))
        self.assertEqual(events(result, "amiya_sp")[0]["reason"], "kill")
        hits = [
            (e["frame"], e["restored_q32"])
            for e in events(result, "heal_projectile_hit")
            if e["target"] == "char_002_amiya" and e["restored_q32"]
        ]
        self.assertEqual(hits, [(2400, 768 * ONE), (2446, 232 * ONE)])

    def test_heal_follows_surviving_recipient_after_withdrawal(self):
        for withdraw in (2062, None):
            result = run_caster_stage(self.tables, nh(withdraw))
            hit = events(result, "heal_projectile_hit")
            restored = [(e["frame"], e["restored_q32"]) for e in hit if e["restored_q32"]]
            self.assertEqual(
                restored[:2], [(2068, 768 * ONE)] if withdraw else [(2068, 768 * ONE), (2114, 32 * ONE)]
            )
            if withdraw:
                self.assertEqual(len(hit), 1)
                self.assertEqual(hit[0]["target"], "char_501_durin")
                self.assertEqual(len(events(result, "heal_projectile_release")), 2)

    def test_rupture_on_walk_after_owner_left_stops_at_block(self):
        q = ncase(2)
        q["squad"].append(dict(operator="芬", skill=1, module=None))
        q["actions"].extend(
            [
                dict(operator_id="char_123_fang", frame=1200, row=2, col=7, direction="RIGHT"),
                dict(kind="withdraw", operator_id=NIGHTM, frame=2064, phase="after_tick"),
            ]
        )
        result = run_caster_stage(self.tables, q)
        self.assertEqual(events(result, "rupture_apply")[0]["frame"], 2063)
        self.assertEqual(events(result, "register_block")[0]["frame"], 2131)
        hits = events(result, "rupture_damage")
        self.assertEqual((len(hits), hits[0]["frame"], hits[-1]["frame"]), (14, 2069, 2133))
        self.assertEqual(events(result, "rupture_finish")[0]["frame"], 2364)
        for e in hits:
            self.assertEqual(e["damage_q32"], e["distance_delta_q32"] * 1200)
