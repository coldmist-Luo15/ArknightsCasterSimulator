"""Compare live mana, forced chant stops, healing and both familiar modes with ordinary inputs."""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from arkengine.action_timeline import resolved_actions
from arkengine.caster_stage import run_caster_stage
from tools.axis_chant import MARCIL, familiar_threshold, live_windows, upgrade_options
from tools.axis_native import NativeMap
from tools.axis_probe import stage_request
from tools.placement_prior import load_profile, load_tables

MOD = "uniequip_002_marcil"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples/S3-6-marcil-s3.json"


def example():
    return json.loads(EXAMPLE.read_bytes())


def command(frame, kind="skill", signal="sp_ready"):
    return dict(
        kind=kind,
        operator_id=MARCIL,
        frame=frame,
        phase="after_tick",
        when=dict(start=frame, delay=0, all=[dict(type=signal, actor=MARCIL)]),
    )


def active(end, *orders):
    q = example()
    return dict(
        q, scene_model="caster_combat", end_frame=end, actions=[q["actions"][0], command(1130), *orders]
    )


def log(r, name):
    return [e for e in r["events"] if e["kind"] == name]


class MarcilleSquadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = load_tables("V079")

    def simulate(self, q):
        return run_caster_stage(self.t, q)

    def test_early_repress_matches_the_fixed_receivers(self):
        expected = self.simulate(example())["hits"]
        q = active(1376, command(1360, "chant_stop", "additional_chant"))
        r = self.simulate(q)
        actual = [
            dict(frame=e["frame"], id=e["target"], damage_q32=e["damage_q32"], hp_after_q32=e["hp_after_q32"])
            for e in log(r, "marcil_blast")
        ]
        self.assertEqual(len(expected), 5)
        self.assertEqual(actual, expected)
        actions = resolved_actions(q["actions"], r["axis_decisions"], r["through_frame"])
        self.assertEqual(
            NativeMap._receipts(actions, r["events"], r["through_frame"]),
            {0: "已执行", 1: "已执行", 2: "已执行"},
        )

    def test_invalid_stop_does_not_cancel_the_subsequent_gate(self):
        r = self.simulate(
            active(
                1321, command(1200, "chant_stop", "deployed"), command(1210, "chant_stop", "additional_chant")
            )
        )
        self.assertEqual(log(r, "chant_stop_rejected")[0]["frame"], 1200)
        self.assertEqual(log(r, "additional_chant_stopped")[0]["frame"], 1281)
        self.assertEqual([e["frame"] for e in log(r, "mana_spent")], [1292])
        self.assertEqual([e["frame"] for e in log(r, "marcil_blast")], [1294])

    def test_full_chant_pays_once_per_blast_and_saves_at_actual_exit_phase(self):
        r = self.simulate(active(1771))
        self.assertEqual([e["mana"] for e in log(r, "mana_spent")], list(range(72, -1, -8)))
        self.assertEqual(
            [e["frame"] for e in log(r, "mana_spent")],
            [1592, 1606, 1619, 1633, 1646, 1660, 1673, 1687, 1700, 1714],
        )
        for phase, mana in (("input", 80), ("after_tick", 72)):
            r = self.simulate(
                active(1608, dict(kind="withdraw", operator_id=MARCIL, phase=phase, frame=1592))
            )
            self.assertEqual(log(r, "marcil_return")[0]["mana"], mana)
            self.assertFalse(log(r, "marcil_blast"))

    def test_ordinary_first_manual_waits_for_birth_and_pays_once_per_group_or_heal(self):
        q = stage_request([("marcil", 1, True, (7, 11, "DOWN"), MOD)], 1470)
        r = self.simulate(q)
        self.assertEqual([e["frame"] for e in log(r, "skill_pressed")], [453])
        self.assertEqual(len([e for e in log(r, "marcil_skill_hit") if e["frame"] == 872]), 2)
        self.assertEqual(len([e for e in log(r, "mana_spent") if e["frame"] == 872]), 1)
        (heal,) = log(r, "skill_heal")
        self.assertEqual((heal["frame"], heal["target"], heal["heal_q32"]), (1453, MARCIL, 3135326142080))
        self.assertIn((1453, "Heal"), [(e["frame"], e["ability"]) for e in log(r, "mana_spent")])

    def test_automatic_second_summon_only_if_first_is_discardable_and_funded(self):
        q = stage_request([("marcil", 2, False, (7, 11, "DOWN"), MOD)], 1420)
        pick = q["squad"][0]
        self.assertEqual(familiar_threshold(tuple(sorted(pick.items()))), 599)
        name, variant, _ = next(upgrade_options(q, dict(until=1516)))
        self.assertEqual(name, "familiar_0")
        r = self.simulate(variant)
        self.assertEqual(
            [(e["frame"], e["upgraded"], e["mana"]) for e in log(r, "marcil_familiar")],
            [(960, False, 35), (1291, True, 0)],
        )
        self.assertEqual(log(r, "familiar_stun")[0]["frame"], 1311)
        self.assertTrue(log(r, "familiar_slow"))
        self.assertFalse(log(r, "skill_rejected"))
        variant["actions"][0]["when"]["start"] -= 1
        r = self.simulate(variant)
        self.assertEqual([e["mana"] for e in log(r, "marcil_familiar")], [34])
        self.assertFalse(log(r, "skill_button"))
        self.assertFalse(log(r, "familiar_stun"))

    def test_short_chant_is_planned_when_ten_blasts_would_miss_deadline(self):
        pick = example()["squad"][0]
        cell = (3, 3)
        station = SimpleNamespace(
            site=SimpleNamespace(active={cell}, direction="DOWN", card=load_profile(self.t, pick)),
            pick=pick,
            uid=MARCIL,
        )
        target = SimpleNamespace(
            key="a", name="目标", total_hp=9999, res=0, weight=1, due=1300, path=[(cell, 1210, 1299)]
        )
        plan = live_windows(station, 661, [target], until=1230)
        self.assertEqual([r["action"]["kind"] for r in plan], ["skill", "chant_stop"])
        self.assertEqual(plan[0]["effect_est"], 1210)
        self.assertEqual(plan[1]["action"]["when"]["all"][0]["type"], "additional_chant")
