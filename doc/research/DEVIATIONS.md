# Deviations from the Registered Week 4 Plan & Milestone Status

Every change after the Week 4 registered test plan (`4_DICTATOR_IS355_Week4.docx`, 2026-11-15) is logged below with its rationale and impact on conclusions.

## 1. Milestone Status (M1–M4)

| Milestone | Description | Target Date | Status | Date Reached | Git Commit / Tag |
|---|---|---|---|---|---|
| **M1** | Data Audit, CBOR Strip & 80 Frozen Splits (`contracts.parquet`, `splits/`) | 2026-11-18 | **Complete** | 2026-11-13 | `1d344d2` / `dec0538` |
| **M2** | Complete ML Sweeps (`E0`–`E6`, `S1`–`S4`, `v1.1` Refresh, Multi-Baseline & 5-Seed SHAP Audit) | 2026-11-29 | **Complete** | 2026-11-21 (audit sync 2026-12-03) | `9f9a032` / `v1.0-report` |
| **M3** | Smart Contracts `v1.1` (`D1`–`D3`, `T1`–`T13`), Sepolia & Arbitrum Sepolia Logs | 2026-12-07 | **Complete (T6 partial UI scope)** | 2026-11-21 | `5120e68` (`v1.0-final`) |
| **M4** | Reproducible Results Package (Part 4), Week 5 LNCS Report & Slides Freeze | 2026-12-04 | **Complete in release v1.0-report** | 2026-12-03 | Tag `v1.0-report` |

---

## 2. Deviation Log (`doc/research/DEVIATIONS.md`)

| # | Date | Scenario / Item | Registered in Week 4 | What we did instead | Why | Effect on conclusions |
|---|---|---|---|---|---|---|
| 1 | 2026-11-13 | `T1-01` / `T1-02` (`splits/`) | Week 4 text wrote MinHash Jaccard threshold `0.85` in Step 2 Card, while the code/pipeline used `0.90`. | Frozen `S_code_group_near` splits used 5-gram opcodes, 128 permutations, Jaccard threshold `t = 0.90` (`4,711` clusters, 59.09% Ponzi in multi-groups). | Align documentation with actual `src/data/clones.py` execution locked at M1 (`1d344d2`). | The recorded threshold is `0.90`; the observed random-to-near PR-AUC difference is `-0.0484`. Neither optimality nor exhaustive near-clone discovery was measured. |
| 2 | 2026-11-21 | `T1-01` (`E1_S0_random_5x5`) | Compared `E0` (85/15 + 5-fold GridSearchCV on `S_full`) against `E1` (5×5 nested Optuna on `group_near`). | Added `E1_S0_random_5x5` using the *exact same* 5×5 nested Optuna + OOF `tau*` protocol on random splits (`S_code_random`). | Matches the tuning budget and threshold-selection rule across different split protocols. | Records random-to-near differences (`-0.0484` PR-AUC, `-0.0561` F1 for LightGBM) with the same direction in 4 tested families; no common-test causal isolation. |
| 3 | 2026-11-21 | `T1-02` / `T2-02` (`F-GSEM` v1.1) | Single-component cyclomatic complexity `E - V + 2` in `F-GSEM`. | Fixed `src/features/gsem.py` (`5535f40`) to multi-component McCabe `M_C = E - V + 2P` and re-ran `E3c, E4c, E4d`, `S1/S2/S4`, `E6`, and TreeSHAP (`9f9a032`). | Disconnected EVM basic-block subgraphs caused negative/understated complexity under `E - V + 2`. | `E4c` PR-AUC remained `+0.0075` (`p_Holm = 0.6036`, n.s.); conclusion unchanged and mathematically sound. |
| 4 | 2026-12-02 | `T1-01` / `T1-02` (Multi-baseline audit) | LightGBM only across `E0`–`E4d`. | Added post-hoc multi-family robustness audit (`XGBoost`, `Random Forest`, `Tabular MLP`) on `E1_S0`, `E1`, `E4b`, `E4c` plus cross-model TreeSHAP agreement. | Verify RQ1 leakage and RQ2 bigram vs CFG findings are not LightGBM artifacts. | Records consistent `-0.044` to `-0.056` random-to-near differences and positive `+F-BIGRAM` gains in the 4 tested families. |
| 5 | 2026-11-13 | `T2-02` (`S3` temporal holdout) | Temporal holdout `S3` gated on `>= 50%` `block_number` coverage. | Recorded `S3 = SKIPPED_NO_TIMESTAMPS` (`0.0%` `block_number` coverage; BigQuery credentials unavailable locally). | Pre-registered coverage gate triggered honestly. | Temporal concept drift remains an accepted external validity threat until deployment timestamps are recovered. |
| 6 | 2026-11-21 | `T3-01` / `T4-05` (`v1.1` contracts & fuzz) | `T1`–`T12` contract suite with 250 Hypothesis traces; global `threshold` and no Sybil roster nonce. | Upgraded `D1`–`D3` to `v1.1` (`T13`: per-case `required_threshold` snapshot, `created_roster_nonce`, symmetric `STATUS_DISPUTED`, `revoke_removed_auditor_vote`); ran 25 Hypothesis traces (`max_examples=25`, `deadline=None`) + 58/58 revert branches (`55` tests in `T3/T4/T6` + `6` deliverable tests = `61` passed). Also, local Windows WDAC blocked `_scrypt.pyd` on `2026-12-02`, so `T3-01_functional.csv` and `T4_security.csv` use the Part 4c CSV format backed by `doc/reports/contract_coverage.md` (`5120e68`). | Closed 3 governance edge cases from security audit (`826a771`); bounded Hypothesis runtime (`286s` total suite); adhered to WDAC sandbox without bypassing security controls. | Stronger on-chain quorum invariants; fuzz coverage is 25 multi-step stateful sequences rather than 250 (`0` counterexamples). |
| 7 | 2026-11-21 | `T5-01` (`E5` gas across environments) | Week 4 targeted `D1 <= 250k` gas and `D3 N=100 <= 10k` gas on Cancun/Sepolia. | Measured actual `v1.1` PyEVM Cancun (`D1 = 484,818`, `D2 = 352,063`, `D3 N=100 = 4,148.1/case`) and live Sepolia as measured (`D1 = 1,881,226`, `D3 N=100 = 15,474.7/case`) + Arbitrum Sepolia (`D3 N=100 = 4,148.1/case`). | `v1.1` added 2 storage snapshot slots; Sepolia gas differs from Cancun. Historical EIP-8037 labels do not verify fork attribution or an activation date. | `D1` exceeds `250k` target (FAIL); `D3 N=100` passes `<= 10k` on Cancun & Arbitrum Sepolia L2 (`4,148.1`) but exceeds on Sepolia L1 (`15,474.7`), motivating L2 routing or `N >= 200` on L1. |
| 8 | 2026-11-21 | `T5-02` (Latency windows) | 30 Sepolia + 30 Arbitrum Sepolia txs across multiple time windows. | Executed 30 sequential `D1.attest` txs on Sepolia (`13:53–13:59 UTC`) and 30 on Arbitrum Sepolia (`14:07–14:09 UTC`) in single contiguous windows. | Constrained by testnet faucet balance and single-session benchmark execution. | Sepolia median `10.56 s` (`1.0` block) meets `<= 2` block target; `p95` (`11.70 s`) is indicative (`n = 30 < 100`) and reflects one UTC window. |
| 9 | 2026-11-21 | `T6-01` / `T6-02` (E2E scope) | 5 manual MetaMask Sepolia `T6-01` flows + 3 independent `N=100` `T6-02` batches. | Completed 1 interactive MetaMask + 4-page Streamlit walkthrough (`xspide_00439`, `demo/screenshots/`), 1 live Sepolia `T8` + `D1` quorum lifecycle (`xspide_00000`), 1 live Arbitrum Sepolia `D1` lifecycle, automated PyEVM E2E tests, plus `D3 N=100` on PyEVM, Sepolia, and Arbitrum Sepolia (`+ N=1000` on PyEVM). | Manual browser wallet signing across 5×3=15 separate MetaMask popups was replaced by 1 full UI walkthrough + deterministic RPC lifecycle logs. | E2E cryptographic hash parity and tamper rejection are verified across all environments; multi-case manual UI repetition is `1` interactive case. |
| 10 | 2026-11-14 | `T7-01` (`E6` PonziGuard) | External evaluation on non-overlapping PonziGuard contracts. | Deduplicating PonziGuard `.bin` against `S_code` via `keccak256` left `10` Ponzi + `97` non-Ponzi = `107` contracts, triggering pre-registered Risk R6 (`< 30` Ponzi -> `SANITY_CHECK_ONLY`) with 1,000-resample bootstrap CI. | High cross-dataset clone overlap (`78/89` Ponzi `.bin` and `1,174/1,291` non-Ponzi `.bin` matched `S_code`). | Reported honestly as `SANITY_CHECK_ONLY` (`PR-AUC = 0.6169`, wide 95% CI `[0.3497, 0.8784]`), preventing overstated external claims. |


## 3. Submission audit corrections (3 December 2026)

- Preserve the five original Week 4 hypothesis IDs: RQ1, RQ2a, RQ2b, RQ3a, RQ3b. Earlier H1/H2a/H2b/H3/H4/H5a/H5b labels split or added conditions; they are not seven pre-registered hypotheses.
- RQ1 is inconclusive overall: the primary 47-feature unbalanced holdout F1 differs by -0.033 (rejection bound 0.03), whereas default and 5-fold reproductions pass tolerance. The random-to-near performance difference remains a supported descriptive sub-result.
- RQ2a is supported through E4b. RQ2b remains inconclusive: top-5 acceptance fails, but its registered top-10 / parse-failure rejection condition is not met.
- RQ3b is rejected for Sepolia N=100 (15,474.7 gas/case >10k); L2 success is a conditional sub-result. Manual UI remains 1/5, not five repetitions.
- Add R31: five local fixed-sample E2E diagnostic runs and six stage observations each, separated from historical live/UI runs. Local timings are not reported as blockchain latency.
- Pilot development of the additional timing script had two bootstrap failures (constructor ABI argument and checksum-address normalization) before its diagnostic configuration was frozen. Neither was a registered Week 4 run. The final fixed diagnostic runs are all retained in T6-01_stage_timings.csv.
- Root results/ is the canonical source. The portable results kit and paper figures are synchronized from it, including five-seed SHAP.
- T1-02 contains 425 method-seed-fold records; T2-01 contains 275 including reused reference configurations. Counts do not count each metric as an independent run.
- No separate lecturer feedback document was supplied. Internal audit items are not represented as responses to unseen lecturer feedback.

**Dated clarification, 7 December 2026:** The preceding feedback statement describes the 3 December record. The repository now contains [detailed feedback](../archive/week5/DICTATOR_gop_y.pdf), [project summary](../archive/week5/DICTATOR_tom_tat_de_tai.pdf), and [data survey](../archive/week5/DICTATOR_khao_sat_du_lieu.pdf). Those PDFs remain unchanged. The seven internal audit actions retain their historical meaning; the [formal response matrix](../reports/feedback_response.md) is recorded separately in completion Phase 7, with final output locators pending Phase 8.

## 4. Historical follow-up targets (excluded from current results)

The dates below preserve the earlier follow-up plan. As of the 7 December 2026 completion-scope decision, these measurements and extensions are outside the current version and carry no active deadline. They are not scheduled by the completion phases; section 7 records the current scope.

| Item | Recorded status | Historical target (ICT) | Current completion treatment |
|---|---|---|---|
| T6-01 manual MetaMask / Sepolia | 1/5 complete | 4 Dec 2026, before 18:00 | Remaining four interactive wallet flows are outside this version; retain 1/5 |
| T6-02 independent N=100 batches | Heterogeneous environments only | 4 Dec 2026, before 18:00 | Additional independent repetitions are outside this version; the N=1000 local case does not fill N=100 coverage |
| Historical live per-stage times | Not recorded | With remaining T6 runs | No retrospective timing is invented; R31 remains separate local diagnostics; new live measurements are outside this version |
| S3 temporal holdout | Not run, timestamp gate triggered | 11 Dec 2026, conditional | Timestamp recovery and temporal evaluation are outside this version; S3 remains not run |
| Safe multisig / symbolic CFG | Future work | 13 Dec 2026 | Possible extensions outside this version; no active implementation deadline |

## 5. Completed confirmation run (3 December 2026)

The local contract runtime loaded successfully without changing security settings. Re-ran the 61 contract/evidence/deliverable tests with IS355_FUZZ_EXAMPLES=250: 61 passed in 605.77 s, zero counterexamples. JUnit is preserved in results/raw/T3_T4_tests.xml; explicit repetition metadata in results/raw/T4-05_fuzz_rerun.csv and results/logs/week5_validation.json. Historical CSV observations (including the earlier 25-trace run) remain unchanged. T4-05 is now Complete and RQ3a Supported. The 29 statistics/model-output checks also passed. Current tally: RQ2a and RQ3a Supported, RQ1 and RQ2b Inconclusive, RQ3b Rejected.

Execution snapshot `9e76e3e` preserves the standardized raw observations. The current manifest git_commit pins the presentation-corrected artifact snapshot; execution_git_commit preserves the original run provenance. The submission manifest records the final source commit without displaying internal commit annotations in the paper or slides.

## 6. Cross-artifact consistency correction (4 December 2026)

The 21 November fuzz record remains 25 traces. Its 3 December confirmation has 250 traces and 61 passing tests; the slide appendix now distinguishes both dates. T1-01 has 214 distinct method/config/seed/fold records (14 E0 + 200 comparison records), not 214 independent repetitions. Runtime is 5.5867 ms median for F-GSEM and 13.8846 ms for full extraction (displayed 5.59 and 13.88 ms). Gas measurements are unchanged; EIP-8037 attribution remains unverified. The current manifest uses the LNCS table numbers and includes R31.

## 7. Completion scope and contribution decision (7 December 2026)

The current work completes the LNCS course artifacts from the existing evidence. Its three contributions are clone-aware evaluation, representation comparisons on the configurations already run, and a verifiable multi-auditor risk-attestation application. The [report scope](../reports/final_report.md#version-scope-contributions-and-completion) defines these contributions and artifact acceptance conditions; the [coverage table](../reports/final_report.md#completed-protocol-and-model-coverage) links each recorded protocol/family cell to its fold CSV. The current record has no P2 exact E1 baseline CSV for XGBoost, Random Forest, or MLP; adding those runs is outside completion scope.

The five registered verdicts remain **RQ1 inconclusive, RQ2a supported, RQ2b inconclusive, RQ3a supported, RQ3b rejected**. E4b/CFG component findings and conditional Cancun/L2 successes do not add hypotheses or change the registered acceptance criteria. Historical M1–M4 milestone labels and the 3 December validation results describe earlier work. Current artifact completion is judged by claim/evidence alignment, numerical consistency, unchanged observations, logged verification, and synchronized deliverables; it does not require every hypothesis to be supported.

Additional timestamp/creation-block or creator/factory collection, cross-source reconciliation, P4/P4a/rolling-origin/PA2 protocols, Jaccard/residual-similarity sweeps, a common test set T*, cluster bootstrap, missing exact-grouped families, independent label audits/Cohen's kappa, external-data expansion, and new gas/latency/live E2E/UI repetitions remain limitations or possible extensions. Algorithms, hyperparameters, prediction/clone thresholds, contracts, and governance stay fixed. An AITI/conference rewrite, new deployment, and research expansion are outside this completion version. No new dates or commitments replace the historical follow-up targets in section 4.

This decision changes documentation scope; it introduces no research experiment and does not rewrite the original preregistration, fold CSVs, measurements, models, evidence, deployment records, archive PDFs, or historical validation logs. Full claim/generator correction and report/slide/package synchronization remain completion phases 2–8 under the [implementation plan](../plans/implementation_plan_existing_results.md).

## 8. Completion Phase 4 interpretation and provenance update (7 December 2026)

[Evidence status and historical annotations](evidence_status.md) is the current cross-document interpretation of S3, F1 discrepancy, the separate fuzz runs, UI/batch coverage, gas/receipt latency and fees. The `configs/T5-01.yaml` EIP-8037 annotation and matching raw/log/figure labels remain frozen bytes; measured Sepolia gas is retained while fork attribution and any activation date remain unverified. No new external activation claim is introduced.

Completion Phase 4 regenerates only the claim CSV/TeX and traceability CSV/Markdown from their maintained generators. IDs, numerical results and original run provenance are checked against the Phase 0 snapshot; current generator/output hashes are recorded under `build/completion/phase4_verification.json`. `results/RESULTS_MANIFEST.csv` retains the earlier publication snapshot and execution locators, not the revised prose's source snapshot. The original checksum files are not replaced. Remaining historical dates have no active deadline; new measurements are outside this version. Build/render/package provenance and the Phase 3 MiKTeX limitation remain open for Phase 8.
