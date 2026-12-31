"""A declared loadout is not an input, an accepted input is not proof of damage."""

import unittest

from arkengine.caster_start import trace_manual_inputs
from tools.axis_probe import automatic_evidence, jobs, manual_evidence, probe, summary


def job(name, slot, mode):
    return next(j for j in jobs((mode,), [name]) if j["skill"] == slot)


class ProbeChecks(unittest.TestCase):
    def test_manual_requires_the_correct_owner_mode_and_positive_damage(self):
        uid = "char_297_hamoni"
        real = dict(kind="projectile_hit", operator_id=uid, frame=61, damage_q32=1, skill_attack=True)
        bad = [
            dict(real, operator_id="other"),
            dict(real, frame=48),
            dict(real, skill_attack=False),
            dict(real, damage_q32=0),
        ]
        self.assertIsNone(manual_evidence(uid, 1, bad, 50))
        self.assertIsNone(manual_evidence(uid, 2, [real], 50))
        self.assertEqual(manual_evidence(uid, 1, [*bad, real], 50)["frame"], 61)

    def test_auto_requires_matching_activation_and_owner(self):
        uid = "char_134_ifrit"
        self.assertIsNone(automatic_evidence(uid, 2, [dict(kind="ordinary_attack", frame=52)]))
        self.assertIsNone(
            automatic_evidence(uid, 2, [dict(kind="attack_hit", frame=52, operator_id="someone")])
        )
        self.assertEqual(
            automatic_evidence(uid, 2, [dict(kind="attack_hit", frame=53, operator_id=uid)]),
            dict(kind="attack_hit", frame=53),
        )

    def test_windup_is_distinct_and_peel_gets_credit(self):
        self.assertFalse(trace_manual_inputs.get())
        row = probe(job("cerber", 2, "solo"), debug=True)
        self.assertFalse(trace_manual_inputs.get())
        self.assertTrue(row["ok"], row["issues"])
        skill = next(
            e for e in row["events"] if e.get("trigger") == "MANUAL" and e["kind"] == "trigger_delivery"
        )
        self.assertEqual(row["pressed"], skill["frame"])
        self.assertGreater(skill["cast_frame"], row["pressed"])
        self.assertTrue(row["hit_from_press"])
        shots = [e for e in row["events"] if e["kind"] == "impact" and "peel" in e]
        self.assertTrue(shots)
        self.assertEqual(row["hits"], sum(e["damage_q32"] > 0 for e in shots))
        for event in shots:
            self.assertEqual(
                event["damage_q32"], sum(v["damage_q32"] for v in (event["peel"], event["main"]) if v)
            )

    def test_unmodded_auto_survival_keeps_the_loss_and_the_real_module(self):
        auto = next(j for j in jobs(("team",), ["gdglow"], unmodded=True) if j["skill"] == 2)
        result = probe(auto)
        self.assertTrue(result["ok"], result["issues"])
        (first,) = result["earlier_attempts"]
        self.assertEqual(first["stop"], "stage_defeat")
        self.assertIsNone(first["owner_defeated"])
        self.assertEqual(first["issues"], ["自动技能未确认"])
        self.assertEqual(first["request"]["squad"], result["request"]["squad"])
        self.assertIsNone(result["request"]["squad"][0]["module"])
        self.assertTrue(result["events_by_kind"]["gg_auto_skill_start"])

    def test_unmodded_mapping_keeps_the_deployed_relay(self):
        auto = next(j for j in jobs(("solo",), ["aphris"], unmodded=True) if j["skill"] == 1)
        result = probe(auto)
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(result["events_by_kind"]["relay_sustained"], 1)

    def test_move_preserves_first_failed_team(self):
        result = probe(job("nights", 2, "team"))
        self.assertTrue(result["ok"], result["issues"])
        (first,) = result["earlier_attempts"]
        self.assertFalse(first["ok"])
        self.assertEqual(first["request"]["actions"][0], result["request"]["actions"][0])
        self.assertEqual(first["issues"], ["全员命中未确认"])
        self.assertTrue(all(p["positive_hits"] > 0 for p in result["actors"]))
        self.assertEqual(summary([result])["team"]["after_move"], 1)

    def test_relay_and_button_are_separate_receipts(self):
        result = probe(job("aphris", 3, "team"))
        self.assertTrue(result["ok"], result["issues"])
        self.assertEqual(len(result["receipts"]), 4)
        self.assertEqual(result["events_by_kind"]["relay_deploy"], 1)
        self.assertGreater(result["events_by_kind"]["relay_extra_impact"], 0)
