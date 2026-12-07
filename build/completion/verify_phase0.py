"""Verify the Phase 0 snapshots without regenerating research outputs."""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def verify():
    receipt = json.loads((OUT / 'capture_receipt.json').read_text(encoding='utf-8'))
    baseline = json.loads((OUT / 'raw_baseline.json').read_text(encoding='utf-8'))
    errors = []
    if digest(OUT / 'raw_baseline.json') != receipt['baseline_sha256']:
        errors.append('Baseline file differs from the original capture receipt.')
    if len(baseline) != receipt['protected_files']:
        errors.append('Protected file count differs from capture receipt.')
    changed = {}
    for name in ['raw_baseline.json', 'results_snapshot.json', 'source_snapshot.json']:
        mapping = json.loads((OUT / name).read_text(encoding='utf-8'))
        failures = []
        for relative, expected in mapping.items():
            path = (ROOT / relative).resolve()
            if not path.is_relative_to(ROOT) or not isinstance(expected, str) or len(expected) != 64:
                errors.append(f'Invalid baseline entry: {relative}')
                continue
            if not path.is_file() or digest(path) != expected:
                failures.append(relative)
        changed[name] = failures
    for name in ['raw_baseline.json', 'results_snapshot.json']:
        errors.extend(f'{name}: changed/missing {path}' for path in changed[name])
    allowed = ['doc/plans/implementation_plan_existing_results.md']
    errors.extend(f'Unexpected existing source change: {path}' for path in changed['source_snapshot.json'] if path not in allowed)
    inventory = json.loads((OUT / 'inventory.json').read_text(encoding='utf-8'))
    for category in ['immutable_inputs', 'immutable_observations', 'historical']:
        current = set()
        for name in inventory[category]['roots']:
            path = ROOT / name
            candidates = [path] if path.is_file() else path.rglob('*') if path.exists() else []
            current.update(p.relative_to(ROOT).as_posix() for p in candidates if p.is_file() and '__pycache__' not in p.parts)
        expected = set(inventory[category]['files'])
        errors.extend(f'{category}: file set changed: {path}' for path in sorted(current ^ expected))
    checks = json.loads((OUT / 'phase0_checks.json').read_text(encoding='utf-8'))
    errors.extend(f'Artifact check failed: {row["command"]}' for row in checks if row['exit_code'])
    report = {
        'checked_at': datetime.now(timezone(timedelta(hours=7))).isoformat(),
        'current_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'protected_files_checked': len(baseline),
        'results_and_configs_checked': len(json.loads((OUT / 'results_snapshot.json').read_text(encoding='utf-8'))),
        'original_source_files_checked': len(json.loads((OUT / 'source_snapshot.json').read_text(encoding='utf-8'))),
        'expected_existing_source_changes': changed['source_snapshot.json'],
        'new_phase0_files': ['doc/plans/phase0_execution.md', 'build/completion/'],
        'artifact_checks': len(checks), 'status': 'PASS' if not errors else 'FAIL', 'errors': errors,
        'scope': 'SHA-256/file-set preservation and two artifact existence checks only. Not a new experiment, full test suite, package consistency result, or visual review.',
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='Write the first verification receipt; refuse overwrite.')
    args = parser.parse_args()
    result = verify()
    if args.record:
        with (OUT / 'phase0_verification.json').open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
    raise SystemExit(0 if result['status'] == 'PASS' else 1)
