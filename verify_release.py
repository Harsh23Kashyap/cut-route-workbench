"""Check all published case projections, objective scores and runtime bytes."""

import hashlib
import json
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text())


def main():
    seal = load('SCIENTIFIC_SEAL.json')
    seal = seal.get('files', seal)
    for name, digest in seal.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    saved = load('annotation-amended-execution/cases.json')
    index = load('site/index.json')
    assert len(saved) == len(index['cases']) == 140
    assert index['validation'] == load('annotation-amended-execution/independent-validation.json')
    assert index['control_summary'] == load('annotation-amended-execution/control-summary.json')
    ids = {row['id']: row for row in saved}
    for row in index['cases']:
        body = (ROOT / f"site/cases/{row['id']}.json").read_bytes()
        assert hashlib.sha256(body).hexdigest() == row['sha256']
        assert json.loads(body) == ids[row['id']]
    assert len(list((ROOT / 'site/cases').glob('*'))) == 140
    for regime in ['tight', 'loose']:
        rows = [r for r in saved if r['regime'] == regime]
        values = []
        counts = {'improved': 0, 'tied': 0, 'regressed': 0}
        for r in rows:
            base = r['arms']['canonical_seed0']['cz_equivalent']
            changed = r['arms']['exchange']['cz_equivalent']
            values.append(Fraction(base - changed, base) if base else Fraction(0))
            counts['improved' if changed < base else 'regressed' if changed > base else 'tied'] += 1
        summary = index['validation']['summary'][regime]
        assert summary['counts'] == counts
        assert summary['exact_mean'] == str(sum(values) / len(values))
        assert summary['mean_fractional_cz_equivalent_reduction'] == float(sum(values) / len(values))
        for arm in ['literal_seed0', 'exchange', 'best16', 'cut_optimum']:
            differences = [r['arms']['canonical_seed0']['cz_equivalent'] - r['arms'][arm]['cz_equivalent'] for r in rows]
            assert index['control_summary'][regime][arm] == {
                'lower_routing_cost': sum(x > 0 for x in differences), 'equal': sum(x == 0 for x in differences),
                'higher_routing_cost': sum(x < 0 for x in differences), 'total_absolute_cz_equivalent_difference': sum(differences)}
        cut_differences = [int(r['arms']['best16']['cut_numerator']) - int(r['arms']['exchange']['cut_numerator']) for r in rows]
        assert index['control_summary'][regime]['best16_versus_exchange_cut'] == {
            'best16_higher': sum(x > 0 for x in cut_differences), 'equal': sum(x == 0 for x in cut_differences),
            'exchange_higher': sum(x < 0 for x in cut_differences)}
    runtime = {str(f.relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest()
               for f in (ROOT / 'site').rglob('*') if f.is_file()}
    assert runtime == load('WEBSITE_RELEASE.json')
    print(json.dumps({'state': 'passed', 'scientific_seals': len(seal), 'runtime_files': len(runtime),
                      'case_projections_exact': 140, 'all_primary_and_control_counts_checked': True}))


if __name__ == '__main__':
    main()
