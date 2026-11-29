from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arkengine.caster_catalog import resolve_caster_loadout
from arkengine.caster_ranges import skill_range_cells
from arkengine.opening_scene import PinnedTables


class CasterRangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = PinnedTables()

    def grid(self, name, slot, module=None, **extra):
        event = dict(rows=5, cols=9, placement=dict(row=2, col=2, direction="RIGHT"))
        card = resolve_caster_loadout(self.tables, name, slot, module)
        return skill_range_cells(self.tables, card, {**event, **extra})

    def test_drones_and_spc(self):
        self.assertEqual(len(self.grid("澄闪", 3)["cells"]), 45)
        self.assertNotEqual(self.grid("夕", 1, "X")["cells"], self.grid("夕", 1, "Y")["cells"])

    def test_secondary_and_forward_shapes(self):
        self.assertEqual(len(self.grid("异客", 3, area="storm", target_tile=dict(row=2,col=4))["cells"]), 13)
        self.assertEqual(len(self.grid("异客", 2)["cells"]), 13)
        self.assertEqual(self.grid("玛露西尔", 3)["center"], (2,4))
        self.assertEqual(self.grid("玛露西尔", 2)["status"], "unresolved")

    def test_relay_and_revisited_tile(self):
        self.assertEqual(self.grid("谬因", 1)["status"], "unresolved")
        self.assertEqual(self.grid("谬因", 1, relays=[dict(row=2,col=4,direction="LEFT")])["cells"],
                         [(2,2), (2,3), (2,4)])
        self.assertEqual(self.grid("谬因", 2, allied_turns=[dict(row=2,col=3,direction="UP")])["cells"],
                         [(2,2),(2,3),(3,3),(4,3)])

    def test_servant_center_is_continuous_and_independent_of_owner(self):
        self.assertEqual(self.grid("死芒", 1)["radius"], 1.5)
        points = {label: dict(row=2.25, col=col) for label, col in
                  (("near", 6.25), ("edge", 6.5), ("far", 6.75), ("owner", 2))}
        area = self.grid("死芒", 1, area="servant_blast", servant_center=dict(row=2.25, col=5),
                         target_centers=points)
        self.assertEqual(area["center_hits"], dict(near=True, edge=None, far=False, owner=False))
        self.assertTrue(area["can_hit_air"])


if __name__ == "__main__":
    unittest.main()
