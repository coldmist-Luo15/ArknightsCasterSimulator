"""Use the recorded operation sequence with a two-wave variant of the pinned level."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from arkengine.opening_replay import run_opening, _shared_scheduler_releases
from arkengine.opening_scene import PinnedTables

ROOT = Path(__file__).resolve().parents[1]


class TwoWaveTables(PinnedTables):
    wait_during_first_kill = False

    def read(self, relative):
        value = super().read(relative)
        if not relative.endswith("level_act28side_ex07.json"):
            return value
        level = deepcopy(value)
        original, = level["waves"]
        a, b = original["fragments"][:2]
        for action in a["actions"][1:]:
            action["dontBlockWave"] = True
        b["actions"] = b["actions"][:2]
        for action in b["actions"]:
            action.update(dontBlockWave=True, count=1)
        # Leave both route-0 swordsmen as the only wave blockers. The first
        # action of the next stage wave is an ordinary spawn on the same map.
        next_action = dict(a["actions"][1], count=1, preDelay=0, autoPreviewRoute=False)
        if self.wait_during_first_kill:
            a["actions"][0]["count"] = 1
        level["waves"] = [dict(original, fragments=[a] if self.wait_during_first_kill else [a,b]),
                          dict(original, fragments=[dict(preDelay=0, actions=[next_action])])]
        return level


def replay(*, wait_during_first_kill=False):
    request = json.loads((ROOT / "runs/2026-11-19-wave-schedule/request.json").read_bytes())
    tables = TwoWaveTables()
    tables.wait_during_first_kill = wait_during_first_kill
    return run_opening(request, tables=tables)


class WaveLifecycleTests(unittest.TestCase):
    def test_only_common_kills_constrain_the_scheduler(self):
        def finish(key, early, late):
            return dict(instance=key, first_possible_frame=early, scheduler_killed_by_frame=late)
        shared = _shared_scheduler_releases([dict(finishes=[finish("a", 10, 12), finish("b", 15, 15)]),
                                             dict(finishes=[finish("a", 9, 11)])])
        self.assertEqual(shared, {"a":[9, 12]})

    def test_confirmed_kills_admit_next_wave_through_opening_entry(self):
        report = replay()
        gate = report["wave_schedule"]["waves"][0]["barrier"]
        self.assertIsNone(report["wave_schedule"]["pending"])
        self.assertEqual(gate["release_frames"], {"w0-f0-a0-n0":[669, 669], "w0-f0-a0-n1":[1003, 1004]})
        self.assertEqual(gate["exit_frame"], gate["first_poll"])
        self.assertEqual(report["final"]["wave_birth_records"]["w1-f0-a0-n0"]["spawn_frame"],
                         gate["exit_frame"] + gate["post_delay_ticks"] + gate["next_wave_pre_delay_ticks"])

    def test_active_wave_keeps_fighting_while_awaiting_projected_kill(self):
        report = replay(wait_during_first_kill=True)
        gate = report["wave_schedule"]["waves"][0]["barrier"]
        self.assertLess(gate["first_poll"], 669)
        self.assertEqual(gate["exit_frame"], 669)
        self.assertEqual(report["final"]["wave_birth_records"]["w1-f0-a0-n0"]["spawn_frame"], 671)


if __name__ == "__main__":
    unittest.main()
