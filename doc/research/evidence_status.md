# Evidence status and historical annotations

Updated 7 December 2026 during completion Phase 4. This page interprets frozen records; it adds no research measurements. The [completion plan](../plans/implementation_plan_existing_results.md) separates this work from the original development phases.

**Completion Phase 5 clarification, 7 December:** The [maintained D1/D2/D3 comparison](../reports/final_report.md#registry-comparison-attested-unit-verification-and-measurement-scope) joins attested units, off-chain dependencies, verification and measurement scope. `finalized_case_total` / `batch_finalized_total` name a benchmark reaching quorum; eligible active auditors may still revise votes and change status (`T5`). Only removed-vote cleanup rejects Approved/Rejected. Earlier “finalized-record lock” descriptions were too broad; code, tests and observations remain unchanged. The reported 58/58 explicit assert guards are bounded coverage, not absolute system safety. [Phase 5 receipt](../plans/phase5_execution.md) records artifact checks separately from historical contract runs.

## Current evidence boundaries

| Topic | Recorded status | Evidence / interpretation |
|---|---|---|
| Temporal evaluation S3 | Not run; creation-block coverage 0/7,446 (0%) | [Data audit](../reports/data_audit.md), [sensitivity summary](../../results/sensitivity_summary.csv). Missing fields and unavailable local BigQuery access triggered the registered gate. Timestamp recovery is possible future work outside this version, without an active deadline. |
| E0 F1 discrepancy | Primary 47-feature holdout F1 0.8340 vs published 0.8670; default and 5-fold alternatives pass tolerance | [RQ1](../reports/rq1_reproduction.md), [E0 CSV](../../results/E0_reproduction.csv). The cause is undetermined; environment, feature-set and threshold differences are hypotheses, not established explanations. Registered RQ1 remains inconclusive. |
| Original fuzz run | 25 multi-step traces, 21 November 2026 | [Coverage report](../reports/contract_coverage.md), [historical security CSV](../../results/raw/T4_security.csv). Retain this run's counts and environment metadata. |
| Confirmation | 250 traces; 61 tests passed, 3 December 2026 | [Confirmation CSV](../../results/raw/T4-05_fuzz_rerun.csv), [JUnit](../../results/raw/T3_T4_tests.xml), [validation log](../../results/logs/week5_validation.json). This is a separate historical run, with zero counterexamples; it is not a new completion-phase test run. |
| Manual UI / batch checks | T6-01 manual UI 1/5; T6-02 spans N=100 on PyEVM, Sepolia and Arbitrum Sepolia, plus N=1000 locally | [Historical T6-01](../../results/raw/T6-01_e2e.csv), [T6-02](../../results/raw/T6-02_merkle_e2e.csv). Heterogeneous records do not fill the missing UI repetitions or independent Sepolia batches. The Streamlit walkthrough does not validate the current React/Starlette UI. |
| Local stage diagnostics | Five cases with six stage observations each | [R31 timings](../../results/raw/T6-01_stage_timings.csv). These local diagnostics do not fill manual UI counts or historical live stage times. D3 accumulation and full-pipeline latency remain unmeasured. |
| Gas | D1 exceeds 250k; D3 N=100 passes 10k on Cancun/Arbitrum Sepolia and fails on Sepolia | [E5 gas](../../results/E5_gas.csv), [RQ3](../reports/rq3_onchain.md). Values are 484,818 gas for Cancun D1, 4,148.10/case for Cancun/L2 D3, and 15,474.70/case for Sepolia D3. N>=155 is a crossover calculated from recorded batch gas, not a measured N=155 batch. |
| Latency and fees | D1.attest receipt inclusion: n=30/network; testnet fee references and fixed-date mainnet estimates have different scopes | [E5 latency](../../results/E5_latency.csv), [E5 summary](../../results/E5_summary.json). Receipt inclusion is separate from D3 latency. Mainnet cost estimates use the frozen price anchor and Cancun gas; testnet fees do not establish mainnet costs. |

The five registered verdicts remain **RQ1/RQ2b inconclusive, RQ2a/RQ3a supported, RQ3b rejected**. Deliverable completion does not change a registered acceptance gate or turn an unmeasured quantity into a result.

## Frozen annotations and provenance

| Locator | Historical wording / status | Current interpretation |
|---|---|---|
| [configs/T5-01.yaml](../../configs/T5-01.yaml), `networks[name=sepolia].note` | “EIP-8037 state/gas pricing active” | Frozen scenario annotation, retained byte-for-byte. It does not verify activation or fork attribution. Use measured Sepolia gas without attributing its cause. |
| [E5 summary](../../results/E5_summary.json), E5 raw/log records and pre-existing figure annotations | EIP-8037 / Glamsterdam or state-gas attribution | Measurements remain valid as recorded; the named cause and activation date are unverified. A historical figure label is an environment annotation, not proof of activation. |
| [Historical WDAC note](wdac_environment_note.txt) | 2 December runtime restriction | Retained as a dated observation. The separate 3 December confirmation loaded the runtime without changing security settings. Neither statement establishes runtime availability for every later session. |
| [Original preregistration](preregistration.md) and historical design targets | Planned thresholds, S3 gate, Safe ownership, earlier CFG formula | Preserve the registered protocol. The [design update](../design/design_v2.md), [contract specification](../design/contract_spec.md) and [deviations](DEVIATIONS.md) identify implemented v1.1 behavior and unmet targets. |
| [Results manifest](../../results/RESULTS_MANIFEST.csv) | `git_commit` pins the earlier presentation snapshot; `execution_git_commit` retains run provenance | Keep IDs, run dates, commands and both original locators. Phase 4 regenerates only claim CSV/TeX and traceability CSV/Markdown. Their current source/output hashes and comparison record are in `build/completion/phase4_verification.json`; the older manifest snapshot is not a claim that these revised prose bytes existed then. Final package provenance belongs to Phase 8. |

Original observations, processed inputs, splits, models, evidence, deployments, frozen configs, preregistration, archive files and historical logs retain their bytes. The initial Phase 0 checksum files remain unchanged; Phase 4 records an explicit exception for the three regenerated derived files, verifies their numerical content, and hashes all other protected files against that baseline.

## Feedback and follow-up status

The 3 December note in [DEVIATIONS](DEVIATIONS.md) that no separate lecturer feedback had been supplied describes that earlier record. As of 7 December, the repository contains [detailed feedback](../archive/week5/DICTATOR_gop_y.pdf), [project summary](../archive/week5/DICTATOR_tom_tat_de_tai.pdf), and [data survey](../archive/week5/DICTATOR_khao_sat_du_lieu.pdf). These PDF sources remain unchanged. The seven historical internal-audit items are distinct from a formal response to those documents; the response matrix belongs to Phase 7.

The earlier 4/11/13 December targets are historical. Remaining UI repetitions, independent batches, timestamp recovery/S3, multisig governance and symbolic CFG work have no active deadline or execution commitment in this completion version. See [historical targets](DEVIATIONS.md#4-historical-follow-up-targets-excluded-from-current-results). Final PDF/render/package checks remain open in Phase 8; an earlier release or historical PASS does not certify the current package.
