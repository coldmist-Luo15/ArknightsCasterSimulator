"""和弦 S1 施法前重选、储能跨态和命中时阻挡。"""

import unittest

from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables
from tools.axis_probe import manual_evidence
from tools.test_passenger_carnelian_harmonie import HARMONIE, stage_request


def scenario(n, start, *, leave=1672, cond=True):
    q = stage_request(HARMONIE, n, "X")
    q.update(scene_model="caster_combat", battle_random_seed=17, end_frame=2320)
    a = q["actions"][1]
    a["frame"] = start
    if cond:
        a["when"] = dict(start=start, delay=0, all=[dict(type="sp_ready", actor=HARMONIE)])
    q["actions"][-1]["frame"] = leave
    q["actions"].sort(key=lambda a: a["frame"])
    return q


def relevant(r):
    kinds = {
        "water_damage",
        "water_enter",
        "water_exit",
        "register_block",
        "charge_start",
        "stored",
        "attack_start",
        "cast_commit",
        "projectile_hit",
        "restore_default_mode",
        "dance_mode_start",
        "water_mode_start",
        "projectile_release",
        "released_enemy_resume_move",
        "select_and_release",
    }
    return [{k: v for k, v in e.items() if k != "operator_id"} for e in r["events"] if e["kind"] in kinds]


def events(r, kind):
    return [e for e in r["events"] if e["kind"] == kind]


class HarmonieTeamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = PinnedTables()

    def test_matching_independent_and_ordinary_clocks(self):
        for n, at in ((1, 1608), (2, 1350)):
            with self.subTest(slot=n):
                x, y = [run_caster_stage(self.t, scenario(n, at, cond=c)) for c in (False, True)]
                self.assertEqual(relevant(x), relevant(y))
                self.assertEqual(x["remaining_hp_q32"], y["remaining_hp_q32"])
                self.assertTrue(manual_evidence(HARMONIE, n, y["events"], at))
                if n == 2:
                    self.assertEqual(events(y, "register_block")[0]["frame"], 1621)
                    self.assertEqual(len(events(y, "water_damage")), 43)
                    self.assertEqual(events(y, "restore_default_mode")[0]["frame"], 2250)

    def test_reselect_at_spell_then_read_block_at_each_impact(self):
        for leave, blocked, value in ((1672, True, 938.75), (1635, False, 751)):
            r = run_caster_stage(self.t, scenario(1, 1608, leave=leave))
            volley = events(r, "select_and_release")
            self.assertEqual([(v["frame"], v["stored"]) for v in volley[:2]], [(1634, 4), (1688, 2)])
            self.assertTrue(any(e["frame"] == 1676 for e in events(r, "charge_start")))
            shots = [e for e in events(r, "projectile_release") if e["frame"] == 1634]
            self.assertEqual(len(shots), 5)
            self.assertTrue(all(e["blocked"] for e in shots))
            for e, packet in zip(events(r, "projectile_hit")[:2], ("primary", "stored"), strict=True):
                self.assertEqual((e["frame"], e["packet"], e["blocked"]), (1639, packet, blocked))
                self.assertAlmostEqual(e["damage_q32"] / ONE, value, places=4)
            self.assertFalse(events(r, "water_damage"))

    def test_scaling_of_inflight_packets_across_expiry(self):
        r = run_caster_stage(self.t, scenario(1, 1485))
        end = events(r, "restore_default_mode")[0]
        self.assertEqual((end["frame"], end["retained_projectiles"]), (1635, 5))
        late = [e for e in events(r, "projectile_hit") if e["frame"] == 1639]
        self.assertEqual({e["packet"] for e in late}, {"primary", "stored"})
        for e in late:
            self.assertTrue(e["skill_attack"])
            self.assertAlmostEqual(e["damage_q32"] / ONE, 938.75, places=4)

    def test_caster_leaves_while_fang_still_blocks(self):
        for cond in (False, True):
            q = scenario(1, 1608, cond=cond)
            q["actions"].insert(-1, dict(frame=1635, kind="withdraw", operator_id=HARMONIE))
            r = run_caster_stage(self.t, q)
            late = [e for e in events(r, "projectile_hit") if e["frame"] == 1639]
            self.assertEqual({e["packet"] for e in late}, {"primary", "stored"})
            for e in late:
                self.assertTrue(e["blocked"] and e["skill_attack"])
                self.assertAlmostEqual(e["damage_q32"] / ONE, 751, places=4)

    def test_normals_after_an_empty_cast_are_not_skill_damage(self):
        r = run_caster_stage(self.t, scenario(1, 1350))
        self.assertTrue(events(r, "projectile_hit"))
        self.assertFalse(manual_evidence(HARMONIE, 1, r["events"], 1350))
