"""Run a fresh checked cohort and retain platform differences explicitly."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'fresh-run'


def main():
    subprocess.run([sys.executable, 'acquire_source.py'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, 'study.py', 'fresh-run'], cwd=ROOT, check=True)
    subprocess.run([sys.executable, 'check_results.py', 'fresh-run'], cwd=ROOT, check=True)
    saved = json.loads((ROOT / 'annotation-amended-execution/cases.json').read_text())
    fresh = json.loads((OUT / 'cases.json').read_text())
    assert [(r['id'], r['sha256'], r['regime']) for r in saved] == [(r['id'], r['sha256'], r['regime']) for r in fresh]
    rows = []
    for a, b in zip(saved, fresh):
        rows.append({'case': a['id'], 'complete_record_equal': a == b,
                     'exact_edges_equal': a['edges'] == b['edges'],
                     'arms': {arm: {'partition_equal': a['arms'][arm]['partition'] == b['arms'][arm]['partition'],
                                    'saved_cost': a['arms'][arm]['cz_equivalent'], 'fresh_cost': b['arms'][arm]['cz_equivalent'],
                                    'qasm_hash_equal': a['arms'][arm]['routed_qasm_sha256'] == b['arms'][arm]['routed_qasm_sha256']}
                              for arm in a['arms']}})
    receipt = {'state': 'fresh_independent_validation_passed_comparison_recorded',
               'complete_records_equal': sum(row['complete_record_equal'] for row in rows),
               'exact_graphs_equal': sum(row['exact_edges_equal'] for row in rows),
               'routed_hashes_equal': sum(v['qasm_hash_equal'] for row in rows for v in row['arms'].values()),
               'fresh_validation': json.loads((OUT / 'independent-validation.json').read_text()),
               'comparison': rows,
               'qualification': 'Fresh platform execution is checked independently. Differences remain explicit; saved first outcomes are never rewritten.'}
    (OUT / 'reproduction.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k not in ['comparison', 'fresh_validation']}, indent=2))


if __name__ == '__main__':
    main()
