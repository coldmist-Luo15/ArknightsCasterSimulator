"""只允许把可定位的未确认记录转入开发，旧战果不能进排名和验收。"""

import unittest
from copy import deepcopy

from arkengine.caster_catalog import IRIS

from .axis_history import cases
from .axis_repair import inactive, repairs
from .axis_search import verified
from .eval_seeds import fingerprint
from .test_axis_history import old_batch


def issue_batch():
    b = old_batch()
    q = b["request"]
    q["actions"] = [
        dict(q["actions"][0], frame=2),
        dict(
            kind="skill",
            operator_id=IRIS,
            frame=22,
            when=dict(
                start=0,
                delay=0,
                all=[dict(type="sp_ready", actor=IRIS), dict(type="enemy_at", target="x", row=0, col=1)],
            ),
        ),
    ]
    b["request_sha256"] = fingerprint(q)
    for r in b["runs"]:
        r.update(
            axis_decisions=[dict(index=1, status="waiting", planned=22, receipt=None)],
            field=dict(
                names={IRIS: "爱丽丝"},
                orders=[dict(index=0, receipt="已执行", frame=2)],
                departures=[dict(actor=IRIS, kind="operator_defeated", frame=45)],
            ),
        )
    b["runs"][0].update(unconfirmed=["爱丽丝"], scope_status="unconfirmed")
    return b


def select(b):
    return cases([b], {"V079": [("baseline", b["request"], "")]}, None, [], 2)


class RepairTests(unittest.TestCase):
    def test_diagnostic_has_no_score_and_replays_same_roster(self):
        b = issue_batch()
        saved = deepcopy(b)
        self.assertFalse(verified(b))
        log = select(b)
        self.assertTrue(log["selected"][0]["diagnostic"])
        self.assertEqual(log["selected"][0]["issue"], ["unconfirmed", "爱丽丝"])
        self.assertEqual(len(log["retired"]), 4)
        (opt,) = list(repairs({"one": b}, None, {}))
        self.assertEqual(opt[1]["squad"], b["request"]["squad"])
        self.assertEqual(
            opt[1]["actions"][1]["when"], dict(start=22, delay=0, all=[dict(type="sp_ready", actor=IRIS)])
        )
        self.assertEqual(b, saved)
        self.assertFalse(verified(b))

    def test_reject_ambiguous_or_incomplete_evidence(self):
        for patch in [
            dict(scenario_inputs=["manual"]),
            dict(support_only=["爱丽丝"]),
            dict(combat_unresolved=True),
            dict(receipt_counts={"未确认": 1}),
            dict(unconfirmed=["爱丽丝", "夜烟"]),
            dict(pruned=True),
            dict(prefix_issue="old"),
            dict(scope_status="conditional"),
            dict(axis_decisions=[]),
            dict(field={"names": {IRIS: "爱丽丝"}}),
            dict(applied_rules=["base_receiver_and_route_without_special_enemy_actions"]),
        ]:
            b = issue_batch()
            b["runs"][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                select(b)

    def test_do_not_retime_custom_conditions_or_already_accepted_buttons(self):
        for mode in ["cost", "late", "accepted"]:
            b = issue_batch()
            a = b["request"]["actions"][1]
            r = b["runs"][0]
            if mode == "cost":
                a["when"]["all"].append(dict(type="dp", value=10))
            elif mode == "late":
                a["frame"] = 52
            else:
                r["field"]["orders"].append(dict(index=1, frame=23, receipt="已执行"))
                r["axis_decisions"][0].update(frame=23, status="triggered", receipt="已执行")
            self.assertTrue(inactive(b))
            self.assertFalse(list(repairs({"one": b}, None, {})))
