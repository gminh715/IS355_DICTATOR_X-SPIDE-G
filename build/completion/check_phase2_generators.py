"""Exercise wording generators in scratch paths; never regenerate canonical results."""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone, timedelta
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import types
import zipfile
import xml.etree.ElementTree as E

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PREVIEW = OUT / 'phase2_preview'
sys.path.insert(0, str(ROOT / 'scripts'))
sys.stdout.reconfigure(encoding='utf-8')
START = json.loads((OUT / 'phase2_start.json').read_text(encoding='utf-8'))


def old_text(name):
    return subprocess.check_output(['git', 'show', START['head']+':'+name], cwd=ROOT).decode('utf-8')


def load(name, previous=False):
    path = ROOT / name
    module = types.ModuleType(('old_' if previous else 'new_') + path.stem)
    module.__file__ = str(path)
    code = old_text(name) if previous else path.read_text(encoding='utf-8')
    exec(compile(code, str(path), 'exec'), module.__dict__)
    return module


def numbers(value):
    return re.findall(r'(?<![\w])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?', str(value))


def main():
    PREVIEW.mkdir(exist_ok=True)
    old, new = load('scripts/aggregate.py', True), load('scripts/aggregate.py')
    frames = []
    for module in (old, new):
        outputs = {}
        module.write = lambda frame, stem, caption: outputs.update({stem: (frame.copy(), caption)})
        module.cmd_claim_evidence(argparse.Namespace())
        frames.append(outputs['Tab_Claim_Evidence'][0])
    assert frames[0]['claim_id'].tolist() == frames[1]['claim_id'].tolist()
    assert frames[0]['evidence_result_ids'].tolist() == frames[1]['evidence_result_ids'].tolist()
    for before, after in zip(frames[0]['claim'], frames[1]['claim']):
        assert numbers(before) == numbers(after), (numbers(before), numbers(after))
    frames[1].to_csv(PREVIEW / 'Tab_Claim_Evidence.csv', index=False)
    # The T1 command also writes a processed CSV: redirect that path before calling.
    numeric_tables = []
    for label, module in [('before', old), ('after', new)]:
        module.PROC_DIR = PREVIEW / label
        module.PROC_DIR.mkdir(exist_ok=True)
        outputs = {}
        module.write = lambda frame, stem, caption: outputs.update({stem: (frame.copy(), caption)})
        module.cmd_t1_repro(argparse.Namespace())
        numeric_tables.append(outputs)
    for name in numeric_tables[0]:
        pd.testing.assert_frame_equal(numeric_tables[0][name][0], numeric_tables[1][name][0], check_exact=True)
    assert (PREVIEW/'before/T1_01_clone_leakage_detail.csv').read_bytes() == (PREVIEW/'after/T1_01_clone_leakage_detail.csv').read_bytes()
    old_trace, new_trace = load('scripts/build_phase8_traceability.py', True), load('scripts/build_phase8_traceability.py')
    old_rows = old_trace.build_traceability_rows(ROOT)
    new_rows = new_trace.build_traceability_rows(ROOT)
    assert len(old_rows) == len(new_rows)
    for before, after in zip(old_rows, new_rows):
        for key in before:
            if key in {'metric_name', 'reported_value'}:
                assert numbers(before[key]) == numbers(after[key]), (before['metric_id'], key)
            else:
                assert before[key] == after[key], (before['metric_id'], key)
    pd.DataFrame(new_rows).to_csv(PREVIEW/'traceability_matrix.csv', index=False)
    (PREVIEW/'traceability_matrix.md').write_text(new_trace.render_traceability_md(new_rows), encoding='utf-8', newline='\n')
    # A complete deck preview exercises run joining, native tables, and notes.
    scratch = PREVIEW/'slide_root'
    for name in ['doc/week5/slides_source.pptx', 'results/raw/T1-01_runs.csv', 'results/RESULTS_MANIFEST.csv']:
        target = scratch/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/name, target)
    shutil.copytree(ROOT/'results/figures', scratch/'results/figures', dirs_exist_ok=True)
    import update_week5_slides as slides
    import sync_week5_content as sync
    slides.ROOT = scratch
    sync.ROOT = scratch
    sys.argv = ['update_week5_slides.py', '--commit', START['head'][:7], '--fuzz-complete']
    slides.main()
    deck = scratch/'build/week5/4_DICTATOR_IS355_Week5_Slides.pptx'
    paragraphs = []
    with zipfile.ZipFile(deck) as z:
        assert z.testzip() is None
        slide_parts = [n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)]
        assert len(slide_parts) == 23
        for name in z.namelist():
            if not name.startswith(('ppt/slides/slide', 'ppt/notesSlides/notesSlide')) or not name.endswith('.xml'):
                continue
            node = E.fromstring(z.read(name))
            for paragraph in node.findall('.//a:p', sync.NS):
                value = sync.text(paragraph)
                if value:
                    paragraphs.append({'part': name, 'text': value})
    (PREVIEW/'slide_paragraphs.json').write_text(json.dumps(paragraphs, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
    forbidden = re.compile(r'clone.leakage.free|leak.free|pure .*leakage|causal decomposition|architecture.invarian', re.I)
    hits = [p for p in paragraphs if forbidden.search(p['text'])]
    assert not hits, hits
    for paragraph in paragraphs:
        if '10.56' in paragraph['text'] and paragraph['part'] in {'ppt/slides/slide2.xml', 'ppt/slides/slide10.xml', 'ppt/slides/slide16.xml', 'ppt/notesSlides/notesSlide2.xml'}:
            assert 'D1.attest' in paragraph['text'], paragraph
    # Verify the research Python changes alter strings/document emission only.
    class Normalize(ast.NodeTransformer):
        def visit_Constant(self, node):
            return ast.copy_location(ast.Constant('<text>'), node) if isinstance(node.value, str) else node
        def visit_Expr(self, node):
            # The sole added audit line emits a constant prose note.
            if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute) and isinstance(node.value.func.value, ast.Name) and node.value.func.value.id == 'lines' and node.value.func.attr == 'append' and len(node.value.args)==1 and isinstance(node.value.args[0], ast.Constant) and isinstance(node.value.args[0].value, str):
                return None
            return self.generic_visit(node)
    source_paths = ['src/data/audit.py', 'src/data/pipeline.py', 'src/features/bigram.py', 'src/models/tuning.py', 'src/models/run_phase2.py', 'src/models/run_phase4_experiments.py']
    for name in source_paths:
        before = ast.dump(Normalize().visit(ast.parse(old_text(name))), include_attributes=False)
        after = ast.dump(Normalize().visit(ast.parse((ROOT/name).read_text(encoding='utf-8'))), include_attributes=False)
        assert before == after, name
    result = {
        'checked_at': datetime.now(timezone(timedelta(hours=7))).isoformat(), 'status': 'PASS',
        'claim_ids_and_evidence_locators_preserved': len(frames[1]),
        'claim_numeric_tokens_preserved': True,
        't1_numeric_tables_unchanged': len(numeric_tables[0]),
        't1_processed_bytes_unchanged_in_preview': True,
        'traceability_rows_numeric_values_ids_and_provenance_unchanged': len(new_rows),
        'research_python_sources_with_unchanged_computational_ast': source_paths,
        'slide_preview_count': 23, 'slide_preview_forbidden_claim_hits': len(hits),
        'scope': 'Preview generations only under build/completion/phase2_preview; source PPTX, canonical results/builds and original observations untouched. No experiments or visual/render review.',
    }
    with (OUT/'phase2_generator_checks.json').open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
