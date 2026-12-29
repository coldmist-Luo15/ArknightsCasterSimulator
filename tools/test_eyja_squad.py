"""艾雅法拉与同场队友使用同一收伤、随机和回转时钟。"""

import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from arkengine.caster_catalog import HAZE
from arkengine.caster_stage import run_caster_stage
from arkengine.damage import HP_EPSILON
from arkengine.eyja_aura import EYJA
from arkengine.fixed import ONE
from arkengine.morphs_kaltons import Kaltons
from arkengine.opening_scene import PinnedTables

from .test_purgatory_amiya_stage import button, deploy, events, fixture


def sample(name):
    q = json.loads((Path(__file__).resolve().parents[1] / "examples" / (name + ".json")).read_bytes())
    q["battle_random_seed"] = q.pop("eyja_deployment_seed")
    return q


def bench(q):
    return dict(q, squad=q["squad"] + [dict(operator="夜烟", skill=2, module="X")])


def hits(report):
    return [
        (e["kind"], e["frame"], e["target"], e["damage_q32"])
        for e in report["events"]
        if e["kind"] in ("volcano_hit", "ordinary_hit", "explosion", "stop_hit")
    ]


class EyjaSquadTests(unittest.TestCase):
    def test_same_first_step_sp_and_landing_with_an_undeployed_ally(self):
        t = PinnedTables()
        for k, count in (("S3-6-eyja-s2", 7), ("SK-1-eyja-s2", 27)):
            q = sample(k)
            old = run_caster_stage(t, q)
            together = run_caster_stage(t, bench(q))
            self.assertEqual(len(hits(old)), count)
            self.assertEqual(hits(old), hits(together))
            for kind in ("deployment", "natural_sp", "replacement"):
                self.assertEqual(
                    *[[(e["frame"], e.get("sp")) for e in events(r, kind)] for r in (old, together)]
                )

    def test_volcano_uses_battle_stream_after_seven_births(self):
        t = PinnedTables()
        q = sample("1-9-eyja-s3")
        q.update(stage_id="sub_03-3-1", end_frame=614, battle_random_seed=27)
        q["actions"][0].update(row=4, col=7)
        q["actions"][1]["frame"] = 575
        old = run_caster_stage(t, q)
        team = run_caster_stage(t, bench(q))
        first = events(team, "volcano_attack")[0]
        self.assertEqual((first["frame"], first["stream_draws"]), (577, [15, 27]))
        self.assertEqual(len(first["target_set"]), 6)
        self.assertEqual(first["target_set"], events(old, "volcano_attack")[0]["target_set"])
        self.assertEqual(hits(old), hits(team))
        self.assertEqual(len(hits(team)), 6)

    def test_retreat_does_not_cancel_launched_ignition(self):
        q = bench(sample("SK-1-eyja-s2"))
        q["actions"].append(dict(kind="withdraw", operator_id=EYJA, frame=416))
        r = run_caster_stage(PinnedTables(), dict(q, end_frame=550))
        self.assertEqual([e["frame"] for e in events(r, "projectile_release")], [414])
        self.assertEqual([e["frame"] for e in events(r, "withdraw")], [416])
        self.assertEqual([e["frame"] for e in events(r, "explosion")], [422, 422])
        self.assertEqual([e["target"] for e in events(r, "eyja_res_down")], ["w0-f0-a0-n0"])

    def test_haze_and_ignition_share_marks_before_damage_then_personal_penetration(self):
        t, q, _, _ = fixture(HAZE, 2, "X")
        q["squad"].append(dict(operator_id=EYJA, skill=2, module="X"))
        q["actions"] = [deploy(HAZE, 1, 3, 3), deploy(EYJA, 31, 2, 3), button(HAZE, 800)]
        r = run_caster_stage(t, dict(q, end_frame=880))
        haze = events(r, "projectile_hit")
        self.assertAlmostEqual(haze[0]["effective_res_q32"] / ONE, 25, places=4)
        self.assertAlmostEqual(haze[1]["attack_q32"] / ONE, 683 * (1 + 0.24 + 0.6), places=3)
        self.assertEqual(
            [(e["kind"], e["frame"]) for e in r["events"] if e["frame"] == 804 and e.get("source") == EYJA],
            [("eyja_res_down", 804), ("explosion", 804), ("stop_hit", 804)],
        )
        for e in (events(r, "explosion")[0], events(r, "stop_hit")[0], haze[1]):
            self.assertAlmostEqual(e["effective_res_q32"] / ONE, 50 * 0.7 * 0.75 - 10, places=4)

    def test_flame_deck_vs_field_on_live_attacks(self):
        for module, expected in (("X", [847] * 4), ("Y", [683, 792, 792, 683])):
            t, q, _, _ = fixture(HAZE, 2, "X")
            q["squad"].append(dict(operator_id=EYJA, skill=2, module=module))
            q["actions"] = [
                deploy(HAZE, 1, 3, 3),
                deploy(EYJA, 799, 2, 3),
                dict(kind="withdraw", operator_id=EYJA, frame=890),
            ]
            r = run_caster_stage(t, dict(q, end_frame=950))
            self.assertEqual([round(e["attack_q32"] / ONE) for e in events(r, "projectile_hit")], expected)

    def test_kalton_lethal_threshold_precedes_next_splash(self):
        # 5-9 第九个开发样本曾在 F5776 留下 38400 个 Q32 最小单位的残量。
        group = object.__new__(Kaltons)
        group.b = SimpleNamespace(
            slot=3,
            mode=0,
            uid="morphs",
            talent1={"spawn_prob": 0},
            log=Mock(),
            crash=Mock(),
            world=SimpleNamespace(incoming=None),
            rng=SimpleNamespace(dice=lambda p: False),
        )
        group.remove = Mock()
        for residue in [HP_EPSILON + 1, HP_EPSILON, 38400]:
            token = dict(hp=ONE, stacked=False, id="k")
            group.live = {"k": token}
            _, hp = group.damage(5776, "k", "test", ONE - residue)
            if residue > HP_EPSILON:
                self.assertEqual(hp, residue)
                group.remove.assert_not_called()
            else:
                self.assertEqual(hp, 0)
                group.remove.assert_called_once_with(5776, token, "defeated", keep_tile=False)
            group.remove.reset_mock()
