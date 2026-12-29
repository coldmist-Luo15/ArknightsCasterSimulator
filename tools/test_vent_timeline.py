from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.device_timeline import _lin_sp_interval, channel_offsets, lin_joint_sp, vent_timeline
from arkengine.blacksteel_threats import _bombardier_target, _gunner_route, _trigger_frames, _within_steal_radius
from arkengine.bombardier_attack import first_shot, shell_attack
from arkengine.enemy_aura import ResistanceAura
from arkengine.enemy_resistance import overload_resistance_bounds
from arkengine.fixed import ONE
from arkengine.health_bounds import HealthBounds
from arkengine.lin_interactions import LIN
from arkengine.mystic_projectiles import _receiver_positions
from arkengine.opening_scene import PinnedTables, load_opening_scene
from arkengine.volley_damage import PositionCursor, PositionIndex, _position_samples


class VentHistoryTests(unittest.TestCase):
    def test_projectile_track_and_splash_share_only_one_final_history(self):
        history = {1:[("free_motion_sample", dict(instance_id="a", row=1, col=2, active_ticks=1))],
                   4:[("checkpoint_begin", dict(instance_id="a", disappeared=True, position=dict(row=1, col=3)))],
                   6:[("post_wait_motion_sample", dict(instance_id="a", row=3, col=2, active_ticks=1))],
                   8:[("route_end_in_range", dict(instance_id="a"))]}
        index = PositionIndex(history)
        reference = _receiver_positions("a", history, 1, 9)
        track = _receiver_positions("a", index, 1, 9)
        self.assertEqual(track[3], (1,2))
        self.assertEqual(index.cursor.through, 3)
        for frame in (0, 1, 3, 5, 9, 7, 6, 4, 11):
            self.assertEqual(track.get(frame), reference.get(frame))
        active, hidden = {}, {}
        frames = {2,4,7,8}
        points = _position_samples(index, frames, active, hidden)
        expect_active, expect_hidden = {}, {}
        self.assertEqual(points, _position_samples(history, frames, expect_active, expect_hidden))
        self.assertEqual((active, hidden), (expect_active, expect_hidden))
        points[2].clear()
        hidden[4].clear()
        active[7].clear()
        self.assertEqual(track[2], (1,2))
        self.assertEqual(index.at(4)[2], {"a":(1,3)})
        self.assertEqual(index.at(7)[1], {"a"})
        self.assertEqual(_position_samples(PositionIndex({}), {2}), {2:{}})

    def test_adjacent_refresh_reads_only_the_new_trajectory(self):
        def step(x):
            return "free_motion_sample", dict(instance_id="a", row=1, col=x, active_ticks=1)

        history = {0:[step(0)], 1:[step(1)], 2:[step(2)]}
        cursor = PositionCursor(history)
        active, hidden = {}, {}
        first = cursor.sample({0,1}, active, hidden)
        self.assertEqual(first[1]["a"], (1,1))
        history[2] = [step(1.5)]
        history[3] = [("checkpoint_begin", dict(instance_id="a", disappeared=True, position=dict(row=1, col=2)))]
        history[4] = [step(3)]
        history[5] = [("route_end_in_range", dict(instance_id="a"))]
        self.assertEqual(cursor.sample({1,2}, active, hidden), {1:{"a":(1,1)}, 2:{"a":(1,1.5)}})
        later = cursor.sample({3,4,5}, active, hidden)
        self.assertEqual(later, {3:{"a":None}, 4:{"a":(1,3)}, 5:{}})
        self.assertEqual((hidden[3], hidden[4], active[3], active[4], active[5]),
                         ({"a":(1,2)}, {}, set(), {"a"}, set()))
        self.assertEqual(cursor.ended, {"a"})
        self.assertEqual(_position_samples(history, {3,4,5}), later)
        with self.assertRaises(ValueError):
            cursor.sample({4})

    def test_aura_extension_matches_rebuilding_on_corrected_positions(self):
        spawned = {k:dict(enemy=k, spawn_frame=0) for k in ("caster", "target")}

        def aura(data):
            return ResistanceAura(spawned, data, ["caster"], {"target":0.2}, 2.5, 30)

        def step(k, x):
            return "free_motion_sample", dict(instance_id=k, row=1, col=x, active_ticks=1)

        history = {0:[step("caster", 0), step("target", 2)], 2:[step("target", 5)]}
        trace = aura({})
        trace.extend_to(history, 1)
        history[2] = [step("target", 2.1)]
        history[4] = [("route_end_in_range", dict(instance_id="caster"))]
        history[7] = [("range_motion_unresolved", dict(instance_id="target"))]
        full = aura(history)
        for f in (2,3,4,5,6,7):
            trace.extend_to(history, f)
            self.assertEqual(trace.bonus_bounds("target", f), full.bonus_bounds("target", f))
        self.assertEqual(trace.bonus_bounds("target", 3), (30,30))
        self.assertEqual(trace.bonus_bounds("target", 6), (0,0))
        self.assertIsNone(trace.position("target", 7))
        with self.assertRaises(ValueError):
            trace.extend_to(history, 2)


class VentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()
        cls.scene = load_opening_scene(tables=cls.tables, stage_id="act28side_ex07")
        cls.step = int(cls.tables.fixed_timestep() * ONE)

    def test_tenth_second_and_exact_divisor(self):
        self.assertEqual(channel_offsets(self.step, 10 * ONE, ONE, ONE), (list(range(0, 301, 30)), 301))
        self.assertEqual(channel_offsets(ONE // 32, 10 * ONE, ONE, ONE), (list(range(0, 289, 32)), 320))

    def test_lin_rolls_change_sp_before_input_only_for_objects_hits(self):
        sp = dict(deployment_frame=0, cost=2, initial_sp=0, step_q32=self.step, modifier_changes=[],
                  hit_recovery=dict(rolls=[dict(probability=.75, sp=2)]),
                  buttons=[dict(frame=1, outcome="rejected")])
        shell = dict(frame=1, source="gun", ignore_for_sp=False)
        devices = dict(devices={})
        uncertain = lin_joint_sp(sp, devices, [shell], 1, [], 1)["buttons"][0]
        self.assertEqual(uncertain["reachable_state_counts"], dict(begin_animation=1,rejected=1))
        for success, expected in ((False,"rejected"),(True,"begin_animation")):
            fixed = dict(sp, lin_hit_talent_success=success)
            attempt = lin_joint_sp(fixed, devices, [shell], 1, [], 1)["buttons"][0]
            self.assertEqual(attempt["possible_outcomes"], [expected])
        pulse = dict(frame=1, contacts=[dict(target_id=LIN)])
        vents = dict(devices=dict(vent=dict(pulses=[pulse])))
        attempt = lin_joint_sp(fixed, vents, [], 1, [], 1)["buttons"][0]
        self.assertEqual(attempt["possible_outcomes"], ["rejected"])

    def test_periodic_energy_retains_clock_remainder_and_uses_unit_centers(self):
        ticks = sorted(_trigger_frames(100,1,700,2,self.step))
        self.assertEqual(ticks[:6], [160,220,280,340,400,461])
        self.assertEqual(ticks[8], 641)
        self.assertTrue(_within_steal_radius((0,0),(0,2.2),2.2))
        self.assertFalse(_within_steal_radius((0,0),(0,2.25),2.2))

    def test_bombardier_shot_relative_to_confirmed_cast_entry(self):
        from arkengine.blacksteel_threats import BOMBER
        lin = dict(operator_id=LIN,row=3,col=7,frame=10)
        ebenholz = dict(operator_id="char_4046_ebnhlz",row=3,col=3,frame=2)
        for start in (20,170):
            shot = first_shot(self.tables,self.scene,"cannon",BOMBER,start,(2.0168,9.6672),lin,
                              [(lin,.25),(ebenholz,.25)],{LIN:"defaultskin"},True)
            self.assertEqual((shot["baked_event_frame"],shot["release_frame"],shot["impact_frame"]),
                             (start+31,start+32,start+43))
            self.assertEqual(shot["affected_operators"],[LIN])
            self.assertFalse(shot["ignore_for_sp"])
            self.assertEqual(shot["cast_end_frame"],start+60)
            self.assertEqual(shot["next_ready_frame"],start+135)
        self.assertAlmostEqual(shell_attack(self.tables,self.scene,BOMBER,15)/ONE,687.5,places=4)

    def test_bombardier_search_intersects_bodies_then_ranks_deployment(self):
        lin = dict(operator_id=LIN,row=3,col=7,frame=10)
        eben = dict(operator_id="char_4046_ebnhlz",row=3,col=3,frame=2)
        for order in ([(lin,.25),(eben,.25)],[(eben,.25),(lin,.25)]):
            self.assertEqual(_bombardier_target(15,(3,9.84),2.6,order),(lin,None))
            self.assertEqual(_bombardier_target(15,(3,9.86),2.6,order),(None,None))
            self.assertEqual(_bombardier_target(6,(3,5),2.6,order),(eben,None))
            self.assertEqual(_bombardier_target(15,(3,5),2.6,order),(lin,None))

    def test_bombardier_impact_on_its_source_removal_tick(self):
        from arkengine.blacksteel_threats import BOMBER, bomber_frontier
        from arkengine.lin_interactions import AXE
        birth = dict(instance_id="gun", frame=0, enemy_key=BOMBER)
        lin = dict(operator_id=LIN, row=3, col=7, frame=0)
        for removed, late, delivered in ((43, True, True), (43, False, False), (42, True, False),
                                        (32, False, False), (33, False, False)):
            history = {t: [("free_motion_sample", dict(instance_id="gun", active_ticks=t, row=4.2426, col=6.0169))]
                       for t in (0,1)}
            report = bomber_frontier(self.tables, self.scene, {"gun":birth}, history, [lin], {"gun":removed},
                50, AXE, 1, operator_skins={LIN:"defaultskin"}, radii={"gun":.25}, devices={}, pulses={}, boards={},
                motion=dict(first_born_tick_delay_frames=1, continued_move_position_rounding=True),
                coroutine_deaths={("gun", removed)} if late else set())
            if delivered:
                shot, = report["shots"]
                self.assertEqual((shot["impact_frame"], shot["source_removal_after_impact"]), (43, "COROUTINES"))
                self.assertIsNone(report["pending"])
            elif removed < 33:
                self.assertEqual(report["shots"], [])
                self.assertIsNone(report["pending"])
                self.assertEqual(report["interrupts"][0]["reason"], "source_removed_before_release")
                self.assertEqual(history[1][0][0], "enemy_attack_hold")
            else:
                self.assertEqual(report["pending"]["reason"], "bombardier_source_lifetime_at_impact")

    def test_vent_slow_during_attack_preserves_bombardier_cooldown_and_resumes_walking(self):
        from arkengine.opening_replay import run_opening
        request = json.loads((ROOT/"runs/2026-11-19-mode-replay/post-cap-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        actions = [a for a in request["actions"] if a["frame"] <= 4540]
        record = run_opening(dict(request,end_frame=4540,actions=actions),tables=self.tables)
        timeline = record["device_timeline"]["first_enemy_effect"]
        bomber = timeline["bombardier"]
        source = bomber["shots"][0]["source"]
        hits = [r for r in timeline["effects"] if r["instance_id"] == source]
        shots = [s for s in bomber["shots"] if s["source"] == source]
        during = next(s for s in shots if s["acquire_frame"] <= hits[0]["frame"] <= s["cast_end_frame"])
        following = shots[shots.index(during)+1]
        self.assertEqual(hits[0]["position"], list(during["source_position"]))
        self.assertEqual(hits[0]["energy_after"],hits[0]["energy_before"]+1)
        self.assertEqual(hits[0]["slowed_movement_through_if_no_refresh"],hits[0]["frame"]+31)
        self.assertEqual(following["acquire_frame"],during["next_ready_frame"])
        self.assertNotEqual(following["source_position"],during["source_position"])
        self.assertIsNotNone(following["scaled_attack_q32"])

    def test_gunner_stun_before_and_after_release(self):
        birth = dict(instance_id="gun",frame=0)
        original = {f:[("free_motion_sample",dict(instance_id="gun",row=3,col=9-f*.01,
                    active_ticks=f,velocity=[0.,-.3]))] for f in range(20)}
        def acquire(frame, p):
            return dict(acquire_frame=frame,cast_end_frame=frame+6,next_ready_frame=frame+15,
                        release_frame=frame+3,source_position=p), None
        for tick, fired in ((3,False),(4,False),(5,True)):
            stun = dict(instance_id="gun",frame=tick,duration_ticks=4)
            route,shots,_,interrupts,applied,pending = _gunner_route(self.tables,self.scene,birth,original,18,19,acquire,
                dict(first_born_tick_delay_frames=1),.25,{},{},{},{tick:stun})
            self.assertIsNone(pending)
            self.assertEqual(applied,[stun])
            self.assertEqual(interrupts[0]["projectile_released"],fired)
            self.assertEqual([s["acquire_frame"] for s in shots],[1,16] if fired else [16])
            self.assertEqual(route[tick+4][0][1]["active_ticks"],1)

    def test_uncertain_aura_gives_enclosing_hp_and_requires_survival_for_precredit(self):
        h = HealthBounds(self.scene, {"unit": dict(enemy="enemy_1353_esabr_2")})
        h.history = {"unit": {1: 300 * ONE}}
        h.lower_history = {"unit": {1: 195 * ONE}}
        event = dict(frame=5, instance_id="unit", damage_q32=None, damage_bounds_q32=[140*ONE,200*ONE])
        self.assertEqual(h.before_projectile_hits(4,6,[event])[2], [])
        self.assertTrue(h.apply_device_hit(event))
        self.assertEqual(h.interval_snapshot()["unit"][-1], dict(frame=5, hp_lower_q32=0, hp_upper_q32=160*ONE))
        h.lower_history["drone"] = {1:ONE}
        event["guaranteeing_aura_sources"] = ["drone"]
        self.assertEqual(h._device_damage(event), (140*ONE,140*ONE))

    def test_bombardier_drain_axe_steal_and_dead_target_excluded_from_live_vent(self):
        from arkengine.opening_replay import run_opening
        request = json.loads((ROOT/"runs/2026-11-19-lin-skill/joint-late-case.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        request["end_frame"] = 2803
        timeline = run_opening(request)["device_timeline"]["first_enemy_effect"]
        events = timeline["bombardier"]["energy_events"]
        self.assertEqual([(e["frame"],e["kind"]) for e in events], [(2699,"steal"),(2706,"self_drain"),(2759,"steal")])
        self.assertEqual([events[0]["source_after"],events[0]["donor_after"],events[1]["after"]],[5,24,23])
        walker = "w0-f4-a0-n0"
        hit, = [e for e in timeline["effects"] if (e["instance_id"],e["frame"]) == (walker,2764)]
        self.assertEqual(hit["resistance_bounds"], [0,0])
        self.assertFalse(any(e["instance_id"]==walker and e["frame"]>2771 for e in timeline["effects"]))

    def test_walker_surviving_stun_keeps_velocity_and_resumes_at_current_vent_speed(self):
        from arkengine.routes import compile_route
        from arkengine.vent_motion import _walk_tick
        key = "enemy_1353_esabr_2"
        route = compile_route(self.scene,8,key)
        command = route["commands"][-1]
        last = dict(instance_id="living",row=5.113,col=6.,velocity=[-.135,0.],active_ticks=100,leg_end=False)
        leg = dict(route=route,command=command,last=last,steering=self.tables.enemy_steering(key),
                   state="slowed",alias="vent",frame=10,travel=dict(arrival_ticks=10),slowed_attribute=.27,
                   slow_through=122,kind="exit_motion_sample",start=last)
        dt = self.tables.fixed_timestep()
        hold, err = _walk_tick(self.scene,leg,100,dt,hold_until=131)
        self.assertIsNone(err)
        self.assertEqual((hold[0][1]["row"],hold[0][1]["resume_move_frame"]),(5.113,131))
        for tick in range(101,131):
            if tick == 120:
                leg["slow_through"] = 151
            self.assertEqual(_walk_tick(self.scene,leg,tick,dt),([],None))
        resume, err = _walk_tick(self.scene,leg,131,dt)
        self.assertIsNone(err)
        self.assertAlmostEqual(resume[0][1]["row"],5.1085,places=4)
        self.assertAlmostEqual(resume[0][1]["velocity"][0],-.135)

    def test_external_hit_before_and_after_poll(self):
        alias = "trap_124_eradio#3"
        for phase, first in (("before_objects", 1441), ("after_objects", 1442)):
            hits = [dict(alias=alias, frame=1441, phase=phase), dict(alias=alias, frame=1450, phase="after_objects")]
            devs = vent_timeline(self.tables, self.scene, 1501, received_hits=hits)["devices"]
            self.assertEqual(devs[alias]["casts"], [first])
            self.assertEqual(devs["trap_124_eradio#1"]["casts"], [1501])
            self.assertTrue(devs[alias]["hits"][1]["stopped"])

    def test_target_occupancy_barrier_energy(self):
        def targets(alias, frame):
            return [dict(id=LIN, row=3, col=7, radius=0, eligible=True, ground=True, marked=False, side="ally",
                         hp_q32=2048*ONE, resistance_q32=15*ONE, ordinary_damage=True,
                         barrier_threshold_q32=200*ONE, barrier_active=True),
                    dict(id="enemy", row=3, col=4, radius=.1, eligible=True, ground=True, marked=True, overloaded=False),
                    dict(id="air", row=3, col=4, radius=.1, eligible=True, ground=False),
                    dict(id="machine", row=3, col=4, radius=.1, eligible=True, ground=True, entity_category=2)]
        devs = vent_timeline(self.tables, self.scene, 1501, targets_at=targets)["devices"]
        contacts = devs["trap_124_eradio#3"]["pulses"][0]["contacts"]
        self.assertEqual([r["target_id"] for r in contacts], [LIN, "enemy"])
        self.assertEqual(contacts[0]["barrier"]["hp_loss_q32"], 0)
        self.assertEqual(contacts[0]["talent_roll"], "pending_battle_die")
        self.assertNotIn("slow_buff", contacts[0])
        self.assertEqual(contacts[1]["energy"]["requested_add"], 1)
        self.assertEqual(devs["trap_124_eradio#1"]["pulses"][0]["contacts"], [])

    def test_button_precedes_same_frame_vent_and_rng_branches(self):
        def run(button):
            sp = dict(initial_sp=30, cost=50, deployment_frame=1050,
                      hit_recovery=dict(rolls=[dict(sp=2, probability=.75)]), buttons=[dict(frame=button)])
            return _lin_sp_interval(sp, {1501:1, 1531:1}, 1651, {1531}, self.step)
        earlier = run(1531)
        self.assertEqual(earlier["buttons"][0]["possible_outcomes"], ["rejected"])
        self.assertEqual(earlier["first_possible_ready"], 1531)
        after = run(1532)
        self.assertEqual(after["buttons"][0]["possible_outcomes"], ["rejected", "begin_animation"])
        self.assertEqual(after["through_frame"], 1531)

    def test_device_damage_shares_previous_hp_and_outstanding_projectiles_stop(self):
        h = HealthBounds(self.scene, {"unit": dict(enemy="enemy_1353_esabr_2")})
        h.history = {"unit": {20: 230 * ONE}}
        h.lower_history = {"unit": {20: 180 * ONE}}
        event = dict(frame=25, instance_id="unit", damage_q32=200*ONE)
        h.last_projected_impact = 26
        self.assertFalse(h.apply_device_hit(event))
        h.last_projected_impact = 25
        self.assertTrue(h.apply_device_hit(event))
        self.assertEqual(h.interval_snapshot()["unit"][-1], dict(frame=25, hp_lower_q32=0, hp_upper_q32=30*ONE))

    def test_nonlethal_vent_before_projectile_applies_once_to_later_hp_bounds(self):
        h = HealthBounds(self.scene, {"unit": dict(enemy="enemy_1353_esabr_2")})
        h.history = {"unit": {20: 1000*ONE, 25: 900*ONE, 30: 750*ONE}}
        h.lower_history = {"unit": {20: 950*ONE, 25: 850*ONE, 30: 700*ONE}}
        h.last_projected_impact = 30
        event = dict(frame=25, instance_id="unit", damage_q32=200*ONE)
        self.assertTrue(h.apply_device_hit(event))
        self.assertEqual(h.history["unit"], {20:1000*ONE, 25:700*ONE, 30:550*ONE})
        self.assertEqual(h.lower_history["unit"], {20:950*ONE, 25:650*ONE, 30:500*ONE})

    def test_second_pulse_resamples_curved_route_and_two_vents_hit_independently(self):
        from arkengine.opening_replay import run_opening
        request = json.loads((ROOT/"runs/2026-11-19-mode-replay/later-buttons-request.json").read_bytes())
        request["clock"]["cost_model"] = "uniform_frames"  # Archived P146 input clock.
        replay = run_opening(request)
        timeline = replay["device_timeline"]["first_enemy_effect"]
        effects = timeline["effects"]
        first, second = "w0-f1-a0-n0", "w0-f1-a1-n0"
        second_pulse = {e["instance_id"]:e for e in effects if e["frame"] == 1531}
        self.assertEqual((second_pulse[first]["energy_after"], second_pulse[second]["energy_after"]), (2, 1))
        # APPEAR finishes at F1369. There are 132 ordinary steps before the first debuff.
        self.assertAlmostEqual(second_pulse[first]["position"][0], 7 - 132*.015 - 30*.0045, places=4)
        curved = next(e for e in effects if e["frame"] == 1561 and e["instance_id"] == second)
        self.assertAlmostEqual(curved["position"][0], second_pulse[second]["position"][0] - 30*.0045, places=4)
        self.assertEqual([e["alias"] for e in effects if e["frame"] == 1591 and e["instance_id"] == first],
                         ["trap_124_eradio#1"])
        overlap = [e for e in effects if e["frame"] == 1621 and e["instance_id"] == first]
        self.assertEqual({e["alias"] for e in overlap}, {"trap_124_eradio#1", "trap_124_eradio#2"})
        self.assertEqual([e["energy_after"] for e in overlap], [5, 6])
        self.assertEqual({e["slowed_movement_through_if_no_refresh"] for e in overlap}, {1652})
        self.assertFalse(any(e["instance_id"] == first and e["frame"] > 1657 for e in effects))
        self.assertEqual(overload_resistance_bounds(timeline, second, 1772), (0,0))
        self.assertEqual(overload_resistance_bounds(timeline, second, 1772, phase="COROUTINES"), (0,30))
        self.assertEqual(overload_resistance_bounds(timeline, second, 1773), (30,30))
        loaded = next(e for e in effects if e["instance_id"] == second and e["frame"] == 1801)
        self.assertEqual((loaded["resistance"], loaded["energy_after"], loaded["damage_q32"]), (30,10,601295408000))
        self.assertGreaterEqual(timeline["through_frame"], request["end_frame"])
        for branch in replay["mode_replay"]["scenarios"]:
            hp = branch["replay"]["hp_intervals"][first]
            hits = [e for e in effects if e["instance_id"] == first and e["frame"] <= 1651]
            self.assertEqual(len(hits), 7)
            self.assertEqual(next(r["hp_upper_q32"] for r in hp if r["frame"]==1651),
                             6000 * ONE - sum(e["damage_q32"] for e in hits))


if __name__ == "__main__":
    unittest.main()
