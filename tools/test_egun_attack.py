"""Regression tests for the bounded 3.8.99 animation reader; never execute game assets."""
import struct
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_egun_attack import parse_skeleton, collect


def string(s):
    raw = s.encode('ascii'); return bytes((1 + len(raw),)) + raw


def fixture():
    header = string('test') + string('3.8.99') + bytes(17) + b'\1' + string('OnAttack')
    # Deliberately an empty setup section: this reader validates the anchored
    # animation section, not the character rig. The real bundles are checked separately.
    data = header + b'\1\1\0' + bytes(4) + b'\1\0\6'
    for name in ('Attack','Default','Die','Idle','Move','Skill'):
        data += string(name) + bytes(7)  # empty sections through draw order
        data += (b'\1' + struct.pack('>f',0.25) + bytes(7)) if name == 'Attack' else b'\0'
    return data


class ShooterClips(unittest.TestCase):
    def test_named_clip_and_end_boundary(self):
        data = fixture(); out = parse_skeleton(data)
        self.assertEqual(out['Attack']['events'][0]['seconds'], 0.25)
        self.assertEqual(out['Skill']['events'], [])
        for bad in (data[:-1], data+b'\0', data.replace(b'Default',b'De_fault'),
                    data.replace(b'3.8.99',b'4.0.00'), data.replace(struct.pack('>f',0.25),struct.pack('>f',float('nan')))):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError): parse_skeleton(bad)

    def test_official_shooter_samples(self):
        result = collect()['enemies']; self.assertEqual(len(result),2)
        self.assertNotEqual(result[0]['skeleton_sha256'],result[1]['skeleton_sha256'])
        for enemy in result:
            self.assertEqual(enemy['wait_for_attack_event'],1)
            self.assertEqual(enemy['projectile_key'],'projectile_enemy_egun')
            for name, seconds in [('Attack',13/30), ('Skill',8/30)]:
                event, = enemy['clips'][name]['events']
                self.assertEqual(event['name'],'OnAttack'); self.assertAlmostEqual(event['seconds'],seconds,places=6)
            self.assertIsNone(enemy['verified_launch_logic_frame'])


if __name__=='__main__': unittest.main()
