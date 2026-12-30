"""合约接手和提前撤退只能依赖实际命中与出弹。"""

import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from tools.axis_compare import read_report
from tools.contract_replay import casualty
from tools.contract_rescue import after_release, prepare_rescue
from tools.contract_support import MANTRA, grants, prepare_assist

FIXTURE = Path(__file__).resolve().parents[1] / "runs/2026-12-30-contract-search/assist.json.gz"


class SupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.logs = read_report(FIXTURE)

    def test_grants_need_receipts_and_end_at_withdrawal(self):
        pressed = dict(
            kind="skill_pressed", operator_id=MANTRA, skill=3, frame=10, mode_frame=13, end_frame=90
        )
        grant = dict(kind="mantra_palsy_grant", frame=15, source="helper", targets=["one", "two"])
        events = [
            dict(grant, frame=9),
            pressed,
            dict(pressed, operator_id="helper", frame=14),
            grant,
            dict(kind="withdraw", frame=20, operator_id=MANTRA),
            dict(grant, frame=21),
            dict(kind="enemy_killed", target="one", frame=30),
        ]
        [win] = grants(events)
        self.assertEqual([g["frame"] for g in win["grants"]], [15])
        self.assertEqual(win["end"], 20)
        self.assertEqual(win["defeated"], {"one": 30})
        self.assertEqual(grants([dict(pressed, skill=2), grant]), [])

    def test_prepare_uses_the_observed_route_and_occupied_site(self):
        team = self.logs["team"]
        proof = team["doc"]["plan"]["assist"]
        q = team["inputs"]["baseline"]
        saved = deepcopy(q)
        with patch("tools.contract_support.observe", return_value=proof):
            plan, inputs = prepare_assist(q, proof["pair"], 4)
        self.assertEqual(inputs, team["inputs"])
        self.assertEqual(q, saved)
        self.assertEqual({i["helper"] for i in plan["candidates"]}, {"char_180_amgoat", "char_4146_nymph"})
        with patch("tools.contract_support.observe", return_value={}):
            _, no_target = prepare_assist(q, proof["pair"], 1)
        self.assertEqual(no_target, {"baseline": q})

    def test_release_only_moves_the_existing_withdrawal(self):
        log = self.logs["release"]
        q = log["inputs"]["baseline"]
        after = log["inputs"]["rescue_001"]
        # 这是历史战报里的确定性提案，按其实际引擎版本重建当时的上下文。
        doc = self.logs["team"]["doc"]
        with patch("tools.contract_rescue.engine_revision", return_value=doc["plan"]["engine_revision"]):
            plan, axes = prepare_rescue(q, doc, budget=1)
        self.assertEqual(axes, log["inputs"])
        self.assertEqual(plan["source"], log["doc"]["plan"]["source"])
        (removed,) = [a for a in q["actions"] if a not in after["actions"]]
        (added,) = [a for a in after["actions"] if a not in q["actions"]]
        self.assertEqual(removed["frame"], 6475)
        self.assertEqual(added, dict(removed, frame=6248))
        self.assertEqual(added["kind"], "withdraw")

    def test_reject_new_proposals_from_a_different_engine(self):
        q = self.logs["release"]["inputs"]["baseline"]
        other = deepcopy(self.logs["team"]["doc"])
        other["plan"]["engine_revision"] = "other-build"
        with self.assertRaisesRegex(ValueError, "本版引擎"):
            prepare_rescue(q, other, budget=1)

    def test_ignore_fake_or_too_late_projectile(self):
        shot = dict(kind="enemy_spell_release", frame=60, source="tower", target="caster")
        lock = dict(kind="enemy_attack_start", frame=25, release_frame=60, source="tower", targets=["caster"])
        hit = dict(
            kind="enemy_spell_hit", frame=64, source="tower", operator_id="caster", hp_after=0, damage=20
        )
        loss = dict(kind="operator_defeated", frame=64, operator_id="caster")
        start = dict(operator_id="caster", frame=1)
        valid = casualty([lock, shot, hit, loss])
        self.assertEqual(len(list(after_release([start], [0], None, valid))), 1)
        for bad in ([], [dict(shot, target="ally")], [dict(shot, source="other")], [dict(shot, frame=59)]):
            context = casualty([lock, *bad, hit, loss])
            self.assertFalse(list(after_release([start], [0], None, context)))
        late = casualty([lock, shot, dict(hit, frame=61), dict(loss, frame=61)])
        self.assertFalse(list(after_release([start], [0], None, late)))
        for pending in (
            dict(start, kind="skill", frame=61),
            dict(start, kind="relay", frame=62),
            dict(start, frame=4, when={}),
        ):
            self.assertFalse(list(after_release([start, pending], [0, 1], None, valid)))
