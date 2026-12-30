"""Check the solver's declared inputs against the actual ordinary stage entry."""

import unittest
from collections import Counter

from arkengine.caster_catalog import stage_loadout
from arkengine.caster_stage import run_caster_stage
from tools.axis_coverage import coverage, describe
from tools.axis_draft import default_pool, deployment_orders
from tools.eval_seeds import read_json
from tools.placement_prior import BENCHMARK, load_tables

STAGE = "act28side_ex08"


def stage_request(members, end, stage=STAGE):
    q = dict(
        stage_id=stage,
        scene_model="caster_combat",
        battle_random_seed=362682414,
        map_random_seed=1301131435,
        clock=dict(
            cost_input_order="cost_before_input", spawn_schedule="native_wave", fragment_start_frame=0
        ),
        movement=dict(first_born_tick_delay_frames=1),
        squad=[],
        actions=[],
    )
    if end is not None:
        q["end_frame"] = end
    # Deliberately misleading frame estimates. Only the live conditions should control the actions.
    for short, n, manual, position, module in members:
        p = next(
            r
            for r in read_json(BENCHMARK)["rows"]
            if r["operator"].endswith("_" + short)
            and r["skill"] == n
            and (not module or r["module"] == module)
        )
        uid = p["operator"]
        q["squad"].append(dict(operator_id=uid, skill=n, module=p["module"]))
        row, col, direction = position
        when = dict(start=0, delay=1, all=[dict(type="deployable", actor=uid, row=row, col=col)])
        if len(q["squad"]) > 1:
            when["all"].append(dict(type="deployed_once", actor=q["squad"][-2]["operator_id"]))
        q["actions"].append(
            dict(
                kind="deploy",
                operator_id=uid,
                frame=30 + len(q["squad"]),
                row=row,
                col=col,
                direction=direction,
                when=when,
            )
        )
        if manual:
            q["actions"].append(
                dict(
                    kind="skill",
                    operator_id=uid,
                    frame=50 + len(q["squad"]),
                    when=dict(start=1, delay=0, all=[dict(type="sp_ready", actor=uid)]),
                )
            )
    q["actions"].sort(key=lambda a: a["frame"])
    return q


def run_one(short, n, manual=True, position=(7, 11, "DOWN"), module=None, *, end=1870, stage=STAGE):
    q = stage_request([(short, n, manual, position, module)], end, stage)
    return run_caster_stage(load_tables("V079"), q)["events"]


class CoverageTests(unittest.TestCase):
    def test_every_short_id_and_module_loads(self):
        for p in read_json(BENCHMARK)["rows"]:
            with self.subTest(uid=p["operator"], skill=p["skill"], module=p["module"]):
                pick = dict(operator_id=p["operator"], skill=p["skill"], module=p["module"])
                card = stage_loadout(load_tables(p["version"]), pick)
                self.assertEqual({k: card[k] for k in pick}, pick)
                self.assertIn("elite", card)
                self.assertIn("level", card)

    def test_removed_slots_are_reported_separately(self):
        audit = coverage(STAGE)
        removed = {(r["operator_id"], r["skill"]) for r in audit["catalog_removed_slots"]}
        self.assertEqual((len({uid for uid, _ in removed}), len(removed)), (11, 13))
        self.assertIn(("char_4204_mantra", 1), removed)
        self.assertTrue(removed.isdisjoint((r["operator_id"], r["skill"]) for r in audit["rows"]))
        self.assertIn("真言 S1", describe(audit)[-1])

    def test_coverage_matches_pool_before_budget(self):
        audit = coverage(STAGE)
        self.assertEqual((audit["operators"], audit["skills"], audit["configurations"]), (32, 72, 109))
        enabled = {
            (r["operator_id"], r["skill"], m)
            for r in audit["rows"]
            if r["status"] in ("solo", "team")
            for m in r["modules"]
        }
        self.assertEqual({(p["operator_id"], p["skill"], p["module"]) for p in default_pool(STAGE)}, enabled)
        self.assertIn("逻各斯", "".join(describe(audit)))
        self.assertTrue(all(r["reason"] for r in audit["rows"]))
        self.assertEqual(coverage("crisis_v2_unknown")["enabled_skills"], 0)

    def test_deployment_order_bound(self):
        for size, expected in ((4, 24), (6, 720), (8, 50), (13, 145)):
            results = list(deployment_orders([(n, 0, 0) for n in range(size)]))
            self.assertEqual(len(set(results)), expected)
            self.assertEqual(len(results), expected)
            self.assertEqual({p[0] for p in results}, set(range(size)))

    def test_automatic_skills_do_not_need_fake_presses(self):
        for short, skill, pos, module, stage, end, kind in (
            ("cerber", 1, (7, 11, "DOWN"), None, STAGE, 1570, "root_applied"),
            ("gdglow", 2, (5, 6, "DOWN"), "uniequip_003_gdglow", "main_00-04", None, "gg_skill_hit"),
            (
                "logos",
                1,
                (3, 6, "RIGHT"),
                "uniequip_002_logos",
                "main_02-02",
                None,
                "execution_projectile_hit",
            ),
        ):
            with self.subTest(short=short):
                events = run_one(short, skill, False, pos, module, stage=stage, end=end)
                counts = Counter(e["kind"] for e in events)
                self.assertEqual(counts["skill_rejected"] + counts["skill_pressed"], 0)
                self.assertGreater(counts[kind], 0)

    def test_sp_and_damage_use_the_real_board(self):
        for short, skill, frame, kind in (
            ("logos", 2, 571, "logos_lock_hit"),
            ("gdglow", 1, 752, "gg_skill_hit"),
            ("gdglow", 3, 842, "gg_explosion_hit"),
        ):
            with self.subTest(short=short, skill=skill):
                events = run_one(short, skill)
                self.assertEqual([e["frame"] for e in events if e["kind"] == "skill_pressed"], [frame])
                self.assertTrue(any(e["kind"] == kind and e["damage_q32"] > 0 for e in events))
                self.assertFalse(any(e["kind"].endswith("_rejected") for e in events))

    def test_simultaneous_deployable_does_not_spend_one_budget_twice(self):
        q = stage_request(
            [
                ("logos", 3, False, (7, 11, "DOWN"), "uniequip_002_logos"),
                ("nymph", 2, False, (6, 7, "RIGHT"), None),
            ],
            940,
        )
        # Remove the drafted predecessor. These two cards cost the same at full potential.
        q["actions"][1]["when"]["all"].pop()
        report = run_caster_stage(load_tables("V079"), q)
        self.assertEqual([e["frame"] for e in report["events"] if e["kind"] == "deployed"], [271, 842])
        self.assertFalse(any(e["kind"] == "deploy_rejected" for e in report["events"]))
        self.assertEqual([d["frame"] for d in report["axis_decisions"]], [271, 842])

    def test_two_casters_keep_their_own_sp_and_targets(self):
        q = stage_request(
            [
                ("logos", 3, True, (7, 11, "DOWN"), "uniequip_002_logos"),
                ("gdglow", 3, True, (2, 6, "RIGHT"), "uniequip_002_gdglow"),
            ],
            2390,
        )
        events = run_caster_stage(load_tables("V079"), q)["events"]
        self.assertCountEqual(
            [e["operator_id"] for e in events if e["kind"] == "skill_pressed"],
            [p["operator_id"] for p in q["squad"]],
        )
        counts = Counter(e["kind"] for e in events)
        for kind in ("buildup", "logos_ordinary_hit", "gg_drone_hit"):
            self.assertGreater(counts[kind], 0)
