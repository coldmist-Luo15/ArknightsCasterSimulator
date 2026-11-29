import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from arkengine.blaze_ring import run_blaze_ring
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.fixed import ONE
from arkengine.opening_scene import PinnedTables


class BlazeRingTests(unittest.TestCase):
    def test_equipped_host_ring_to_enemy_burst(self):
        t = PinnedTables()
        scenario = dict(frame=0,end_frame=550,placement=dict(row=3,col=1,direction="RIGHT"),rows=8,cols=9,
            guard=dict(row=3,col=4,max_hp_q32=4000*ONE),
            enemy=dict(row=3,col=5,radius=.2,level="NORMAL",hp_q32=50000*ONE,arts_resistance_q32=0))
        damage = {}
        for mod in ("X","Y"):
            card = resolve_caster_loadout(t,"烛煌",1,mod)
            r = run_blaze_ring(t,card,scenario)
            self.assertEqual([e["frame"] for e in r["events"][:4]],[0,240,255,285])
            burst, = [e for e in r["element_events"] if e["kind"]=="burst_start"]
            self.assertEqual(burst["frame"],435)
            hits = [e for e in r["element_events"] if e["kind"]=="elemental_hp"]
            self.assertEqual([(e["frame"],e["source"]) for e in hits],[(435,"FIRE"),(435,"blaze_burst_talent")])
            damage[mod]=hits[1]["damage_q32"]
            self.assertTrue(all(a["arts_damage_q32"]==r["events"][3]["arts_damage_q32"] for a in r["events"][3:]))
        self.assertGreater(damage["X"],damage["Y"])
        immune = run_blaze_ring(t,card,dict(scenario,enemy=dict(scenario["enemy"],element_immune=True)))
        self.assertLess(immune["receiver"]["hp_q32"],scenario["enemy"]["hp_q32"])
        self.assertIsNone(immune["receiver"]["burst"])
        self.assertEqual({e["reason"] for e in immune["element_events"]},{"element_immune"})
        bad = dict(scenario,guard=dict(row=3,col=4,max_hp_q32=1))
        with self.assertRaises(ValueError):
            run_blaze_ring(t,card,bad)


if __name__=="__main__":
    unittest.main()
