from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.route_timing import birth_timer, checkpoint_sequence


class RouteTimingTests(unittest.TestCase):
    def test_native_wait_subtracts_q32_until_zero(self):
        for seconds, expected in ((0,1), (1,31), (20,601), (.125,4)):
            commands=[dict(kind="WAIT_FOR_SECONDS",seconds=seconds,source="wait"),dict(kind="END")]
            native=checkpoint_sequence(commands,0,dict(row=5,col=9),timestep=.03333330154418945)
            self.assertEqual(native["next_offset"],expected)
        exact=checkpoint_sequence(commands,0,dict(row=5,col=9),timestep=.03125)
        self.assertEqual(exact["next_offset"],4)

    def test_zero_positive_and_tile_dependent_birth(self):
        for delay, expected in [(0, 1), (0.000001, 1), (0.5, 15), (1.01, 31)]:
            timer = birth_timer(dict(_delayToBorn=delay, _onlyDelayToBornOnTileStart=0))
            self.assertEqual(timer["first_default_request_update"], expected)
            self.assertIsNone(timer["first_move_frame"])
        self.assertEqual(birth_timer(dict(_delayToBorn=1, _onlyDelayToBornOnTileStart=1))["status"],
                         "unresolved")
        self.assertEqual(birth_timer({})["status"], "unresolved")

    def test_zero_wait_preserves_entry_position_then_applies_appear_offset(self):
        commands = [dict(kind="WAIT_FOR_SECONDS", seconds=0, source="wait"),
                    dict(kind="APPEAR_AT_POS", target=dict(row=7, col=6), source="out",
                         randomize_reach_offset=False, reach_offset=dict(x=0.25, y=-0.5)),
                    dict(kind="END", target=dict(row=1, col=6))]
        seq = checkpoint_sequence(commands, 0, dict(row=1.047, col=2))
        self.assertEqual([e["offset"] for e in seq["events"]], [0, 1, 1, 2])
        self.assertEqual(seq["events"][1]["position"], dict(row=1.047, col=2))
        self.assertEqual(seq["events"][2]["position"], dict(row=6.5, col=6.25))
        self.assertEqual(seq["next_command"], commands[-1])
        commands[1]["randomize_reach_offset"] = True
        partial = checkpoint_sequence(commands, 0, dict(row=0, col=0))
        self.assertEqual((len(partial["events"]), partial["next_command"]), (2, commands[1]))

    def test_wait_clock_does_not_cross_unmodeled_command(self):
        for seconds, ticks in [(1, 30), (25, 750), (0.125, 4)]:
            commands = [dict(kind="WAIT_FOR_SECONDS", seconds=seconds, source="one"),
                        dict(kind="WAIT_CURRENT_WAVE_TIME", seconds=20), dict(kind="END")]
            seq = checkpoint_sequence(commands, 0, dict(row=3, col=4))
            self.assertEqual(seq["next_offset"], ticks)
            self.assertEqual(seq["next_command"], commands[1])
