import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from arkengine.battle_features import FEATURE_NAMES
from arkengine.battle_random import BattleRandom, battle_observer
from arkengine.battle_snapshot import restore
from arkengine.caster_prefabs import _json_values
from arkengine.caster_stage import run_caster_stage
from arkengine.opening_scene import PinnedTables
from arkengine.recal_battle import RecalBattle
from arkengine.replay_scope import combat_scope
from arkengine.report_time import annotate_stage_times
from tools.eval_seeds import early_reason, evaluate, read_json, seed_pool, shadow_summary
from tools.seed_simulation import Settings, prune_signal
from tools.train_pruner import train
from tools.light_model import score


ROOT = Path(__file__).resolve().parents[1]
ORDINARY = ROOT/"examples/0-4-iris-haze-s2.json"
RECAL = ROOT / "tools" / "fixtures" / "recal" / "seed-replay.json"


class SeedEngineTests(unittest.TestCase):
    def test_parallel_branches_match_complete_replays_and_checkpoint_labels(self):
        for path in (ORDINARY, RECAL):
            q = read_json(path)
            pairs = [(q["battle_random_seed"], q.get("map_random_seed", 0)), (1, 0), (2, 0), (3, 0)]
            if path == RECAL:
                pairs = [(seed, q["map_random_seed"]) for seed, _ in pairs]
            rows, branched = [], []
            base = evaluate(q, pairs, workers=1, settings=Settings(prefix=False, digest=True, checkpoints=True), sample_sink=rows.append)
            forks = evaluate(q, pairs, workers=2, settings=Settings(digest=True, checkpoints=True), sample_sink=branched.append)
            self.assertEqual(rows, branched)
            for original, branch in zip(base["runs"], forks["runs"]):
                self.assertEqual(original["replay_sha256"], branch["replay_sha256"])
                self.assertEqual(original["first_rng_frame"], branch["first_rng_frame"])
            # The public CLI runs this dispatcher with no evaluation observer installed.
            t = PinnedTables()
            t.begin_scene()
            scene = dict(q, battle_random_seed=pairs[1][0], map_random_seed=pairs[1][1])
            raw = run_caster_stage(t, scene)
            raw["combat_scope"] = combat_scope(t, scene, raw)
            annotate_stage_times(raw)
            encoded = json.dumps(_json_values(raw), ensure_ascii=False, sort_keys=True,
                                 allow_nan=False, separators=(",", ":")).encode()
            self.assertEqual(forks["runs"][1]["replay_sha256"], sha256(encoded).hexdigest())
            self.assertEqual(forks["first_rng_frame"], None if path == ORDINARY else 715)
            if path == RECAL:
                self.assertEqual(forks["runs"][1]["snapshot_frames"], [714])
            else:
                self.assertIn(forks["runs"][1]["through_frame"], forks["runs"][1]["snapshot_frames"])

    def test_prefix_boundaries_actions_no_draw_and_map_isolation(self):
        q = read_json(ORDINARY)
        q["clock"] = {"fragment_start_frame": 1200}
        q["end_frame"] = 1420
        q["actions"] = [dict(q["actions"][0], frame=510), q["actions"][1],
                        dict(q["actions"][2], frame=1200), dict(q["actions"][3], frame=1201)]
        pairs = [(1, 17), (9, 17), (3, 25), (8, 25)]
        base = evaluate(q, pairs, workers=1, settings=Settings(prefix=False, digest=True))
        for cutoff in (511, 1400):
            fork = evaluate(q, pairs, workers=1, settings=Settings(digest=True, cutoff=cutoff))
            self.assertEqual([r["replay_sha256"] for r in base["runs"]], [r["replay_sha256"] for r in fork["runs"]])
            self.assertTrue(all(f <= cutoff for r in fork["runs"] for f in r["snapshot_frames"]))
        q["end_frame"] = 120
        q["actions"] = [dict(q["actions"][0], frame=90)]
        for prefix in (False, True):
            r = evaluate(q, pairs[:2], workers=1, settings=Settings(prefix=prefix, digest=True))
            self.assertIsNone(r["first_rng_frame"])
            self.assertEqual(r["unsettled_count"], 2)

    def test_same_seed_midbattle_snapshot_and_separate_map_stream(self):
        q = read_json(RECAL)
        b = RecalBattle(PinnedTables(), q)
        b.advance(710)
        state = b.snapshot()
        self.assertEqual(state.next_frame, 711)
        clone = restore(state)
        self.assertEqual(clone.run(), b.run())
        self.assertEqual(b.run(), b.snapshot().restore().run())
        changed = state.restore(battle_seed=19).run()
        self.assertEqual(changed, RecalBattle(PinnedTables(), dict(q, battle_random_seed=19)).run())
        with self.assertRaises(ValueError):
            b.snapshot().restore(battle_seed=19)
        class Observer:
            draws = 0
            def draw(self):
                self.draws += 1
        observer = Observer()
        with battle_observer.set(observer):
            BattleRandom(0, stream="map").value()
            BattleRandom(1).range_int(3, 4)
            BattleRandom(2).value()
        self.assertEqual(observer.draws, 1)

    def test_snapshot_of_live_ordinary_projectiles_continues_from_next_tick(self):
        class Split:
            def draw(self):
                pass
            def before_frame(self, battle, frame):
                pass
            def after_frame(self, battle, frame):
                pass
            def run_battle(inner, cls, tables, request, args):
                b = cls(tables, request, *args)
                b.advance(1349)
                self.assertEqual(b.snapshot().next_frame, 1350)
                twin = b.restore(b.snapshot(), tables)
                expected = b.run()
                self.assertEqual(expected, twin.run())
                return expected
        with battle_observer.set(Split()):
            result = run_caster_stage(PinnedTables(), read_json(ORDINARY))
        self.assertEqual(result["stop"], "stage_victory_projected")

    def test_stops_use_current_target_and_confirmed_outcomes(self):
        far = dict(outcome="loss", leaks=[dict(frame=1)], key_enemy_hp_ratio=.8)
        self.assertIsNotNone(early_reason([far]*10, .1, 1, .15))
        self.assertIsNone(early_reason([far]*9+[dict(far, key_enemy_hp_ratio=.01)], .1, 1, .15))
        self.assertIsNone(early_reason([far]*30, .1, 1, .15))
        self.assertEqual(early_reason([far]*30, .15, 1, .15), "wilson_upper_below_target")
        self.assertIsNone(early_reason([dict(far, outcome="pruned")]*30, .99, 1, .15))

    def test_training_and_actual_in_loop_abort(self):
        with TemporaryDirectory() as d:
            path = Path(d)/"data.jsonl"
            with path.open("w", encoding="utf-8") as f:
                for i in range(40):
                    f.write(json.dumps(dict(feature_names=list(FEATURE_NAMES), features=[i]*len(FEATURE_NAMES),
                        outcome="win" if i >= 20 else "loss", pruned=False,
                        battle_random_seed=int(i >= 20), map_random_seed=17))+"\n")
            model = train(path, "python")
            self.assertEqual(model["training_seed_pairs"], [(0, 17), (1, 17)])
            self.assertLess(score(model, [0]*len(FEATURE_NAMES)), score(model, [39]*len(FEATURE_NAMES)))
            # A calibrated low constant makes the intended first checkpoint independent of map features.
            pruner = dict(model, backend="constant", bias=-8)
            r = evaluate(read_json(RECAL), [(1, 0)], settings=Settings(pruner=pruner, milestones=(9,),min_frame=0), workers=1)
            self.assertEqual((r["pruned_count"], r["runs"][0]["through_frame"]), (1, 9))
            self.assertEqual(r["pass_rate_bounds"], [0, 1])

    def test_shadow_keeps_native_outcomes_and_records_the_first_real_cut(self):
        q = read_json(RECAL)
        m = q["map_random_seed"]
        pairs = [(q["battle_random_seed"], m), (452311954, m)]
        always = dict(task="battle_pruner", backend="constant", bias=-8, features=list(FEATURE_NAMES))
        settings = Settings(shadow_pruners={"low": always, "equal": dict(always, bias=0)},
                            threshold=.5, milestones=(9,), min_frame=0, digest=True)
        shadow = evaluate(q, pairs, workers=2, settings=settings)
        truth = evaluate(q, pairs, workers=1, settings=Settings(prefix=False, digest=True))
        hard = evaluate(q, pairs, workers=1, settings=Settings(pruner=always, threshold=.5, milestones=(9,),min_frame=0))
        audit = shadow["shadow_audit"]
        self.assertEqual((audit["settled_wins"], audit["settled_losses"], shadow["pruned_count"]), (1, 1, 0))
        self.assertEqual(audit["models"]["low"]["false_prune_rate"], 1)
        self.assertEqual(audit["models"]["equal"]["false_prune_rate"], 0)
        for row, full, cut in zip(shadow["runs"], truth["runs"], hard["runs"], strict=True):
            self.assertEqual(row["replay_sha256"], full["replay_sha256"])
            signal = row["shadow_signals"]["low"]
            self.assertEqual((signal["frame"], signal["prediction"]), (cut["through_frame"], cut["prediction"]))
            self.assertEqual(signal["frame"], 9)
            self.assertNotIn("equal", row["shadow_signals"])

    def test_shadow_excludes_ineligible_runs_and_handles_no_wins(self):
        model = dict(task="battle_pruner", features=list(FEATURE_NAMES), backend="constant", bias=0)
        settings = Settings(shadow_pruners={"model": model})
        base = dict(frame_hooks=True, outcome="loss", through_frame=300, saw_checkpoint=True, shadow_signals={})
        rows = [base, dict(base, outcome="unsettled", shadow_signals={"model": {"frame": 1}}),
                dict(base, outcome="win", frame_hooks=False, saw_checkpoint=False)]
        audit = shadow_summary({}, [(i, 0) for i in range(3)], settings, rows)
        self.assertEqual((audit["settled_losses"], audit["without_frame_hooks"], audit["unsettled_with_hooks"]), (1, 1, 1))
        self.assertIsNone(audit["models"]["model"]["false_prune_rate"])
        self.assertIsNone(audit["models"]["model"]["false_prune_wilson_95"])
        rows.append(dict(base, outcome="win", saw_checkpoint=False))
        audit = shadow_summary({}, [(i, 0) for i in range(4)], settings, rows)
        self.assertEqual((audit["settled_without_checkpoint"], audit["models"]["model"]["kept_wins"]), (1, 1))
        self.assertIsNone(audit["models"]["model"]["win_fraction_among_flagged"])

    def test_shadow_rejects_reused_seeds_and_incomplete_validation(self):
        q = read_json(RECAL)
        model = dict(task="battle_pruner", features=list(FEATURE_NAMES), backend="constant", bias=0,
                     training_seed_pairs=[[7, 12]])
        settings = Settings(shadow_pruners={"model": model})
        for pairs in ([(7, 12)], [(-7, 12)], [(4, 2), (-4, 2)]):
            with self.assertRaises(ValueError):
                evaluate(q, pairs, settings=settings)
        with self.assertRaises(ValueError):
            evaluate(q, [(1, 2)], settings=settings, early_stop=True)
        with self.assertRaises(ValueError):
            evaluate(q, [(1, 2)], settings=Settings(pruner=model, shadow_pruners={"model": model}))
        with self.assertRaises(ValueError):
            seed_pool(q, 1, pool=[[1, 2]], exclude=[(1, 2)])

    def test_rebranch_replays_discarded_offsets_but_not_a_used_draw(self):
        rng = BattleRandom(19)
        rng.advance_spawn_offsets(5)
        self.assertEqual((rng.draws, rng.dependent_draws), (10, 0))
        rng.rebranch(27)
        control = BattleRandom(27)
        for _ in range(10):
            control.next_double()
        self.assertEqual([rng.value() for _ in range(4)], [control.value() for _ in range(4)])
        with self.assertRaises(ValueError):
            rng.rebranch(28)

    def test_reused_tables_preserve_all_cli_source_records(self):
        q = read_json(ORDINARY)
        q.update(stage_id="main_02-02", squad=q["squad"][:1], actions=[dict(q["actions"][0], row=3, col=6)])
        pairs = [(927942303, 0), (2073162777, 0), (1952672847, 0)]
        cfg = Settings(prefix=False, digest=True)
        batch = evaluate(q, pairs, settings=cfg, workers=1)
        fresh = evaluate(q, pairs[-1:], settings=cfg, workers=1)
        self.assertIsNotNone(fresh["runs"][0]["through_frame"])
        self.assertEqual(batch["runs"][-1]["replay_sha256"], fresh["runs"][0]["replay_sha256"])

    def test_regression_targets_fallback_thresholds_and_frame_savings(self):
        rows = [dict(features=[float(i)]*len(FEATURE_NAMES), feature_names=list(FEATURE_NAMES),
                     battle_random_seed=i, map_random_seed=0, outcome="loss" if i else "win",
                     final_remaining_hp_ratio=i/10, final_leaks=i) for i in range(10)]
        with TemporaryDirectory() as directory:
            path = Path(directory)/"samples.jsonl"
            path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
            hp = train(path, "python")
            leaks = train(path, "python", "leaks")
            self.assertEqual((hp["target"], leaks["target"]), ("remaining-hp", "leaks"))
            self.assertAlmostEqual(score(hp, rows[8]["features"]), .8, places=2)
            self.assertAlmostEqual(score(leaks, rows[8]["features"]), 8, places=1)
            constant = dict(hp, backend="constant", bias=.25)
            constant.pop("calibration", None)
            sample = dict(frame=300, features=rows[8]["features"])
            self.assertIsNone(prune_signal(constant, sample, Settings(max_rem_hp=.25)))
            self.assertIsNotNone(prune_signal(constant, sample, Settings(max_rem_hp=.24)))
            self.assertIsNone(prune_signal(dict(leaks, backend="constant", bias=1.5), sample, Settings(max_leaks=1)))
            for row in rows:
                del row["final_remaining_hp_ratio"]
            path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
            self.assertEqual(train(path, "python")["target"], "leaks")
            with self.assertRaises(ValueError):
                train(path, "python", "remaining-hp")
        base = dict(frame_hooks=True, saw_checkpoint=True, through_frame=999, outcome="loss",
                    shadow_signals={"hp": {"frame": 300}})
        audit = shadow_summary({}, [(1,0), (2,0)], Settings(shadow_pruners={"hp": hp}),
                               [base, dict(base, outcome="win", shadow_signals={})])
        self.assertEqual(audit["models"]["hp"]["estimated_saved_frame_ratio"], 699/2000)
