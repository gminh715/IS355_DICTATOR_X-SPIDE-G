"""One-time Phase 0 snapshot; reads research artifacts and writes only beside this file."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
NOW = lambda: datetime.now(timezone(timedelta(hours=7))).isoformat()


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def write(name, value):
    with (OUT / name).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def under(name):
    path = ROOT / name
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob('*') if p.is_file()) if path.exists() else []


def capture():
    if (OUT / 'raw_baseline.json').exists():
        raise SystemExit('Refusing to replace the original baseline.')
    started = NOW()
    status = git('status', '--porcelain=v1', '-z', '--untracked-files=all')
    (OUT / 'initial_status.porcelain').write_bytes(status)
    tokens = status.decode('utf-8').split('\0')
    entries = []
    i = 0
    while tokens[i]:
        token = tokens[i]
        entry = {'status': token[:2], 'path': token[3:]}
        if 'R' in token[:2] or 'C' in token[:2]:
            i += 1
            entry['original_path'] = tokens[i]
        entries.append(entry)
        i += 1
    index = git('ls-files', '--stage', '-z')
    write('initial_git_state.json', {
        'captured_at': started, 'timezone': 'Asia/Saigon',
        'head': git('rev-parse', 'HEAD').decode().strip(),
        'branch': git('branch', '--show-current').decode().strip(),
        'dirty': bool(status), 'status_entries': entries,
        'index_entries_sha256': hashlib.sha256(index).hexdigest(),
        'staged_diff_empty': not bool(git('diff', '--cached', '--name-only')),
        'head_scope': 'Reference commit only; does not represent the dirty working tree.',
    })
    tracked = git('ls-files', '--cached', '--others', '--exclude-standard', '-z').decode().split('\0')
    snapshot = {name: digest(ROOT / name) for name in sorted(set(tracked)) if name and (ROOT / name).is_file()}
    write('source_snapshot.json', snapshot)
    groups = {
        'immutable_inputs': ['data', 'splits', 'models', 'evidence', 'deployments.json', 'contracts/artifacts'],
        'immutable_observations': ['results/raw', 'results/logs', 'results/baselines'],
        'historical': ['doc/archive', 'doc/research/preregistration.md', 'doc/research/wdac_environment_note.txt'],
        'derived': ['results/processed', 'results/tables', 'results/figures', 'figures'],
        'maintained': ['README.md', 'doc/reports', 'doc/design', 'doc/guides', 'doc/research/CLAIM_EVIDENCE.md', 'doc/research/DEVIATIONS.md', 'doc/reproducibility.md', 'doc/week5', 'doc/README.md', 'doc/team.md'],
        'generators': ['scripts', 'src', 'configs', 'Makefile', 'reproduce.sh'],
        'build_products': ['build/week5', 'web/dist'],
    }
    observations = [p for p in (ROOT / 'results').glob('*') if p.is_file() and (
        p.name.endswith('_folds.csv') or p.name in {
            'E0_reproduction.csv', 'E5_gas.csv', 'E5_latency.csv', 'E6_predictions.csv',
            'E6_sanity_check.csv', 'error_analysis_cases.csv', 'feature_extraction_cost.csv'
        })]
    inventory = {}
    protected = set(observations)
    for category, roots in groups.items():
        paths = sorted({p for name in roots for p in under(name) if '__pycache__' not in p.parts})
        inventory[category] = {
            'roots': roots, 'files': [p.relative_to(ROOT).as_posix() for p in paths],
            'count': len(paths), 'bytes': sum(p.stat().st_size for p in paths),
        }
        if category in {'immutable_inputs', 'immutable_observations', 'historical'}:
            protected.update(paths)
    inventory['immutable_fold_and_benchmark_csvs'] = {'files': [p.relative_to(ROOT).as_posix() for p in sorted(observations)], 'count': len(observations)}
    write('inventory.json', inventory)
    baseline = {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(protected)}
    write('raw_baseline.json', baseline)
    # Separately retain every current numerical/derived output and configuration for later comparison.
    outputs = sorted(set(under('results') + under('configs')))
    write('results_snapshot.json', {p.relative_to(ROOT).as_posix(): digest(p) for p in outputs})
    commands = [
        [sys.executable, '--version'], ['python', '--version'], ['node', '--version'],
        ['npm', '--version'], ['pdflatex', '--version'], ['bibtex', '--version'],
        ['pdfinfo', '-v'], ['pdftoppm', '-v'], ['mutool', '-v'], ['soffice', '--version'],
    ]
    probes = []
    for command in commands:
        exe = shutil.which(command[0])
        record = {'requested_command': command, 'executable': exe, 'started_at': NOW()}
        if exe:
            try:
                proc = subprocess.run([exe, *command[1:]], cwd=ROOT, capture_output=True, text=True, errors='replace', timeout=20)
                record.update(exit_code=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)
            except (OSError, subprocess.TimeoutExpired) as error:
                record['error'] = str(error)
        else:
            record['status'] = 'unavailable_on_PATH'
        probes.append(record)
    packages = {}
    for name in ['pip', 'pytest', 'pandas', 'numpy', 'lightgbm', 'python-pptx', 'PyMuPDF', 'Pillow', 'pywin32']:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    powerpoint = None
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r'PowerPoint.Application\CLSID') as key:
                powerpoint = winreg.QueryValue(key, None)
        except OSError:
            pass
    write('environment.json', {
        'captured_at': NOW(), 'platform': platform.platform(), 'python_executable': sys.executable,
        'python_version': sys.version, 'venv': sys.prefix != sys.base_prefix, 'packages': packages,
        'web_node_modules_exists': (ROOT / 'web/node_modules').is_dir(),
        'web_dist_exists': (ROOT / 'web/dist/index.html').is_file(),
        'powerpoint_registered_clsid': powerpoint,
        'slides_note': 'PPTX XML can be inspected with stdlib zipfile. Registration/package presence is not a successful render or visual inspection.',
        'commands': probes,
    })
    patterns = re.compile(r'pure clone|clone.leakage|leak.free|causal|architectur.*invarian|EIP.8037|No separate lecturer|4 Dec|11 Dec|13 Dec', re.I)
    candidates = [*under('scripts'), ROOT / 'src/models/run_phase4_experiments.py']
    findings = []
    for path in candidates:
        if path.suffix != '.py' or '__pycache__' in path.parts:
            continue
        for line, value in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if patterns.search(value):
                findings.append({'path': path.relative_to(ROOT).as_posix(), 'line': line, 'text': value})
    write('generator_claim_inventory.json', findings)
    write('capture_receipt.json', {
        'started_at': started, 'finished_at': NOW(), 'protected_files': len(baseline),
        'source_files': len(snapshot), 'initial_status_entries': len(entries),
        'baseline_sha256': digest(OUT / 'raw_baseline.json'),
        'scope': 'Local inventory, file hashing and tool version probes only. No experiments, generators, packaging, transactions or tests executed by capture.',
    })
    print(json.dumps({'protected_files': len(baseline), 'source_files': len(snapshot), 'status_entries': len(entries), 'baseline_sha256': digest(OUT / 'raw_baseline.json')}))


if __name__ == '__main__':
    capture()
