"""Freeze the existing single-commit inputs and derive this experiment's roster."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
GAME = ROOT / 'runs/2026-10-30-source-validation/gamedata'
OLD = ROOT / 'runs/2026-10-30-H9-6'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(name, value):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    chars, skills, equips, ranges = [read(GAME / (n + '.json')) for n in ('character', 'skill', 'battle_equip', 'range')]
    units = {}
    for short, cid in [('wang', 'char_2027_wang'), ('makoto', 'char_4217_makoto')]:
        char = chars[cid]
        module = equips['uniequip_002_' + short]['phases'][-1]
        stats = char['phases'][-1]['attributesKeyFrames'][-1]['data'].copy()
        for k, v in char['favorKeyFrames'][-1]['data'].items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                stats[k] += v
        for pot in char['potentialRanks']:
            if pot.get('buff'):
                for attr in pot['buff']['attributes']['attributeModifiers']:
                    assert attr['formulaItem'] == 'ADDITION'
                    stats[{'ATK': 'atk', 'COST': 'cost'}[attr['attributeType']]] += attr['value']
        for attr in module['attributeBlackboard']:
            stats[{'max_hp': 'maxHp', 'atk': 'atk', 'def': 'def'}[attr['key']]] += attr['value']
        units[short] = dict(id=cid, name=char['name'], phase=2, level=90, potential=6,
                            trust=200, skill=3, skill_level=10, module='uniequip_002_' + short,
                            module_level=3, stats=stats, skill_data=skills[char['skills'][2]['skillId']]['levels'][-1],
                            talents=[t['candidates'][-1] for t in char['talents'] if t and t.get('candidates')],
                            module_data=module, range=ranges[char['phases'][-1]['rangeId']])
    sources = [GAME / (n + '.json') for n in ('character', 'skill', 'battle_equip', 'range', 'manifest')]
    sources += [OLD / 'map' / n for n in ('level.raw.json', 'enemies.response.json', 'manifest.json')]
    write('sources.json', {'gamedata_commit': read(GAME / 'manifest.json')['commit'],
                          'map_version': 'not provided by lutonada; not claimed client-version matched',
                          'inputs': [{'path': str(p.relative_to(ROOT)), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sources]})
    write('request.json', {'map': 'H9-6', 'level': 'obt/hard/level_hard_09-06',
                          'roster': units, 'goal': 'zero leaks, only selected two operators and legal tokens/devices',
                          'user_constraint': 'Independent calculation. No strategy guides, clear videos, or borrowed deployments/timings.',
                          'source_boundary': 'A search result title was seen before prohibition; no video was opened or viewed, no strategy imported.',
                          'operation_assumption': '1x logical seconds; pause allowed for selecting and deploying; no auto-control of game'})
    write('input/level.json', read(OLD / 'map/level.raw.json'))
    write('input/enemies.json', read(OLD / 'map/enemies.response.json')['data']['EnemyDatas'])
    write('input/ranges.json', ranges)
    write('input/stone.json', chars['token_10064_wang_stone1'])
    buff = read(OLD / 'gamedata-battle/buff.json')
    write('input/relevant_buffs.json', {k: v for k, v in buff.items() if any(s in k for s in ('wang_', 'makoto_', 'mandra', 'dupilr', 'dugago', 'duspfr', 'duholy', 'dusocr', 'dushdo', 'durokt'))})
    assert units['wang']['stats']['atk'] == 756
    assert units['makoto']['stats']['atk'] == 893
    print(json.dumps({k: v['stats'] for k, v in units.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()
