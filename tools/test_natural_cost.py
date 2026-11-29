import unittest

from arkengine.fixed import ONE
from arkengine.natural_cost import NaturalCostClock
from arkengine.skill_recovery import READY_EPSILON


STEP = 143165440 / ONE


class NaturalCostTests(unittest.TestCase):
    def test_native_credit_and_ruler_boundary(self):
        clock = NaturalCostClock(1, STEP)
        expected = [30, 300, 331, 361, 1048892, 2097483]
        self.assertEqual([clock.credit_frame(n) for n in (1, 10, 11, 12, 34963, 69916)], expected)
        frames = {}
        credits = []
        for frame in range(362):
            if clock.advance(frame):
                credits.append(frame)
            if frame in (0, 299, 300, 329, 330, 331, 332, 361):
                frames[frame] = clock.bar(0, 99)["ruler_display"]
        self.assertEqual(credits, [*range(30, 301, 30), 331, 361])
        self.assertEqual(frames, {0:"0/29", 299:"29/29", 300:"0/30", 329:"29/30",
                                 330:"30/30", 331:"0/29", 332:"1/29", 361:"0/29"})

    def test_native_period_is_float32_and_threshold_is_strict(self):
        clock = NaturalCostClock(1.3, STEP)
        self.assertEqual((clock.period, clock.credit_frame(8), clock.credit_frame(9)), (5583457280, 312, 352))
        self.assertEqual([NaturalCostClock(1.25, STEP).credit_frame(n) for n in (1, 2, 9, 10)], [38, 75, 338, 376])
        clock.remaining = clock.step + READY_EPSILON
        self.assertEqual(clock.advance(1), 0)
        self.assertEqual(clock.advance(2), 1)
        short = NaturalCostClock(0.01, STEP)
        self.assertEqual(short.advance(1), 3)
