import unittest
from copy import deepcopy
from types import SimpleNamespace

from arkengine.action_timeline import validate_when
from tools.axis_compare import clean, settled
from tools.axis_decisions import field_evidence
from tools.axis_native import result_label
from tools.axis_relief import handoff, lethal_lock, predecessor, relief, unlock
from tools.axis_search import better, simplify, verified
from tools.axis_search_log import after_study
from tools.axis_tactics import _can_move, exchange
from tools.test_axis_solve import batch


def deploy(uid, f, previous=None):
    tests = [dict(type="deployable", actor=uid, row=1, col=f // 100)]
    if previous:
        tests.append(dict(type="deployed", actor=previous))
    return dict(
        kind="deploy",
        operator_id=uid,
        frame=f,
        row=1,
        col=f // 100,
        direction="UP",
        when=dict(start=0, delay=1, all=tests),
    )


def artillery(leave=False):
    rows = [
        dict(frame=1, kind="enemy_attack_start", source="x", targets=["A"], release_frame=11),
        dict(frame=11, kind="artillery_mark", source="x", row=1, col=2, target="A", impact_frame=101),
        dict(frame=35, kind="snow_entry_arts", operator_id="B", target="e", hp_after=0, damage=17),
        dict(frame=37, kind="snow_slow_stacks", operator_id="B", target="e"),
    ]
    if leave:
        rows.append(dict(frame=100, kind="withdraw", operator_id="A", dp=13))
    rows.append(
        dict(
            frame=101, kind="artillery_detonation", row=1, col=2, source="x", targets=["B"] if leave else ["A"]
        )
    )
    if not leave:
        rows.extend(
            [
                dict(frame=101, kind="artillery_hit", source="x", operator_id="A", hp_after=0, damage=7),
                dict(frame=101, kind="operator_defeated", operator_id="A", dp=4),
            ]
        )
    rows.append(dict(frame=150, kind="enemy_attack_start", source="x", targets=["B"]))
    return rows


class ReliefTests(unittest.TestCase):
    def test_match_detonation_and_next_lock(self):
        log = exchange(artillery(), dict(target="e"))
        self.assertEqual(len(log["hits"]), 1)
        self.assertEqual(log["hits"][0]["damage"], 17)
        self.assertEqual(log["shots"][0]["hp_after"], 0)
        lock = lethal_lock(log, log["defeated"][0])
        self.assertEqual(lock["frame"], 1)
        self.assertEqual(lock["releases"][0]["hit"]["frame"], 101)
        self.assertEqual(lock["next_lock"]["targets"], ["B"])
        record = field_evidence(artillery(True), [], {}, dict(operators=[dict(operator_id="A", name="甲")]))
        item = record["attacks"][0]["releases"][0]
        self.assertNotIn("hit", item)
        self.assertEqual(item["blast"], dict(frame=101, targets=["B"]))
        self.assertEqual(record["departures"][0]["dp"], 13)
        events = artillery()
        events[1]["row"] = 3
        log = exchange(events, dict(target="e"))
        self.assertIsNone(lethal_lock(log, log["defeated"][0]))

    def test_do_not_guess_overlapping_spells(self):
        ev = []
        for f in (1, 4):
            ev.extend(
                [
                    dict(kind="enemy_spell_start", frame=f, source="x", targets=["A"], release_frame=f + 1),
                    dict(kind="enemy_spell_release", frame=f + 1, source="x", target="A"),
                ]
            )
        ev.extend(
            [
                dict(kind="enemy_spell_hit", frame=50, source="x", operator_id="A", hp_after=0),
                dict(kind="operator_defeated", frame=50, operator_id="A"),
            ]
        )
        incident = exchange(ev, dict(target="t"))
        self.assertIsNone(lethal_lock(incident, incident["defeated"][0]))

    def test_ordinary_holder_and_overlapping_projectile_timing(self):
        from arkengine.fixed import ONE
        from tools.threat_audit import _attack_lines

        for kind in ("enemy_spell", "cocktail", "crossbow"):

            def item(f, tag, **values):
                return dict(frame=f, kind=kind + "_" + tag, source="x", holder="A", **values)

            ev = [
                item(1, "start"),
                item(3, "release", impact_frame=11),
                item(6, "start"),
                item(8, "release", impact_frame=15),
                item(11, "hit", damage_q32=ONE, hp_after_q32=3 * ONE),
                item(12, "start"),
                item(15, "hit", damage_q32=3 * ONE, hp_after_q32=0),
                dict(frame=15, kind="operator_defeated", operator_id="A"),
            ]
            trace = exchange(ev, dict(target="e"))
            self.assertEqual(trace["chains"][0]["releases"][0]["hit"]["hp_after"], 3)
            self.assertEqual(trace["incoming"][4]["damage"], 1)
            actual = lethal_lock(trace, trace["defeated"][0])
            self.assertEqual(actual["frame"], 6)
            self.assertEqual(actual["next_lock"]["frame"], 12)
            self.assertIn("F15 命中", next(_attack_lines([actual], {})))
            ev[3]["impact_frame"] = 16
            trace = exchange(ev, dict(target="e"))
            self.assertIsNone(lethal_lock(trace, trace["defeated"][0]))

    def test_multiple_hits_on_same_frame_require_evidence(self):
        rows = []
        for src in "xy":
            for f, tag in [(1, "start"), (5, "release"), (11, "hit")]:
                rows.append(dict(frame=f, kind="crossbow_" + tag, source=src, holder="A"))
        rows.append(dict(kind="operator_defeated", frame=11, operator_id="A"))

        def check():
            log = exchange(sorted(rows, key=lambda r: r["frame"]), dict(target="e"))
            return lethal_lock(log, log["defeated"][0])

        self.assertIsNone(check())
        rows[5]["hp_after_q32"] = 0
        self.assertEqual(check()["source"], "y")
        rows[2]["hp_after_q32"] = 0
        self.assertIsNone(check())

    def test_death_unlocks_stalled_chain_only_with_observation(self):
        q = dict(actions=[deploy("A", 1), deploy("B", 200, "A"), deploy("C", 300, "B")])
        before = deepcopy(q)
        board = SimpleNamespace(names={x: x for x in "ABC"})
        trace = dict(blocked={1: 215}, presence={1: []})
        single, all_deploys = list(unlock(q, board, trace))
        self.assertEqual(single[1]["actions"][1]["frame"], 216)
        self.assertEqual(predecessor(single[1]["actions"][2]), "B")
        third = all_deploys[1]["actions"][2]
        self.assertEqual(third["when"]["start"], 299)
        self.assertIsNone(predecessor(third))
        trace["presence"][1] = [(290, 320)]
        self.assertFalse(list(unlock(q, board, trace)))
        self.assertEqual(q, before)
        q["actions"][2]["when"].update(stable_frames=2)
        self.assertFalse(_can_move(q["actions"][2]))
        self.assertIsNone(predecessor(q["actions"][2]))
        self.assertEqual(handoff(q, 1, 180, chain=True)["actions"][2], q["actions"][2])

    def test_evacuate_handoff_and_actual_deployable_return(self):
        q = dict(actions=[deploy("A", 1), deploy("B", 150, "A")])
        board = SimpleNamespace(
            names={x: x for x in "AB"}, scene=SimpleNamespace(level={"mapData": {"map": [[1]]}})
        )
        trace = dict(
            exchange=exchange(artillery(), dict(target="e")),
            presence={0: [(1, 100)], 1: []},
            return_ready={0: dict(frame=333, cost=35)},
        )
        variants = {
            k: v["actions"] for k, v, _ in relief(q, board, dict(until=400), trace, {0: None, 1: None}, [], {})
        }
        action = variants["evacuate"][1]
        self.assertEqual(action["frame"], 100)
        self.assertEqual(action["when"]["delay"], 99)
        self.assertEqual(action["when"]["all"][0], dict(type="targeted", actor="A"))
        validate_when(action, actors={"A", "B"})
        self.assertEqual(variants["return"][-1]["when"]["start"], 333)
        self.assertEqual(variants["handoff"][-1]["when"]["start"], 100)
        self.assertEqual(len(variants["handoff"][-1]["when"]["all"]), 1)
        self.assertEqual(len(q["actions"]), 2)

    def test_redeployment_and_unrelated_conditions_survive_drop(self):
        q = dict(
            squad=[dict(operator_id=x) for x in "ABC"],
            actions=[deploy("A", 1), deploy("B", 200, "A"), deploy("C", 300, "B"), deploy("A", 500)],
        )
        q["actions"][-1]["when"]["start"] = 499
        item = next(iter(simplify(q, 2, ["A", "C"])))[1]
        self.assertEqual(item["actions"][-1], q["actions"][-1])
        self.assertEqual(predecessor(item["actions"][1]), "A")

    def test_no_credit_for_unconfirmed_inputs_or_mixed_environments(self):
        row = batch(0)["runs"][0]
        self.assertTrue(clean(row))
        self.assertFalse(settled(dict(row, receipt_counts={"未确认": 1})))
        self.assertFalse(settled(dict(row, scenario_inputs=["injection"])))
        self.assertTrue(settled(dict(row, through_frame=10, axis_decisions=[dict(frame=11, receipt=None)])))
        self.assertFalse(settled(dict(row, through_frame=10, axis_decisions=[dict(frame=10, receipt=None)])))
        x = batch(0)
        y = batch(0)
        y["request"]["excluded_operator_ids"] = ["a"]
        with self.assertRaises(ValueError):
            better(x, y)
        x["pairs"] = [[1, 2]]
        self.assertFalse(verified(x))
        self.assertEqual(
            result_label([dict(kind="skill_button", operator_id="char_1046_sbell2", sp=50)]), "已执行"
        )
        self.assertEqual(result_label([dict(kind="skill_button", operator_id="other", sp=50)]), "未确认")
        self.assertIn(
            "拒绝",
            result_label(
                [dict(kind="skill_button", operator_id="char_1046_sbell2", sp=50, outcome="not_discardable")]
            ),
        )

    def test_different_late_results_remain_separate(self):
        b = batch(20, 20)
        for i, r in enumerate(b["runs"]):
            r["through_frame"] = 90
            r["first_leak"].update(frame=30)
            r.update(born_at={"l": 20, "a": 1}, killed_at={("x", "y")[i]: 28}, absorbed_at={"z": 10})
        line = after_study(
            dict(question="回看", batches={"x": b}),
            [dict(wave=1, fragment=2, route="r", name="敌", instances=list("alxyz"))],
        )
        self.assertEqual(line.count("已杀 1/5"), 2)
        self.assertIn("被吸收 z", line)
        self.assertIn("已出现未确认击杀 l", line)
        self.assertIn("未见进场记录", line)
