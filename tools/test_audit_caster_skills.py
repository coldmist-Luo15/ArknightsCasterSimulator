"""Configuration evidence only; no assertions about skill execution time."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_caster_skills import build, changed_refs, compare_records, inventory, markdown, select

ROOT = Path(__file__).resolve().parents[1]
CURRENT = ROOT / 'runs/2026-11-17-phase1/gamedata-current'
HISTORICAL = ROOT / 'runs/2026-11-17-phase1b/gamedata-historical-retry'


def sample():
    # A repeated, noncontiguous profile and a shared skill with different binding overrides.
    skill = {'skillId': 'shared', 'levels': [
        {'skillType': 'MANUAL', 'durationType': 'NONE', 'duration': duration, 'prefabId': 'prefab', 'name': 'Skill',
         'spData': {'spType': 'INCREASE_WITH_TIME', 'increment': 0.0, 'maxChargeTime': 1, 'initSp': 3, 'spCost': 9}}
        for duration in (-1, -2, 0, -1)]}
    unit = {'profession': 'CASTER', 'isNotObtainable': False, 'name': 'Caster', 'skills': [
        {'skillId': 'shared', 'overrideTokenKey': 'token_a', 'overridePrefabKey': None, 'unlockCond': {}}]}
    second = deepcopy(unit)
    second['skills'][0]['overrideTokenKey'] = None
    return {'character': {'char_1_a': unit, 'char_2_b': second, 'char_3_c': {**unit, 'skills': []},
                          'char_guest': {**unit, 'isNotObtainable': True}, 'token_guest': unit,
                          'char_other': {**unit, 'profession': 'SPECIAL'}},
            'skill': {'shared': skill}}


class ConfigTests(unittest.TestCase):
    def test_counts_distinguish_bindings_from_unique_records(self):
        report = inventory(*select(sample()))
        self.assertEqual(report['summary'], {'candidate_operators': 3, 'empty_skill_arrays': 1, 'bindings': 2,
                         'bound_level_rows': 8, 'distinct_skill_ids': 1, 'distinct_skill_level_rows': 4,
                         'configuration_profiles': 2, 'bindings_with_profile_changes': 2})
        a, b, c = report['operators']
        self.assertEqual([op['id'] for op in (a, b, c)], ['char_1_a', 'char_2_b', 'char_3_c'])
        self.assertEqual([x['bindings'][0]['overrideTokenKey'] for x in (a, b)], ['token_a', None])
        self.assertEqual(c['bindings'], [])
        self.assertFalse(report['strict_battle_ready'])

    def test_same_profile_may_recur_without_merging_across_levels(self):
        report = inventory(*select(sample()))
        by_sign = {p['fields']['duration_sign']: p['members'] for p in report['profiles']}
        self.assertEqual([(m['first_ordinal'], m['last_ordinal']) for m in by_sign['negative']
                          if m['operator'] == 'char_1_a'], [(1, 2), (4, 4)])
        self.assertEqual([m['first_ordinal'] for m in by_sign['zero']], [3, 3])
        levels = report['levels_by_skill_id']['shared']
        self.assertEqual([x['duration'] for x in levels], [-1, -2, 0, -1])
        self.assertEqual(levels[1]['ref'], 'skill#/shared/levels/1')
        self.assertEqual(levels[2]['spData']['increment'], 0.0)

    def test_missing_skill_or_unknown_scope_is_not_an_empty_skill_array(self):
        for mutate in [lambda t: t['skill'].pop('shared'), lambda t: t['skill']['shared'].update(skillId='other'),
                       lambda t: t['skill']['shared'].update(levels=[]),
                       lambda t: t['character']['char_1_a'].pop('isNotObtainable')]:
            t = sample()
            mutate(t)
            with self.assertRaises(ValueError):
                select(t)

    def test_invalid_numbers_are_not_classified_but_unknown_enum_is_retained(self):
        for value in [None, True, float('nan'), float('inf'), '0']:
            t = sample()
            t['skill']['shared']['levels'][0]['duration'] = value
            with self.assertRaises(ValueError):
                inventory(*select(t))
        t = sample()
        t['skill']['shared']['levels'][0]['skillType'] = 'NEW_FROM_CONFIG'
        self.assertIn('NEW_FROM_CONFIG', {p['fields']['skillType'] for p in inventory(*select(t))['profiles']})

    def test_comparison_includes_nonprofile_fields_and_unmatched_ids(self):
        old = {'retired': {}, 'shared': {'levels': [{'description': None, 'a/b~': [1, 2], 'x': None}]}, 'same': {}}
        new = {'added': {}, 'shared': {'levels': [{'description': '', 'a/b~': [1], 'flag': None}]}, 'same': {}}
        diff = compare_records(old, new, 'skill#')
        self.assertEqual(diff, {'only_current': ['added'], 'only_baseline': ['retired'], 'identical_common': 1,
                               'changed_common': {'shared': ['skill#/shared/levels/0/' + p
                                                            for p in ('a~1b~0/1', 'description', 'flag', 'x')]}})
        self.assertEqual(list(changed_refs(False, 0, 'root')), ['root'])


@unittest.skipUnless(CURRENT.is_dir() and HISTORICAL.is_dir(), 'pinned snapshots not installed')
class PinnedEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = build(CURRENT, HISTORICAL)

    def test_every_level_of_every_candidate_slot_has_exactly_one_profile(self):
        report = self.report
        levels = report['levels_by_skill_id']
        expected = Counter((op['id'], b['slot'], b['skillId'], i + 1) for op in report['operators']
                           for b in op['bindings'] for i in range(len(levels[b['skillId']])))
        actual = Counter((m['operator'], m['slot'], m['skillId'], i) for group in report['profiles']
                         for m in group['members'] for i in range(m['first_ordinal'], m['last_ordinal'] + 1))
        self.assertEqual(expected, actual)
        self.assertEqual(len(actual), 1334)
        self.assertEqual((len(report['operators']), len(levels), len(report['profiles'])), (60, 124, 18))
        self.assertEqual(report['summary']['bindings_with_profile_changes'], 10)

    def test_historical_changes_and_logos_anchor(self):
        report = self.report
        diff = report['comparison']['bound_skill_records']
        self.assertEqual(diff['identical_common'], 118)
        self.assertEqual(len(diff['only_current']), 4)
        self.assertEqual(diff['only_baseline'], [])
        self.assertEqual(diff['changed_common'], {k: [f'skill#/{k}/levels/{i}/description' for i in range(10)]
                                                  for k in ('skchr_aroma_2', 'skchr_sbell2_2')})
        self.assertEqual(report['comparison']['operator_skills_arrays']['identical_common'], 58)
        row = report['levels_by_skill_id']['skchr_logos_2'][-1]
        self.assertEqual((row['skillType'], row['duration'], row['spData']['initSp'], row['spData']['spCost']),
                         ('MANUAL', 20.0, 20, 30))
        self.assertIn('skchr_sbell2_2', markdown(report))


if __name__ == '__main__':
    unittest.main()
