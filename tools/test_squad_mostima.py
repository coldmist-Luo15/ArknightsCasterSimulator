"""莫斯提马三个技能在普通混队和专项入口的时序对照。"""

import json
import unittest
from pathlib import Path

from arkengine.area_caster_skills import MOSTIMA
from arkengine.caster_stage import run_caster_stage
from tools.placement_prior import load_tables
from tools.test_axis_coverage import stage_request


def sample(stage="S5-2", slot=3):
    path = Path(__file__).resolve().parents[1] / "examples" / f"{stage}-mostima-s{slot}-y.json"
    q = json.loads(path.read_bytes())
    q.update(scene_model="caster_combat", ordinary_team=True)
    return q


def mostima(n, m):
    return "mostma", n, True, (7, 11, "DOWN"), f"uniequip_00{m}_mostma"


def run(q, version="V079"):
    return run_caster_stage(load_tables(version), q)["events"]


def aura_test(m=None, retreat=None, morpheus=False):
    # Hold first contact back so Lin's hit recovery and control don't obscure
    # the difference between the two auras at a fixed deployment time.
    member = ("morphs", 3, True, (3, 2, "UP"), None) if morpheus else ("lin", 3, True, (6, 9, "RIGHT"), None)
    q = stage_request([mostima(3, m), member] if m else [member], 2070)
    q["clock"]["fragment_start_frame"] = 3300
    q["actions"] = [a for a in q["actions"] if a["kind"] == "deploy" or a["operator_id"] != MOSTIMA]
    place = next(a for a in q["actions"] if a["kind"] == "deploy" and a["operator_id"] != MOSTIMA)
    place.pop("when")
    place["frame"] = 1510 if morpheus else 1400
    if retreat:
        q["actions"].append(dict(operator_id=MOSTIMA, frame=retreat, kind="withdraw"))
    q["actions"].sort(key=lambda a: a["frame"])
    es = run(q, "V080" if morpheus else "V079")
    (cast,) = (e for e in es if e["kind"] in ("morphs_skill_start", "skill_pressed"))
    return cast["frame"]


class SquadMostimaTests(unittest.TestCase):
    def test_natural_sp_changes_for_new_ally_and_after_withdrawal(self):
        self.assertEqual([aura_test(), aura_test(3), aura_test(3, 1550)], [2001, 1776, 1911])
        self.assertEqual(
            [aura_test(m, r, True) for m, r in ((None, None), (2, None), (3, None), (3, 1610))],
            [1720, 1660, 1642, 1664],
        )

    def test_y_conditions_and_damage_on_real_contacts(self):
        for n, t, kind in (
            (1, 744, "mostima_buff_hit"),
            (2, 851, "channel_hit"),
            (3, 1065, "mostima_key_hit"),
        ):
            with self.subTest(skill=n):
                q = stage_request([mostima(n, 2)], 1290)
                es = run(q)
                self.assertEqual([e["frame"] for e in es if e["kind"] == "skill_pressed"], [t])
                self.assertTrue(any(e.get("damage_q32", 0) > 0 and e["kind"] == kind for e in es))
                if n == 1:
                    # S1 leaves the swing already in progress intact.
                    self.assertEqual(next(e["frame"] for e in es if e["kind"] == kind), 747)
                if n == 2:
                    self.assertEqual(
                        [e["frame"] for e in es if e["kind"] == "mostima_pulse"], list(range(869, 1050, 30))
                    )
                if n == 3:
                    changes = {round(e["ratio_delta"], 2) for e in es if e["kind"] == "mostima_slow"}
                    self.assertTrue({-0.18, -0.33, -0.99} <= changes)

    def test_channel_interrupt_order(self):
        for kind, frame, phase, expected in (
            ("interrupt", 1401, "before_pulse", [1371]),
            ("interrupt", 1401, "after_pulse", [1371, 1401]),
            ("stunned", 1371, "owner_tick", []),
            ("disarm_on", 1370, "before_pulse", [1371, 1401]),
        ):
            with self.subTest(kind=kind, phase=phase):
                q = sample("S3-6", 2)
                q["owner_channel_events"] = [dict(kind=kind, frame=frame, phase=phase)]
                hits = [e for e in run(q) if e["kind"] == "channel_hit"]
                self.assertEqual([e["frame"] for e in hits], expected)
                if expected:
                    self.assertEqual(hits[-1]["hp_after_q32"], 0 if len(expected) == 2 else 325558770388)

    def test_normal_splash_after_channel(self):
        q = sample("S3-6", 2)
        q["clock"]["fragment_start_frame"] = 1000
        q["end_frame"] = 1910
        hits = [(e["frame"], e["target"]) for e in run(q) if e["kind"] == "mostima_ordinary_hit"]
        self.assertEqual(hits, [(1904, "w0-f1-a0-n0"), (1904, "w0-f1-a0-n1")])

    def test_push_respects_level_multiplier_and_targetability(self):
        for use_team in (False, True):
            q = dict(sample(), ordinary_team=use_team)
            es = run(q)
            self.assertEqual(
                [e["frame"] for e in es if e["kind"] in ("mostima_key_hit", "skill_hit")],
                [1567, 1650, 1733, 1816],
            )
            self.assertEqual([e["frame"] for e in es if e["kind"] == "push"], [1567, 1733])
        key = "w0-f0-a0-n0"
        es = run(dict(sample(), enemy_target_free=[dict(id=key, start_frame=1512, end_frame=1567)]))
        self.assertEqual(
            [e["frame"] for e in es if e["kind"] == "mostima_key_hit" and e["target"] == key], [1591, 1674]
        )
        self.assertTrue(
            any(
                e["kind"] == "mostima_slow" and e["target"] == key and e["frame"] < 1567 and e["inside"]
                for e in es
            )
        )

    def test_end_of_expanded_range_precedes_unblocked_recovery(self):
        for first, end, last, hp in (
            (1950, 2260, 2253, 0),
            (2000, 2300, 2274, 0),
            (2100, 2480, 2479, 150324159200),
        ):
            q = sample()
            q["clock"]["fragment_start_frame"] = first
            q["end_frame"] = end
            es = run(q)
            self.assertEqual([e["frame"] for e in es if e["kind"] == "mostima_key_ended"], [2164])
            hits = [e for e in es if e["kind"] == "mostima_ordinary_hit" and e["target"] == "w0-f0-a0-n0"]
            self.assertEqual((hits[-1]["frame"], hits[-1]["hp_after_q32"]), (last, hp))
