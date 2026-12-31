"""Regression for a reservation that missed the second leak and a fatal turn."""

from copy import deepcopy
from types import SimpleNamespace as Box
from unittest import TestCase

from tools.axis_followup import (
    followup_proposals,
    lost_rotation,
    observe,
    waiting_orders,
)
from tools.axis_plan import _following

UID = "char_2013_cerber"


def example():
    def press(f, target):
        return dict(
            kind="skill",
            frame=f,
            operator_id=UID,
            when=dict(
                start=0,
                delay=0,
                all=[dict(type="sp_ready", actor=UID), dict(type="enemy_at", target=target, row=3, col=6)],
            ),
        )

    q = dict(
        stage_id="cv",
        squad=[dict(operator_id=UID, skill=3)],
        actions=[
            dict(frame=271, kind="deploy", operator_id=UID, row=2, col=6, direction="RIGHT"),
            press(1021, "first"),
            press(7651, "boss"),
            press(12183, "late"),
        ],
    )
    row = dict(
        leaks=[dict(frame=3864, instance="mob"), dict(frame=6345, instance="axe")],
        born_at=dict(boss=2635, late=9411),
        axis_decisions=[
            dict(index=1, status="triggered", frame=1022, receipt="已执行"),
            dict(index=2, status="waiting"),
            dict(index=3, status="waiting"),
        ],
    )
    return q, row


def orders(q, r):
    focus = dict(target="mob", until=3864)
    return waiting_orders(q["actions"], r, focus, [0], _following(r, focus))


class FollowupTests(TestCase):
    def test_one_live_window_only_changes_missed_reservation(self):
        q, row = example()
        (item,) = orders(q, row)

        def read(b, f, signal, *, owner=None):
            if signal["type"] == "sp_ready":
                return f >= 5224
            return owner == UID and signal == dict(type="enemy_in_base_range", target="axe") and f >= 5493

        battle = Box(timeline=Box(_can_request_skill=lambda *args: True), stunned=lambda uid, f: f == 5493)
        for f in (3810, 5224, 5493, 5494, 5495, 6345):
            observe(item, battle, f, Box(ordinary=True, _matches=read), {UID})
        self.assertEqual((item["ready"], item["first"], item["last"]), (5224, 5494, 5495))
        trace = dict(later_contacts=[item])
        ((_, trial, _),) = followup_proposals(q, Box(names={UID: "刻俄柏"}), trace)
        self.assertEqual(
            trial["actions"][2]["when"]["all"][1], dict(type="enemy_in_base_range", target="axe")
        )
        self.assertEqual(q, example()[0])
        for i in (0, 1, 3):
            self.assertEqual(q["actions"][i], trial["actions"][i])

    def test_respect_successes_manual_reserves_unseen_targets_and_reentries(self):
        for case in range(5):
            q, r = example()
            if case == 0:
                r["axis_decisions"][1].update(status="triggered", frame=7870, receipt="已执行")
            if case == 1:
                q["actions"][2]["when"]["all"].append(dict(type="dp", value=1))
            if case == 2:
                r["born_at"]["boss"] = 6350
            if case == 3:
                q["actions"].append(dict(q["actions"][0], frame=13000))
            if case == 4:
                r["axis_decisions"][-1].update(status="triggered", frame=12500, receipt="已执行")
            self.assertFalse(orders(q, r), case)

    def test_turn_is_at_risk_only_if_every_deployment_fell_before_contact(self):
        q, _ = example()
        turn = dict(q["actions"][0], direction="UP")
        old = deepcopy(q)
        old["actions"][0] = turn
        field = dict(
            orders=[dict(index=0, frame=271, receipt="已执行")],
            departures=[dict(kind="operator_defeated", actor=UID, frame=3555)],
        )
        record = dict(outcome="loss", field=field)
        h = [dict(request=old, runs=[record, deepcopy(record)])]
        self.assertEqual(lost_rotation(q, 0, turn, 3693, h)["latest"], 3555)
        self.assertIsNone(lost_rotation(q, 0, turn, 3555, h))
        self.assertIsNone(lost_rotation(q, 0, dict(turn, row=1), 3693, h))
        survived = deepcopy(h[0])
        survived["runs"][0]["outcome"] = "win"
        self.assertIsNone(lost_rotation(q, 0, turn, 3693, [*h, survived]))
        h[0]["runs"][1]["field"]["departures"].clear()
        self.assertIsNone(lost_rotation(q, 0, turn, 3693, h))
