"""真言同场的条件输入、状态归属与逐帧对照。"""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from arkengine.caster_stage import run_caster_stage
from arkengine.continuous_ranged import prepare_continuous_ranged
from arkengine.elemental_casters import MANTRA
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request

LIN = "char_4080_lin"


def duo(position=(6, 9, "RIGHT")):
    return stage_request(
        [
            ("mantra", 3, True, (7, 11, "DOWN"), "uniequip_002_mantra"),
            ("lin", 1, True, position, "uniequip_002_lin"),
        ],
        1820,
    )


def substage():
    return json.loads(
        (Path(__file__).resolve().parents[1] / "examples" / "S3-6-mantra-s2-x.json").read_bytes()
    )


class SquadMantraTests(unittest.TestCase):
    def execute(self, q):
        return run_caster_stage(load_tables("V079"), q)

    def test_condition_waits_on_vent_but_explicit_deploy_is_rejected(self):
        q = duo((5, 10, "RIGHT"))
        r = self.execute(q)
        self.assertEqual(
            [d["status"] for d in r["axis_decisions"]], ["triggered", "waiting", "triggered", "waiting"]
        )
        self.assertFalse([e for e in r["events"] if e["kind"].endswith("_rejected")])
        q["actions"][1].pop("when")
        r = self.execute(q)
        (reject,) = (e for e in r["events"] if e["kind"] == "deploy_rejected")
        self.assertEqual(
            (reject["operator_id"], reject["frame"], reject["reason"]), (LIN, 32, "tile_occupied")
        )
        self.assertTrue(any(e["kind"] == "mantra_attack_hit" and e["frame"] > 1000 for e in r["events"]))

    def test_real_cast_grant_and_reveal(self):
        key = "w0-f0-a1-n0"
        q = duo()
        q["enemy_target_flags"] = [
            dict(target=key, flag="INVISIBLE", start_frame=0, end_frame=q["end_frame"])
        ]
        r = self.execute(q)
        es = r["events"]
        self.assertEqual([d["frame"] for d in r["axis_decisions"]], [271, 932, 541, 1057])
        self.assertEqual(
            [(e["frame"], e["source"]) for e in es if e["kind"] == "mantra_palsy_grant"],
            [(555, MANTRA), (1067, LIN)],
        )
        self.assertEqual(
            [
                (e["kind"], e["frame"])
                for e in es
                if e.get("target") == key
                and e["kind"] in ("field_attached", "field_detached", "mantra_attack_hit")
            ],
            [("field_attached", 552), ("mantra_attack_hit", 570), ("field_detached", 615)],
        )
        (event,) = (e for e in es if e["kind"] == "mantra_attack_interrupted")
        self.assertEqual((event["frame"], event["control_until"]), (867, 883))
        self.assertFalse(
            [
                e
                for e in es
                if e["kind"] == "crossbow_release" and e["frame"] == 867 and e["source"] == event["target"]
            ]
        )

    def test_entry_and_late_resistance(self):
        q = substage()
        key = "w0-f1-a0-n0"
        q.update(
            ordinary_team=True,
            end_frame=1580,
            enemy_status_resistance=[dict(target=key, start_frame=0, end_frame=1580, remaining_ratio=0.5)],
        )
        for start, expected in ((0, [1435]), (1350, [1500]), (None, [])):
            with self.subTest(start=start):
                flags = (
                    []
                    if start is None
                    else [dict(target=key, start_frame=start, end_frame=1580, flag="STATUS_RESISTANCE")]
                )
                es = self.execute(dict(q, enemy_target_flags=flags))["events"]
                self.assertEqual(
                    [
                        e["frame"]
                        for e in es
                        if e["kind"] == "palsy_stack_grant" and e["source"] == "mantra_t_2"
                    ][:3],
                    [1285, 1346, 1407],
                )
                self.assertEqual(
                    [e["frame"] for e in es if e["kind"] == "palsy_stack_decay" and e["target"] == key],
                    expected,
                )

    def test_s2_dying_locks_and_late_bounces_match_fixed_executor(self):
        q = substage()
        q["clock"]["fragment_start_frame"] = 700
        q["actions"][1]["frame"] = 1080
        q["end_frame"] = 1945
        fixed = self.execute(q)["events"]
        es = self.execute(dict(q, ordinary_team=True))["events"]
        old = {
            "ordinary_impact",
            "primary_impact",
            "bounce_impact",
            "locked_target_dead_at_release",
            "skill_mode_end",
        }
        team = {
            "mantra_attack_hit",
            "mantra_primary_hit",
            "mantra_bounce_hit",
            "locked_target_dead_at_release",
            "mantra_mode_end",
        }

        def rows(events, kinds):
            return [
                (e["frame"], e.get("target"), e.get("hp_after_q32")) for e in events if e["kind"] in kinds
            ]

        self.assertEqual(rows(es, team), rows(fixed, old))
        self.assertEqual(
            [e["frame"] for e in es if e["kind"] in team and e["frame"] > 1840], [1841, 1845, 1849, 1906]
        )

    def test_shared_field_caps_grants_and_attributes_overflow(self):
        def durable_wave(*args, **kwargs):
            prepared = prepare_continuous_ranged(*args, **kwargs)
            for receiver in prepared[-1].stats.values():
                receiver["hp"] = 20000
            return prepared

        q = substage()
        q["squad"][0]["skill"] = 3
        q.update(
            ordinary_team=True,
            battle_random_seed=17,
            ally_skill_starts=[
                dict(frame=f, row=2, col=3, operator_id=f"ally{n}")
                for n, f in enumerate((1320, 1330, 1340, 1350), 1)
            ],
        )
        with patch("arkengine.ranged_operator_battle.prepare_continuous_ranged", side_effect=durable_wave):
            es = self.execute(q)["events"]
        self.assertEqual([e["frame"] for e in es if e["kind"] == "mantra_palsy_grant"], [1320, 1330, 1340])
        hits = [
            (e["frame"], e["target"], e["operator_id"])
            for e in es
            if e.get("source") == "mantra_s_3_overflow" and e["frame"] <= 1340
        ]
        self.assertEqual(
            hits,
            [(1323, "w0-f1-a0-n0", MANTRA), (1333, "w0-f0-a0-n0", MANTRA), (1340, "w0-f0-a0-n1", MANTRA)],
        )
        self.assertEqual(sum(e["frame"] == 1387 and e["kind"] == "mantra_overflow_release" for e in es), 2)
