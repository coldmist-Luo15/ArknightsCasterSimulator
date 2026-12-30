"""用已发生的阵亡、费用和成功部署计数重建下一波。"""

import unittest
from copy import deepcopy
from types import SimpleNamespace

from arkengine.action_timeline import validate_when
from arkengine.natural_cost import NaturalCostClock

from .axis_returns import Funds, return_options
from .placement_prior import load_tables
from .test_axis_survival import example


def sample():
    b, ctx = example()
    ctx["board"] = SimpleNamespace(level={"options": dict(initialCost=20, maxCost=99, costIncreaseTime=1.0)})
    for bank in ctx["banks"]:
        for s in bank:
            s.site.cost = 5
            s.site.card["panel_attributes"]["respawnTime"] = 1
    row = b["runs"][0]
    row.update(first_leak=row["leaks"][0], born_at=dict(enemy=380))
    return b, ctx


class SecondRound(unittest.TestCase):
    def test_escape_path_preserves_tunnel_time(self):
        from tools.axis_milestones import escape_path

        world = SimpleNamespace(
            births={"runner": {"frame": 100}},
            active={f: ({"runner"} if f != 102 else set()) for f in range(100, 106)},
            positions={f: {"runner": (3.1, 4.0)} for f in range(100, 106)},
        )
        path = escape_path(world, dict(instance="runner", frame=105))
        self.assertEqual(path, [[[3, 4], 100, 102], [[3, 4], 103, 105]])

    def test_meter_pauses_at_cap_and_tracks_actual_receipts(self):
        timer = NaturalCostClock(1, load_tables("V079").fixed_timestep())
        funds = Funds(timer, 99, 10)
        for f, c in [(271, 19), (842, 19), (1382, 18), (2042, 22), (3002, 32), (3512, 17)]:
            self.assertEqual(funds.earliest(c), f)
            funds.spend(f, c)
        funds.spend(7633, 28)
        self.assertEqual(funds.dp, 71)
        self.assertEqual(funds.earliest(25), 7634)
        funds.spend(7634, 25)
        self.assertEqual(funds.dp, 46)
        self.assertEqual(funds.earliest(48), 7694)
        funds.spend(7694, 48)
        self.assertEqual(funds.dp, 0)
        with self.assertRaises(ValueError):
            funds.spend(7000, 5)

    def test_ready_and_second_cast_use_distinct_predicates(self):
        b, ctx = sample()
        original = deepcopy(b)
        plans = return_options(b, ctx)
        self.assertEqual(b, original)
        self.assertGreater(len(plans), 2)
        for name, q, why in plans:
            extra = q["actions"][2:]
            places = [(a["row"], a["col"]) for a in extra if a["kind"] == "deploy"]
            self.assertTrue(places)
            self.assertEqual(len(places), len(set(places)))
            self.assertEqual(len(q["squad"]), 2)
            for a in extra:
                validate_when(a, actors={"a", "b"}, ordinary=True)
                actor = a["operator_id"]
                rule = a["when"]
                if a["kind"] == "deploy":
                    self.assertGreaterEqual(a["frame"], 132)
                    self.assertEqual(rule["delay"], 1)
                    self.assertIn(dict(type="deployed_once", actor=actor), rule["all"])
                    self.assertEqual(
                        rule["all"][0], dict(type="deployable", actor=actor, row=a["row"], col=a["col"])
                    )
                else:
                    self.assertIn(dict(type="deployments", actor=actor, value=2), rule["all"])
                    self.assertIn(dict(type="sp_ready", actor=actor), rule["all"])
            self.assertIn("7 费", why)
            if name == "return_passive":
                self.assertTrue(all(a["kind"] == "deploy" for a in extra))

    def test_never_predict_reentry_without_evidence(self):
        for reason in ["cooldown", "withdraw", "rejected", "full", "custom", "reentry", "fee"]:
            b, ctx = sample()
            r = b["runs"][0]
            if reason == "cooldown":
                for g in ctx["banks"]:
                    g[0].site.card["panel_attributes"]["respawnTime"] = 35
            elif reason == "withdraw":
                for e in r["field"]["departures"]:
                    e["kind"] = "withdraw"
            elif reason == "rejected":
                for e in r["field"]["orders"]:
                    e["receipt"] = "被拒"
            elif reason == "full":
                r.update(leaks=[], first_leak=None)
            elif reason == "custom":
                for a in b["request"]["actions"]:
                    a["when"]["delay"] = 2
            elif reason == "reentry":
                b["request"]["actions"].append(deepcopy(b["request"]["actions"][1]))
            elif reason == "fee":
                ctx["board"].level["options"]["maxCost"] = 6
            self.assertFalse(return_options(b, ctx), reason)
