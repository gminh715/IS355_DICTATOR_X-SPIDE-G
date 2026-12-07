"""Verify Phase 2 preservation and its recorded checks; no experiment execution."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
ALLOWED = {
    'doc/design/design_v2.md', 'doc/reports/data_audit.md', 'doc/reports/defense_qa.md',
    'doc/reports/final_report.md', 'doc/reports/rq1_reproduction.md', 'doc/reports/rq2_results.md',
    'doc/reports/traceability_matrix.md', 'doc/research/CLAIM_EVIDENCE.md', 'doc/research/DEVIATIONS.md',
    'doc/week5/report/main.tex', 'doc/plans/implementation_plan_existing_results.md',
    'scripts/aggregate.py', 'scripts/build_phase8_traceability.py', 'scripts/clean_week5_annotations.py',
    'scripts/make_figures.py', 'scripts/sync_week5_content.py', 'src/data/audit.py',
    'src/data/pipeline.py', 'src/features/bigram.py', 'src/models/run_phase2.py',
    'src/models/run_phase4_experiments.py', 'src/models/tuning.py',
}


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf-8'))


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def verify():
    errors = []
    start = read('phase2_start.json')
    assert digest(OUT/'raw_baseline.json') == read('capture_receipt.json')['baseline_sha256']
    for name in ['raw_baseline.json', 'results_snapshot.json']:
        for relative, expected in read(name).items():
            path = ROOT/relative
            if not path.is_file() or digest(path) != expected:
                errors.append(f'{name}: changed or missing {relative}')
    inventory = read('inventory.json')
    for group in ['immutable_inputs', 'immutable_observations', 'historical']:
        current = set()
        for name in inventory[group]['roots']:
            path = ROOT/name
            candidates = [path] if path.is_file() else path.rglob('*') if path.exists() else []
            current.update(p.relative_to(ROOT).as_posix() for p in candidates if p.is_file() and '__pycache__' not in p.parts)
        errors.extend(f'{group}: changed file set {p}' for p in current.symmetric_difference(inventory[group]['files']))
    changed = []
    for relative, expected in start['file_hashes'].items():
        path = ROOT/relative
        if not path.is_file() or digest(path) != expected:
            changed.append(relative)
    errors.extend('Unexpected existing file change: '+p for p in changed if p not in ALLOWED)
    before = subprocess.check_output(['git', 'show', start['head']+':doc/week5/report/main.tex'], cwd=ROOT).decode('utf-8')
    after = (ROOT/'doc/week5/report/main.tex').read_text(encoding='utf-8')
    for pattern in [r'\\(?:cite\w*|ref|Cref|label)\{[^}]*\}', r'\\begin\{equation\}.*?\\end\{equation\}']:
        assert re.findall(pattern, before, re.S) == re.findall(pattern, after, re.S), pattern
    num = lambda text: re.findall(r'(?<![\w])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?', text)
    old_tables = re.findall(r'\\begin\{table\}.*?\\end\{table\}', before, re.S)
    new_tables = re.findall(r'\\begin\{table\}.*?\\end\{table\}', after, re.S)
    assert len(old_tables) == len(new_tables)
    assert all(num(a) == num(b) for a,b in zip(old_tables,new_tables)), 'LNCS table numeric values changed'
    checks = read('phase2_checks.json')
    errors.extend('Failed command: '+str(c['command']) for c in checks if c['exit_code'])
    assert read('phase2_generator_checks.json')['status'] == 'PASS'
    assert read('phase2_scan_after.json')['unsupported_active_assertions_after_review'] == 0
    pytest_check = next(c for c in checks if 'pytest' in c['command'])
    assert '23 passed' in pytest_check['stdout']
    result = {
        'checked_at': datetime.now(timezone(timedelta(hours=7))).isoformat(),
        'current_head': subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'status': 'PASS' if not errors else 'FAIL', 'errors': errors,
        'protected_files_unchanged': len(read('raw_baseline.json')),
        'results_and_configs_unchanged': len(read('results_snapshot.json')),
        'prior_completion_records_unchanged': sum(p.startswith('build/completion/') for p in start['file_hashes']),
        'allowed_existing_file_changes': changed,
        'lncs_table_numeric_values_unchanged': len(old_tables),
        'lncs_citations_references_labels_and_equations_unchanged': True,
        'logged_commands': len(checks), 'artifact_statistics_tests_passed': 23,
        'generator_checks': read('phase2_generator_checks.json'),
        'scope': 'Preservation and documented artifact/generator checks only. Source PPTX and canonical results remain unchanged; preview is not a final build or visual review.',
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    result = verify()
    if args.record:
        with (OUT/'phase2_verification.json').open('x', encoding='utf-8', newline='\n') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write('\n')
    raise SystemExit(0 if result['status']=='PASS' else 1)
