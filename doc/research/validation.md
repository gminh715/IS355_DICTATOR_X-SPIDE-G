# X-SPIDE-G 2.0 validation status

This page identifies the evidence supporting version 2.0 (`v2.0-final`). Recorded research checks and source/package checks have different scopes. Rebuilding documentation does not execute a research experiment. Chronological deviations and feedback responses live in [DEVIATIONS.md](../../results/DEVIATIONS.md).

| Area | Recorded evidence | Scope or gap |
|---|---|---|
| Dataset | [Data audit](../reports/data_audit.md), [summary](../../results/data_audit_summary.json), [block audit](../../results/logs/creation_blocks_audit.json) | 7,446 contracts, 100% bytecode and creation-block coverage (`100/100` RPC match), 80 frozen CV splits + `S_code_temporal_holdout.json` (`24/24` mixed-label `group_near` clusters exported) |
| ML | [RQ1](../reports/rq1_reproduction.md), [RQ2](../reports/rq2_results.md), [statistics](../../results/stat_tests.csv), [S3 temporal](../../results/S3_temporal_holdout.csv) | Clean `E0` + `E0_1009_47feats_notebook_bug` control; four families for random/near protocols; exact-grouped E1 baseline only for LightGBM; `S3` single 80/20 temporal holdout; CFG incremental gain non-significant |
| Explainability | [SHAP summary](../../results/xai_gsem_summary.json), [error cases](../../results/error_analysis_cases.csv) | Fitted-model attribution and a 24-case error audit; no causal or independent label validation |
| Contracts | [250-trace confirmation](../../results/raw/T4-05_fuzz_rerun.csv), [JUnit](../../results/raw/T3_T4_tests.xml), [coverage](../reports/contract_coverage.md) | 61 passing recorded checks, zero counterexamples, 58/58 explicit assert guards; bounded invariant coverage |
| Gas and fees | [E5 gas](../../results/E5_gas.csv), [summary](../../results/E5_summary.json) | D1 fails 250k; D3 N=100 passes 10k on Cancun/L2 and fails on Sepolia. Fork attribution is unverified. |
| Receipt latency | [E5 latency](../../results/E5_latency.csv) | D1.attest n=30/network; median Sepolia 10.56 s, Arbitrum Sepolia 1.212 s; D3 full-pipeline latency unmeasured |
| UI and batches | [T6-01](../../results/raw/T6-01_e2e.csv), [T6-02](../../results/raw/T6-02_merkle_e2e.csv) | Manual UI 1/5; heterogeneous batch records do not establish independent Sepolia repetition or React interaction |
| Local diagnostics | [Stage timings](../../results/raw/T6-01_stage_timings.csv) | Five cases × six stage observations; separate from network receipt and manual UI measurements |
| Traceability | [Results manifest](../../results/RESULTS_MANIFEST.csv), [claim matrix](CLAIM_EVIDENCE.md), [traceability](../reports/traceability_matrix.md) | 32 result IDs (`R1..R32`); presence and claim/source mapping are distinct from empirical validity |

## Re-run source checks

Use the [artifact-only commands](../reproducibility.md#1-check-existing-artifacts). Documentation checks verify local links and manuscript dependencies. Saved-output tests verify recorded artifacts and statistical routines. A web build verifies TypeScript and SPA production output; it does not verify wallet interaction.

## Release verification

The [paper workflow](../../final_report/paper/README.md) stages version 2.0 under `build/release/2.0/`. Compilation, `slides_v2` export, full visual review and package provenance are checked against actual file hashes. A changed PDF or deck invalidates the corresponding review receipt. Successful source tests do not substitute for those checks.

Registered outcomes remain **RQ1/RQ2b inconclusive, RQ2a/RQ3a supported, RQ3b rejected**. See [limitations](limitations.md) for protocol deviations and remaining evidence gaps.
