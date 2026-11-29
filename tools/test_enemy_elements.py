import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_model import run_caster
from arkengine.damage import MINIMUM_RATIO, ONE_PERCENT
from arkengine.enemy_elements import EnemyElements, run_enemy_elements
from arkengine.fixed import mul, ONE
from arkengine.opening_scene import PinnedTables


class EnemyElementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def receiver(self,**options):
        return EnemyElements(self.tables,**dict(dict(enemy_level="NORMAL",hp_q32=50000*ONE),**options))

    def test_qanik_arts_fragility_reads_receiver_and_collision_callback_order(self):
        from arkengine.volley_damage import _raw_f32

        card=resolve_caster_loadout(self.tables,"雪绒",2,"Y")
        source=card["operator_id"]
        setup=dict(frame=0,end_frame=13,
                   enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE,base_arts_resistance_q32=20*ONE),
                   source_loadouts={"ally":dict(operator="艾雅法拉",skill=2,module=None)})

        def action(frame,phase,kind,**fields):
            return dict(frame=frame,phase=phase,source=source,kind=kind,**fields)

        def shot(frame,phase):
            return dict(frame=frame,phase=phase,source="ally",kind="ordinary_arts_hit",attack_q32=1000*ONE)

        def replay(hits,**options):
            report=run_enemy_elements(self.tables,card,dict(setup,hits=hits,**options))
            return [e["damage_q32"] for e in report["events"] if e["kind"]=="ordinary_hit"],[
                (e["frame"],e["kind"],e["reason"]) for e in report["events"] if e["kind"].startswith("qanik_fragility")]

        enter=action(0,"coroutines","qanik_aura_contact",touching=True)
        base=mul(80000*ONE,ONE_PERCENT)
        weak=mul(base,_raw_f32(1.30))
        hits, changes=replay([
            enter,shot(1,"before_receiver"),shot(1,"after_receiver"),
            action(5,"before_receiver","receiver_motion",airborne=False),shot(5,"after_receiver"),
            shot(6,"before_receiver"),shot(6,"after_receiver"),
            action(7,"before_receiver","receiver_motion",airborne=True),shot(9,"after_receiver"),
            shot(10,"coroutines"),action(10,"coroutines","qanik_aura_contact",touching=False),shot(10,"coroutines"),
        ],receiver_airborne=True)
        self.assertEqual(hits,[base,weak,weak,weak,base,weak,weak,base])
        self.assertEqual(changes,[(1,"qanik_fragility_applied","receiver_poll"),(6,"qanik_fragility_removed","receiver_poll"),
                                  (9,"qanik_fragility_applied","receiver_poll"),(10,"qanik_fragility_removed","contact_exit")])

        for retry_phase, expected, apply_frame in (("before_receiver",[base,weak,weak],11),
                                                   ("after_receiver",[base,base,weak],12)):
            with self.subTest(retry_phase=retry_phase):
                hits, changes=replay([
                    enter,action(4,"before_receiver","receiver_motion",airborne=True),
                    shot(10,"after_receiver"),action(11,retry_phase,"qanik_aura_retry"),shot(11,"after_receiver"),
                    shot(12,"after_receiver"),
                ])
                self.assertEqual(hits,expected)
                self.assertEqual(changes,[(apply_frame,"qanik_fragility_applied","receiver_poll")])

    def test_ifrit_s2_burn_reads_source_attack_at_each_trigger(self):
        from arkengine.damage import ordinary_arts_hit
        from arkengine.eyja_aura import FlameBreath
        from arkengine.volley_damage import _raw_f32

        owner="char_134_ifrit"
        ally=dict(operator="艾雅法拉",skill=2,module=None)
        eyja=resolve_caster_loadout(self.tables,**ally)
        aura=FlameBreath.from_card(self.tables,eyja)
        def burn(frame,ratio=0):
            return dict(frame=frame,phase="coroutines",source=owner,kind="ifrit_s2_burn_tick",distance=0.,
                        other_atk_ratio_q32=ratio)
        def aura_action(frame,kind):
            return dict(frame=frame,phase="coroutines",source="ally",kind=kind)
        changes=[burn(0),aura_action(1,"eyja_aura_attach"),burn(1,ONE//2),aura_action(2,"eyja_aura_detach"),burn(2)]
        for module in ("X","Δ"):
            with self.subTest(module=module):
                card=resolve_caster_loadout(self.tables,"伊芙利特",2,module)
                replay=run_enemy_elements(self.tables,card,dict(frame=0,end_frame=2,hits=changes,
                    enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE,base_arts_resistance_q32=0),
                    source_loadouts={"ally":ally}))
                hits=[e["damage_q32"] for e in replay["events"] if e["kind"] in ("ordinary_hit","arts_hp")]
                base=_raw_f32(card["panel_attributes"]["atk"])
                burn_ratio=_raw_f32(next(row["value"] for row in card["skill_row"]["blackboard"]
                                         if row["key"]=="burn.atk_scale"))
                attack_snapshots=[base,mul(base,ONE+ONE//2+aura.ratio),base]
                self.assertEqual(hits,[ordinary_arts_hit(attack_raw=mul(atk,burn_ratio),resistance_raw=0,
                                 hp_raw=50000*ONE).damage_raw for atk in attack_snapshots])
                if module=="Δ":
                    self.assertEqual(replay["receiver"]["remaining_ep_q32"]["FIRE"],
                                     1000*ONE-sum(mul(value,_raw_f32(.08)) for value in hits))

    def test_ifrit_s2_x_burn_distinguishes_off_field_from_invalid_source(self):
        card=resolve_caster_loadout(self.tables,"伊芙利特",2,"X")
        owner=card["operator_id"]
        callback=dict(phase="coroutines",source=owner,kind="ifrit_s2_burn_tick")
        replay=run_enemy_elements(self.tables,card,dict(frame=0,end_frame=3,
            enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE,base_arts_resistance_q32=0),hits=[
                dict(callback,frame=0,distance=0.),dict(callback,frame=1,distance=6.),
                dict(callback,frame=2,owner_on_field=False,source_present=True),
                dict(callback,frame=3,source_present=False)]))
        first,far,off_field=[e for e in replay["events"] if e["kind"]=="ordinary_hit"]
        self.assertGreater(far["damage_q32"],first["damage_q32"])
        self.assertEqual(off_field["damage_q32"],first["damage_q32"])
        self.assertEqual([e["frame"] for e in replay["events"] if e["kind"]=="scorch_burn_skipped"],[3])
        self.assertEqual(replay["receiver"]["hp_q32"],off_field["hp_after_q32"])

    def test_ifrit_s2_shared_defense_extension_and_expiration_order(self):
        def hit(frame,phase):
            return dict(frame=frame,phase=phase,source="ally",kind="ordinary_physical_hit",
                        attack_q32=1000*ONE,base_defense_q32=650*ONE)
        def scorch(frame):
            return dict(frame=frame,phase="coroutines",source="char_134_ifrit",kind="ifrit_s2_scorch_defense")

        actions=[hit(0,"before_receiver"),scorch(0),hit(0,"coroutines"),scorch(50),hit(50,"coroutines"),
                 hit(91,"after_receiver"),hit(141,"before_receiver"),hit(141,"after_receiver")]
        for module in ("X","Δ"):
            with self.subTest(module=module):
                card=resolve_caster_loadout(self.tables,"伊芙利特",2,module)
                replay=run_enemy_elements(self.tables,card,dict(frame=0,end_frame=141,hits=actions,
                    enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE),
                    source_loadouts={"ally":dict(operator="刻俄柏",skill=3,module=None)}))
                self.assertEqual([e["damage_q32"]//ONE for e in replay["events"] if e["kind"]=="ordinary_hit"],
                                 [350,650,650,650,650,350])
                self.assertEqual([e["frame"] for e in replay["events"] if e["kind"]=="scorch_defense_expired"],[141])
                self.assertEqual(replay["receiver"]["def_add_q32"],0)

    def test_ifrit_s3_shared_resistance_and_receiver_expiration(self):
        ifrit="char_134_ifrit"
        ally=dict(operator="艾雅法拉",skill=2,module="Y")
        def shot(frame,phase):
            return dict(frame=frame,phase=phase,source="ally",kind="ordinary_arts_hit",attack_q32=1000*ONE)
        def pulse(frame):
            return dict(frame=frame,phase="coroutines",source=ifrit,kind="ifrit_s3_pulse",
                        actual_attack_q32=1000*ONE,distance=0)
        for module in ("X","Δ"):
            event=dict(kind="enemy_elements",frame=0,end_frame=41,source_loadouts={"ally":ally},
                enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE,base_arts_resistance_q32=60*ONE),
                hits=[shot(0,"coroutines"),pulse(0),shot(0,"coroutines"),pulse(10),
                      shot(31,"after_receiver"),shot(41,"before_receiver"),shot(41,"after_receiver")])
            out=run_caster(self.tables,dict(loadout=dict(operator="伊芙利特",skill=3,module=module),events=[event]))
            replay=out["events"][0]["result"]
            hits=[r for r in replay["events"] if r["kind"] in ("ordinary_hit","arts_hp")]
            ally_damage=[round(r["damage_q32"]/ONE) for r in hits if r["packet_source"]=="ally"]
            self.assertEqual(ally_damage,[400,600,600,600,400],module)
            self.assertEqual([round(r["damage_q32"]/ONE) for r in hits if r["packet_source"]==ifrit],[840,840])
            expired=[r["frame"] for r in replay["events"] if r["kind"]=="scorched_earth_expired"]
            self.assertEqual(expired,[41])
            self.assertEqual(replay["receiver"]["arts_resistance_add_q32"],0)

    def test_ifrit_s3_flat_resistance_before_percent_and_independent_fire(self):
        card=resolve_caster_loadout(self.tables,"伊芙利特",3,"Δ")
        ally_card=resolve_caster_loadout(self.tables,"刻俄柏",2,"X",skill_level=10)
        ally=ally_card["operator_id"]
        source=card["operator_id"]
        def shot(frame,phase):
            return dict(kind="ordinary_arts_hit",frame=frame,phase=phase,source=ally,source_atk_scale_q32=ONE,
                        resistance_scale_q32=ONE//2)
        pulse=dict(kind="ifrit_s3_pulse",frame=0,phase="before_receiver",source=source,actual_attack_q32=1000*ONE,
                   resistance_scale_q32=ONE//2)
        replay=run_enemy_elements(self.tables,card,dict(frame=0,end_frame=30,
            enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE,base_arts_resistance_q32=60*ONE),
            source_loadouts={ally:ally_card},
            hits=[dict(kind="buildup",frame=0,phase="before_receiver",source=source,element="FIRE",amount_q32=1000*ONE),
                  pulse,shot(0,"after_receiver"),shot(30,"before_receiver"),shot(30,"after_receiver")]))
        fire=replay["receiver"]["arts_resistance_add_q32"]
        self.assertLess(fire,0)
        shots=[r["damage_q32"] for r in replay["events"] if r["kind"]=="ordinary_hit"]
        ally_atk=int(ally_card["panel_attributes"]["atk"]*ONE)
        expected=lambda extra:mul(mul(ally_atk,100*ONE-(60*ONE+fire+extra)//2),ONE_PERCENT)
        self.assertEqual(shots,[expected(-20*ONE),expected(-20*ONE),expected(0)])
        order=[r["kind"] for r in replay["events"] if r.get("packet_index")==1]
        self.assertEqual(order,["elemental_hp","scorched_earth_applied","arts_hp","buildup_blocked"])

    def test_independent_gauges_and_chronology(self):
        for level,threshold in (("NORMAL",1000),("ELITE",1000),("BOSS",2000)):
            s = self.receiver(enemy_level=level)
            self.assertEqual(s.max_ep,threshold*ONE)
            s.apply_buildup(5,"WATER",100*ONE)
            self.assertEqual(s.gauges["DARK"],s.max_ep)
            s.apply_buildup(5,"DARK",s.max_ep)
            self.assertEqual(s.apply_buildup(5,"FIRE",s.max_ep)["reason"],"break_recovery")
            for f in range(6,456):
                s.tick(f)
            self.assertEqual(s.burst,"DARK")
            self.assertEqual(s.gauges["WATER"],s.gauges["SANITY"])
            self.assertLess(s.gauges["DARK"],s.max_ep)
            ticks = [r for r in s.events if r["kind"]=="elemental_hp"]
            self.assertEqual([r["frame"]-5 for r in ticks],[1,30,60,90,120,150,180,210,240,270,300,331,361,391,421])
            self.assertEqual(s.hp,50000*ONE-15*mul(800*100*ONE,ONE_PERCENT))
            s.tick(456)
            self.assertEqual(s.gauges,dict.fromkeys(s.gauges,s.max_ep))
            s.apply_buildup(456,"FIRE",s.max_ep)
            self.assertEqual(s.burst,"FIRE")

    def test_resistances_immune_and_water_stacks(self):
        s = self.receiver(elemental_resistance_q32=50*ONE,buildup_resistance_q32=100*ONE)
        hit = s.apply_buildup(0,"WATER",1000*ONE)
        self.assertEqual(hit["amount_q32"],mul(1000*ONE,MINIMUM_RATIO))
        s.apply_buildup(0,"WATER",25000*ONE)
        self.assertEqual(s.hp,50000*ONE-mul(5000*50*ONE,ONE_PERCENT))
        for f in range(1,242):
            s.tick(f)
        s.apply_buildup(241,"WATER",25000*ONE)
        self.assertEqual(s.snapshot()["def_add_q32"],-240*ONE)
        immune = self.receiver(neutral=True)
        self.assertEqual(immune.apply_buildup(0,"DARK",1000*ONE)["reason"],"neutral")
        immune = self.receiver(element_immune=True)
        self.assertEqual(immune.apply_buildup(0,"FIRE",1000*ONE)["reason"],"element_immune")

    def test_same_frame_first_crossing_independent_of_lowest_bar_and_id(self):
        card = resolve_caster_loadout(self.tables,"妮芙",2,"X")
        enemy = dict(enemy_level="NORMAL",hp_q32=50000*ONE)
        def packet(frame,element,amount):
            return dict(kind="buildup",frame=frame,phase="after_receiver",element=element,amount_q32=amount*ONE)
        partial = [packet(0,"DARK",600),packet(0,"FIRE",700)]
        def run(hits):
            return run_enemy_elements(self.tables,card,dict(frame=0,end_frame=1,enemy=enemy,hits=hits))
        both = run(partial)["receiver"]
        self.assertEqual((both["min_ep_type"],both["burst"]),("FIRE",None))
        self.assertEqual((both["remaining_ep_q32"]["DARK"],both["remaining_ep_q32"]["FIRE"]),(400*ONE,300*ONE))
        tie = run([packet(0,"DARK",700),packet(0,"FIRE",700)])["receiver"]
        self.assertEqual(tie["min_ep_type"],"FIRE")
        for first,second in (("DARK","FIRE"),("FIRE","DARK")):
            r = run([*partial,packet(1,first,500),packet(1,second,500)])
            self.assertEqual([e["element"] for e in r["events"] if e["kind"]=="burst_start"],[first])
            self.assertEqual((r["events"][-1]["element"],r["events"][-1]["reason"]),(second,"break_recovery"))

    def test_two_equipped_casters_on_one_enemy(self):
        eben = resolve_caster_loadout(self.tables,"黑键",3,"D")
        ifrit = resolve_caster_loadout(self.tables,"伊芙利特",2,"D")
        attacks = {"黑键":int(eben["panel_attributes"]["atk"]*ONE),"伊芙":int(ifrit["panel_attributes"]["atk"]*ONE)}
        prior = [dict(frame=11,phase="after_receiver",kind="buildup",source=name,element=element,amount_q32=980*ONE)
                 for name,element in (("黑键","DARK"),("伊芙","FIRE"))]
        scene = dict(kind="enemy_elements",frame=11,end_frame=12,
            source_loadouts={"黑键":eben,"伊芙":dict(operator="伊芙利特",skill=2,module="D")},
            enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE,base_arts_resistance_q32=20*ONE))
        eben_damage = {}
        for first,second,element in (("黑键","伊芙","DARK"),("伊芙","黑键","FIRE")):
            packets = [dict(frame=12,phase="after_receiver",kind="module_arts_hit",source=name,attack_q32=attacks[name])
                       for name in (first,second)]
            r = run_enemy_elements(self.tables,eben,dict(scene,hits=[*prior,*packets]))
            burst, = [e for e in r["events"] if e["kind"]=="burst_start"]
            self.assertEqual((burst["packet_source"],burst["packet_index"],burst["element"]),(first,2,element))
            blocked = r["events"][-1]
            self.assertEqual((blocked["packet_source"],blocked["packet_index"],blocked["reason"]),(second,3,"break_recovery"))
            eben_damage[element], = [e["damage_q32"] for e in r["events"] if e["kind"]=="arts_hp" and e["packet_source"]=="黑键"]
            # Supply the later object first. The fixed-tick dispatcher must still execute the earlier one first.
            native_hits = [dict(p,tick_owner_uid=30) for p in prior]
            native_hits.extend(dict(frame=12,kind="module_arts_hit",source=name,
                                    attack_q32=attacks[name],tick_owner_uid=uid)
                               for name,uid in ((second,31),(first,29)))
            ordered = run_enemy_elements(self.tables,eben,dict(scene,receiver_object_uid=20,hits=native_hits))
            native_burst, = [e for e in ordered["events"] if e["kind"]=="burst_start"]
            self.assertEqual((native_burst["packet_source"],native_burst["packet_index"],ordered["receiver"]),
                             (first,3,r["receiver"]))
        self.assertGreater(eben_damage["FIRE"],eben_damage["DARK"])
        with self.assertRaisesRegex(ValueError,"来源未绑定"):
            run_enemy_elements(self.tables,eben,dict(scene,hits=[dict(packets[0],source="未知")]))

        def impact(source,kind,**values):
            return dict(frame=12,phase="after_receiver",source=source,kind=kind,**values)
        ifrit_attack=impact("伊芙","ifrit_delta_hit",ability="attack_hit",actual_attack_q32=attacks["伊芙"],
                            arts_resistance_before_fire_q32=20*ONE)
        eben_attack=impact("黑键","module_arts_hit",attack_q32=attacks["黑键"])
        for element in ("FIRE","DARK"):
            start=impact("伊芙" if element=="FIRE" else "黑键","buildup",amount_q32=1000*ONE,element=element)
            result=run_enemy_elements(self.tables,eben,dict(scene,hits=[start,ifrit_attack]))
            bonus=[e for e in result["events"] if e.get("source")=="ifrit_e_003_ele"]
            self.assertEqual(len(bonus),int(element=="FIRE"))
        low_hp=dict(scene,enemy=dict(scene["enemy"],hp_q32=6000*ONE))
        dead=run_enemy_elements(self.tables,eben,dict(low_hp,hits=[*prior,ifrit_attack,eben_attack]))
        self.assertEqual([e["element"] for e in dead["events"] if e["kind"]=="burst_start"],["FIRE"])
        self.assertEqual((dead["receiver"]["hp_q32"],dead["events"][-1]["kind"],dead["events"][-1]["packet_source"]),
                         (0,"arts_hit_skipped","黑键"))

        projectile=impact("黑键","eben_delta_projectile",mode="Default",projectile="main",
                          target_center=[1,3],other_living_centers=[])
        for first,second,winner in ((projectile,ifrit_attack,"DARK"),(ifrit_attack,projectile,"FIRE")):
            mixed=run_enemy_elements(self.tables,eben,dict(scene,hits=[*prior,first,second]))
            self.assertEqual([e["element"] for e in mixed["events"] if e["kind"]=="burst_start"],[winner])
            black=[e for e in mixed["events"] if e.get("packet_source")=="黑键" and e["kind"] in ("arts_hp","elemental_hp")]
            self.assertEqual([e["source"] for e in black],
                ["ebnhlz_t_2",*(["ebnhlz_e_004[t_2_ele]"] if winner=="DARK" else []),"projectile_chr_ebnhlz"])
        crowded=dict(projectile,other_living_centers=[[1,4]])
        mixed=run_enemy_elements(self.tables,eben,dict(scene,hits=[*prior,crowded,crowded]))
        bonus=[e for e in mixed["events"] if e.get("source")=="ebnhlz_e_004[t_2_ele]"]
        self.assertEqual([e["packet_index"] for e in bonus],[3])
        charged=dict(crowded,mode="S3",projectile="stored")
        elite=run_enemy_elements(self.tables,eben,dict(scene,enemy=dict(scene["enemy"],enemy_level="ELITE"),hits=[charged]))
        self.assertEqual(elite["events"][0]["source"],"projectile_chr_ebnhlz_s3_elite_charge")
        self.assertAlmostEqual(elite["events"][0]["damage_q32"]/ONE,1726*1.65*1.89*.8,places=3)
        # A projectile object resolves before the channel/casting coroutine,
        # even when the coroutine's packet is supplied first in the input.
        native_prior=[dict(p,tick_owner_uid=30) for p in prior]
        burning=dict(ifrit_attack,phase="coroutines")
        passing=dict(projectile,tick_owner_uid=31)
        for shot_frame,expected in ((12,"DARK"),(13,"FIRE")):
            r=run_enemy_elements(self.tables,eben,dict(scene,end_frame=13,receiver_object_uid=20,
                hits=[*native_prior,burning,dict(passing,frame=shot_frame)]))
            self.assertEqual([e["element"] for e in r["events"] if e["kind"]=="burst_start"],[expected])

    def test_nymph_and_module_hit_to_burst(self):
        for uid,alias in (("黑键","MSC-D"),("逻各斯","CCR-D")):
            card = resolve_caster_loadout(self.tables,uid,3,alias)
            result = run_enemy_elements(self.tables,card,dict(frame=0,end_frame=1,
                enemy=dict(enemy_level="NORMAL",hp_q32=50000*ONE),
                hits=[dict(frame=0,phase="after_receiver",kind="module_arts_hit",
                           attack_q32=13000*ONE,effective_arts_resistance_q32=0)]))
            self.assertEqual([r["kind"] for r in result["events"]],["arts_hp","buildup","burst_start","elemental_hp"])
            self.assertLess(result["receiver"]["hp_q32"],37000*ONE)
        for slot,params in ((1,dict(modifier_value_q32=10000*ONE)),
                            (2,dict(hp_before_arts_q32=18000*ONE,hp_after_arts_q32=4000*ONE))):
            card = resolve_caster_loadout(self.tables,"妮芙",slot,"X")
            result = run_enemy_elements(self.tables,card,dict(frame=7,end_frame=7,
                enemy=dict(enemy_level="NORMAL",hp_q32=13000*ONE),
                hits=[dict(frame=7,phase="before_receiver",kind="nymph_skill_arts",**params)]))
            self.assertEqual(result["receiver"]["burst"],"DARK")
            self.assertEqual(result["events"][-1]["frame"],7)


if __name__=="__main__":
    unittest.main()
