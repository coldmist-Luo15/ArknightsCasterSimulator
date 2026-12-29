"""真实同场。以 1-7 固定双随机检查每位队友和莫菲丝独立行动、共享敌人生命与时钟。"""

import unittest
from copy import deepcopy

from arkengine.caster_catalog import AMIYA as A
from arkengine.caster_catalog import HAZE as H
from arkengine.caster_catalog import IRIS as I
from arkengine.caster_catalog import MORPHEUS as M
from arkengine.caster_catalog import PURGATORY as P
from arkengine.caster_prefabs import caster_prefab_evidence
from arkengine.iris_haze_stage import component, iris_wake_radius
from arkengine.morphs_dreams import nightmare_burst_profile
from arkengine.v080_tables import V080Tables

from .axis_compare import clean
from .axis_review import ReplayRunner

CARDS = {
    M: (90, 2, "morphs"),
    I: (80, 2, "iris"),
    H: (70, 2, "nights"),
    A: (80, 3, "amiya"),
    P: (80, 1, "lava2"),
}


def deploy(uid, frame, row, col, direction):
    return dict(kind="deploy", operator_id=uid, frame=frame, row=row, col=col, direction=direction)


def cast(uid, frame):
    return dict(
        kind="skill",
        operator_id=uid,
        frame=frame,
        when=dict(start=frame, delay=0, all=[dict(type="sp_ready", actor=uid)]),
    )


def common(other, second):
    return [deploy(M, 271, 5, 2, "DOWN"), deploy(other, second, 2, 1, "RIGHT")]


class TestMorpheusSquad(unittest.TestCase):
    def battle(self, actions, *, skill=3, end=None):
        squad = []
        for a in actions:
            if a["kind"] == "deploy":
                uid = a["operator_id"]
                level, slot, key = CARDS[uid]
                squad.append(
                    dict(
                        operator_id=uid,
                        elite=2,
                        level=level,
                        potential=6,
                        skill=skill if uid == M else slot,
                        skill_level=10,
                        module="uniequip_002_" + key,
                        module_level=3,
                    )
                )
        q = dict(stage_id="main_01-07", scene_model="caster_combat", squad=squad, actions=actions)
        if end:
            q["end_frame"] = end
        runner = ReplayRunner(q, [], digest=True)
        row = runner.run(1, (701270, 260117))
        report = runner.report
        self.assertFalse(report.get("support_only_allies"))
        self.assertEqual(row["model_version"], "V080")
        if end is None:
            self.assertTrue(clean(row), row.get("first_leak"))
            self.assertEqual(len(row["killed_at"]), 41)
            self.assertTrue(all(e.get("receipt") == "已执行" for e in row["axis_decisions"]))
            for p in squad:
                self.assertTrue(
                    any(
                        e.get("source") == p["operator_id"] and e.get("damage_q32", 0) > 0
                        for e in report["events"]
                    ),
                    p,
                )
        return report["events"]

    def test_simultaneous_buttons_have_distinct_owners(self):
        from .axis_native import NativeMap

        actions = common(H, 932) + [cast(M, 1800), cast(H, 1800)]
        events = self.battle(actions)
        starts = [e for e in events if e["kind"] == "morphs_skill_start"]
        self.assertEqual([(e["operator_id"], e["frame"]) for e in starts], [(M, 1800)])
        self.assertEqual(
            NativeMap._receipts([(2, actions[2]), (3, actions[3])], events, 1800),
            {2: "已执行", 3: "已执行"},
        )

    def test_joint_nightmare_wake_and_expiry(self):
        key = "w0-f5-a3-n0"
        for third in (False, True):
            with self.subTest(haze=third):
                actions = common(I, 932) + [cast(M, 3630), cast(I, 3720)]
                if third:
                    actions.append(deploy(H, 3820, 1, 3, "UP"))
                events = self.battle(actions, skill=2)
                target = [e for e in events if e.get("target") == key]
                (end,) = (e for e in target if e["kind"] == "nightmare_end")
                self.assertEqual(end["reason"], "damage_threshold" if third else "expired")
                at = 3902 if third else 3922
                self.assertEqual(
                    [
                        (e["kind"], e["frame"])
                        for e in target
                        if e["kind"]
                        in (
                            "iris_sleep",
                            "nightmare_start",
                            "iris_sleep_finished_by_nightmare",
                            "nightmare_end",
                            "iris_wake_burst",
                            "iris_wake_hit",
                            "nightmare_burst",
                        )
                    ],
                    [
                        ("iris_sleep", 3741),
                        ("nightmare_start", 3742),
                        ("iris_sleep_finished_by_nightmare", at),
                        ("nightmare_end", at),
                        ("iris_wake_burst", at),
                        ("iris_wake_hit", at),
                    ]
                    + ([("nightmare_burst", at + 1)] if third else []),
                )
                self.assertFalse(
                    any(e.get("target") == "w0-f5-a4-n2" and e["kind"] == "iris_wake_burst" for e in events)
                )

    def test_haze_first_kill_notifies_morpheus(self):
        events = self.battle([deploy(H, 211, 5, 2, "DOWN"), deploy(M, 782, 2, 1, "RIGHT"), cast(H, 2079)])
        on_frame = [e for e in events if e["frame"] == 1515 and e.get("target") == "w0-f2-a0-n0"]
        self.assertEqual(
            [
                e["kind"]
                for e in on_frame
                if e["kind"] in ("haze_res_down", "projectile_hit", "morphs_death_listener")
            ],
            ["haze_res_down", "projectile_hit", "morphs_death_listener"],
        )
        self.assertTrue(any(e.get("source") == H and e.get("hp_after_q32") == 0 for e in on_frame))

    def test_haze_pending_shot_survives_host_withdrawal(self):
        events = self.battle(
            [
                deploy(H, 211, 5, 2, "DOWN"),
                deploy(M, 782, 2, 1, "RIGHT"),
                dict(kind="withdraw", operator_id=M, frame=1022),
            ],
            end=1068,
        )
        self.assertTrue(any(e["kind"] == "withdraw" and e["frame"] == 1022 for e in events))
        self.assertTrue(
            any(e["kind"] == "projectile_release" and e["frame"] == 1027 and e["source"] == H for e in events)
        )
        self.assertTrue(
            any(e["kind"] == "projectile_hit" and e["frame"] > 1027 and e["source"] == H for e in events)
        )

    def test_chimera_end_keeps_host_active(self):
        events = self.battle(common(A, 812) + [cast(A, 1800)])
        (leave,) = (e for e in events if e["kind"] == "amiya_forced_withdraw")
        self.assertEqual((leave["frame"], leave["refunded_dp"], leave["redeploy_frame"]), (3033, 9, 5134))
        self.assertTrue(any(e["frame"] > 3033 and e.get("source") == M and e.get("damage_q32") for e in events))

    def test_purgatory_grant_at_cap(self):
        events = self.battle(common(P, 1232) + [cast(M, 2779), cast(P, 3025)])
        self.assertEqual(
            [(e["target"], e["requested"], e["granted"]) for e in events if e["kind"] == "purgatory_sp"],
            [(P, 40, 40), (M, 5, 0)],
        )

    def test_bound_wake_parameters(self):
        tables = V080Tables()
        ev = deepcopy(caster_prefab_evidence(tables, I, 2))
        attack = component(ev["skill"], "", "RangedAttack")
        self.assertAlmostEqual(iris_wake_radius(ev, attack), 0.8)
        component(ev["projectiles"]["projectile_chr_iris_s2"]["base"], "", "AttachToTarget")["_delayTime"] = 1
        with self.assertRaises(ValueError):
            iris_wake_radius(ev, attack)
        nodes = tables.read("battle/buff_template_data.json")
        delay, radius = nightmare_burst_profile(nodes)
        self.assertAlmostEqual(delay, 0.01)
        self.assertEqual(radius, 1)
        altered = dict(nodes, nightmare=deepcopy(nodes["nightmare"]))
        altered["nightmare"]["eventToActions"]["ON_TAKE_DAMAGE"].reverse()
        with self.assertRaises(ValueError):
            nightmare_burst_profile(altered)
