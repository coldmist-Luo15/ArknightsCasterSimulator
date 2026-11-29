import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.opening_spawns import first_wave_schedule, native_wave_schedule, opening_spawns

LEVELS = ROOT / "runs/2026-11-18-cn2791-gamedata/zh_CN/gamedata/levels/activities/act28side"


def level(stage="ex07"):
    return json.loads((LEVELS / f"level_act28side_{stage}.json").read_bytes())


class OpeningSpawns(unittest.TestCase):
    def test_real_opening_rows_do_not_serialize_or_double_count_preview_flags(self):
        expected = [(90, 0, 0, 0), (390, 1, 1, 0), (450, 0, 0, 1), (600, 2, 2, 0)]
        rows = opening_spawns(level())
        self.assertEqual([(r["relative_frame"], r["route_index"], r["action_index"],
                           r["occurrence_index"]) for r in rows], expected)
        self.assertTrue(all(r["frame"] is None and r["kind"] == "spawn" for r in rows))
        self.assertEqual({r["enemy_key"] for r in rows}, {"enemy_1353_esabr_2"})
        self.assertEqual(len({r["instance_id"] for r in rows}), 4)
        self.assertEqual([r["auto_preview_route"] for r in rows], [True, True, True, False])

    def test_explicit_fragment_origin_does_not_add_parent_delays_twice(self):
        d = level()
        d["waves"][0]["preDelay"] = 1.0
        d["waves"][0]["fragments"][0]["preDelay"] = 2.0
        events = opening_spawns(d, fragment_start_frame=90)
        self.assertEqual([r["frame"] for r in events], [180, 480, 540, 690])
        self.assertEqual(events, opening_spawns(d, fragment_start_frame=90))

    def test_real_cv5_preview_and_display_have_no_enemy_instances(self):
        rows = opening_spawns(level("05"), fragment_start_frame=0)
        display = [r for r in rows if r["kind"] != "spawn"]
        self.assertEqual([(r["kind"], r["frame"], r["instance_id"]) for r in display],
                         [("display_enemy_info", 0, None), ("preview", 90, None)])
        self.assertEqual(sum(r["instance_id"] is not None for r in rows), 3)

    def test_reject_unresolved_rows_before_emitting_schedule(self):
        for change in [{"hiddenGroup": "optional"}, {"randomType": "GROUP"},
                       {"actionType": "ACTIVATE_PREDEFINED"}, {"managedByScheduler": False},
                       {"preDelay": 0.01}, {"count": -1}, {"routeIndex": -1}]:
            with self.subTest(change=change):
                d = level()
                d["waves"][0]["fragments"][0]["actions"][-1].update(change)
                with self.assertRaisesRegex(ValueError, r"/waves/0/fragments/0/actions/2"):
                    opening_spawns(d)
        with self.assertRaises(ValueError):
            opening_spawns(level(), fragment_start_frame=True)

    def test_native_queue_births_previews_and_equal_delay_quicksort(self):
        report = first_wave_schedule(level(), lambda _: 0, 1/30)
        self.assertIsNone(report["pending"])
        births = [e for e in report["events"] if e["kind"] == "spawn"]
        self.assertEqual([e["frame"] for e in births[:4]], [92, 395, 456, 607])
        self.assertEqual([e["frame"] for e in report["events"] if e["fragment_index"] == 0 and e["generated"]],
                         [0, 10, 303, 313])
        self.assertEqual(report["fragments"][1]["start_frame"], 609)
        self.assertEqual([(e["frame"], e["instance_id"]) for e in births[4:6]],
                         [(1001, "w0-f1-a1-n0"), (1002, "w0-f1-a0-n0")])
        self.assertEqual([e["precreate_frame"] for e in births], [e["frame"] for e in births])
        self.assertEqual(len(births), 40)

    def test_native_delay_to_born_and_start_origin(self):
        d = level()
        f = d["waves"][0]["fragments"][0]
        f["preDelay"] = 2
        f["actions"] = [dict(f["actions"][0], count=1, autoPreviewRoute=False)]
        d["waves"][0]["fragments"] = [f]
        report = first_wave_schedule(d, lambda _: 1.5, 1/30, fragment_start_frame=60)
        self.assertEqual(report["fragments"][0]["start_frame"], 0)
        birth, = report["events"]
        self.assertEqual((birth["configured_seconds"], birth["queue_seconds"], birth["frame"]), (5, 3.5, 105))

    def test_native_safe_prefix_at_unknown_born_or_conditional_group(self):
        for kind, frame in (("hidden", 609), ("unknown_delay", 0)):
            with self.subTest(kind=kind):
                d = level()
                fragments = d["waves"][0]["fragments"]
                if kind == "hidden":
                    fragments[1]["actions"][0]["hiddenGroup"] = "optional"
                delay = (lambda _: None) if kind == "unknown_delay" else (lambda _: 0)
                q = first_wave_schedule(d, delay, 1/30)
                self.assertEqual(q["pending"]["frame"], frame)
                self.assertTrue(all(e["frame"] < frame for e in q["events"]))

    def test_blocking_callbacks_finish_before_next_fragment(self):
        d = level()
        d["waves"][0]["fragments"][0]["actions"][0]["blockFragment"] = True
        q = first_wave_schedule(d, lambda _: 0, 1/30)
        self.assertEqual([e["block_counter_after_callback"] for e in q["events"] if e["block_fragment"]], [1, 0])
        self.assertEqual(q["fragments"][1]["start_frame"], 609)
        self.assertFalse(any(e["block_fragment"] for e in q["events"] if e["generated"]))

    def test_wave_poll_exit_timeout_and_post_pre_delays(self):
        d = level()
        wave = d["waves"][0]
        action = dict(wave["fragments"][0]["actions"][0], count=1, preDelay=0, autoPreviewRoute=False,
                      autoDisplayEnemyInfo=False, dontBlockWave=False)
        wave.update(fragments=[dict(preDelay=0, actions=[action])], postDelay=.1)
        d["waves"].append(dict(wave, preDelay=.2))
        def run(**kwargs):
            return native_wave_schedule(d, lambda _: 0, 1/30, **kwargs)
        first = "w0-f0-a0-n0"
        q = run()
        self.assertEqual((q["pending"]["frame"], q["pending"]["instances"]), (12, [first]))
        for kwargs, expected in [({"wave_releases": {first: 2}}, 12),
                                 ({"wave_releases": {first: 8}}, 17), ({"enemy_counts": lambda _: False}, 12)]:
            q = run(**kwargs)
            self.assertIsNone(q["pending"])
            self.assertEqual((q["events"][-1]["instance_id"], q["events"][-1]["frame"]), ("w1-f0-a0-n0", expected))
        wave["maxTimeWaitingForNextWave"] = .2
        self.assertEqual(run()["pending"]["latest_fragment_start_frame"], 17)
        self.assertEqual(run(wave_releases={first: 88})["events"][-1]["frame"], 17)
        wave["maxTimeWaitingForNextWave"] = 0
        self.assertEqual(run()["events"][-1]["frame"], 12)
        wave["maxTimeWaitingForNextWave"] = -1
        action["dontBlockWave"] = True
        self.assertEqual(run()["events"][-1]["frame"], 12)


if __name__ == "__main__":
    unittest.main()
