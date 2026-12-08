from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.beewax_scene import run_beewax_first_impact, run_beewax_cycle
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.fixed import ONE
from arkengine.phalanx_mode_scene import run_phalanx_active_attacks
from arkengine.phalanx_skills import execute_phalanx_event
from arkengine.opening_scene import PinnedTables


class PhalanxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def run_event(self, name, slot, module, kind, **args):
        card = resolve_caster_loadout(self.tables, name, slot, module)
        return execute_phalanx_event(self.tables, card, dict(kind="phalanx_"+kind,frame=100,**args))

    def test_charge_and_sp(self):
        normal = self.run_event("卡涅利安",3,"X","activate",sp=55)
        charged = self.run_event("卡涅利安",3,"X","activate",sp=56)
        self.assertEqual(normal["sp_after"],0)
        self.assertTrue(charged["sp_blocked_while_affecting"])
        self.assertGreater(charged["heal_request_q32"],normal["heal_request_q32"])
        self.assertTrue(charged["charged"])
        self.assertEqual(self.run_event("圣聆初雪",1,None,"activate",sp=24)["sp_after"],12)
        args=dict(ticks=30,sp=28,fresh_timer=True,recovery_talent_active=True)
        self.assertEqual(self.run_event("卡涅利安",3,"Y","sp",blocked=False,**args)["sp_after"],30)
        self.assertEqual(self.run_event("卡涅利安",3,"Y","sp",blocked=True,**args)["sp_after"],28)

    def test_every_skill_impact(self):
        enemy=dict(row=2,col=3,radius=.1,hp_q32=20000*ONE,resistance_q32=10*ONE,ground=True,eligible=True,prior_marks=4)
        for name, slots, modules in (("蜜蜡",2,[None,"X"]), ("卡涅利安",3,[None,"X","Y"]),("圣聆初雪",3,[None,"Y"])):
            for slot in range(1,slots+1):
                for module in modules:
                    args=dict(targets={"near":enemy,"far":dict(enemy,row=8,col=8)},placement=dict(row=2,col=2,direction="RIGHT"),
                              rows=9,cols=9,charged=True,completed_ramp_steps=20,aura_count=2)
                    result=self.run_event(name,slot,module,"impact",**args)
                    self.assertEqual(set(result["hits"]),{"near"})
                    hit=result["hits"]["near"]
                    self.assertLess(hit["hp_after_q32"],enemy["hp_q32"])
                    if (name,slot)==("卡涅利安",3):
                        self.assertEqual(hit["marks_after"],5)
                    if (name,slot)==("蜜蜡",2):
                        hit=self.run_event(name,slot,module,"impact",**args,source="obelisk_appearance",obelisk_tile=dict(row=2,col=3))["hits"]["near"]
                        self.assertEqual(hit["status_requests"]["stun_seconds"],3)

    def test_beeswax_deploy_to_first_hp_hit(self):
        card=resolve_caster_loadout(self.tables,"蜜蜡",1,"X")
        target=dict(row=4,col=3,radius=.1,eligible=True,hp_q32=3000*ONE,resistance_q32=10*ONE)
        scene=dict(frame=0,end_frame=500,placement=dict(row=2,col=2,direction="RIGHT"),
                   rows=7,cols=7,targets={"expanded":target,"outside":dict(target,row=6)})
        result=run_beewax_first_impact(self.tables,card,scene)
        self.assertEqual([r["frame"] for r in result["events"]],[0,300,319,320,321,324,325])
        self.assertEqual(set(result["hits"]),{"expanded"})
        self.assertEqual(result["hits"]["expanded"]["hp_after_q32"],7287700549556)
        early=run_beewax_first_impact(self.tables,card,dict(scene,end_frame=324))
        self.assertEqual(early["stop"],"horizon_before_impact")

    def test_beeswax_full_cycle_and_death_during_skill(self):
        card=resolve_caster_loadout(self.tables,"蜜蜡",1,"X")
        durable=dict(row=2,col=3,radius=.1,eligible=True,hp_q32=20000*ONE,resistance_q32=10*ONE)
        scene=dict(frame=0,end_frame=1500,placement=dict(row=2,col=2,direction="RIGHT"),rows=5,cols=5,
                   targets={"durable":durable,"fragile":dict(durable,hp_q32=1400*ONE)})
        result=run_beewax_cycle(self.tables,card,scene)
        attacks=[e for e in result["events"] if e["kind"]=="area_arts_damage"]
        self.assertEqual([r["frame"] for r in attacks],list(range(325,875,61)))
        self.assertEqual((result["natural_end_frame"],result["ready_again_frame"]),(921,1462))
        self.assertIn("fragile",attacks[1]["hits"])
        self.assertNotIn("fragile",attacks[2]["hits"])
        self.assertEqual(result["hp_after_q32"]["fragile"],0)
        self.assertEqual(scene["targets"]["fragile"]["hp_q32"],1400*ONE)

    def test_other_phalanx_mode_clocks(self):
        airborne=dict(row=2,col=3,radius=.1,eligible=True,hp_q32=100000*ONE,resistance_q32=10*ONE,
                      ground=False,airborne=True,immune_to_induction=True,prior_marks=0)
        e=dict(frame=100,end_frame=300,rows=5,cols=5,placement=dict(row=2,col=2,direction="RIGHT"),
               charged=True,aura_count=1,targets={"e":airborne})
        for name,slot,interval,first in (("卡涅利安",1,61,111),("卡涅利安",2,27,110),("卡涅利安",3,61,111),
                                        ("圣聆初雪",2,60,123),("圣聆初雪",3,46,117)):
            card=resolve_caster_loadout(self.tables,name,slot,"Y")
            result=run_phalanx_active_attacks(self.tables,card,e)
            self.assertEqual([x["impact_frame"] for x in result["events"]],list(range(first,301,interval)))
            self.assertLess(result["hp_after_q32"]["e"],airborne["hp_q32"])
        guarded=run_phalanx_active_attacks(self.tables,card,dict(e,targets={"e":dict(airborne,airborne=False)}))
        self.assertEqual(guarded["status"],"unresolved")

    def test_snow_module_deployment_and_departure(self):
        args=dict(permanent=True,skill_active=False,layers=0)
        self.assertEqual(self.run_event("圣聆初雪",3,"Y","snow_tile",action="deploy",**args)["layers"],1)
        self.assertEqual(self.run_event("圣聆初雪",3,None,"snow_tile",action="deploy",**args)["layers"],0)
        args.update(layers=4,permanent=False,skill_active=True)
        self.assertEqual(self.run_event("圣聆初雪",3,None,"snow_tile",action="teleport_off",**args)["layers"],4)
        self.assertFalse(self.run_event("圣聆初雪",3,None,"snow_tile",action="affected_enemy_walked_off",**args)["exists"])


if __name__ == "__main__":
    unittest.main()
