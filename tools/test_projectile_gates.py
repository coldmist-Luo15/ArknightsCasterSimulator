"""Pure Python regression tests. No APK or game process is needed."""
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.projectiles import ProjectileStopState, clear_on_ranged_cast_end, stop_on_source_check


class ProjectileGates(unittest.TestCase):
    def test_base_cast_end_dispatch(self):
        for pair in product((False, True), repeat=2):
            with self.subTest(pair=pair):
                self.assertEqual(clear_on_ranged_cast_end(wait_for_projectile_invalid=pair[0], keep_on_cast_end=pair[1]),
                                 pair == (True, False))

    def test_source_gate_is_short_circuited(self):
        for flag, valid, extra in product((False, True), repeat=3):
            with self.subTest(case=(flag,valid,extra)):
                calls = []
                def source_valid():
                    calls.append('source'); return valid
                def extra_check():
                    calls.append('extra'); return extra
                result = stop_on_source_check(stop_when_source_invalid=flag, source_valid=source_valid,
                                              extra_check_to_finish=extra_check)
                self.assertEqual(calls, [] if not flag else (['source'] if valid else ['source','extra']))
                self.assertEqual(result, flag and not valid and extra)

    def test_stop_dispatch_order_and_idempotence(self):
        for stopped, eliminated, prior, end_hit, reach, valid in product((False,True), repeat=6):
            with self.subTest(case=(stopped,eliminated,prior,end_hit,reach,valid)):
                shot = ProjectileStopState(stopped,prior); calls=[]
                def target_valid():
                    calls.append('validate'); return valid
                def hit():
                    self.assertTrue(shot.has_hit_trace_target)
                    calls.append('forced_hit'); shot.stop(**inputs)  # recursive stop inside DealHitTarget
                def finish():
                    self.assertTrue(shot.stopped); calls.append('stop_tail')
                inputs = dict(eliminated=eliminated, hit_trace_at_end=end_hit, reach_at_end=reach,
                              trace_target_valid=target_valid, deal_forced_hit=hit,
                              on_reach=lambda: calls.append('reach'), finish_stop=finish)
                shot.stop(**inputs); shot.stop(**inputs)
                check_target = not stopped and not eliminated and not prior and end_hit
                expected = (['validate'] if check_target else []) + (['forced_hit'] if check_target and valid else [])
                if reach and not stopped and not eliminated: expected.append('reach')
                if not stopped: expected.append('stop_tail')
                self.assertEqual(calls, expected)
                self.assertEqual(shot.has_hit_trace_target, prior or check_target and valid)


if __name__ == '__main__':
    unittest.main()
