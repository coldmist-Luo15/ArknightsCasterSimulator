"""夕从正式部署指令到召唤、技能、阻挡和离场。"""

import unittest

from arkengine.area_caster_skills import DUSK
from arkengine.caster_stage import run_caster_stage
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables

from .axis_native import NativeMap
from .axis_probe import stage_request


def case(slot=3, pos=(7, 11, "DOWN"), end=1250, module="003"):
    return stage_request([("dusk", slot, slot > 1, pos, f"uniequip_{module}_dusk")], end)


def events(report, kind):
    return [a for a in report["events"] if a["kind"] == kind]


class DuskTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def replay(self, q):
        return run_caster_stage(self.tables, q)

    def test_one_landing_no_retry_sp_and_refresh(self):
        report = self.replay(case())
        (t,) = events(report, "servant_spawn")
        self.assertEqual(
            (t["position"], t["frame"], t["capacity"], t["hp_q32"], t["defense_q32"]),
            ((5, 11), 484, 2, 2397 * ONE, 327 * ONE),
        )
        self.assertEqual(events(report, "dusk_first_summon")[0]["requested"], 2)
        self.assertEqual(events(report, "register_block")[0]["frame"], 485)
        self.assertEqual(events(report, "freeling_hit")[0]["frame"], 541)
        self.assertEqual(events(report, "freeling_hit")[0]["attack_q32"], 423 * ONE)
        grants = events(report, "freeling_sp")
        self.assertEqual([e["credited"] for e in grants[:12]], [1] * 11 + [0])
        self.assertEqual(events(report, "cast_commit")[0]["frame"], 993)
        (refreshed,) = events(report, "freeling_refresh")
        self.assertEqual(
            (refreshed["servant"], refreshed["frame"], refreshed["expiry"]), (t["servant"], 1146, 1896)
        )
        self.assertGreater(refreshed["heal_q32"], 0)

    def test_loss_of_block_and_sp_changes_real_cast(self):
        for manual in (True, False):
            q = case(end=1450)
            q["actions"].append(
                dict(
                    frame=500,
                    kind="servant_withdraw" if manual else "withdraw",
                    operator_id=DUSK,
                    row=5,
                    col=11,
                )
            )
            r = self.replay(q)
            self.assertEqual(events(r, "servant_leave")[0]["reason"], "manual" if manual else "host_left")
            self.assertEqual(events(r, "release_block")[0]["frame"], 500)
            self.assertFalse(events(r, "freeling_sp"))
            self.assertEqual([e["frame"] for e in events(r, "cast_commit")], [1323] if manual else [])

    def test_first_attack_respects_direction_before_damage(self):
        for col, direction, second in [(4, "RIGHT", (3, 5)), (5, "UP", (4, 4)), (6, "LEFT", (3, 3))]:
            with self.subTest(direction=direction):
                r = self.replay(case(1, (2, col, direction), end=850))
                self.assertEqual(
                    [(e["frame"], e["position"]) for e in events(r, "servant_spawn")],
                    [(844, (3, 4)), (844, second)],
                )
                self.assertLess(
                    r["events"].index(events(r, "servant_spawn")[1]),
                    r["events"].index(events(r, "dusk_s1_hit")[0]),
                )

    def test_kill_credit_includes_token_and_owner(self):
        report = self.replay(case(1, (3, 2, "RIGHT"), end=1200))
        self.assertEqual([e["stacks"] for e in events(report, "dusk_stack")], [1, 2])
        self.assertEqual(
            events(report, "dusk_stack")[-1]["source"], events(report, "servant_spawn")[0]["servant"]
        )
        self.assertEqual([e["skill"] for e in events(report, "dusk_attack")[:3]], [1, 0, 1])

    def test_range_cast_and_per_target_half_hp(self):
        r = self.replay(case(2, end=850))
        first = [e for e in events(r, "dusk_s2_hit") if e["frame"] == 709]
        self.assertEqual(sorted(round(e["output_ratio_q32"] / ONE, 1) for e in first), [1, 1.3])
        q = case(2, end=1100)
        for a, f in zip(q["actions"], (430, 870)):
            a.pop("when")
            a["frame"] = f
        fixed = self.replay(q)
        self.assertEqual(events(fixed, "cast_commit")[0]["frame"], 870)
        self.assertTrue(events(fixed, "dusk_s2_hit"))
        self.assertEqual(
            NativeMap._receipts(list(enumerate(q["actions"])), fixed["events"], 1100),
            {0: "已执行", 1: "已执行"},
        )
