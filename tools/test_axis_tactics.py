"""验证只在已经发生过的失守局上推导条件替换。"""

import unittest
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch as mock_patch

from .axis_tactics import (
    _casting,
    _cycle_gap,
    cycle_options,
    exchange,
    idle_skill_options,
    lock_options,
    retry_windows,
    tour_options,
)

M = "char_4152_morphs"


def skill(frame):
    return dict(
        kind="skill",
        frame=frame,
        operator_id=M,
        when=dict(
            start=0,
            delay=0,
            all=[dict(type="sp_ready", actor=M), dict(type="enemy_at", target="w0-f0-a1-n0", row=0, col=1)],
        ),
    )


def case():
    request = dict(
        actions=[
            dict(kind="deploy", operator_id=M, frame=1),
            skill(361),
            skill(2494),
            skill(4710),
            skill(6800),
        ]
    )
    leak = dict(frame=6742, instance="w0-f0-a2-n0")
    row = dict(
        outcome="loss",
        scope_status="observed",
        through_frame=6872,
        first_leak=leak,
        leaks=[leak],
        axis_decisions=[
            dict(index=0, frame=1),
            dict(index=1, frame=362),
            dict(index=2, status="waiting"),
            dict(index=3, frame=6225),
            dict(index=4, status="waiting"),
        ],
    )
    return dict(request=request, runs=[row])


class SkillReachTests(unittest.TestCase):
    def test_global_uses_observed_enemy_outside_the_base_range(self):
        for slot in (2, 3):
            with self.subTest(slot=slot):
                uid = "char_1038_whitw2"
                action = dict(kind="deploy", frame=301, operator_id=uid, direction="DOWN")
                button = skill(2611)
                button["operator_id"] = button["when"]["all"][0]["actor"] = uid
                q = dict(actions=[action, button])
                row = dict(axis_decisions=[dict(index=0, frame=301), dict(index=1, status="waiting")])
                board = SimpleNamespace(names={uid: "荒芜拉普兰德"})
                card = dict(operator_id=uid, skill=slot, skill_row=dict(skillType="MANUAL"))
                with mock_patch("tools.axis_tactics.Roster") as roster:
                    roster.return_value.loadout.return_value = card
                    opts = list(
                        _casting(
                            q,
                            board,
                            dict(target="w0-f0-a0-n0", until=1396),
                            dict(skill_ready={0: [[601, 1395]]}),
                            row,
                            {0: ({"DOWN": {(5, 11)}}, None)},
                            {0: [(590, (4, 4, 0.1)), (601, (4, 3, 0.1))]},
                        )
                    )
                if slot == 2:
                    self.assertFalse(opts)
                else:
                    name, variant, _ = opts[0]
                    self.assertEqual(name, "global_contact_0")
                    self.assertEqual(variant["actions"][1]["frame"], 601)
                    self.assertEqual(
                        variant["actions"][1]["when"]["all"][1],
                        dict(type="enemy_at", target="w0-f0-a0-n0", row=4, col=3),
                    )
                self.assertEqual(button["frame"], 2611)


class CycleTests(unittest.TestCase):
    def test_only_positive_manual_recovery_without_multiple_charges(self):
        sp = dict(spCost=37, increment=1, spType="INCREASE_WITH_TIME")
        k = dict(skillType="MANUAL", duration=35, spData=sp)
        self.assertEqual(_cycle_gap(k), 2160)
        for s in (
            dict(k, duration=-1),
            dict(k, duration=0),
            dict(k, skillType="AUTO"),
            dict(k, spData=dict(sp, spType="ON_ATTACK")),
            dict(k, spData=dict(sp, maxChargeTime=2)),
            dict(k, spData=dict(sp, increment=0)),
        ):
            self.assertIsNone(_cycle_gap(s))

    def test_real_window_and_first_receipt_keep_later_reservation(self):
        q = dict(actions=[dict(kind="deploy", operator_id=M, frame=271), skill(1029), skill(4987)])
        original = deepcopy(q)
        trace = dict(skill_ready={0: [(481, 1040), (3054, 5707)]}, presence={0: [(271, 5707)]})
        row = dict(axis_decisions=[dict(index=1, frame=1040, receipt="已执行")])

        def variants(v=q, t=trace, r=row):
            with mock_patch("tools.axis_tactics.Roster") as roster:
                roster.return_value.loadout.return_value = dict(
                    name="莫菲丝",
                    skill_row=dict(
                        skillType="MANUAL",
                        duration=35,
                        spData=dict(spCost=37, increment=1, spType="INCREASE_WITH_TIME"),
                    ),
                )
                return list(cycle_options(v, None, t, r, [0]))

        ((name, new, why),) = variants()
        self.assertEqual(name, "cycle_0_3054")
        self.assertEqual(
            new["actions"][2]["when"],
            dict(start=3054, end=3546, delay=0, all=[dict(type="sp_ready", actor=M)]),
        )
        self.assertIn("2160", why)
        self.assertEqual(new["actions"][-1], original["actions"][-1])
        self.assertEqual(q, original)
        self.assertFalse(variants(r=dict(axis_decisions=[])))
        self.assertFalse(variants(t=dict(trace, skill_ready={0: [(3054, 5214)]})))
        self.assertFalse(variants(t=dict(trace, presence={0: [(271, 1200), (2800, 5707)]})))
        custom = deepcopy(q)
        custom["actions"][-1]["when"]["end"] = 6000
        self.assertFalse(variants(v=custom))


class RetryTests(unittest.TestCase):
    def test_redeploy_keeps_a_lost_charge_out_of_the_second_tour(self):
        first = dict(kind="deploy", operator_id=M, frame=1)
        second = dict(
            kind="deploy",
            operator_id=M,
            row=1,
            col=2,
            frame=900,
            when=dict(
                start=899,
                delay=1,
                all=[dict(type="deployable", actor=M, row=1, col=2), dict(type="deployed_once", actor=M)],
            ),
        )
        guarded = dict(
            kind="skill",
            operator_id=M,
            frame=900,
            when=dict(
                start=900,
                delay=0,
                all=[dict(type="deployments", actor=M, value=2), dict(type="sp_ready", actor=M)],
            ),
        )
        q = dict(actions=[first, skill(110), skill(210), skill(880), second, guarded, skill(940)])
        row = case()["runs"][0]
        row["first_leak"].update(instance="w0-f0-a1-n0", frame=320)
        row["axis_decisions"] = [
            dict(index=i, frame=f, receipt="已执行") for i, f in [(0, 1), (1, 173), (4, 901), (5, 981)]
        ]
        row["axis_decisions"] += [
            dict(index=2, status="waiting"),
            dict(index=3, frame=990, receipt="拒绝"),
            dict(index=6, status="waiting"),
        ]
        row["rejected"] = [dict(index=3)]
        data = dict(request=q, runs=[row])
        a, b = tour_options(data)
        self.assertEqual(a[1]["actions"], [first, skill(210), second, guarded, skill(940)])
        self.assertEqual(b[1]["actions"][3]["when"]["end"], 899)
        for _, candidate, _ in retry_windows(data):
            for j in (3, 4, 5, 6):
                self.assertEqual(candidate["actions"][j], q["actions"][j])
        self.assertEqual(next(retry_windows(data))[1]["actions"][1]["when"]["end"], 899)
        self.assertNotIn("end", q["actions"][3]["when"])
        second["when"]["delay"] = 2
        self.assertEqual(list(tour_options(data)), [])
        self.assertEqual(list(retry_windows(data)), [])

    def test_last_charge_uses_first_real_lock_per_person(self):
        mate = "char_141_nights"
        q = dict(
            squad=[dict(operator_id=M), dict(operator_id=mate)],
            actions=[dict(kind="deploy", operator_id=M, frame=1), skill(99)],
        )
        board = SimpleNamespace(squad_ids={M, mate}, names={M: "莫菲丝", mate: "夜烟"})
        target = "w0-f0-a1-n0"
        order = dict(index=1, status="waiting")
        row = dict(axis_decisions=[order])
        events = [
            dict(frame=1, kind="enemy_attack_start", holder=mate, source=target),
            dict(frame=4, kind="enemy_attack_start", holder="token", source=target),
            dict(frame=5, kind="egun_start", holder=M, targets=[M], source="other"),
            dict(frame=8, kind="cliff_skill_start", holder=mate, source=target),
            dict(frame=9, kind="cliff_start", holder=M, source=target),
            dict(frame=10, kind="operator_defeated", operator_id=M),
        ]
        trace = dict(
            skill_ready={0: [[3, 9]]}, presence={0: [[1, 9]]}, exchange=exchange(events, dict(target=target))
        )

        def options():
            return list(lock_options(q, board, trace, row, {0: None}))

        items = options()
        self.assertEqual(len(items), 2)
        for (_, v, why), actor, frame in zip(items, [mate, M], [8, 5], strict=True):
            rule = v["actions"][1]["when"]
            self.assertEqual(
                rule["all"], [dict(type="sp_ready", actor=M), dict(type="targeted", actor=actor)]
            )
            self.assertEqual(rule["start"], 3)
            self.assertIn(f"F{frame} ", why)
        self.assertEqual(q["actions"][1], skill(99))
        order.update(frame=9, status="executed")
        self.assertEqual(options(), [])
        order.pop("frame")
        order.update(status="waiting")
        trace["skill_ready"][0] = [[3, 8]]
        self.assertEqual(options(), [])
        trace["skill_ready"][0] = [[3, 9]]
        q["actions"].append(dict(kind="deploy", operator_id=M, frame=100))
        self.assertEqual(options(), [])
        q["actions"].pop()
        q["actions"][1]["when"]["start"] = 7
        self.assertEqual(options(), [])

    def test_omitted_manual_cast_has_two_distinct_interpretable_clocks(self):
        q = dict(actions=[dict(kind="deploy", operator_id=M, frame=3992)])
        trace = dict(skill_ready={0: [[3512, 6759]]}, presence={0: [[3272, 6759]]})
        with mock_patch("tools.axis_tactics.Roster") as factory:
            unit = factory.return_value
            unit.loadout.return_value = {"name": "干员", "skill_row": {"skillType": "MANUAL"}}
            plans = list(idle_skill_options(q, None, trace, {0: None}))
            self.assertEqual(
                [a["frame"] for _, v, _ in plans for a in v["actions"] if a["kind"] == "skill"], [4232, 3512]
            )
            self.assertEqual(len(q["actions"]), 1)
            for _, v, _ in plans:
                a = next(a for a in v["actions"] if a["kind"] == "skill")
                self.assertEqual(
                    a["when"], dict(start=a["frame"], delay=0, all=[dict(type="sp_ready", actor=M)])
                )
            scheduled = dict(actions=[*q["actions"], skill(6100)])
            self.assertEqual(list(idle_skill_options(scheduled, None, trace, {0: None})), [])
            unit.loadout.return_value["skill_row"]["skillType"] = "AUTO"
            self.assertEqual(list(idle_skill_options(q, None, trace, {0: None})), [])

    def test_group_missed_and_late_then_compare_each(self):
        batch = case()
        before = deepcopy(batch)
        choices = list(retry_windows(batch))
        self.assertEqual([n for n, _, _ in choices], ["ready_window_2_3", "ready_window_2", "ready_window_3"])
        self.assertEqual(batch, before)
        revised = choices[0][1]["actions"]
        for i in (0, 1, 4):
            self.assertEqual(revised[i], before["request"]["actions"][i])
        for i in (2, 3):
            self.assertEqual(
                revised[i]["when"],
                dict(start=revised[i]["frame"], delay=0, all=[dict(type="sp_ready", actor=M)]),
            )

    def test_first_leak_hit_and_lethal_blast_are_separate_hypotheses(self):
        b = case()
        r = b["runs"][0]

        def shot(f, who, at, actor):
            hits = {actor: dict(frame=at, hp_after=0)}
            release = dict(target="token#2", blast=dict(frame=at, hits=hits))
            return dict(frame=f, source=who, targets=["token#2"], releases=[release])

        r["field"] = dict(
            departures=[dict(kind="operator_defeated", actor=M, frame=2300)],
            attacks=[
                shot(2110, r["first_leak"]["instance"], 2170, M),
                shot(2240, "other", 2300, M),
                shot(2220, "other", 2300, "token#2"),
                shot(2299, "other", 2310, M),
            ],
        )
        before = deepcopy(b)
        opts = list(retry_windows(b))
        self.assertEqual(
            [n for n, _, _ in opts if n.startswith("before")], ["before_lock_2_2110", "before_lock_2_2240"]
        )
        changed = opts[0][1]["actions"][2]
        self.assertEqual(changed["frame"], 2109)
        self.assertEqual(changed["when"], dict(start=2109, delay=0, all=[dict(type="sp_ready", actor=M)]))
        self.assertIn("token#2", opts[0][2])
        self.assertEqual(b, before)
        for patch in [dict(status="waiting", frame=None), dict(frame=2140)]:
            r["axis_decisions"][1].update(patch)
            self.assertFalse(any(n.startswith("before_lock_2_2110") for n, _, _ in retry_windows(b)))

    def test_original_button_after_leak_can_be_brought_before_fatal_shot(self):
        b = case()
        r = b["runs"][0]
        r["first_leak"]["frame"] = 2320
        r["field"] = dict(
            departures=[dict(kind="operator_defeated", actor=M, frame=2300)],
            attacks=[
                dict(source="gun", frame=2215, releases=[dict(target=M, hit=dict(frame=2300, hp_after=0))])
            ],
        )
        self.assertEqual([n for n, _, _ in retry_windows(b)], ["before_lock_2_2215"])
        r["first_leak"]["frame"] = 2299
        self.assertFalse(list(retry_windows(b)))

    def test_does_not_relax_custom_logic_or_infer_a_missing_reading(self):
        batch = case()
        batch["request"]["actions"][2]["when"]["stable_frames"] = 3
        batch["request"]["actions"][3]["when"]["end"] = 5200
        self.assertFalse(list(retry_windows(batch)))
        for change in (
            dict(axis_decisions=[]),
            dict(scope_status="pending"),
            dict(pruned=True),
            dict(outcome="win", first_leak=None, leaks=[]),
        ):
            batch = case()
            batch["runs"][0].update(change)
            self.assertFalse(list(retry_windows(batch)))
        batch = case()
        batch["runs"][0]["axis_decisions"][0].pop("frame")
        self.assertFalse(list(retry_windows(batch)))
