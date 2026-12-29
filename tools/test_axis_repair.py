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

    def test_distinct_historical_runs_can_have_different_missing_members(self):
        b = issue_batch()
        q = b["request"]
        q["squad"].append(dict(q["squad"][0], operator_id="char_141_nights"))
        q["actions"].append(dict(q["actions"][0], operator_id="char_141_nights", col=3))
        b["request_sha256"] = fingerprint(q)
        for row in b["runs"]:
            row["field"]["names"]["char_141_nights"] = "夜烟"
            row["field"]["orders"].append(dict(index=2, receipt="已执行", frame=7))
        b["runs"][1].update(unconfirmed=["夜烟"], scope_status="unconfirmed")
        picked = select(b)
        self.assertEqual([x["issue"] for x in picked["selected"]], [["unconfirmed", "爱丽丝"], ["unconfirmed", "夜烟"]])
        self.assertTrue(all(x["diagnostic"] for x in picked["selected"]))
        self.assertEqual(len(picked["retired"]), 4)
        self.assertIsNone(inactive(b))
        self.assertFalse(verified(b))
        b["runs"][1]["field"]["orders"].pop()
        with self.assertRaises(ValueError):
            select(b)

    def test_independent_rejection_does_not_block_historical_diagnostic(self):
        b = issue_batch()
        other = b["runs"][3]
        other["rejected"] = [dict(index=1, frame=22, reason="拒绝 · stunned")]
        other["axis_decisions"][0].update(status="triggered", frame=22, receipt="拒绝 · stunned")
        saved = deepcopy(b)
        records = cases([b], {"V079": [("baseline", b["request"], "")]}, None, [], 4)
        selected = {x["index"]: x for x in records["selected"]}
        self.assertEqual(len(records["retired"]), 4)
        self.assertEqual(selected[1]["issue"], ["unconfirmed", "爱丽丝"])
        self.assertTrue(selected[1]["diagnostic"])
        self.assertEqual(selected[4]["issue"], ["rejected", 1, "拒绝 · stunned"])
        self.assertFalse(selected[4]["diagnostic"])
        self.assertFalse(verified(b))
        self.assertIsNone(inactive(b))
        self.assertEqual(list(repairs({"old": b}, None, {})), [])
        self.assertEqual(b, saved)

    def test_unconfirmed_rejection_and_missing_receipts_still_block_import(self):
        for index, change in [
            (0, dict(rejected=[dict(index=1, frame=22, reason="拒绝 · stunned")])),
            (1, dict(receipt_counts={"未确认": 1})),
            (1, dict(pruned=True)),
            (1, dict(combat_unresolved=True)),
        ]:
            b = issue_batch()
            b["runs"][index].update(change)
            with self.subTest(index=index, change=change), self.assertRaises(ValueError):
                select(b)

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
