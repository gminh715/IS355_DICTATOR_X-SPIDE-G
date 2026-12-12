"""Audit the generated v2 deck against its frozen local evidence, without experiments."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'final_report/slides_v2'


def rows(name):
    path = Path(name)
    if not path.is_absolute():
        path = ROOT / path
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def f(value, digits=4):
    return f'{float(value):.{digits}f}'


def signed(value, digits=4):
    return ('+' if float(value) >= 0 else '−') + f(abs(float(value)), digits)


def ci(row):
    return f'[{signed(row["ci95_low"])}, {signed(row["ci95_high"])}]'


def audit(out_dir: Path = OUT):
    out_dir = Path(out_dir)
    deck = Presentation(out_dir / 'X-SPIDE-G_Slides_v2.pptx')
    receipt = json.loads((out_dir / 'BUILD_RECEIPT_v2.json').read_text(encoding='utf-8'))
    checks = []

    def check(name, condition):
        checks.append({'check': name, 'passed': bool(condition)})

    def text(index):
        slide = deck.slides[index - 1]
        return '\n'.join(
            shape.text if shape.has_text_frame else
            '\n'.join(cell.text for row in shape.table.rows for cell in row.cells)
            if shape.has_table else '' for shape in slide.shapes
        )

    def cells(index):
        return [[cell.text for cell in row.cells]
                for shape in deck.slides[index-1].shapes if shape.has_table
                for row in shape.table.rows]

    expected_commit = receipt['evidence_commit']
    expected_short = expected_commit[:7]
    expected_tag = receipt['evidence_tag']
    check('16 main + 17 appendix; 12 minute main talk',
          len(deck.slides) == 33 and receipt['main_slides'] == 16
          and receipt['appendix_slides'] == 17
          and sum(p['seconds'] for p in receipt['slides'][:16]) == 720)
    check('Each core result slide 7–12 has a table or figure, assessment and source',
          all(any(s.has_table or s.shape_type == 13 for s in deck.slides[i-1].shapes)
              and 'ASSESSMENT' in text(i) and f'evidence commit {expected_short}' in text(i)
              for i in range(7, 13)))
    check('No invalid generated numeric placeholders',
          all('NaN' not in text(i) and 'undefined' not in text(i) for i in range(1, 34)))
    check('No stale v1 gaps or EIP-8037 causal assertions in slides',
          all('lacks a dated results/DEVIATIONS.md' not in text(i)
              and 'S3 unrun' not in text(i)
              and 'S3: not run' not in text(i)
              and 'S3 remains unrun' not in text(i)
              and 'EIP-8037' not in text(i)
              for i in range(1, 34)))
    check('Reproducibility slide identifies active release tag and commit',
          f'{expected_tag} · commit {expected_short}' in text(17))
    check('Appendices A3 and A4 cite results/DEVIATIONS.md',
          'results/DEVIATIONS.md' in text(19) and 'results/DEVIATIONS.md' in text(20))
    summary = rows('results/tables/Tab_T1-02_summary.csv')
    lookup = {(r['method'], r['metric']): r for r in summary}
    full = cells(31)
    for row in full[1:]:
        for column, metric in enumerate(['pr_auc', 'f1', 'recall'], 1):
            r = lookup[row[0], metric]
            expected = f'{f(r["mean"])} ± {f(r["sd"])}\n[{f(r["ci95_low"])}, {f(r["ci95_high"])}]'
            check(f'T1 {row[0]} {metric}: mean/SD/CI', row[column] == expected and r['n'] == '25')
    repro_rows = rows('results/tables/Tab_T1-01_published_vs_reproduced.csv')
    primary = next(r for r in repro_rows if r['run_or_paper'] == 'E0_1009_47feats_unbal')
    bug_ctrl = next(r for r in repro_rows if r['run_or_paper'] == 'E0_1009_47feats_notebook_bug')
    check('RQ1 Inconclusive synchronized with column-swap bug control',
          abs(float(primary['delta_f1_vs_paper'])) > .03
          and abs(float(bug_ctrl['delta_f1_vs_paper'])) <= .001
          and '0.8669' in text(7)
          and cells(2)[1] == ['Inconclusive', 'Supported', 'Inconclusive', 'Supported', 'Rejected']
          and cells(13)[1][-1] == 'Inconclusive')
    stats = rows('results/tables/Tab_T1-02_prereg_holm8.csv')
    for displayed, r in zip(cells(25)[1:], stats, strict=True):
        check(f'Holm-8 {r["comparison"]}: difference/CI/wins',
              displayed[:3] == [r['comparison'], signed(r['mean_delta']), ci(r)]
              and displayed[4] == f'{r["wins"]} / {r["losses"]}')
    sensitivities = rows('results/tables/Tab_T2-01_ablation_sensitivity.csv')
    for displayed, r in zip(cells(32)[1:], sensitivities, strict=True):
        if r['study'] == 'S3_temporal_holdout' or not r['var_PR_AUC_sd']:
            check(f'T2 {r["variant"]}: n, S3 bootstrap CI and delta',
                  displayed[1] == r['n_folds']
                  and f(r['var_PR_AUC_mean']) in displayed[2]
                  and r['var_PR_AUC_boot_ci95'] in displayed[2]
                  and signed(r['Delta_PR_AUC']) in displayed[4])
        else:
            check(f'T2 {r["variant"]}: n, absolute metric and difference',
                  displayed[1] == r['n_folds']
                  and displayed[2] == f'{f(r["var_PR_AUC_mean"])} ± {f(r["var_PR_AUC_sd"])}'
                  and f'{signed(r["Delta_PR_AUC"])} {ci(r)}' == displayed[4])
    gas = rows('results/tables/Tab_T5-01_gas.csv')
    local = {(r['variant']+' '+r['function'], r['input_size']): r
             for r in gas if r['network'] == 'anvil_pyevm'}
    for displayed in cells(26)[1:]:
        r = local[displayed[0], displayed[1]]
        check(f'Gas {displayed[0]} N={displayed[1]}',
              displayed[2:4] == [r['state'], r['n']] and displayed[5] == f(r['mean'], 0)
              and displayed[4] == (f(r['estimated_gas'],0) if r['estimated_gas'] else 'N/A')
              and displayed[6] == (signed(r['diff_vs_estimate_pct'],1)+'%' if r['diff_vs_estimate_pct'] else 'N/A')
              and abs(float(displayed[7]) - float(r['cost_eth_20gwei']))
              <= max(1e-12, abs(float(r['cost_eth_20gwei'])) * .0005))
    check('Gas appendix includes cold, warm, and N=1/10/100/1000',
          all(x in text(26) for x in ['attest_cold_1_open', 'attest_cold_2_finalize',
                                     'attest_warm_replace', '1000']))
    latency = rows('results/tables/Tab_T5-02_latency.csv')
    for displayed, r in zip(cells(10)[1:], latency, strict=True):
        check(f'Latency {r["network"]}', displayed[1:] == [f(r[k],3) for k in ['median_s','p95_s','max_s']])
    external = rows('results/raw/T7-01_external_e6.csv')
    for displayed, metric in zip(cells(29)[1:], ['pr_auc','f1','recall'], strict=True):
        r = next(r for r in external if r['metric'] == metric)
        check(f'E6 {metric}: value/bootstrap SD/CI',
              displayed[1] == f'{f(r["value"])}\nSD {f(r["boot_std"],3)}'
              and displayed[2] == f'[{f(r["ci95_low"])}, {f(r["ci95_high"])}]')
    runtime = next(r for r in rows('results/raw/T7-01_runtime.csv') if r['stage'] == 'end_to_end')
    check('T7 full extraction median, p95 and sample count',
          f(runtime['median_ms'],2)+' ms' in text(12)
          and f(runtime['p95_ms'],2)+' ms' in text(12)
          and f'{int(runtime["n_contracts"]):,}' in text(12))
    e2e, batch = rows('results/raw/T6-01_e2e.csv'), rows('results/raw/T6-02_merkle_e2e.csv')
    check('T6 distinguishes mixed records from manual and independent targets',
          len(e2e) == 5 and len(batch) == 4 and cells(12)[1][1] == '1 / 1'
          and cells(12)[2][1] == '5 / 5' and cells(12)[3][1] == '4 / 4'
          and '1/5 planned' in text(12) and 'heterogeneous' in text(12))
    for displayed, r in zip(cells(27)[1:], rows('results/tables/Tab_T6-01_stage_timings.csv'), strict=True):
        check(f'T6 local timing {r["stage"]}',
              displayed[1] == r['n'] and displayed[2:] == [f(float(r[k])*1000,3) for k in ['mean_s','sd_s','median_s']])
    func = rows('results/tables/Tab_T3-01_functional.csv')
    check('All canonical functional groups retained',
          cells(33)[1:] == [[r['module'], r['variant'], f'{r["cases_passed"]} / {r["cases_total"]}'] for r in func])
    original = rows('results/RESULTS_MANIFEST.csv')
    mapped = rows(out_dir / 'RESULTS_MANIFEST_v2.csv')
    check('All 32 IDs preserve every original manifest field and match canonical slide references',
          len(original) == 32 and len(mapped) == 32
          and all(all(r[k] == original[i][k] for k in original[i])
                  and r['v2_slide_no'] == original[i]['slide_no']
                  and all(1 <= int(n) <= 33 for n in r['v2_slide_no'].split(';'))
                  for i, r in enumerate(mapped)))
    for name, digest in receipt['input_sha256'].items():
        check(f'Unmodified input {name}', hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest)
    with ZipFile(out_dir / 'X-SPIDE-G_Slides_v2.pptx') as archive:
        media = {hashlib.sha256(archive.read(n)).hexdigest() for n in archive.namelist() if n.startswith('ppt/media/')}
        check('All 8 canonical result figures embedded byte-for-byte',
              sum(digest in media for name,digest in receipt['input_sha256'].items() if name.startswith('results/figures/')) == 8)
    report = {'checks_passed': sum(r['passed'] for r in checks), 'checks_total': len(checks),
              'checks': checks, 'remaining_source_gaps': [
                  'No separate Week 4 lecturer feedback file archived; tracked via 4_DICTATOR_IS355_Week4.docx.',
                  'S3 covers a single 80/20 deployment-block holdout rather than multi-origin rolling CV.',
                  'Manual UI remains 1/5 planned; T6-02 batch records span heterogeneous environments.',
                  'E6 remains sanity-only (10 unseen Ponzi contracts); D3 batch accumulation latency is unmeasured.'
              ]}
    (out_dir / 'AUDIT_v2.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'{report["checks_passed"]}/{len(checks)} checks passed')
    failures = [r['check'] for r in checks if not r['passed']]
    if failures:
        raise SystemExit('\n'.join(failures))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dir', type=Path, default=OUT, help='Directory containing generated slides_v2 outputs')
    args = parser.parse_args()
    audit(args.dir)
