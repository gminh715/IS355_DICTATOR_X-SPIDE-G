"""Recorded, one-time wording edits for completion Phase 2; no experiment execution."""
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[2]
START = json.loads((ROOT/'build/completion/phase2_start.json').read_text(encoding='utf-8'))
if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() != START['head']:
    raise SystemExit('This is a one-time Phase 2 edit record; HEAD has advanced. Use verify_phase2.py for verification.')


def edit(name, pairs):
    path = ROOT / name
    value = path.read_bytes().decode('utf-8')
    for old, new in pairs:
        if '\r\n' in value:
            old, new = old.replace('\n', '\r\n'), new.replace('\n', '\r\n')
        if old not in value:
            if new in value:
                continue
            raise ValueError(f'Missing expected text in {name}: {old[:90]}')
        value = value.replace(old, new)
    path.write_bytes(value.encode('utf-8'))


edit('doc/research/CLAIM_EVIDENCE.md', [
    ('All Result IDs (`R*`) resolve directly to files, commands, and commits in `results/RESULTS_MANIFEST.csv` and `results/tables/Tab_Claim_Evidence.csv`.',
     'Result IDs (`R*`) retain their locators in `results/RESULTS_MANIFEST.csv`. The wording and `scripts/aggregate.py claim-evidence` generator were calibrated on 7 December 2026; generated canonical tables await Phase 4 synchronization. Original observations and numerical outputs remain unchanged.'),
    ('**Clone leakage severely inflates Ponzi detection benchmarks:** Enforcing MinHash near-clone grouping (`group_near`) drops', '**Random-to-near-grouped protocol comparison:** Moving to recorded MinHash grouping (`group_near`) changes'),
    ('with consistent inflation across', 'with differences in the same direction in the tested'),
    ('**In-fold opcode bigrams beat clone-controlled X-SPIDE, whereas compact 15-d CFG features alone do not clear the `+0.020` MDE:**', '**In-fold opcode bigrams improve near-grouped E1; the 15-d CFG addition does not clear the `+0.020` MDE in this configuration:**'),
    ('and generalizes across XGB', 'and has gains meeting within-family Holm criteria in the tested XGB'),
    ('**CFG loop-and-call features provide consistent structural explainability across seeds and model families:**', '**Recorded CFG attribution rankings are stable across seeds and agree among tested tree models:**'),
    ('**Vyper `0.4.3` `k`-of-`n` quorum registry prevents admin override, Sybil injection, and 1-byte evidence tampering:**', '**Historical checks support the specified Vyper `0.4.3` commitment and quorum invariants, including hash-tamper detection:**'),
    ('Vyper `assert` revert branches pass', 'explicit Vyper `assert` branches are covered in the historical record'),
    ('**Merkle batching (`D3`, `N = 100`) slashes L2/Cancun attestation cost by `99.1%` while Sepolia confirms in 1 block median:**', '**Gas savings and receipt latency are separate measurements:** Merkle batching (`D3`, `N = 100`) reduces Cancun/L2 gas by `99.1%`.'),
    ('; `D1.attest` confirms', '. Separately, `D1.attest` receipt inclusion is'),
])
p = ROOT / 'doc/research/CLAIM_EVIDENCE.md'
value = p.read_bytes().decode('utf-8')
gaps = {
    'C1': ('**Strong** for observed protocol differences; causal attribution unverified', 'Each seed has OOF predictions on the same corpus, with different folds/training contexts. No common test T*, residual-similarity measurement, LSH recall audit, Jaccard sweep or cluster bootstrap. Group-ID separation verifies recorded groups, not exhaustive near-clone discovery. P2 exact exists only for LightGBM. S3 was not run (`0%` block coverage). The recorded `0.90` threshold, historically differing from the `0.85` text, is not an optimized choice.'),
    'C2': ('**Strong** for E4b in tested configurations; **Negative** for E4c clearing `+0.020` MDE', 'E6 is code-only sanity evidence with `10` unique non-overlapping Ponzi contracts and wide CI (`PR-AUC = 0.6169 [0.3497, 0.8784]`, Risk R6). Broad external generalization, other architectures and independently audited labels remain unverified. This result does not establish that CFG representations are universally ineffective.'),
    'C3': ('**Strong** for observed XAI stability; **Inconclusive** for registered RQ2b', 'Static lookback jump resolution leaves `526/7,446` (`7.06%`) contracts with `unresolved_jump_ratio > 0.50`; the audit records `202` seed-42 false negatives without identifying unresolved jumps as their cause. Best CFG global rank is 5–8 (mean 6.2). SHAP describes fitted-model attribution, not verified causal mechanisms or label correctness. Mixed-label groups require independent auditing; S3 remains unrun.'),
    'C4': ('**Strong** within recorded invariants/tests and threat model', 'Commitments and authorized auditor agreement do not certify ML accuracy or ground truth. Residual risks include `>=k` colluding/compromised auditors, EOA governance of future cases, RPC trust and loss of off-chain evidence. The historical 3 December `61`-test / `250`-trace confirmation and explicit branch coverage are bounded evidence, not an absolute system-safety proof.'),
    'C5': ('**Conditional** on environment and measurement scope', 'Sepolia L1 D3 N=100 costs `15,474.7` gas/case (`>10k`); fork attribution is unverified. D3 accumulation/full-pipeline latency is unmeasured. D1.attest has `n=30/network`, making p95 indicative within single UTC windows. Manual UI remains `1/5`, separate from RPC and local diagnostics. Testnet fee references do not establish mainnet cost.'),
}
lines = value.splitlines(keepends=True)
for i, line in enumerate(lines):
    for claim, (strength, gap) in gaps.items():
        if line.startswith('| **'+claim+'** |'):
            cells = line.rstrip('\r\n').split('|')
            assert len(cells) == 7, cells
            cells[4], cells[5] = ' '+strength+' ', ' '+gap+' '
            lines[i] = '|'.join(cells) + ('\r\n' if line.endswith('\r\n') else '\n')
value = ''.join(lines)
if 'Historical notes in raw/logs' not in value:
    value += '\nHistorical notes in raw/logs, `results/sensitivity_summary.csv`, `results/multi_baseline_rq1_leakage.csv` and old generated tables retain their bytes and IDs. Their causal leakage wording is interpreted as the observed protocol differences above. Sequential LightGBM differences `-0.0201` and `-0.0283` sum to `-0.0484` arithmetically; separate causal effects have not been identified.\n'
p.write_bytes(value.encode('utf-8'))

edit('doc/reports/rq1_reproduction.md', [
    ('controlled `E1_S0_random_5x5` causal decomposition', 'matched-budget `E1_S0_random_5x5` protocol comparison'),
    ('Controlled Causal Decomposition:', 'Matched-Budget Protocol Comparison:'),
    ('Controlled 3-Step Causal Decomposition', 'Sequential Protocol Differences'),
    ('disentangling evaluation-protocol effects from pure clone leakage:', 'comparing the recorded protocols. Each seed produces OOF predictions on the same corpus, but folds, fitted training contexts, inner validation outcomes and selected thresholds differ. No common fixed test T* or residual-similarity analysis isolates a causal leakage effect:'),
    ('| Single Factor Varied |', '| Protocol Transition |'), ('| Causal Interpretation |', '| Descriptive Interpretation |'),
    ('Pure evaluation-protocol uplift', 'Observed tuning/cutoff/repetition difference'),
    ('Pure exact-clone leakage', 'Observed random-to-exact difference'),
    ('Pure near-clone leakage', 'Observed exact-to-near difference'),
    ('**Total pure clone leakage**', '**Observed random-to-near difference**'),
    ('Exact-clone quarantine', 'Exact-grouped partitioning'), ('Near-clone quarantine', 'Near-grouped partitioning'),
    ('**Full clone quarantine under identical 5×5 nested protocol**', '**Random-to-near partition change under matched nested tuning budget**'),
    ('Combined transition (protocol `+0.0102` + clone `-0.0484`)', 'Combined transition (random-protocol `+0.0102` + grouping `-0.0484`)'),
    ('Net paper-to-leak-free shift', 'Net paper-to-near-grouped difference'),
    ('**Pure clone leakage (`E1_S0_random_5x5` → `E1`):**', '**Observed protocol difference (`E1_S0_random_5x5` → `E1`):**'),
    ('Under an identical 5×5 nested Optuna + $\\tau^*$ protocol, blocking exact and near-clones lowers', 'Under the same 5×5 nested Optuna budget and inner OOF threshold-selection rule, the near-grouped evaluation has lower'),
    ('decomposed cleanly into', 'with sequential differences of'),
    ('**`-0.0201`** exact-clone + **`-0.0283`** near-clone leakage', '**`-0.0201`** random-to-exact + **`-0.0283`** exact-to-near'),
    ('actually *underestimated* pure clone leakage by', 'is smaller than the matched-budget random-to-near difference by'),
    ('because moving from `GridSearch + 0.5` to `5×5 Nested Optuna + τ*` improved random-split performance', 'while the observed random-split protocol change from `GridSearch + 0.5` to `5×5 Nested Optuna + τ*` has higher performance'),
    ('To verify that the RQ1 clone-leakage inflation (`E1_S0_random_5x5 -> E1`) is not an artifact of leaf-wise LightGBM,', 'To examine the random/near-grouped difference (`E1_S0_random_5x5 -> E1`) beyond the LightGBM configuration,'),
    ('ungrouped random splitting inflates', 'the recorded random-CV scores exceed near-grouped scores by'),
])

edit('doc/reports/final_report.md', [
    ('The detailed study summary follows. Full calibration of its existing wording and generator text belongs to completion Phase 2.\n\n', ''),
    ('leak-free `group_near`', 'clone-aware `group_near`'),
    ('isolates **-0.0484 PR-AUC** (`-0.0561 F1`) of pure clone leakage (`-0.0201` exact-clone + `-0.0283` near-clone)', 'records a **-0.0484 PR-AUC** (`-0.0561 F1`) random-to-near difference (`-0.0201` random-to-exact + `-0.0283` exact-to-near)'),
    ('because nested tuning adds `+0.0102`', 'with an observed random-protocol difference of `+0.0102`'),
    ('generalize across all four model families', 'are observed in the four tested model families'),
    ('and can strict grouped validation eliminate it?', 'and how do recorded clone-grouped protocols compare?'),
    ('against leak-free 5×5', 'against clone-aware 5×5'),
    ('Leak-Free Bytecode & N-Gram vs. CFG Benchmark', 'Clone-Aware Bytecode & N-Gram vs. CFG Benchmark'),
    ('leakage-free in-fold', 'fold-fitted'),
    ('for controlled `S0` leakage decomposition', 'for the matched-budget `S0` protocol comparison'),
    ('Controlled Clone-Leakage Decomposition', 'Matched-Budget Clone-Grouped Comparison'),
    ('isolates **-0.0484 PR-AUC** (`-0.0561 F1`) of pure clone leakage (`-0.0201` exact-clone + `-0.0283` near-clone, `RQ1-S0`)', 'records a **-0.0484 PR-AUC** (`-0.0561 F1`) random-to-near difference (`-0.0201` random-to-exact + `-0.0283` exact-to-near, `RQ1-S0`)'),
    ('shows both RQ1 and RQ2 conclusions are architecture-invariant', 'shows the same direction of protocol differences and feature-addition findings in these tested configurations'),
    ('XGBoost is statistically equivalent', 'the XGBoost difference is non-significant'),
    ('reflecting either up to 10% opcode variation within $J \\ge 0.90$ near-clone families or post-deployment behavioral differences (e.g., dormant vs. active instances of a template)', 'identifying candidates for independent label auditing. Jaccard is computed over opcode-shingle sets and connected components may link pairs transitively; it is not a bound on bytecode variation. Label errors and post-deployment behavioral differences remain possible explanations that the current audit has not resolved'),
])

edit('doc/reports/rq2_results.md', [
    ('(total pure clone leakage)', '(observed random-to-near difference; same corpus, different folds)'),
    ('(pure exact-clone leakage)', '(observed random-to-exact difference)'),
    ('Exact-hash deduplication leaves near-clones across folds (`+0.0283` leakage bias)', 'Observed exact-to-near difference (`+0.0283`); different fold partitions'),
    ('Because `group_near` clusters ($J \\ge 0.90$) allow up to 10% opcode variation and X-SPIDE\'s labeling incorporates post-deployment transaction behavior (e.g., dormant vs active deployments of the same bytecode template), mixed-label clone clusters create friction for static bytecode features when account activity is low or ambiguous.', 'These clusters identify cases for independent label auditing. Jaccard measures opcode-shingle sets, not a percentage of opcode/bytecode edits, and connected components may join pairs transitively. Label errors and deployment-specific behavior are possible explanations; the current audit does not determine which applies.'),
    ('**Pre-deployment static detection (`E3b`):**', '**Code-only representation (`E3b`):**'),
    ('directly addressing pre-deployment / zero-transaction Ponzi detection without relying on post-hoc transaction counts', 'using code-only inputs. Performance on a separately sampled day-0/pre-deployment population has not been evaluated'),
    ('pure clone leakage inflates random splits by', 'random scores exceed near-grouped scores by'),
    ('(`+0.0201` exact + `+0.0283` near-clone)', '(`+0.0201` random-to-exact + `+0.0283` exact-to-near; descriptive differences)'),
    ('mixed-label exact/near-clone deployments account for nearly a fifth', 'mixed-label exact/near-clone groups contain nearly a fifth'),
])

edit('doc/reports/defense_qa.md', [
    ('Controlled 3-Step Causal Decomposition That Eliminated Leakage', 'Matched-Budget Random/Exact/Near Protocol Comparison'),
    ('removes **`-0.0201` PR-AUC** (`-0.0300` F1) of pure exact-clone leakage', 'records a **`-0.0201` PR-AUC** (`-0.0300` F1) difference'),
    ('removes another **`-0.0283` PR-AUC**', 'records another **`-0.0283` PR-AUC** difference'),
    ('of pure clone leakage.', 'as an observed random-to-near difference. Each seed covers the same corpus OOF, but folds and training contexts differ; no common-test causal isolation was performed.'),
    ('Holding the 5×5 nested Optuna + $\\tau^*$ protocol 100% constant', 'Holding the 5×5 nested Optuna budget and $\\tau^*$ selection rule constant'),
    ('leakage-free **Tabular MLP**', 'fold-fitted **Tabular MLP**'),
    ("proving `F-GSEM`'s gap is not a LightGBM artifact", 'showing the same direction in the four tested configurations, without a claim about every architecture'),
    ('matching XGBoost statistically', 'having a non-significant difference from XGBoost'),
    ('code-only `F-BIGRAM` remains deployable on **zero-tx day-0 newly deployed contracts** where transaction features are zero!', 'code-only `F-BIGRAM` accepts bytecode without transaction features; separate day-0 performance remains unmeasured.'),
])

edit('doc/research/DEVIATIONS.md', [
    ('Tighter `0.90` threshold conservatively preserves cluster boundary and confirms `-0.0484` PR-AUC clone leakage.', 'The recorded threshold is `0.90`; the observed random-to-near PR-AUC difference is `-0.0484`. Neither optimality nor exhaustive near-clone discovery was measured.'),
    ('Isolates pure clone leakage from hyperparameter/threshold protocol differences.', 'Matches the tuning budget and threshold-selection rule across different split protocols.'),
    ('Proves pure clone leakage (`-0.0484` PR-AUC, `-0.0561` F1) cleanly across all 4 families.', 'Records random-to-near differences (`-0.0484` PR-AUC, `-0.0561` F1 for LightGBM) with the same direction in 4 tested families; no common-test causal isolation.'),
    ('Confirms consistent `-0.044` to `-0.056` leakage and consistent `+F-BIGRAM` superiority across all 4 families.', 'Records consistent `-0.044` to `-0.056` random-to-near differences and positive `+F-BIGRAM` gains in the 4 tested families.'),
    ('Clone leakage remains a supported sub-result.', 'The random-to-near performance difference remains a supported descriptive sub-result.'),
])

edit('src/models/run_phase4_experiments.py', [
    ('(total pure clone leakage)', '(observed random-to-near difference; same corpus, different fold/training contexts; no common-test causal isolation)'),
    ('(pure exact-clone leakage)', '(observed random-to-exact difference; different fold/training contexts)'),
])
edit('src/data/pipeline.py', [('controlled causal baseline', 'matched-budget random baseline')])
edit('src/features/bigram.py', [('leak-free top-k vectorization', 'training-fold top-k vectorization')])
edit('src/models/tuning.py', [('guarantees zero leakage across folds while', 'keeps feature selection fitted to that training slice while')])
edit('src/models/run_phase2.py', [('leakage-controlled `group_near`', 'clone-aware `group_near`')])

edit('scripts/build_phase8_traceability.py', [
    ('E1_S0 random 5x5 control & pure clone leakage', 'E1_S0 random 5x5 control & observed protocol differences'),
    ('pure clone leakage vs E1: Delta PR-AUC=', 'random-to-near difference vs E1: Delta PR-AUC='),
    ('({exact_drop:+.4f} exact, {near_drop:+.4f} near)', '({exact_drop:+.4f} random-to-exact, {near_drop:+.4f} exact-to-near)'),
    ('(protocol {s0_pr_mean-e0_grid[\'PR-AUC\']:+.4f} + clone {total_clone_drop:+.4f})', '(random-protocol {s0_pr_mean-e0_grid[\'PR-AUC\']:+.4f} + grouping {total_clone_drop:+.4f})'),
    ('S1 group_exact vs group_near leakage', 'S1 group_exact vs group_near protocol difference'),
    ('Cross-family RQ1 clone leakage (E1_S0 vs E1, 25 folds, 99 feats)', 'Cross-family RQ1 random-to-near differences (E1_S0 vs E1, 25 folds, 99 feats)'),
])
edit('doc/reports/traceability_matrix.md', [
    ('E1_S0 random 5x5 control & pure clone leakage', 'E1_S0 random 5x5 control & observed protocol differences'),
    ('pure clone leakage vs E1: Delta PR-AUC=', 'random-to-near difference vs E1: Delta PR-AUC='),
    ('(-0.0201 exact, -0.0283 near)', '(-0.0201 random-to-exact, -0.0283 exact-to-near)'),
    ('(protocol +0.0102 + clone -0.0484)', '(random-protocol +0.0102 + grouping -0.0484)'),
    ('S1 group_exact vs group_near leakage', 'S1 group_exact vs group_near protocol difference'),
    ('Cross-family RQ1 clone leakage (E1_S0 vs E1, 25 folds, 99 feats)', 'Cross-family RQ1 random-to-near differences (E1_S0 vs E1, 25 folds, 99 feats)'),
])
edit('doc/week5/report/main.tex', [
    ('Clone-Leakage-Free', 'Clone-Aware'), ('Clone-Free', 'Clone-Aware'),
    ('near-clone-isolated', 'clone-aware'), ('clone-isolated', 'clone-aware'),
    ('Clone-Isolated Corpus', 'Clone-Aware Corpus'),
    ('strict near-clone isolation', 'the recorded near-grouped protocol'),
    ('near-clone quarantine', 'near-clone grouping'),
    ('Near-Clone Quarantine', 'Near-Clone Grouping'),
    ('Under identical nested tuning, pure clone leakage inflates Precision--Recall Area Under the Curve (PR-AUC) by', 'Under matched nested tuning budgets, random Precision--Recall Area Under the Curve (PR-AUC) exceeds near-grouped PR-AUC by'),
    ('exact, $+0.0283$ near-clone', 'random-to-exact, $+0.0283$ exact-to-near'),
    ('and isolate $+0.0484$ PR-AUC of pure clone leakage', 'and record a random-over-near PR-AUC difference of $+0.0484$'),
    ('exact deduplication (', 'exact-grouped evaluation ('),
    ('removes $-0.0201$ PR-AUC, and MinHash quarantine', 'has a $-0.0201$ PR-AUC difference, and MinHash grouping'),
    ('removes $-0.0283$, totaling $-0.0484$ pure clone leakage', 'has a $-0.0283$ difference, totaling a $-0.0484$ random-to-near difference'),
    ('Pure clone leakage', 'Random/near difference'),
    ('Clone-leakage deflation', 'Random-to-near-grouped PR-AUC differences'),
    ('split-granularity leakage', 'split-granularity differences'),
    ('confirm architecture invariance:', 'show consistent trends in the four tested families:'),
    ('random splitting inflates PR-AUC by', 'random PR-AUC exceeds near-grouped PR-AUC by'),
    ('XGBoost matches (', 'the XGBoost difference is non-significant ('),
    ('frozen \\texttt{group\\_near} splits with in-fold tuning block leakage.', 'frozen \\texttt{group\\_near} splits separate recorded groups, and preprocessing/tuning are fitted within training folds.'),
    ('from $\\le 10\\%$ code drift or dormant deployments.', 'requiring independent label auditing; label error and deployment-specific behavior remain possible explanations.'),
    ('\\texttt{F-BIGRAM} beats \\texttt{F-GSEM} because', 'One possible explanation of the recorded \\texttt{F-BIGRAM}/\\texttt{F-GSEM} difference is that'),
    ('inflating random-split PR-AUC by', 'with random PR-AUC exceeding near-grouped PR-AUC by'),
    ('with $10.56\\text{ s}$ (Sepolia) and $1.21\\text{ s}$ (Arbitrum Sepolia) median confirmation.', '. Separately, \\texttt{D1.attest} receipt inclusion has $10.56\\text{ s}$ (Sepolia) and $1.21\\text{ s}$ (Arbitrum Sepolia) medians.'),
    ('), confirms in $10.56\\text{ s}$ median', '). Separately, \\texttt{D1.attest} receipt inclusion is $10.56\\text{ s}$ median'),
    (', and achieves 100\\% assert-branch coverage across invariants', '. Historical tests cover 100\\% of the explicit assert branches for invariants'),
])

edit('doc/reports/data_audit.md', [('controlled `E1_S0_random_5x5` protocol-vs-clone decomposition', 'matched-budget `E1_S0_random_5x5` protocol comparison')])

print('Applied bounded Phase 2 prose edits; research computations and outputs were not run.')
