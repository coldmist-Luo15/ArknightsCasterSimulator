from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.elemental_casters import execute_elemental_event
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables


class ElementalEvents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def event(self, name, slot, action, module=None, **inputs):
        c=resolve_caster_loadout(self.tables,name,slot,module)
        event=dict(kind="elemental_skill",frame=60,action=action,effective_atk_q32=1000*ONE,**inputs)
        return execute_elemental_event(self.tables,c,event)

    def test_nymph(self):
        r=self.event("妮芙",1,"hit",burst_type="DARK")
        self.assertEqual([p["type"] for p in r["packets"]],["elemental_hp","arts"])
        r=self.event("妮芙",2,"after_arts",hp_before_arts_q32=100*ONE,hp_after_arts_q32=0)
        self.assertEqual(r["packets"][0]["amount_before_receiver_modifiers_q32"],25*ONE)
        packets = self.event("妮芙",3,"hit",burst_type="DARK")["packets"]
        self.assertEqual([p["type"] for p in packets], ["arts", "elemental_hp"])
        self.assertEqual(packets[0]["power_q32"], 0)
        self.assertEqual(self.event("妮芙",3,"burst_start","X",in_attack_range=False,prior_stacks=9,burst_type="DARK")["attack_speed"],12)
        self.assertEqual(self.event("妮芙",3,"burst_start","Y",in_attack_range=False,prior_stacks=9,burst_type="DARK")["stacks_after"],9)

    def test_blaze(self):
        r=self.event("烛煌",1,"field_hit");self.assertEqual(r["buff_circle_radius"],1.5)
        self.assertEqual(self.event("烛煌",2,"field_hit",airborne=True)["packets"],[])
        self.assertEqual(self.event("烛煌",2,"attack_start",max_hp_q32=100*ONE,hp_q32=4*ONE)["hp_after_q32"],0)
        self.assertEqual(self.event("烛煌",3,"burn_burst_start","X",ammo=24)["ammo_after"],25)
        self.assertIn("atk_buff_seconds",self.event("烛煌",3,"burn_burst_start","X",ammo=24))
        self.assertNotIn("atk_buff_seconds",self.event("烛煌",3,"burn_burst_start","Y",ammo=24))

    def test_mantra(self):
        hit=self.event("真言",2,"hit",burst_type_after_buildup="SANITY",bounce=1)
        self.assertEqual(hit["following_packet"]["type"],"elemental_hp")
        r=self.event("真言",3,"grant_palsy",previous_grants=2,eligible_in_grid={"a":1,"b":2})
        self.assertEqual((r["grants_after"],r["debuffs"]["b"]["overflow_added"]),(3,2))
        self.assertEqual(self.event("真言",3,"grant_palsy",previous_grants=2,eligible_in_grid={})["grants_after"],2)

    def test_necrass(self):
        self.assertEqual(self.event("死芒",1,"resummon",ordinary_tokens_upgraded=[True,False])["summon_attempts"],3)
        self.assertEqual(self.event("死芒",2,"tether_tick",link_active=False)["packets"],[])
        r=self.event("死芒",3,"consume_servant",special_level=5,consumed="upgraded")
        self.assertEqual((r["special_level_after"],r["heal_attempts"],r["block_and_forward_extension_added"]),(6,2,1))
        self.assertEqual(self.event("死芒",3,"skill_attack")["repeat_limit"],3)


if __name__ == "__main__":
    unittest.main()
