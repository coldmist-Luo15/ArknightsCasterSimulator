import unittest

from arkengine.battle_random import BattleRandom
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import execute_caster_event
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables


class NymphBattleTests(unittest.TestCase):
    def test_ground_fear_uses_a_turn_then_resumes_original_route(self):
        import json
        from pathlib import Path
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.fear_navigation import GroundFearNavigation
        from arkengine.opening_scene import load_opening_scene
        from arkengine.continuous_ranged import prepare_continuous_ranged

        def durable_wave(*args, **kwargs):
            setup=prepare_continuous_ranged(*args, **kwargs)
            for receiver in setup[-1].stats.values():
                receiver["hp"]=1000000
            return setup

        tables=PinnedTables()
        scene=load_opening_scene(tables=tables,stage_id="sub_03-3-1")
        nav=GroundFearNavigation(scene)
        self.assertEqual(nav.probe((1,3),(4,5)),(True,5))
        self.assertEqual(nav.probe((1,3),(5,5)),(True,6))
        self.assertEqual(nav.get_map((4,5))[1][(1,3)],(1,4))
        self.assertEqual(nav.probe((2,3),(4,5)),(False,None))

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-nymph-s2-x.json").read_bytes())
        place,button=request["actions"]
        request.update(end_frame=2130,battle_random_seed=74,map_random_seed=19,
                       actions=[dict(place,row=3,direction="RIGHT"),dict(button,frame=1450)])
        with patch("arkengine.nymph_stage.prepare_continuous_ranged",side_effect=durable_wave):
            result=run_caster_stage(tables,request)
        self.assertEqual(result["stop"],"stage_defeat")
        pick=[e for e in result["events"] if e["kind"]=="fear_checkpoint"]
        self.assertEqual([(e["frame"],e["origin"],e["destination"]) for e in pick[:3]],
                         [(1466,(3,5),(3,6)),(1526,(3,6),(3,6)),(1538,(3,6),(6,8))])
        self.assertEqual(pick[-1]["trials"][-1]["dist_to_final"],5)
        back,=[e for e in result["events"] if e["kind"]=="fear_return_to_route"]
        self.assertEqual((back["frame"],back["target"],back["original_goal"]),(1617,pick[0]["target"],(1,5)))
        self.assertGreater(back["position"][0],4)
        resumed,=[e for e in result["events"] if e["kind"]=="fear_resume_checkpoint"]
        self.assertEqual((resumed["frame"],resumed["target"],resumed["goal"]),(1815,back["target"],(1,0)))
        escaped,=[e for e in result["escapes"] if e["instance"]==back["target"]]
        self.assertEqual(escaped["frame"],2115)
        blast,=[e for e in result["events"] if e["kind"]=="splash_query"]
        self.assertIn(back["target"],blast["feared_positions"])
        self.assertNotEqual(tuple(blast["center"]),blast["feared_positions"][back["target"]])

    def test_stage_two_charges_share_receiver_and_restore_ordinary_attack(self):
        import json
        from copy import deepcopy
        from pathlib import Path
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.continuous_ranged import prepare_continuous_ranged

        def durable_immune_wave(*args, **kwargs):
            setup=prepare_continuous_ranged(*args, **kwargs)
            world=setup[-1]
            world.scene.enemies=deepcopy(world.scene.enemies)
            for enemy in world.scene.enemies.values():
                enemy["attributes"]["fearedImmune"]["m_value"]=True
            for receiver in world.stats.values():
                receiver["hp"]=20000
            return setup

        root=Path(__file__).resolve().parents[1]/"examples"
        request=json.loads((root/"S3-6-nymph-s2-x.json").read_bytes())
        request["squad"][0]["module"]="Y"
        deploy,button=request["actions"]
        request["actions"]=[deploy,*(dict(button,frame=f) for f in (1620,1652,1654))]
        request["end_frame"]=1740
        with patch("arkengine.nymph_stage.prepare_continuous_ranged",side_effect=durable_immune_wave):
            result=run_caster_stage(PinnedTables(),request)
        self.assertEqual(result["stop"],"horizon")
        self.assertEqual([(a["cast_frame"],a["sp_before"],a["sp_after"]) for a in result["casts"]],
                         [(1620,24,12),(None,12,12),(1654,12,0)])
        hits=[e for e in result["events"] if e["kind"]=="primary_hit"]
        self.assertEqual([e["frame"] for e in hits],[1636,1669])
        self.assertEqual(hits[0]["target"],hits[1]["target"])
        ordinary=next(e for e in result["events"] if e["kind"]=="ordinary_hit" and e["frame"]>1669)
        self.assertEqual((ordinary["frame"],ordinary["target"]),(1710,hits[0]["target"]))
        self.assertLess(ordinary["hp_q32"],hits[1]["hp_q32"])
        faster=next(e for e in result["y_recovery"] if e["kind"]=="period_changed")
        self.assertEqual(faster["frame"],1645)
        restored=next(e["frame"] for e in result["y_recovery"] if e["kind"]=="natural_sp" and e["frame"]>1654)
        self.assertGreaterEqual(restored,1689)
        self.assertLess(restored,1718)

    def test_stage_s2_withdrawal_stops_primary_or_delayed_splash(self):
        import json
        from pathlib import Path
        from arkengine.caster_stage import run_caster_stage

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/S3-6-nymph-s2-x.json").read_bytes())
        for frame,hit_frames,stopped in ((1635,[],(1,False)),(1636,[1636],(0,True))):
            with self.subTest(frame=frame):
                withdraw=dict(kind="withdraw",frame=frame,phase="after_tick",operator_id="char_4146_nymph")
                result=run_caster_stage(PinnedTables(),dict(request,actions=[*request["actions"],withdraw]))
                self.assertEqual(result["stop"],"horizon")
                self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="primary_hit"],hit_frames)
                self.assertFalse(any(e["kind"]=="splash_query" for e in result["events"]))
                event,=[e for e in result["events"] if e["kind"]=="withdraw"]
                self.assertEqual((event["cancelled_primary"],event["cancelled_splash"]),stopped)

    def test_stage_s3_restores_default_mode_and_attack(self):
        import json
        from pathlib import Path
        from arkengine.caster_stage import run_caster_stage

        request=json.loads((Path(__file__).resolve().parents[1]/"examples/SK-3-nymph-s3-y.json").read_bytes())
        request["end_frame"]=3900
        result=run_caster_stage(PinnedTables(),request)
        self.assertEqual((result["stop"],result["skill_end_frame"],result["first_unblocked_recovery_tick"]),
                         ("horizon",3858,3860))
        restore,=[e["frame"] for e in result["events"] if e["kind"]=="restore_default_mode"]
        self.assertEqual(restore,3859)
        first=next(e for e in result["events"] if e["kind"]=="ordinary_hit" and e["frame"]>restore)
        self.assertEqual((first["frame"],first["attack_q32"]),(3887,847*ONE))

    def test_stage_firing_uses_prior_side_for_vertical_aim_and_one_side_for_volley(self):
        import json
        from pathlib import Path
        from unittest.mock import patch
        from arkengine.caster_stage import run_caster_stage
        from arkengine.continuous_ranged import prepare_continuous_ranged

        examples=Path(__file__).resolve().parents[1]/"examples"
        cases=(
            ("S3-6-nymph-s2-x.json",1620,1642,"LEFT","primary",{"w0-f0-a0-n0":(1.,3.)},-1,[1634]),
            ("SK-3-nymph-s3-y.json",2809,2840,"DOWN","s3",{"w0-f1-a2-n0":(3.,6.),"w0-f1-a3-n2":(3.,4.)},1,[2826,2827]),
        )
        for file,first,end,direction,kind,positions,sign,impacts in cases:
            def controlled_positions(*args,**kwargs):
                prepared=prepare_continuous_ranged(*args,**kwargs)
                world=prepared[-1]
                for frame in range(first,end+1):
                    for key in positions.keys() & world.active[frame]:
                        world.positions[frame][key]=positions[key]
                return prepared

            request=json.loads((examples/file).read_bytes())
            request["actions"][0]["direction"]=direction
            request["end_frame"]=end
            with self.subTest(skill=kind), patch("arkengine.nymph_stage.prepare_continuous_ranged",side_effect=controlled_positions):
                result=run_caster_stage(PinnedTables(),request)
                self.assertEqual(result["stop"],"horizon")
                releases=[e for e in result["events"] if e["kind"]==kind+"_release"]
                self.assertEqual({e["target"] for e in releases},positions.keys())
                self.assertEqual({(e["view"],e["face_sign"]) for e in releases},{("Front",sign)})
                self.assertEqual([e["frame"] for e in result["events"] if e["kind"]==kind+"_hit"],impacts)

    def test_ordinary_shot_in_flight_when_s3_begins(self):
        import json
        from pathlib import Path
        from arkengine.caster_stage import run_caster_stage

        tables = PinnedTables()
        request = json.loads((Path(__file__).resolve().parents[1]/"examples/SK-3-nymph-s3-y.json").read_bytes())
        for press, active_on_hit in ((2728, True), (2729, False)):
            tables.begin_scene()
            request["actions"][1]["frame"] = press
            result = run_caster_stage(tables,request)
            self.assertEqual(result["cast"]["spell_frame"],press+9)
            release, = [e for e in result["events"] if e["frame"]==2727 and e["kind"]=="ordinary_release"]
            hit, = [e for e in result["events"] if e["frame"]==2738 and e["kind"]=="ordinary_hit"]
            self.assertEqual(hit["target"],release["target"])
            self.assertAlmostEqual(hit["attack_q32"]/ONE,2710.4 if active_on_hit else 847,places=3)
            self.assertEqual(hit["damage_q32"],hit["arts_damage_q32"])
            self.assertIsNone(hit["elemental_damage"])

    def test_retained_projectile_action_with_live_source_in_shared_receiver(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables,"妮芙",3,"Y")
        uid = card["operator_id"]
        event = dict(frame=1,end_frame=6,kind="enemy_elements",nymph=dict(talent_attached=False,s3_active=True),
            enemy=dict(enemy_level="NORMAL",hp_q32=300000*ONE,base_arts_resistance_q32=0),
            source_loadouts={"黑键":dict(operator="黑键",skill=3,module="D")},
            hits=[dict(frame=1,phase="before_receiver",source="黑键",kind="module_arts_hit",attack_q32=30000*ONE),
                  dict(frame=2,phase="after_receiver",source=uid,kind="nymph_basic_hit"),
                  dict(frame=3,phase="coroutines",source=uid,kind="nymph_s3_mode",active=False),
                  dict(frame=4,phase="after_receiver",source=uid,kind="nymph_s3_hit")])
        result = execute_caster_event(tables,card,event)
        basic, = [e for e in result["events"] if e["frame"]==2 and e["kind"]=="ordinary_hit"]
        tail, = [e for e in result["events"] if e["frame"]==4 and e.get("source")=="nymph_s3" and e["kind"]=="elemental_hp"]
        self.assertAlmostEqual(basic["damage_q32"]/ONE,2710.4,places=3)
        self.assertEqual(tail["base_q32"],847*ONE)

    def test_teammate_causes_break_while_nymphs_listener_is_waiting(self):
        t = PinnedTables()
        c = resolve_caster_loadout(t,"妮芙",3,"Y")
        uid = c["operator_id"]
        def run(attached):
            event = dict(frame=1,end_frame=40,kind="enemy_elements",
                nymph=dict(talent_attached=attached,s3_active=True),
                enemy=dict(enemy_level="NORMAL",hp_q32=300000*ONE,base_arts_resistance_q32=0),
                source_loadouts={"黑键":dict(operator="黑键",skill=3,module="D")},
                hits=[dict(frame=1,phase="after_receiver",source=uid,kind="nymph_s3_hit"),
                      dict(frame=3,phase="before_receiver",source="黑键",kind="module_arts_hit",attack_q32=30000*ONE),
                      dict(frame=7,phase="after_receiver",source=uid,kind="nymph_s3_hit"),
                      dict(frame=10,phase="coroutines",source=uid,kind="nymph_s3_mode",active=False)])
            return execute_caster_event(t,c,event)
        inside,outside = run(True),run(False)
        self.assertEqual([x["nymph_stacks"] for x in (inside,outside)], [1,0])
        for trace in (inside,outside):
            self.assertEqual([(e["frame"],e["packet_source"]) for e in trace["events"] if e["kind"]=="burst_start"],
                             [(3,"黑键")])
            self.assertFalse(any(e.get("source")=="nymph_s3" and e["kind"]=="elemental_hp" and e["frame"]==1 for e in trace["events"]))
            self.assertTrue(any(e.get("source")=="nymph_s3" and e["kind"]=="elemental_hp" and e["frame"]==7 for e in trace["events"]))
            ticks=[e for e in trace["events"] if e.get("source")=="nymph_soul"]
            self.assertEqual([e["frame"] for e in ticks],[5,25])
            self.assertGreater(ticks[0]["base_q32"],ticks[1]["base_q32"])
        self.assertGreater(next(e["base_q32"] for e in inside["events"] if e.get("source")=="nymph_soul"),
                           next(e["base_q32"] for e in outside["events"] if e.get("source")=="nymph_soul"))

    def test_soul_delayed_recheck_source_ownership_and_priority(self):
        from arkengine.caster_prefabs import caster_prefab_evidence
        from arkengine.enemy_elements import EnemyElements
        from arkengine.nymph_soul import SoulOnTarget, SoulRules
        t = PinnedTables()
        c = resolve_caster_loadout(t,"妮芙",2,"X")
        ev = caster_prefab_evidence(t,c["operator_id"],2,module_id=c["module"],module_level=3)
        rules = SoulRules.from_card(t,c,ev)
        first, second = SoulOnTarget(rules), SoulOnTarget(rules)
        state = EnemyElements(t,enemy_level="NORMAL",hp_q32=50000*ONE)
        first.before_attack_damage()
        second.before_attack_damage()
        for frame in range(1,70):
            state.tick(frame)
            # Both sources attacked before the target broke. Its state on the delayed check decides.
            if frame==2:
                state.apply_buildup(frame,"DARK",1000*ONE)
            if frame==5:
                second.withdraw()
                first.after_s2_buildup(state)
            if frame==15:
                first.after_s2_buildup(state)
            power=(1000 if frame<20 else 1500)*ONE
            for soul in (first,second):
                soul.tick(frame,state,power,ONE)
        dots=[p for p in state.events if p.get("source")=="nymph_soul"]
        self.assertEqual([p["frame"] for p in dots],[4,4,5,34,64])
        self.assertLess(dots[0]["base_q32"],dots[2]["base_q32"])
        self.assertEqual([p["base_q32"] for p in dots[2:]],[1000*ONE,1500*ONE,1500*ONE])
        self.assertIsNone(second.active)

    def test_y_enhanced_soul_rechecks_source_at_each_receiver_tick(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables,"妮芙",2,"Y")
        source = card["operator_id"]
        hits = [
            dict(frame=1,phase="before_receiver",source="黑键",kind="module_arts_hit",attack_q32=30000*ONE),
            dict(frame=2,phase="after_receiver",source=source,kind="nymph_s2_hit"),
        ]
        event = dict(frame=1,end_frame=66,kind="enemy_elements",nymph=dict(talent_attached=False),
                     enemy=dict(enemy_level="NORMAL",hp_q32=300000*ONE,base_arts_resistance_q32=0),
                     source_loadouts={"黑键":dict(operator="黑键",skill=3,module="D")})
        for phase, expected in ((None,[3,32,62]),("before_receiver",[3]),("after_receiver",[3,32])):
            callbacks = hits.copy()
            if phase:
                callbacks.append(dict(frame=32,phase=phase,source=source,kind="nymph_withdraw"))
            result = execute_caster_event(tables,card,dict(event,hits=callbacks))
            self.assertEqual([e["frame"] for e in result["events"] if e.get("source")=="nymph_soul"],expected)

        from arkengine.caster_prefabs import caster_prefab_evidence
        from arkengine.enemy_elements import EnemyElements
        from arkengine.nymph_soul import SoulOnTarget, SoulRules
        evidence = caster_prefab_evidence(tables,source,2,module_id=card["module"],module_level=3)
        soul = SoulOnTarget(SoulRules.from_card(tables,card,evidence))
        self.assertNotEqual(soul.rules.root,soul.rules.enhanced.parent_key)
        state = EnemyElements(tables,enemy_level="NORMAL",hp_q32=50000*ONE)
        state.apply_buildup(1,"DARK",1000*ONE)
        soul.after_s2_buildup(state)
        soul.withdraw()
        for frame in range(2,470):
            state.tick(frame)
            soul.tick(frame,state,847*ONE,ONE)
        self.assertIsNone(state.burst)
        self.assertIs(soul.active,soul.rules.enhanced)
        self.assertFalse(any(e.get("source")=="nymph_soul" for e in state.events))

    def test_same_card_redeploy_does_not_inherit_old_enhanced_soul_source(self):
        tables = PinnedTables()
        for module, first_enhanced, expected in (
                ("X", True, [3,2112,2141]),
                ("Y", True, [3]),
                ("Y", False, [2112,2141])):
            with self.subTest(module=module, first_enhanced=first_enhanced):
                card = resolve_caster_loadout(tables,"妮芙",2,module)
                source = card["operator_id"]
                hits = [
                    dict(frame=1,source=source,phase="before_receiver",kind="buildup",element="DARK",amount_q32=1000*ONE),
                    dict(frame=5,source=source,phase="before_receiver",kind="nymph_withdraw"),
                    dict(frame=2110,source=source,phase="before_receiver",kind="nymph_redeploy",talent_attached=False),
                    dict(frame=2110,source=source,phase="after_receiver",kind="buildup",element="DARK",amount_q32=1000*ONE),
                    dict(frame=2111,source=source,phase="after_receiver",kind="nymph_s2_hit"),
                ]
                if first_enhanced:
                    hits.append(dict(frame=2,source=source,phase="after_receiver",kind="nymph_s2_hit"))
                event = dict(frame=1,end_frame=2150,kind="enemy_elements",nymph=dict(talent_attached=True),
                             enemy=dict(enemy_level="NORMAL",hp_q32=300000*ONE,base_arts_resistance_q32=0),hits=hits)
                result = execute_caster_event(tables,card,event)
                self.assertEqual([e["frame"] for e in result["events"] if e.get("source")=="nymph_soul"],expected)
                self.assertEqual(result["nymph_stacks"],1 if module=="X" else 0)
                self.assertEqual([e["frame"] for e in result["events"] if e["kind"]=="burst_start"],[1,2110])

    def test_y_sp_follows_live_burst_aura_and_preserves_elapsed_recovery(self):
        tables = PinnedTables()
        card = resolve_caster_loadout(tables,"妮芙",3,"Y")
        source=card["operator_id"]

        def run(enter=None,leave=None,*,unlock=None,clock_first=False,end=100):
            hits=[dict(frame=5,phase="before_receiver",source=source,kind="buildup",element="FIRE",amount_q32=1000*ONE)]
            for frame in range(1,end+1):
                tick=dict(frame=frame,phase="after_receiver",source=source,kind="nymph_sp_tick")
                if clock_first:
                    hits.append(tick)
                if frame in (enter,leave):
                    hits.append(dict(frame=frame,phase="after_receiver",source=source,kind="nymph_y_contact",active=frame==enter))
                if frame==unlock:
                    hits.append(dict(frame=frame,phase="after_receiver",source=source,kind="nymph_sp_block",active=False))
                if not clock_first:
                    hits.append(tick)
            event=dict(frame=1,end_frame=end,kind="enemy_elements",hits=hits,
                       enemy=dict(enemy_level="NORMAL",hp_q32=800000*ONE),
                       nymph=dict(talent_attached=False,y_recovery=dict(target_attached=False,stopped=unlock is not None)))
            result=execute_caster_event(tables,card,event)
            self.assertEqual(result["nymph_stacks"],0)
            return result["nymph_recovery"]["events"]

        for inputs,expected in (({},[30,60,90]),(dict(enter=9,leave=28),[25,55,85]),
                                (dict(enter=9),[25,50,75,100]),(dict(enter=9,leave=28,unlock=20),[49,79]),
                                (dict(enter=25),[25,50,75,100]),(dict(enter=25,clock_first=True),[26,50,75,100])):
            with self.subTest(inputs=inputs):
                events=run(**inputs)
                self.assertEqual([x["frame"] for x in events if x["kind"]=="natural_sp"],expected)
        changes=[e for e in run(9,28) if e["kind"]=="period_changed"]
        self.assertEqual([(e["frame"],e["period_q32"]) for e in changes],[(9,3579139404),(28,ONE)])
        expiry=[e for e in run(9,end=310) if e["kind"]=="period_changed"]
        self.assertEqual([(e["frame"],e["period_q32"]) for e in expiry],[(9,3579139404),(305,ONE)])

    def test_same_s3_volley_dispatches_per_receiver_at_impact(self):
        from arkengine.caster_prefabs import caster_prefab_evidence
        from arkengine.enemy_elements import EnemyElements
        from arkengine.nymph_impact import apply_s3_hit, s3_damage_scales

        tables = PinnedTables()
        card = resolve_caster_loadout(tables, "妮芙", 3, "Y")
        ev = caster_prefab_evidence(tables, card["operator_id"], 3, module_id=card["module"], module_level=3)
        ability, = (part["fields"] for part in ev["character"]["components"]
                    if part["path"] == "Modes/S3/Body/Attack" and part["script"] == "RangedAttackWithExtraActions")
        scales = s3_damage_scales(ability, {r["key"]:r["value"] for r in card["skill_row"]["blackboard"]})
        for burst in ("DARK", "FIRE", None):
            target = EnemyElements(tables, enemy_level="NORMAL", hp_q32=50000*ONE)
            if burst:
                target.apply_buildup(8, burst, 1000*ONE)
            arts, element = apply_s3_hit(target, 9, 1000*ONE, 60*ONE, ONE, scales)
            self.assertEqual(arts["damage_q32"] == 0, burst == "DARK")
            self.assertEqual([row["kind"] for row in target.events if row["frame"] == 9],
                             ["ordinary_hit", "elemental_hp"] if burst == "DARK" else ["ordinary_hit"])
            if burst == "DARK":
                self.assertGreater(element["damage_q32"], 999*ONE)

    def test_fear_before_damage_movement_before_blast(self):
        t = PinnedTables()
        card = resolve_caster_loadout(t,"妮芙",2,"X")
        event = dict(kind="nymph_s2_scene",frame=0,rows=7,cols=14,view="Front",round_position=True,
            placement=dict(col=1,row=3,tile_z=-.2,direction="RIGHT"),
            fear_terrain=dict(walkable=[[3,c] for c in range(14)],exit=[3,13],map_seed=16),
            enemy=dict(row=3,col=3,tile_z=0,prefab="enemy_1002_nsabr",fear_immune=False,move_speed=1,
                       route_target=[3,12],level="NORMAL",hp_q32=50000*ONE,arts_resistance_q32=0))
        stream = BattleRandom(42)
        r = execute_caster_event(t,card,event,stream=stream)
        self.assertGreater(stream.draws,0)
        primary,splash = r["events"][-2:]
        self.assertEqual((primary["frame"],primary["fear_request_seconds"],primary["fear_applied"]),(106,5,True))
        self.assertEqual(r["fear_motion"]["positions"][106],(3,3))
        self.assertEqual(splash["frame"],115)
        self.assertEqual(splash["blast_center"],(3,3))
        self.assertEqual(splash["body_position"],r["fear_motion"]["positions"][115])
        self.assertGreater(splash["body_position"][1],3)
        self.assertLess(splash["hp_after_q32"],primary["hp_after_q32"])
        pinned = execute_caster_event(t,card,dict(event,seed=42))
        self.assertEqual(pinned["fear_motion"]["positions"],r["fear_motion"]["positions"])
        shared_terrain = dict(event["fear_terrain"])
        del shared_terrain["map_seed"]
        battle_rng,map_rng = BattleRandom(42),BattleRandom(16)
        replay = execute_caster_event(t,card,dict(event,fear_terrain=shared_terrain),stream=battle_rng,map_stream=map_rng)
        self.assertEqual(replay["fear_motion"]["positions"],pinned["fear_motion"]["positions"])
        previous_map_draws = map_rng.draws
        replay2 = execute_caster_event(t,card,dict(event,frame=200,fear_terrain=shared_terrain),
                                      stream=battle_rng,map_stream=map_rng)
        self.assertGreater(map_rng.draws,previous_map_draws)
        self.assertNotEqual(replay2["fear_motion"]["events"][0]["reach_offset"],replay["fear_motion"]["events"][0]["reach_offset"])
        walking = execute_caster_event(t,card,dict(event,seed=42,
            enemy=dict(event["enemy"],pre_hit_motion="move",velocity=(0,1))))
        self.assertEqual(walking["flight"]["reach_frame"],108)
        self.assertEqual(walking["through_frame"],117)
        primary_xy = walking["blast_center"]
        self.assertAlmostEqual(primary_xy[1],3.5994,places=4)
        self.assertEqual(primary_xy,walking["fear_motion"]["positions"][108])
        self.assertGreater(walking["events"][-1]["body_position"][1],primary_xy[1])

    def test_mode_attacks_against_fresh_and_broken_targets(self):
        t = PinnedTables()
        event = dict(kind="nymph_mode_scene",frame=0,end_frame=1000,rows=7,cols=9,view="Front",round_position=True,
            placement=dict(col=1,row=3,tile_z=-.2,direction="RIGHT"),
            enemy=dict(row=3,col=3,tile_z=0,prefab="enemy_1002_nsabr",level="NORMAL",
                       hp_q32=100000*ONE,arts_resistance_q32=0,radius=.2))
        for mod in ("X","Y"):
            for slot in (1,3):
                card = resolve_caster_loadout(t,"妮芙",slot,mod)
                fresh = execute_caster_event(t,card,event)
                hits = [row for row in fresh["events"] if row["kind"]=="skill_impact"]
                self.assertEqual([r["frame"] for r in hits[:3]],[326,374,422] if slot==1 else [598,628,658])
                self.assertGreater(hits[0]["arts_damage_q32"],0)
                self.assertIsNone(hits[0]["elemental_damage"])
                if slot==1:
                    self.assertEqual(fresh["through_frame"],901)
                    self.assertEqual(next(p["frame"] for p in fresh["element_events"] if p.get("source")=="nymph_soul"),474)
                    self.assertEqual(fresh["receiver"]["burst"],"DARK")
                else:
                    self.assertEqual(fresh["through_frame"],1000)
                    self.assertIsNone(fresh["receiver"]["burst"])
                broken = execute_caster_event(t,card,dict(event,initial_external_dark_buildup_q32=1000*ONE))
                hit = next(r for r in broken["events"] if r["kind"]=="skill_impact")
                self.assertGreater(hit["elemental_damage"]["damage_q32"],0)
                self.assertEqual(hit["arts_damage_q32"]==0,slot==3)
                ticks=[p for p in broken["element_events"] if p.get("source")=="nymph_soul"]
                self.assertEqual(ticks[0]["frame"],hit["frame"]+4)
                self.assertEqual(ticks[2]["frame"]-ticks[1]["frame"],30 if mod=="X" else 21)
                self.assertEqual(broken["talent_stacks"],1)
                if slot == 3:
                    resistant = dict(event,enemy=dict(event["enemy"],arts_resistance_q32=40*ONE))
                    baseline = execute_caster_event(t,card,resistant)
                    fresh_hit = next(r for r in baseline["events"] if r["kind"]=="skill_impact")
                    fire = execute_caster_event(t,card,dict(resistant,initial_external_buildup=dict(
                        element="FIRE",amount_q32=1000*ONE)))
                    fire_hit = next(r for r in fire["events"] if r["kind"]=="skill_impact")
                    self.assertIsNone(fire_hit["elemental_damage"])
                    self.assertGreater(fire_hit["arts_damage_q32"], fresh_hit["arts_damage_q32"])

    def test_tenth_dark_break_retimes_cooldown_without_retiming_the_current_cast(self):
        tables = PinnedTables()
        event=dict(kind="nymph_mode_scene",frame=0,end_frame=660,rows=7,cols=9,view="Front",round_position=True,
                   placement=dict(col=1,row=3,tile_z=-.2,direction="RIGHT"),prior_dark_stacks=9,
                   enemy=dict(row=3,col=3,tile_z=0,prefab="enemy_1002_nsabr",level="NORMAL",
                              hp_q32=500000*ONE,arts_resistance_q32=0,radius=.2))
        buffed=dict(frame=587,element="DARK",amount_q32=1000*ONE)
        for level,buildup,speed,starts,releases in (
                (3,None,160,[580,610,640],[591,621,651]),
                (3,buffed,172,[580,610,638],[591,620,648]),
                (2,buffed,167,[580,610,639],[591,620,649]),
                (3,dict(buffed,frame=580),172,[580,608,636],[590,618,646])):
            with self.subTest(level=level,buildup=buildup):
                card=resolve_caster_loadout(tables,"妮芙",3,"X",module_level=level)
                result=execute_caster_event(tables,card,dict(event,initial_external_buildup=buildup))
                log=result["events"]
                attacks=[e for e in log if e["kind"]=="attack_start"]
                self.assertEqual([e["frame"] for e in attacks[:3]],starts)
                self.assertEqual([e["frame"] for e in log if e["kind"]=="projectile_release"][:3],releases)
                self.assertEqual(attacks[1]["attack_speed"],speed)
                self.assertEqual(result["talent_stacks"],9+int(buildup is not None))
                if buildup is buffed:
                    change,=[e for e in log if e["kind"]=="talent_attack_speed"]
                    self.assertEqual((change["frame"],change["active_cast_end"],attacks[0]["attack_speed"]),(587,610,160))
                    self.assertLess(change["cooldown_after_q32"],change["cooldown_before_q32"])

    def test_tracking_primary_secondary_and_modules(self):
        t = PinnedTables()
        event = dict(kind="nymph_s2_scene",frame=0,rows=7,cols=9,view="Front",round_position=True,
            placement=dict(col=1,row=3,tile_z=-.2,direction="RIGHT"),
            enemy=dict(row=3,col=3,tile_z=0,prefab="enemy_1002_nsabr",fear_immune=True,
                       level="NORMAL",hp_q32=50000*ONE,arts_resistance_q32=0,radius=.2))
        for mod,atk in (("X",.03),("Y",.02)):
            card = resolve_caster_loadout(t,"妮芙",2,mod)
            r = execute_caster_event(t,card,event)
            times = {row["kind"]:row["frame"] for row in r["events"]}
            self.assertEqual([times[k] for k in ("first_ready","baked_OnAttack","projectile_release","primary","splash")],
                             [90,98,99,106,115])
            self.assertEqual(r["events"][-1]["talent"]["atk_add_ratio"],atk)
            events = r["element_events"]
            self.assertEqual([v["kind"] for v in events],["buildup","buildup","burst_start"])
            self.assertEqual(events[-1]["frame"],115)
            self.assertEqual(events[-1]["element"],"DARK")
            continued=execute_caster_event(t,card,dict(event,effect_end_frame=600))
            ticks=[p for p in continued["element_events"] if p.get("source")=="nymph_soul"]
            self.assertEqual([p["frame"] for p in ticks[:3]],[116,145,175])
            self.assertEqual(continued["effect_through_frame"],566)
            self.assertIsNone(continued["receiver"]["burst"])
            withdrawn = execute_caster_event(t,card,dict(event,effect_end_frame=600,withdraw_frame=145))
            self.assertEqual([e["frame"] for e in withdrawn["element_events"] if e.get("source")=="nymph_soul"],
                             [116,145])
            self.assertEqual(withdrawn["effect_through_frame"],566)
            self.assertIsNone(withdrawn["receiver"]["burst"])
        boss = dict(event,enemy=dict(event["enemy"],level="BOSS"))
        self.assertEqual([v["kind"] for v in execute_caster_event(t,card,boss)["element_events"]],["buildup","buildup"])
        dead = dict(event,enemy=dict(event["enemy"],hp_q32=10*ONE))
        self.assertEqual(execute_caster_event(t,card,dead)["through_frame"],106)
        no_route = execute_caster_event(t,card,dict(event,enemy=dict(event["enemy"],fear_immune=False)))
        self.assertEqual(no_route["stop"],"requires_fear_terrain_and_route")
        self.assertTrue(no_route["events"][-1]["fear_applied"])
        self.assertEqual(no_route["through_frame"],106)
        self.assertEqual(no_route["blast_center"],(3,3))


if __name__=="__main__":
    unittest.main()
