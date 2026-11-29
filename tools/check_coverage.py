"""Report readiness. An exploratory/partial model never qualifies for reproduction."""
import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATUSES = {'missing', 'approximate', 'implemented', 'verified'}


def audit(document):
    problems = []
    if document.get('schema_version') != 1:
        problems.append({'id': 'schema', 'reason': 'unsupported coverage schema'})
    if document.get('inventory_complete') is not True:
        problems.append({'id': 'inventory', 'reason': 'mechanism dependency inventory is not complete'})
    if document.get('version_binding_verified') is not True:
        problems.append({'id': 'version', 'reason': 'client/config/map/hotfix binding has not been verified'})
    mechanisms = document.get('mechanisms', [])
    if not mechanisms:
        problems.append({'id': 'inventory', 'reason': 'empty mechanism inventory'})
    seen = set()
    for mechanism in mechanisms:
        mid = mechanism.get('id')
        if not mid or mid in seen:
            problems.append({'id': mid, 'reason': 'missing or duplicate mechanism ID'})
        seen.add(mid)
        status = mechanism.get('status')
        if status not in STATUSES:
            problems.append({'id': mid, 'reason': 'unknown mechanism status'})
        elif status != 'verified':
            problems.append({'id': mid, 'reason': mechanism.get('gap') or status})
        else:
            # Status text is not sufficient evidence. A later validator must bind
            # code, tests, observations and hashes before enabling strict runs.
            problems.append({'id': mid, 'reason': 'verified-evidence validator not implemented'})
    if not document.get('game_comparison'):
        problems.append({'id': 'game_comparison', 'reason': 'no matching game comparison has been recorded'})
    else:
        problems.append({'id': 'game_comparison', 'reason': 'game-comparison validator not implemented'})
    return {'scope': document.get('scope'), 'ready_for_reproduction': False,
            'registered_mechanisms': len(mechanisms), 'issues': problems}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coverage', type=Path, default=ROOT/'mechanics/h9-6.json')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    report = audit(json.loads(args.coverage.read_text(encoding='utf-8')))
    text = json.dumps(report, ensure_ascii=False, indent=2)+'\n'
    if args.out:
        args.out.write_text(text, encoding='utf-8')
        print(json.dumps({k: v for k, v in report.items() if k != 'issues'}, ensure_ascii=False))
        print('issues:', len(report['issues']))
    else:
        print(text, end='')
    raise SystemExit(2 if not report['ready_for_reproduction'] else 0)


if __name__ == '__main__':
    main()
