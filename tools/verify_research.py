"""Reproduce integrity/coverage checks against the frozen local research inputs.

These checks validate research tooling and explicit failure boundaries, not gameplay.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from index_metadata import MetadataError, MetadataIndex


ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=ROOT/'runs/2026-11-17-H9-6-independent')
    args = parser.parse_args()
    run = args.run.resolve()
    source = run/'apk-native/extracted/assets/bin/Data/Managed/Metadata/global-metadata.dat'
    raw = source.read_bytes()
    metadata = MetadataIndex(raw)
    checks = {'metadata_structure_and_member_ownership': True}
    try:
        MetadataIndex(bytes([raw[0] ^ 1])+raw[1:])
    except MetadataError:
        checks['altered_source_rejected'] = True
    else:
        raise AssertionError('Modified source was accepted')
    for type_name, method_name in [('BattleController', 'ManualFrameTick'),
                                   ('WangStoneTriggerManager', '_DoStoneExplode')]:
        typ = next(t for t in metadata.types if t['namespace'] == 'Torappu.Battle' and t['name'] == type_name)
        members = metadata.methods[typ['method_start']:typ['method_start']+typ['method_count']]
        assert any(m['name'] == method_name for m in members)
        checks[type_name+'.'+method_name] = True
    for script, argv in [(ROOT/'tools/check_coverage.py', []), (run/'model.py', ['--search', '1'])]:
        result = subprocess.run([sys.executable, '-X', 'utf8', str(script), *argv], cwd=ROOT,
                                capture_output=True, text=True, encoding='utf-8', timeout=30)
        assert result.returncode == 2, (str(script), result.returncode, result.stderr)
        checks[script.name+'_strict_cli_rejected'] = True
    model = load('exploratory_opening', run/'model.py')
    candidate = json.loads((run/'candidate.json').read_text(encoding='utf-8'))
    for call in [lambda: model.Simulation(candidate['config']), lambda: model.search(1)]:
        try:
            call()
        except RuntimeError:
            pass
        else:
            raise AssertionError('Strict API accepted incomplete model')
    checks['strict_api_rejected'] = True
    model.self_check()
    sim = model.Simulation(candidate['config'], exploratory=True, record=True)
    result = sim.run(until=135.4)
    assert result['coverage_stop']['reason'] == 'unsupported_enemy'
    assert result['coverage_stop']['key'] == 'enemy_1172_dugago_2'
    assert not result['complete_clear'] and not result['reproducible_in_game']
    checks['exploratory_stopped_before_unsupported_enemy'] = True
    (run/'guarded-exploration.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (run/'guarded-events.jsonl').write_text(''.join(json.dumps(e, ensure_ascii=False)+'\n' for e in sim.events), encoding='utf-8')
    paths = [ROOT/'tools/index_metadata.py', ROOT/'tools/check_coverage.py', Path(__file__), run/'model.py']
    report = {'checks': checks, 'verified_layer': 'research tooling, source integrity and explicit coverage stops',
              'game_validation': False,
              'simulation': {k: result[k] for k in ('t', 'kills', 'spawned', 'leaks', 'alive', 'coverage_stop', 'validation_layer')},
              'source_hashes': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (run/'validation-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
