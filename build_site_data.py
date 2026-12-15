"""Project the complete saved cohort; keep exact integers as strings."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXECUTED = ROOT / 'annotation-amended-execution'
SITE = ROOT / 'site'


def main():
    validation = json.loads((EXECUTED / 'independent-validation.json').read_text())
    assert validation['state'] == 'passed' and validation['saved_routings_independently_checked'] == 700
    records = json.loads((EXECUTED / 'cases.json').read_text())
    (SITE / 'cases').mkdir(parents=True, exist_ok=True)
    index = []
    for record in records:
        body = (json.dumps(record, separators=(',', ':'), allow_nan=False) + '\n').encode()
        (SITE / 'cases' / f"{record['id']}.json").write_bytes(body)
        base = record['arms']['canonical_seed0']['cz_equivalent']
        exchange = record['arms']['exchange']['cz_equivalent']
        total = sum(int(edge[2]) for edge in record['edges'])
        gain = int(record['arms']['exchange']['cut_numerator']) - int(record['arms']['canonical_seed0']['cut_numerator'])
        index.append({'id': record['id'], 'benchmark': record['benchmark'].split('benchmarks/')[1],
                      'family': record['benchmark'].split('benchmarks/')[1].split('/')[0],
                      'qubits': record['qubits'], 'regime': record['regime'], 'capacity': record['capacity'],
                      'base_cost': base, 'exchange_cost': exchange, 'cost_difference': base - exchange,
                      'cut_fraction_gain': gain / total,
                      'sha256': hashlib.sha256(body).hexdigest()})
    examples = {}
    for name, predicate in {
        'helps': lambda c: c['regime'] == 'tight' and c['cost_difference'] > 0,
        'hurts': lambda c: c['regime'] == 'tight' and c['cost_difference'] < 0,
        'cut_only': lambda c: c['regime'] == 'tight' and c['cost_difference'] == 0 and c['cut_fraction_gain'] > 0,
        'unchanged': lambda c: c['regime'] == 'tight' and c['cost_difference'] == 0 and c['cut_fraction_gain'] == 0,
    }.items():
        examples[name] = next(c['id'] for c in index if predicate(c))
    data = {'cases': index, 'validation': validation,
            'control_summary': json.loads((EXECUTED / 'control-summary.json').read_text()),
            'examples': examples,
            'scope': 'Fixed author-artifact small-circuit census, compatibility environment; not full Atomique or physical fidelity.'}
    (SITE / 'index.json').write_text(json.dumps(data, separators=(',', ':'), allow_nan=False) + '\n')
    (SITE / 'math.mjs').write_bytes((ROOT / 'site-math.mjs').read_bytes())
    print(f'Projected all {len(records)} cases; examples {examples}')


if __name__ == '__main__':
    main()
