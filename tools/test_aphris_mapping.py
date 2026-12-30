"""V079 automatic mapping needs a live stock and the DECK/OBJECTS order."""

import unittest
from pathlib import Path

from arkengine.area_caster_skills import APHRIS
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from tools.axis_draft import draft
from tools.axis_probe import stage_request
from tools.eval_seeds import read_json
from tools.placement_prior import load_tables

Y = "uniequip_002_aphris"
STAGE = "act28side_ex08"


def prepare(age):
    q = stage_request([("aphris", 1, False, (7, 11, "DOWN"), Y)], 2135)
    q["actions"][0]["when"]["start"] = 534
    q["actions"].append(
        dict(
            kind="relay_deploy",
            operator_id=APHRIS,
            frame=540,
            relay="one",
            row=5,
            col=11,
            direction="LEFT",
            when=dict(
                start=0,
                delay=1,
                all=[dict(type="deployed_frames", actor=APHRIS, value=age - 1), dict(type="dp", value=3)],
            ),
        )
    )
    return q


class MappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = load_tables("V079")

    def simulate(self, q):
        return run_caster_stage(self.t, q)["events"]

    def test_timeout_precedes_activation_but_next_frame_lifetime_is_cancelled(self):
        for age, atk, tag in [(5, 2891.15, "relay_withdraw"), (6, 3273, "relay_sustained")]:
            es = self.simulate(prepare(age))

            def at(k):
                return [e["frame"] for e in es if e["kind"] == k]

            self.assertEqual(at("aphris_auto_begin"), [1586])
            self.assertEqual(at("aphris_auto_commit"), [1590])
            self.assertEqual(at("aphris_mapping"), [1591])
            self.assertEqual(at("relay_deploy"), [535 + age])
            self.assertEqual(at(tag), [1591])
            self.assertFalse(at("relay_capacity") or at("relay_reset_redeploy"))
            hits = [
                e["attack_q32"] / ONE for e in es if e["frame"] > 1592 and e["kind"] == "ordinary_beam_impact"
            ]
            self.assertTrue(hits)
            self.assertAlmostEqual(hits[-1], atk, places=3)

    def test_new_token_after_manual_recall_still_waits_for_its_card(self):
        q = prepare(6)
        a = q["actions"][1]
        q["actions"] += [
            dict(kind="relay_withdraw", frame=1350, operator_id=APHRIS, relay="one"),
            dict(a, frame=1951, relay="recast", when=dict(a["when"], start=1950)),
        ]
        es = self.simulate(q)
        placed = [e for e in es if e["kind"] == "relay_deploy"]
        self.assertEqual([e["frame"] for e in es if e["kind"] == "relay_ready"], [1951])
        self.assertEqual([(e["frame"], e["expires_frame"]) for e in placed], [(541, 1592), (1951, None)])
        self.assertFalse(any("rejected" in e["kind"] for e in es))

    def test_relay_only_direction_survives_candidate_generation_and_reaches_first_wave(self):
        pick = dict(operator_id=APHRIS, skill=1, module=Y, row=6, col=7, direction="UP")
        (plan,) = draft(STAGE, pool=[pick], max_operators=1, limit=1)["plans"]
        q = plan["request"]
        deploy, relay = q["actions"]
        self.assertEqual((relay["row"], relay["col"], relay["direction"]), (7, 7, "RIGHT"))
        self.assertIn(dict(type="deployed_frames", actor=APHRIS, value=5), relay["when"]["all"])
        q = dict(q, end_frame=830, battle_random_seed=362682414, map_random_seed=1301131435)
        es = self.simulate(q)
        self.assertEqual(
            [(e["frame"], e["target"]) for e in es if e["kind"] == "ordinary_beam_impact"],
            [(599, "w0-f0-a1-n0")],
        )
        self.assertEqual(
            [(e["frame"], e["cause"]) for e in es if e["kind"] == "relay_withdraw"], [(759, "host_removed")]
        )
        self.assertFalse(
            any(e["kind"] == "ordinary_beam_impact" for e in self.simulate(dict(q, actions=[deploy])))
        )

    def test_ordinary_installed_data_includes_the_sampling_recipient_attack(self):
        example = read_json(Path(__file__).resolve().parents[1] / "examples/aphris-sampling-ally.json")
        card = resolve_caster_loadout(self.t, APHRIS, 3, Y)
        result = execute_caster_event(self.t, card, example["events"][0])
        self.assertEqual(
            [
                (e["frame"], e["fixed_res_penetration"], e["damage_q32"])
                for e in result["events"]
                if e["kind"] == "ally_arts_impact"
            ],
            [(57, 13, 1008844845608), (95, 0, 850833002320)],
        )
