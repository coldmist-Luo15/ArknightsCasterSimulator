import unittest
from pathlib import Path
from runpy import run_path

from tools.eval_seeds import seed_pool
from tools.optimize_timeline import at_ready, comfort, local_stats, pauses, rank


def column(frame, outcomes=("win","win"), status="accepted", hp=.4):
    wins=outcomes.count("win")
    return dict(pass_rate=wins/len(outcomes), combat_unresolved_detected=False, support_only_operators=[],
                unsettled_count=0, failure_summary=dict(mean_leaks_on_fail=1, mean_key_enemy_rem_hp_ratio=hp),
                runs=[dict(outcome=s, frame_hooks=True, first_rng_frame=10, leaks=[] if s=="win" else [1],
                           key_enemy_hp_ratio=None if s=="win" else hp,
                           input_records=[dict(frame=frame,status=status)]) for s in outcomes])


class OptimizerTests(unittest.TestCase):
    def test_player_export_shows_each_optimized_action_in_pause_order(self):
        render = run_path(str(Path(__file__).resolve().parents[1]/"skills/arknights-timeline/scripts/export_timeline.py"))["render"]
        actions = [dict(frame=25, operation="撤退", anchor="看退场"), dict(frame=25, operation="部署")]
        axis = dict(title="同帧操作", setup="两手", result="结算", steps=actions)
        nodes = [dict(index=i, frame=25, node_type="deterministic", window=[25,26], precise_pause=True,
                      ready_anchor=False) for i in range(2)]
        report = dict(nodes=nodes, final_inputs_confirmed=True, pause_packs=[nodes], final_after=dict(
            unsettled_count=0, pruned_count=0, pass_count=1, evaluated_seeds=1, failure_summary=dict(failed_seeds=0)))
        ruler, table = render(axis, optimization=report)
        self.assertIn("撤退 → 部署", ruler)
        self.assertIn("看退场 | 确定性 | F25–F26 | 暂停包 1 第 1 手", table)
        self.assertIn("暂停包 1 第 2 手", table)
        self.assertIn("独立终验 1/1", table)
    def test_windows_check_seed_identity_gaps_legality_and_deterministic_precision(self):
        cells={f:column(f) for f in (15,16,17,18,19)}
        cells[18]=column(18,("loss","win"))
        cells[15]=column(15,status="rejected:insufficient_sp")
        window=local_stats(cells,17,0)
        self.assertEqual((window["window"],window["node_type"]),([16,17],"rng_sensitive"))
        self.assertEqual(comfort(dict(window=[16,17],node_type="deterministic"),17,2),0)
        self.assertGreater(comfort(window,17,2),0)
        no_win=local_stats({17:column(17,("loss","loss"))},17,0)
        self.assertIsNone(no_win["window"])
        self.assertEqual(no_win["feasible_window"],[17,17])

    def test_smooth_loss_gradient_and_disjoint_holdout(self):
        a,b=column(1,("loss",)*2,hp=.8),column(1,("loss",)*2,hp=.2)
        self.assertGreater(rank(b,.1),rank(a,.1))
        self.assertGreater(rank(column(1,("win","loss")),.1),rank(b,.1,2))
        common=seed_pool({},20,7)
        holdout=seed_pool({},100,7,exclude=common)
        self.assertFalse(set(common)&set(holdout))
        self.assertEqual(holdout,seed_pool({},100,7,exclude=common))

    def test_native_anchors_and_cross_tile_pause_order(self):
        self.assertTrue(at_ready(dict(frame=120,deployable_since=120,status="accepted")))
        self.assertFalse(at_ready(dict(frame=121,sp_ready_since=120,status="accepted")))
        actions=[dict(operator_id="a",row=1,col=1),dict(operator_id="b",row=1,col=5),
                 dict(operator_id="a",kind="skill"),dict(operator_id="a",kind="withdraw")]
        self.assertEqual([[r["index"] for r in g] for g in pauses(actions,(360,373,373,388))],[[0,1,2]])
