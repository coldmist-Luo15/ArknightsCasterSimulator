"""Qanipalaat through the ordinary request and the V079 S3-6 reference timeline."""

import unittest
from unittest.mock import patch

from arkengine.caster_stage import run_caster_stage
from arkengine.damage import ordinary_arts_hit
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from arkengine.ranged_operator_battle import prepare_continuous_ranged

OWNER = "char_466_qanik"


def qa_replay(conditional=True, when=1370, end=1799, module="Y", more=None):
    q = dict(
        scene_model="caster_combat",
        stage_id="sub_03-3-1",
        squad=[dict(operator="雪绒", skill=2, module=module)],
        actions=[
            dict(operator_id=OWNER, frame=670, row=6, col=3, direction="DOWN"),
            dict(kind="skill", operator_id=OWNER, frame=when, phase="after_tick"),
        ],
        clock=dict(
            fragment_start_frame=490, cost_input_order="cost_before_input", spawn_schedule="native_wave"
        ),
        movement=dict(first_born_tick_delay_frames=1),
        end_frame=end,
    )
    if conditional:
        q["actions"][1].update(
            frame=51, when=dict(start=when, delay=0, all=[dict(type="sp_ready", actor=OWNER)])
        )
    if more:
        more(q)
    return run_caster_stage(PinnedTables(), q)


def qmass(mass=4, level="NORMAL", immune=False, **kw):
    def tweak(*a, **kwargs):
        result = prepare_continuous_ranged(*a, **kwargs)
        for key in ("w0-f1-a0-n0", "w0-f1-a0-n1"):
            result[-1].stats[key].update(mass_level=mass, hp=50000, level=level, levitate_immune=immune)
        return result

    with patch("arkengine.ranged_operator_battle.prepare_continuous_ranged", tweak):
        return qa_replay(**kw)


def with_heyak(q):
    u = "char_4027_heyak"
    q["squad"].append(dict(operator_id=u, skill=2, module=None))
    q["actions"].insert(1, dict(kind="deploy", operator_id=u, frame=1290, row=5, col=3, direction="DOWN"))


def matching(r, kind):
    return [e for e in r["events"] if e["kind"] == kind]


class QanikTeamTest(unittest.TestCase):
    def test_ready_button_waits_for_ground_then_matches_existing_shot_for_shot(self):
        fixed = qa_replay(False, end=1650)
        live = qa_replay(when=1200, end=1650)
        self.assertEqual(live["axis_decisions"][0]["frame"], 1370)
        self.assertFalse(matching(live, "skill_rejected"))
        kinds = (
            "attack_start",
            "cast_commit",
            "lasso_hit",
            "link_arts",
            "landing_arts",
            "projectile_hit",
            "link_stopped",
            "first_unblocked_recovery_tick",
        )

        def signature(r):
            return [
                (e["kind"], e["frame"], e.get("target"), e.get("damage_q32"))
                for e in r["events"]
                if e["kind"] in kinds
            ]

        self.assertEqual(signature(fixed), signature(live))
        self.assertEqual([e["frame"] for e in matching(live, "first_unblocked_recovery_tick")], [1427])

    def test_heavy_lands_while_weak_and_immune_keeps_damage(self):
        for mass, landing in ((3, 1583), (4, 1478)):
            result = qmass(mass, end=1595)
            self.assertEqual(matching(result, "lasso_hit")[0]["frame"], 1372)
            self.assertEqual(matching(result, "qanik_fragility_applied")[0]["frame"], 1381)
            blasts = matching(result, "landing_arts")
            self.assertEqual([e["frame"] for e in blasts], [landing] * 3)
            self.assertEqual([e["air_fragile"] for e in blasts], [True, False, False])
            self.assertEqual(matching(result, "qanik_fragility_removed")[0]["frame"], landing + 1)
            self.assertEqual(matching(result, "first_unblocked_recovery_tick")[0]["frame"], 1592)
        immune = qmass(immune=True, end=1595)
        self.assertFalse(matching(immune, "lasso_hit")[0]["levitate_applied"])
        self.assertFalse(matching(immune, "landing_arts"))
        self.assertEqual(len(matching(immune, "link_arts")), 14)

    def test_ally_uses_airborne_and_receiver_weakness(self):
        for module, bonus in ((None, 1.22), ("Y", 1.30)):
            r = qmass(more=with_heyak, end=1510, module=module)
            first, second, third = matching(r, "ordinary_hit")
            self.assertEqual((first["frame"], first["target"]), (1389, "w0-f1-a0-n0"))
            for e in (first, second):
                self.assertTrue(e["airborne"])
                self.assertAlmostEqual(e["damage_q32"] / e["attack_q32"], bonus, places=6)
            self.assertFalse(third["airborne"])
            expected = ordinary_arts_hit(attack_raw=third["attack_q32"], resistance_raw=0, hp_raw=50000 * ONE)
            self.assertEqual(third["damage_q32"], expected.damage_raw)

    def test_pre_cast_bolt_survives_and_hits_elite_without_gaining_sp_during_cast(self):
        before = qmass(level="ELITE", when=1390, end=1410)
        self.assertTrue(matching(before, "ordinary_windup_interrupted"))
        self.assertFalse(matching(before, "projectile_hit"))
        r = qmass(level="ELITE", when=1396, end=1660)
        head, tail = matching(r, "projectile_hit")
        self.assertEqual((head["frame"], head["target_airborne"], head["module_sp"]), (1400, True, 0))
        self.assertEqual(tail["module_sp"], 1)
