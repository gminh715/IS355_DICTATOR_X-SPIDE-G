# X-SPIDE-G: Clone-Aware Evaluation of Smart Ponzi Detection and On-Chain Risk Attestation

**Course:** IS355 – Blockchain Technology (`IS355.R11.CTTT.2`)
**Institution:** University of Information Technology – VNU-HCM, Faculty of Information Systems
**Group:** 4 – DICTATOR
**Repository:** https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G (Version: `2.0.1`, tag `v2.0.1-final`)

**Companion Artifacts:** [LNCS Manuscript](../../final_report/paper/main.tex) · [Deviation Log](../../results/DEVIATIONS.md) · [Traceability Matrix](traceability_matrix.md) · [Defense Q&A](defense_qa.md)

| No. | Full Name | Student ID | Role | Contribution | Primary Project Contributions |
|---|---|---|---|---:|---|
| 1 | Phạm Vũ Gia Minh | 23520948 | Leader (`23520948@gm.uit.edu.vn`) | 20% | Project lead & pre-registration; core ML & statistical evaluation (`RQ1`–`RQ2`): 5×5 nested Optuna CV (`E0`–`E6`), multi-family baselines, `S3` temporal holdout, Nadeau–Bengio/Holm–Bonferroni tests & reproducibility verification |
| 2 | Vũ Thế Vinh | 23521801 | Member (`23521801@gm.uit.edu.vn`) | 20% | Core data, bytecode/CFG features & smart contracts (`RQ1`–`RQ3`): corpus audit & RPC block recovery, CBOR stripping, MinHash LSH clustering, `F-BIGRAM`/`F-GSTAT`/`F-GSEM` extraction; Vyper `0.4.3` registries (`D1`–`D3`), `T1`–`T13` security tests & EVM gas/latency benchmark (`E5`) |
| 3 | Hoàng Phan Anh Sơn | 23521354 | Member (`23521354@gm.uit.edu.vn`) | 20% | Web Demo DApp & E2E testing: React/TypeScript DeFi Firewall UI & Starlette API, zero-server-key browser MetaMask EIP-1559 signing, end-to-end tamper/quorum scenarios (`T6`, `T8`) & demo guide |
| 4 | Nguyễn Thiện Nhân | 23521084 | Member (`23521084@gm.uit.edu.vn`) | 20% | Supporting research & technical writing: literature review & research gaps, threat model & security review, TreeSHAP/error analysis & Canonical JSON v1.0/IPFS evidence schema; LNCS paper, final technical report & traceability/limitations documentation |
| 5 | Võ Minh Quân | 23521274 | Member (`23521274@gm.uit.edu.vn`) | 20% | Presentation slides, demo video & defense package: 10-minute presentation slide deck & result visuals, demo narration, screen recording & editing of presentation/Web Demo videos, defense Q&A bank, reproducibility guide & final submission check |

> **Academic Integrity & Pre-Registration Disclosure:** All hypotheses, Minimum Detectable Effect thresholds ($\Delta\text{PR-AUC} \ge 0.02$), Holm–Bonferroni families, and on-chain gas/latency pass criteria were frozen in [doc/research/preregistration.md](../research/preregistration.md) before ML and on-chain experiments. Negative or constrained results—specifically `F-GSEM` failing MDE/significance (`E4c`, `E4d`), Risk `R6` downgrade of PonziGuard `E6` to sanity check, and `D1` exceeding the 250,000-gas single-case ceiling—alongside single-cut `S3` temporal holdout boundaries (`test_pos_rate = 29.73%`), testnet boundaries (`owner_type='eoa_demo_limit'`, `gasUsedForL1=0x0`, and measured Sepolia gas differences with fork attribution unverified) are reported verbatim without post-hoc threshold modifications.

---

## Executive Summary

### Version scope and contributions

**Version 2.0.1 (`v2.0.1-final`).** The release contains clone-aware evaluation, the X-SPIDE `E0` column-swap diagnostic control, full `block_number` recovery and `S3` 80/20 temporal holdout, representation comparisons, explainability, and a multi-auditor risk-attestation application using the recorded datasets, frozen splits/models, ML results, gas/latency measurements, and evidence. Source checks and release builds are separate from research measurements.

The study makes three contributions within the recorded evidence:

1. **Clone-aware evaluation:** a corpus audit and comparison of random, exact-grouped, and near-grouped protocols where fold CSVs exist, with additional random/near comparisons across four model families. MinHash grouping uses the recorded Jaccard threshold of 0.90; the protocol comparisons have different folds and training contexts on the same corpus.
2. **Representation comparison:** an evaluation of opcode unigrams, in-fold bigrams, transition statistics, and static CFG descriptors on the configurations already run. E4b supports the registered improvement criterion, while the incremental E4c result remains non-significant. Predictive improvement and attribution stability answer different parts of the research questions.
3. **Verifiable risk attestation:** a D1/D2/D3 multi-auditor application binding risk evidence to on-chain commitments, with the existing functional/security evidence and environment-specific gas and receipt-latency records. The registry supports commitment and quorum verification; the accuracy of the ML prediction and its label remains an off-chain evidence question.

The research areas are RQ1–RQ3. The five registered hypothesis IDs are **RQ1, RQ2a, RQ2b, RQ3a, and RQ3b**; E/S/D/T identifiers and Result IDs retain their recorded meanings. The post-hoc model-family audit supplements these hypotheses and introduces no new registered hypothesis. The table below follows the recorded [submission audit and confirmation](../research/limitations.md) and the LNCS [verdict table source](../../final_report/paper/main.tex).

| Registered hypothesis | Recorded verdict | Evidence and interpretation |
|---|---|---|
| RQ1 | Inconclusive | Clean primary `E0` unbalanced 47-feature holdout (`F1 = 0.8340`) exceeds its `-0.03` F1 rejection bound; diagnostic control `E0_1009_47feats_notebook_bug` (`F1 = 0.8669`, `ROC-AUC = 0.9773`) isolates the gap to a `72/76` opcode column-name swap in X-SPIDE's notebook while alternative clean reproductions pass tolerance. The random/grouped comparison is a separate sub-result; see [RQ1](rq1_reproduction.md). |
| RQ2a | Supported | E4b meets the registered improvement gate against E1. CFG additions retain their negative/non-significant findings; see [statistical results](../../results/stat_tests.csv). |
| RQ2b | Inconclusive | The global top-5 CFG acceptance condition fails (`rank 5–8`, mean `6.2`), while the registered top-10/parse-failure rejection condition is not met. `S3` 80/20 temporal holdout is completed (`E1 = 0.8451`, `E4c = 0.8646`; single cut, not rolling-origin CV) and `E6` remains a sanity check; see [RQ2](rq2_results.md). |
| RQ3a | Supported | Support is scoped to the recorded invariants/tests and the 3 December confirmation: 61 tests, 250 fuzz traces, zero counterexamples; see the [recorded validation log](../../results/logs/week5_validation.json). |
| RQ3b | Rejected | D3 N=100 exceeds the registered gas bound on Sepolia L1. Cancun/L2 success and D1.attest receipt latency are conditional sub-results; manual UI remains 1/5; see [RQ3](rq3_onchain.md). |

Release checks require traceable claims, consistent numbers and units, preserved observations, and synchronized report/slides/package. Source tests and rendering/package verification have separate scopes.

### Completed protocol and model coverage

P1/P2/P3 are comparison aliases for random/exact/near evaluation. The repo locators **E1-S0 / E1-S1 / E1** map to the CSV experiment IDs `E1_S0_random_5x5` / `E1_S1_group_exact` / `E1`. The table lists the matched baseline comparison and its bigram/CFG extensions; each linked cell contains 25 recorded seed/fold rows. A missing cell represents missing evidence and is outside the release scope.

| Protocol / representation | Features | LightGBM | XGBoost | Random Forest | Tabular MLP |
|---|---|---|---|---|---|
| P1 random — E1-S0 | 99 | [CSV](../../results/E1_S0_random_5x5_folds.csv) | [CSV](../../results/baselines/xgb_E1_S0_random_5x5_folds.csv) | [CSV](../../results/baselines/rf_E1_S0_random_5x5_folds.csv) | [CSV](../../results/baselines/mlp_E1_S0_random_5x5_folds.csv) |
| P2 exact — E1-S1 | 99 | [CSV](../../results/E1_S1_group_exact_folds.csv) | No recorded run | No recorded run | No recorded run |
| P3 near — E1 | 99 | [CSV](../../results/E1_folds.csv) | [CSV](../../results/baselines/xgb_E1_folds.csv) | [CSV](../../results/baselines/rf_E1_folds.csv) | [CSV](../../results/baselines/mlp_E1_folds.csv) |
| P3 near + F-BIGRAM — E4b | 299 | [CSV](../../results/E4b_folds.csv) | [CSV](../../results/baselines/xgb_E4b_folds.csv) | [CSV](../../results/baselines/rf_E4b_folds.csv) | [CSV](../../results/baselines/mlp_E4b_folds.csv) |
| P3 near + F-GSEM — E4c | 114 | [CSV](../../results/E4c_folds.csv) | [CSV](../../results/baselines/xgb_E4c_folds.csv) | [CSV](../../results/baselines/rf_E4c_folds.csv) | [CSV](../../results/baselines/mlp_E4c_folds.csv) |

The broader LightGBM matrix also includes E0/E2/E3/E3b/E3c/E4/E4d and sensitivity configurations, including [E4c exact-grouped](../../results/E4c_S1_group_exact_folds.csv). Those additional runs do not fill the three missing P2 baseline cells. P3 uses the recorded near-clone grouping at 0.90; candidate retrieval by LSH is approximate. Group-ID separation does not establish exhaustive near-clone discovery or isolate a causal leakage effect.

X-SPIDE-G audits and extends the X-SPIDE Ethereum smart Ponzi detection pipeline `[1]` while anchoring multi-auditor risk attestations on-chain:

- **RQ1 (Clone-Aware Protocol Comparison):** After stripping Solidity CBOR compiler metadata `[13]` and clustering 5-gram opcodes via MinHash LSH ($t=0.90$), **59.09%** of Ponzi contracts (`520/880`) in X-SPIDE share near-duplicate bytecodes (`DATA-04`). Under an identical 5×5 nested Optuna + $\tau^*$ protocol (`RQ1-S0`), moving from random splits (`E1_S0_random_5x5`: `PR-AUC = 0.9251 ± 0.0110`, `F1 = 0.8679 ± 0.0149`) to clone-aware `group_near` (`E1`: `PR-AUC = 0.8767 ± 0.0254`, `F1 = 0.8118 ± 0.0275`) records a **-0.0484 PR-AUC** (`-0.0561 F1`) random-to-near difference (`-0.0201` random-to-exact + `-0.0283` exact-to-near), while the net shift from paper-style 5-fold random evaluation (`E0`: `0.9149`) to `E1` is `-0.0382` (`RQ1-03`) with an observed random-protocol difference of `+0.0102`.
- **RQ2 (N-Gram vs. Static CFG Features & XAI):** Within the pre-registered 8-test Holm–Bonferroni family (Nadeau–Bengio $df = 24$, $\text{MDE} \ge 0.02$ PR-AUC), explicit in-fold top-200 opcode bigrams (`F-BIGRAM`, `E4b`: `0.8995 ± 0.0212`) yield a **Confirmed Improvement** (**+0.0227 PR-AUC**, 95% NB CI `[+0.0096, +0.0358]`, `p_Holm,NB = 9.27e-03`, `p_Holm,W = 4.77e-07`, `STAT-E4b_vs_E1`), and code-only bigrams (`E3b`) reach `0.9013 ± 0.0191` (`RQ2-E3b`). Conversely, even after adopting multi-component McCabe cyclomatic complexity ($M_C = |E_C|-|V_C|+2P$), 15 static basic-block CFG semantic features (`F-GSEM`, `E4c`: `0.8842`, $\Delta = +0.0075$, 95% NB CI `[-0.0029, +0.0179]`, `p_Holm,NB = 0.6036`) produce **No Significant Difference** (`STAT-E4c_vs_E1`) despite ranking high in TreeExplainer SHAP (`call_block_ratio`, `n_loops_with_call`).
- **Post-Hoc Multi-Family Robustness Audit (`MBL-01`–`MBL-04`):** Extending the identical 25-fold nested protocol to `XGBoost` `[14]`, `Random Forest` `[15]`, and a `ClippedYeoJohnsonScaler` + `Tabular MLP` (`results/baselines/`) confirms that the random-to-near protocol differences (`-0.0436` to `-0.0559` PR-AUC) and RQ2 (`+F-BIGRAM` Confirmed Improvement `+0.0237` to `+0.0331` at within-family $p_{\text{Holm},m=3}<0.05$, vs. `+F-GSEM` Null `+0.0021` to `+0.0070`) are observed in the four tested model families, while LightGBM maintains top `PR-AUC`/`Recall@P>=0.9` with lower compute than Random Forest and significant gains over MLP (`-0.0271`, $p_{\text{Holm}}=0.0235$) plus strong cross-model TreeSHAP agreement ($\rho=0.7861$ on `E4b`, $\rho=0.9301$ on `E4c` for XGBoost vs. LightGBM).
- **RQ3 (Vyper k-of-n On-Chain Registry & E5 Benchmark):** Across three verified Vyper `0.4.3` contracts (`D1` full storage, `D2` compact event-only, `D3` Merkle batch) enforcing on-chain `T13` quorum isolation (`required_threshold` snapshot, `created_roster_nonce` Sybil guard, tie-safe `Disputed`, and permissionless non-finalized vote revocation), deterministic Cancun PyEVM measurement shows single-case `D1` consumes **484,818 gas** (**FAIL** vs. `<= 250,000` ceiling, `$0.802242` at `0.971057 gwei` / `$1,704.05` ETH), `D2` saves `27.38%` (`352,063` gas), and `D3` amortizes cost to **4,148.10 gas/case** at `N=100` (`$0.006864`) and **414.82 gas/case** at `N=1,000` (**PASS** vs. `<= 10,000`, `RQ3-03`). Live `n=30/network` `D1.attest` 1-block receipt confirmation latency passes on Ethereum Sepolia (median `10.560 s` / `1.00 block`) and achieves `1.212 s` median receipt inclusion on Arbitrum Sepolia (`RQ3-04`), accompanied by live `T1`/`T6` revert, `T8` tamper-rejection, and `T13` Sybil/revocation proofs (`RQ3-05`) and a 4-page DApp with zero-server-key `ethers.js v6` MetaMask signing.

---

## 1. Introduction & Research Questions (RQ1–RQ3)

Smart Ponzi schemes on Ethereum disguise investor-funded redistribution loops as staking, yield, or gaming DApps. While prior ML detectors combining account summaries and opcode frequencies report high headline scores on random splits `[1, 5]`, practical deployment faces two core bottlenecks: (1) near-identical contract clones leak across train/test splits while static unigram opcodes omit control-flow ordering, and (2) off-chain model predictions and explanations lack tamper-evident provenance, neutral quorum governance, and client-controlled cryptographic signing.

| RQ | Research Question | Pre-Registered Benchmarks & Methods |
|---|---|---|
| **RQ1** | How do recorded random and clone-grouped protocols compare on Ethereum Ponzi detection? | Compare `E0` random splits against clone-aware 5×5 `StratifiedGroupKFold` (`E1`, `E2`) after CBOR stripping + MinHash `group_near` ($t=0.90$). |
| **RQ2** | Do static basic-block CFG semantic features (`F-GSEM`) and transition statistics (`F-GSTAT`) add statistically significant predictive value beyond X-SPIDE unigrams `[1]` and opcode bigrams (`F-BIGRAM`), and are their attributions domain-faithful? | Nested 30-trial Optuna LightGBM + 8-test Holm–Bonferroni + Nadeau–Bengio ($df=24$, $\text{MDE} \ge 0.02$ PR-AUC) + `S1–S4`, `E6`, and OOF SHAP + 24-case error audit. |
| **RQ3** | Can a gas-bounded, k-of-n multi-auditor Vyper attestation architecture anchor deterministic model/XAI evidence on-chain with sub-10k amortized gas/case and acceptable L1/L2 confirmation latency? | Deploy & verify `D1/D2/D3` (Sepolia & Arbitrum Sepolia), benchmark Cancun PyEVM gas (`<= 250k` single, `<= 10k` batch), $n=30$ testnet latency (`<= 2` blocks), `T1–T13` + E2E tamper rejection. |

---

## 2. Literature Review & Research Gaps (G1, G2)

1. **Account + Unigram Opcode Tabular Detectors `[1, 5, 6]`:** Chen et al. `[5]` introduced account statistics + opcode frequencies; Pennella et al. (X-SPIDE `[1, 9]`) built a 99-feature LightGBM + SHAP pipeline. Random `85/15` or 5-fold partitions motivate checking clone overlap. The current audit compares recorded random and grouped protocols; it does not establish exhaustive clone isolation or a causal leakage effect.
2. **Ordered Opcode N-Gram Representations `[5, 7]`:** Prior bytecode studies noted that consecutive opcode bigrams/n-grams capture EVM dispatcher sequences, `CALLVALUE` guards, and storage update motifs destroyed by unordered histograms. However, static CFG proposals have seldom been benchmarked directly against fold-fitted top-$K$ opcode bigrams.
3. **Static & Runtime Control-Flow Graphs `[2, 3, 8, 10]`:** SADPonzi `[8]` and PonziGuard `[2, 3]` modeled semantic paths and dynamic Contract Runtime Behavior Graphs (CRBGs). Lightweight static CFG extraction from deployed runtime bytecode encounters unresolved indirect `JUMP`/`JUMPI` targets, leaving open whether scalar static CFG descriptors outperform ordered bigrams.
4. **On-Chain AI Audit Provenance `[4]`:** ProvAuditChain `[4]` pioneered hash + IPFS URI anchoring for AI-assisted contract audits, yet leaves multi-auditor $k$-of-$n$ quorum separation, EIP-170 modular batching (`D3`), and zero-server-key browser signing under-explored.

| Gap / Innovation | Literature Limitation | X-SPIDE-G Solution |
|---|---|---|
| **G1 / I1 (Clone-Aware Bytecode & N-Gram vs. CFG Benchmark)** | Random partitions can share clones across folds; the current study compares static CFG descriptors with fold-fitted bigrams under recorded grouping. | CBOR-stripped MinHash near-clone `StratifiedGroupKFold`, fair extraction benchmark (`FEAT-01`), and pre-registered `F-BIGRAM` vs. `F-GSEM` statistical testing. |
| **G2 / I2 (Quorum & Gas-Amortized Provenance Registry)** | Single-publisher or storage-heavy provenance without client-only signing or batch amortization. | Vyper `0.4.3` `D1/D2/D3` enforcing $k$-of-$n$ separation (`owner` isolated from `auditor`), canonical JSON + IPFS CIDv1 + `ethers.js v6` browser signer. |

---

## 3. Threat Model & "Why Blockchain?"

Per [doc/design/threat_model.md](../design/threat_model.md), trust is split across four non-overlapping roles:
- **Owner:** Governance authority managing the authorized auditor whitelist and quorum threshold $k$; contract invariants explicitly forbid the owner from calling `register_case`, `attest`, or editing/deleting recorded verdicts. *(Testnet limitation: Sepolia/Arbitrum Sepolia currently use `owner_type='eoa_demo_limit'` rather than a multi-sig Safe).*
- **Auditors ($k$-of-$n$, default $k=2, n=3$):** Independent analysts who register canonical case hashes and cast one vote per address (`Approve`, `Reject`, `NeedsReview`).
- **ML Inference / DApp Service:** Untrusted off-chain producer that holds **zero live private keys** (`RPC`-only view queries + unsigned signer links).
- **Public Verifiers:** Anyone fetching the JSON evidence artifact (`evidence/<case_id>.json` or `ipfs://<cidv1>`), recomputing canonical `keccak256`, and verifying on-chain via view `verify_evidence`.

| Adversarial Threat Scenario | Off-Chain Signed DB Only | X-SPIDE-G Blockchain (`D1`/`D2`/`D3`) | Proof |
|---|---|---|---|
| ML operator alters JSON risk score or SHAP weights post-publication | Undetectable without external anchor | Recomputed `keccak256` fails immutable `evidence_hash` (`False`) | `T8` Sepolia & DApp Page 4 |
| Single compromised auditor rubber-stamps verdict | Accepted immediately | Remains `Open` (`status=0`) until $k=2$ independent auditors approve | `T3`/`T5` (`k=2`) |
| Compromised governance owner attempts direct attestation or mid-case Sybil/threshold manipulation | Can impersonate/override DB rows | Reverts (`status=0`: caller not active auditor; post-creation Sybil reverts `"Auditor added after case creation"`; `required_threshold` snapshotted per case) | `T6` (`0x686750805433...`) & `T13` (`0x56d73080cfed...`) Sepolia |
| Replay / overwrite existing `case_id` | Possible if DB upsert permitted | Reverts on duplicate `case_id`; Merkle roots append-only | `T2`/`T12` Sepolia & Anvil |

**Explicit Non-Goals:** Smart contracts do NOT execute ML inference on-chain, store arbitrary-length JSON on-chain, enforce legal finality, or replace decentralized IPFS pinning if local mirrors disappear.

---

## 4. Data Audit, Clone Clustering & Clone-Aware Splits

Auditing X-SPIDE commit `dcf6027c2bd1` (`[9]`), PonziGuard (`[10]`), and Blockchain@Unica (`[11]`) established the corpus properties recorded in [results/data_audit_summary.json](../../results/data_audit_summary.json):

- **Bytecode Completeness (`DATA-01`):** `7,446` unique valid contracts (`880` Ponzi, `6,566` non-Ponzi, `0` label conflicts). Runtime hex achieved `100.0%` non-empty coverage (`|S_code| = |S_full| = 7,446`), clearing Risk `R1` (`> 400` Ponzis).
- **Selection Bias in 8k Table (`Risk R2`):** Comparing kept `7,446` contracts against `516` dropped rows from `bytecode_opcode_8k.csv` shows significant distribution shifts (e.g., `lifetime` median `15.0` vs. `2.0` days, `KS = 0.1384`, `p = 1.58e-08`; `tx_out` median `0.0` vs. `1.0`, `KS = 0.2467`, `p = 2.50e-26`).
- **CBOR & Clone Clustering (`DATA-02`, `DATA-03`, `DATA-04`):** Stripping Solidity CBOR trailers trimmed `6,417` contracts (`1,029` pre-`0.4.7` unaffected). Exact `keccak256` grouped contracts into `6,145` clusters (`225/880 = 25.57%` Ponzi in multi-groups; `10` mixed-label clusters). MinHash LSH (5-gram opcodes, $t=0.90$, `128` permutations) collapsed the corpus into `4,711` groups (max size `99`, all `24/24` mixed-label clusters exported in `results/data_audit_summary.json`), uncovering that **`520/880` (`59.09%`) Ponzi contracts** share near-duplicate code.
- **Cross-Dataset Overlap (`DATA-05`):** Blockchain@Unica overlapped `161/182` addresses; PonziGuard's `.bin` corpus overlapped X-SPIDE on `78/89` extracted Ponzi runtimes by near-clone cluster, leaving only `10` unique non-overlapping Ponzis (`+ 97` non-Ponzi = `107`), triggering Risk `R6` downgrade of `E6` to `SANITY_CHECK_ONLY`.
- **Frozen Partitions & Deployment Blocks (`DATA-06`):** `80` CV split JSONs are frozen untouched (`25` `S_code_group_near`, `25` `S_code_group_exact`, `25` `S_code_random` for the matched-budget `S0` protocol comparison, and `5` `S_full_E0_random`), supplemented by `splits/S_code_temporal_holdout.json` (`100.0%` `block_number` coverage across `7,446/7,446` contracts via Etherscan API V2, blocks `49,880`–`10,311,201`, `100/100` Mainnet RPC cross-check match; `cutoff_block = 5,025,677`, `n_train = 5,956` [`437` Ponzi], `n_test = 1,490` [`443` Ponzi, `29.73%`]).

---

## 5. Methodology

### 5.1 Bytecode Feature Families & Extraction Cost

Beyond the `99` baseline X-SPIDE features (`23` account + `76` normalized opcode unigram frequencies), the feature pipeline implements linear-sweep EVM disassembly over CBOR-stripped bytecode (`PUSH1..32 -> PUSH`, `DUP1..16 -> DUP`, `SWAP1..16 -> SWAP`, `LOG0..4 -> LOG`):
- **`F-BIGRAM` (`top_k=200` in-fold):** Consecutive normalized opcode bigrams vectorized strictly inside each training fold via `BigramTopKVectorizer`.
- **`F-GSTAT` (16 Transition Features):** Directed opcode transition-graph descriptors: `gstat_n_nodes`, `gstat_n_edges`, self-loop-aware `gstat_density` ($|E|/|V|^2$), `gstat_total_transitions`, mean/max weighted in-degree and out-degree (`gstat_mean_w_in_deg`, `gstat_max_w_in_deg`, `gstat_mean_w_out_deg`, `gstat_max_w_out_deg`), `gstat_transition_entropy` (Shannon entropy over transition edge weights), `gstat_self_loop_ratio`, and 6 instruction-length (`/L`) normalized variants.
- **`F-GSEM` (15 Static CFG & Semantic Features):** Basic-block CFG recovering stack-local `JUMP`/`JUMPI` targets: `n_blocks`, `n_cfg_edges`, `cyclomatic` (multi-component McCabe complexity $M_C = |E_C|-|V_C|+2P \ge P \ge 1$ where $P$ counts weakly connected CFG components), `n_scc_cycles`, `has_loop_with_call`, `n_loops_with_call`, `n_loops_with_sstore`, `path_callvalue_to_call`, `n_blocks_with_call`, `call_block_ratio`, `unresolved_jump_ratio`, `has_selfdestruct`, `selfdestruct_reachable`, `pagerank_CALL`, and `pagerank_SSTORE`.

Measured on a 12th Gen Intel Core i5-12450H (`15.63 GB` RAM, Python `3.12.13`), end-to-end extraction succeeded on `7,446/7,446` contracts (`0` errors, `554` truncated-PUSH edge cases handled deterministically) with **median `13.885 ms/contract`** (`p95 = 50.839 ms`, total `136.94 s`, `FEAT-01`).

### 5.2 Fold-Fitted ML Pipeline & Statistical Protocol

The primary near-grouped feature comparisons reuse the identical `25` frozen `StratifiedGroupKFold(n_splits=5)` `group_near` splits (`seeds 42..46`). Inside each outer training fold, Optuna executes `30` TPE trials over `3`-fold inner `StratifiedGroupKFold` maximizing PR-AUC (with strictly nested `RFECV` or `BigramTopKVectorizer`), selects threshold $\tau^*$ maximizing OOF F1, and evaluates once on the outer test fold. Inference applies **Nadeau–Bengio** correlated paired $t$-tests ($df = 24$), Wilcoxon checks, and **Holm–Bonferroni** adjustment across the pre-registered `8`-test family, requiring $\Delta\text{PR-AUC} \ge 0.02$, `95%` NB CI strictly $> 0$, and $p_\text{Holm,NB} < 0.05$ for `Confirmed Improvement`.

Random/exact/near protocol comparisons each cover the same corpus OOF per seed but use different fold partitions and fitted training contexts; their sequential differences are descriptive. LSH finds approximate candidates, verifies exact Jaccard only for those candidates and forms connected components. Group-ID separation therefore does not establish exhaustive near-clone detection or a causal leakage effect. The recorded 0.90 threshold has not been shown optimal. These limits do not change the paired statistical conclusions for feature variants sharing the same near-grouped folds.

### 5.3 Smart Contract Architecture & Canonical Evidence Pipeline

Three Vyper `0.4.3` contracts implement $k$-of-$n$ governance (`k=2` of `n=3`) with `0%` auditor/owner privilege overlap and on-chain `T13` quorum isolation (`required_threshold` snapshot, `created_roster_nonce` Sybil guard, tie-safe `STATUS_DISPUTED`, and permissionless non-finalized `revoke_removed_auditor_vote`): `D1 RiskAttestationRegistry`, `D2_EventOnly`, and `D3_MerkleBatch` (OpenZeppelin sorted-pair `keccak256` Merkle trees), verified across `46` contract tests (`T1`–`T13`) with `100%` revert-branch coverage (`D1` `20/20`, `D2` `20/20`, `D3` `18/18`). The application produces deterministic canonical JSON, evidence/model hashes, a CID and retained evidence mirror, exposed through React/Starlette with browser MetaMask signing; see the [demo guide](../guides/defi_firewall_demo_guide.md).

| Network (`chainId`) | Variant | Verified Address (`Pass - Verified`) | Role / Threshold |
|---|---|---|---|
| Ethereum Sepolia (`11155111`) | `D1` | `0x9E01ed5Aa19f0758d8dEc7C461dc374AcDA52Fad` | `k=2, n=3`, `owner=eoa_demo_limit` |
| Ethereum Sepolia (`11155111`) | `D2` | `0x33f7f3369A7b1fe3326032FeEbbdE873bD1E3f24` | `k=2, n=3`, `owner=eoa_demo_limit` |
| Ethereum Sepolia (`11155111`) | `D3` | `0xe71C0468c32bC8ae555624b07e4B3CFDE3fb88e0` | `k=2, n=3`, `owner=eoa_demo_limit` |
| Arbitrum Sepolia (`421614`) | `D1` | `0x8D757ED6419C30117c497a921ee6b685995C96B7` | `k=2, n=3`, `owner=eoa_demo_limit` |
| Arbitrum Sepolia (`421614`) | `D3` | `0x93C99e7F0fe273fa9d9e45f43D4d24Fc8C6c70Ee` | `k=2, n=3`, `owner=eoa_demo_limit` |

---

## 6. Experimental Results

### 6.1 RQ1: Baseline Reproduction & Matched-Budget Clone-Grouped Comparison (`E0–E2`)

| Run / Configuration | Split Scheme & Protocol | Features | PR-AUC | ROC-AUC | F1 | P | R |
|---|---|---|---|---|---|---|---|
| Published X-SPIDE `[1]` | Paper 85/15 random | 47 | — | `0.9770` | `0.8670` | `0.8700` | `0.8640` |
| `E0_1009_47feats_unbal` *(clean primary)* | 85/15 random (`seed=42`) | 47 | `0.9173` | `0.9772` | `0.8340` | `0.8504` | `0.8182` |
| `E0_1009_47feats_notebook_bug` (`RQ1-E0-BUG`) | 85/15 random (72/76 col swap ctrl) | 47 | `0.9259` | `0.9773` | `0.8669` | `0.8702` | `0.8636` |
| `E0` Random 5-fold (GridBest, `RQ1-01`) | `S_full` random 5-fold (`0.5` cutoff) | 99 | `0.9149` | `0.9768` | `0.8589` | `0.9158` | `0.8091` |
| `E1_S0_random_5x5` (`RQ1-S0`, control) | `S_code_random` 5×5 Nested Optuna + $\tau^*$ | 99 | `0.9251 ± 0.0110` | `0.9785` | `0.8679 ± 0.0149` | `0.8858` | `0.8518` |
| `E1_S1_group_exact` (`SENS-S1`) | `S_code` 5×5 `group_exact` Nested Optuna + $\tau^*$ | 99 | `0.9051 ± 0.0197` | `0.9730` | `0.8379 ± 0.0243` | `0.8777` | `0.8045` |
| `E1` Main Grouped Baseline (`RQ1-02`) | `S_code` 5×5 `group_near` Nested Optuna + $\tau^*$ | 99 | `0.8767 ± 0.0254` | `0.9631` | `0.8118 ± 0.0275` | `0.8374` | `0.7909` |
| `E2` In-Fold RFECV (`RQ1-04`) | `S_code` 5×5 `group_near` Nested Optuna + $\tau^*$ | `71.4 [39–99]` | `0.8768 ± 0.0237` | `0.9638` | `0.8095 ± 0.0264` | `0.8392` | `0.7848` |

Replicating the `72/76` opcode column-name misalignment in X-SPIDE's `1009_best_features_SHAP.ipynb` (cells 5–7) reproduces published metrics to four decimals (`E0_1009_47feats_notebook_bug`: `F1 = 0.8669`, `ROC-AUC = 0.9773`, $\Delta\text{F1} = -0.0001$), isolating why clean `E0_1009_47feats_unbal` (`F1 = 0.8340`) deviates by `-0.0330` while retaining `RQ1 = Inconclusive`. Matching the 5×5 nested Optuna budget and $\tau^*$ selection rule across `E1_S0_random_5x5` → `E1_S1_group_exact` → `E1` records a **-0.0484 PR-AUC** (`-0.0561 F1`) random-to-near difference (`-0.0201` random-to-exact + `-0.0283` exact-to-near, `RQ1-S0`). The paper-style `E0` (`GridSearch + 0.5`) to `E1_S0` random-protocol difference is `+0.0102` PR-AUC; the net `E0` → `E1` difference is `-0.0382` (`-0.0471 F1`, `RQ1-03`). Frozen `models/baseline_v1` (seed 42 fold 0, $\tau^* = 0.256746$) achieves `PR-AUC = 0.8956`, `F1 = 0.8222` (`MOD-01`).

### 6.2 RQ2: Feature Ablations, Statistical Tests, Sensitivity & XAI

| Exp | Feature Set | Feats | PR-AUC (`mean ± std`) | $\Delta$ PR-AUC | F1 (`mean ± std`) | ROC-AUC | `Recall@P>=0.9` |
|---|---|---|---|---|---|---|---|
| `E1` | 99 X-SPIDE baseline | 99 | `0.8767 ± 0.0254` | `+0.0000` | `0.8118 ± 0.0275` | `0.9631` | `0.7141` |
| `E2` | In-fold RFECV over 99 | `71.4` | `0.8768 ± 0.0237` | `+0.0000` | `0.8095 ± 0.0264` | `0.9638` | `0.7148` |
| `E3` | `F-GSTAT` only | 16 | `0.6000 ± 0.0629` | `-0.2767` | `0.5364 ± 0.0703` | `0.8402` | `0.2711` |
| `E3b` | `F-BIGRAM` only (in-fold top-200) | 200 | **`0.9013 ± 0.0191`** | `+0.0246` | `0.8247 ± 0.0241` | `0.9736` | `0.7520` |
| `E3c` | `F-GSEM` only | 15 | `0.7832 ± 0.0421` | `-0.0935` | `0.7049 ± 0.0395` | `0.9269` | `0.5077` |
| `E4` | 99 X-SPIDE + `F-GSTAT` | 115 | `0.8805 ± 0.0242` | `+0.0037` | `0.8140 ± 0.0243` | `0.9641` | `0.7241` |
| `E4b` | 99 X-SPIDE + `F-BIGRAM` | 299 | `0.8995 ± 0.0212` | **`+0.0227`** | `0.8263 ± 0.0269` | **`0.9738`** | `0.7548` |
| `E4c` | 99 X-SPIDE + `F-GSEM` | 114 | `0.8842 ± 0.0237` | `+0.0075` | `0.8144 ± 0.0295` | `0.9657` | `0.7370` |
| `E4d` | 99 + `F-BIGRAM` + `F-GSEM` | 314 | `0.9011 ± 0.0191` | `+0.0244` | **`0.8267 ± 0.0241`** | `0.9738` | **`0.7677`** |

| Comparison ($df=24$) | $\Delta$ PR-AUC | 95% Nadeau–Bengio CI | NB $t$-stat | NB $p$-val | $p_\text{Holm,NB}$ ($p_\text{Holm,W}$) | Pre-Registered Verdict |
|---|---|---|---|---|---|---|
| `E4b vs E1` (`STAT-E4b_vs_E1`) | **`+0.0227`** | `[+0.0096, +0.0358]` | `+3.57` | `1.55e-03` | `9.27e-03` (`4.77e-07`) | **Confirmed Improvement** |
| `E3c vs E3` (`STAT-E3c_vs_E3`) | **`+0.1832`** | `[+0.1271, +0.2394]` | `+6.73` | `5.78e-07` | `4.04e-06` (`4.77e-07`) | **Confirmed Improvement** |
| `E4 vs E1` | `+0.0037` | `[-0.0027, +0.0102]` | `+1.19` | `2.46e-01` | `7.37e-01` (`1.38e-02`) | No Significant Difference |
| `E4c vs E1` | `+0.0075` | `[-0.0029, +0.0179]` | `+1.48` | `1.51e-01` | `6.04e-01` (`2.53e-03`) | No Significant Difference |
| `E4d vs E4b` | `+0.0017` | `[-0.0091, +0.0125]` | `+0.32` | `7.50e-01` | `1.00e+00` (`5.99e-01`) | No Significant Difference |
| `E2 vs E1` | `+0.0000` | `[-0.0070, +0.0071]` | `+0.01` | `9.93e-01` | `1.00e+00` (`1.00e+00`) | No Significant Difference |
| `E4c vs E4b` | `-0.0152` | `[-0.0275, -0.0030]` | `-2.56` | `1.71e-02` | `8.53e-02` (`9.83e-06`) | Inconclusive |
| `E3c vs E3b` | `-0.1181` | `[-0.1524, -0.0838]` | `-7.10` | `2.41e-07` | `1.93e-06` (`4.77e-07`) | Inconclusive |

![PR Curves](../../figures/pr_curves.png) ![Delta PR-AUC CI](../../figures/delta_pr_auc_ci.png)

- **Sensitivity, `S3` Temporal Holdout & `E6` Sanity Check:** Weakening grouping from `group_near` to `group_exact` (`S1`) under identical 5×5 nested tuning is associated with higher PR-AUC by `+0.0283` on `E1` (`0.9051`) and `+0.0261` on `E4c` (`0.9104`). Both `S2` (CBOR metadata recomputation, max $|\Delta| = 0.0032$) and `S4` (raw vs. normalized opcodes, max $|\Delta| = 0.0025$) show negligible sensitivity. On the registered 80/20 `S3` temporal holdout (`SENS-S3`, `cutoff_block = 5,025,677`, `n_train = 5,956` [`437` Ponzi], `n_test = 1,490` [`443` Ponzi, `29.73%` base rate]; 1,000× stratified bootstrap 95% CI):
  - `E1_S3_temporal`: `PR-AUC = 0.8451 [0.8170, 0.8745]` (`F1 = 0.5723 [0.5265, 0.6166]`, `ROC-AUC = 0.9222`); cross-time `group_near`-isolated (`n = 1,248`, `403` Ponzi, `32.29%`): `PR-AUC = 0.8334 [0.7996, 0.8676]`.
  - `E4c_S3_temporal`: `PR-AUC = 0.8646 [0.8366, 0.8930]` (`F1 = 0.4610 [0.4133, 0.5066]`, `ROC-AUC = 0.9361`); `near_isolated`: `PR-AUC = 0.8536 [0.8202, 0.8868]`.
  - `E4b_S3_temporal` *(appendix)*: `PR-AUC = 0.8655 [0.8405, 0.8903]` (`F1 = 0.5633 [0.5186, 0.6074]`, `ROC-AUC = 0.9328`); `near_isolated`: `PR-AUC = 0.8569 [0.8315, 0.8821]`.
  - External code-only `E6` on `107` non-overlapping PonziGuard contracts (`10` Ponzi / `97` non-Ponzi) yields `PR-AUC = 0.6169` (95% bootstrap CI `[0.3497, 0.8784]`, `F1 = 0.5882`, `TP=5, FP=2, TN=95, FN=5`, `RQ2-E6`).
- **XAI & Error Audit (`XAI-01`, `XAI-02`):** OOF TreeExplainer on seed-42 `E4c` shows `call_block_ratio` (`0.2796`), `n_loops_with_call` (`0.2205`), `unresolved_jump_ratio` (`0.1582`), and `n_blocks_with_call` (`0.1493`) are actively weighted by the model (`has_loop_with_call` mean SHAP `+0.3906` when present vs. `-0.0424` when absent), though `has_loop_with_call` is a static `CALL`-in-SCC heuristic rather than proof of a Ponzi payout loop. Error breakdown yields `TP=678, FP=99, TN=6467, FN=202`, with FPs linked to transaction-asymmetry mimics, legitimate distributor loops (`xspide_06872`), and mixed-label near-clone clusters (`13` FPs, `38` FNs).

#### Post-Hoc Multi-Family Robustness Audit (`MBL-01`–`MBL-04`)

Running the identical 25 frozen splits and 30-trial Optuna TPE budget across `XGBoost` `[14]`, `Random Forest` `[15]`, and `Tabular MLP` (`ClippedYeoJohnsonScaler`) shows the same direction of protocol differences and feature-addition findings in these tested configurations (`results/multi_baseline_comparison.csv`, `results/multi_baseline_stat_tests.csv`):

| Model Family | `E1_S0` PR-AUC | `E1` PR-AUC | $\Delta_{\text{leak}}$ | `E4b` (`+BIGRAM`) | $\Delta_{\text{E4b-E1}}$ | `E4c` (`+GSEM`) | $\Delta_{\text{E4c-E1}}$ | `E4b` R@P0.9 | `E4b` Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **LightGBM** *(pre-reg.)* | `0.9251` | `0.8767` | `-0.0484` | **`0.8995`** | `+0.0227*` | `0.8842` | `+0.0075` | **`0.7548`** | `856.5` |
| **XGBoost** (`hist`) | `0.9229` | `0.8744` | `-0.0485` | `0.8981` | `+0.0237*` | `0.8766` | `+0.0021` | `0.7505` | `699.7` |
| **Random Forest** | `0.9190` | `0.8631` | `-0.0559` | `0.8892` | `+0.0261*` | `0.8701` | `+0.0070` | `0.7123` | `2201.7` |
| **Tabular MLP** | `0.8829` | `0.8393` | `-0.0436` | `0.8724` | `+0.0331*` | `0.8462` | `+0.0069` | `0.6773` | `290.4` |

*\*Confirmed Improvement under within-family $m=3$ Holm–Bonferroni NB ($p < 0.05$, $\Delta \ge 0.02$, $\text{CI}_{\text{low}}>0$); all `+F-GSEM` deltas remain non-significant. Cross-family vs. LightGBM ($m=6$ Holm): the XGBoost difference is non-significant (`-0.0014` on `E4b`, $p_{\text{Holm}}=1.00$), Random Forest trails at `2.57x–3.56x` training cost, and MLP lags significantly (`-0.0374` on `E1` $p_{\text{Holm}}=0.0014$; `-0.0271` on `E4b` $p_{\text{Holm}}=0.0235$). Fold-0 TreeSHAP (`MBL-04`) confirms strong cross-tree ranking alignment (`E4b` $\rho=0.7861$ `xgb/lgbm`; `E4c` $\rho=0.9301$ with `10/10` `F-GSEM` Top-10 overlap for `xgb/lgbm` and `9/10` for `rf/lgbm`).*

![Multi-family RQ1 clone leakage and RQ2 structural ablations](../../figures/multi_baseline_rq1_rq2.png)

### 6.3 RQ3: Gas, Mainnet USD Estimates, Latency, Security Proofs & Live DApp (`E5`)

#### Registry comparison: attested unit, verification and measurement scope

This is the maintained D1/D2/D3 summary, reconciled with [contract interfaces](../design/contract_spec.md) and [E5 details](rq3_onchain.md). A commitment establishes a byte-level binding and the recorded auditor agreement; prediction accuracy, label correctness and data availability require separate evidence.

| Variant / attested unit | On-chain state and commitment | Required off-chain data | Public verification | Finalization gas by environment (gas/case) | Recorded latency |
|---|---|---|---|---|---|
| **D1 / one case** | Full 12-field `Case`, evidence/model hashes, per-auditor votes, threshold/roster snapshots; URI in event | Canonical evidence JSON; model artifact to inspect the model hash; event history for vote revisions | Recompute JSON `keccak256`; call `verify_evidence`; inspect `get_case`, votes and events, including model hash | Cancun **484,818**; Arbitrum Sepolia **484,830**; Sepolia **1,881,226** (`register_case + 2 attest`, k=2) | `D1.attest` receipt only: Sepolia median **10.560 s**, Arbitrum Sepolia **1.212 s**, n=30/network; full case workflow unmeasured |
| **D2 / one case** | Compact evidence hash, counters/status and threshold/roster snapshots; subject, model hash and URI in events | Canonical JSON, model artifact and event indexer/history to reconstruct omitted metadata | `verify_evidence` + compact state; decode `CaseRegistered` and attestation events for metadata/history | Cancun **352,063**; Sepolia **1,220,763**; Arbitrum Sepolia unmeasured (`register_case + 2 attest`, k=2) | Separate D2 receipt and full case workflow unmeasured |
| **D3 / one verdict-homogeneous batch** | Root-keyed `Batch` (leaf count, counters/status, threshold/roster snapshots) and batch votes; URI in event | Canonical JSON/model artifacts, leaf tuples `(case_id, evidence_hash, model_version_hash)`, sorted-pair Merkle proofs and batch manifest/URI | Recompute leaf and root; `verify_inclusion` or `verify_case_inclusion`; read batch quorum/status separately. Inclusion alone does not imply approval | N=100: Cancun/Arbitrum Sepolia **4,148.10**; Sepolia **15,474.70**. N=1000: Cancun **414.82** only (`register_batch + 2 attest_batch`, divided by N) | **Unmeasured:** waiting to accumulate N, D3 receipt benchmark and full D3 pipeline; D1/local timings cannot substitute |

Sources: [E5 gas CSV](../../results/E5_gas.csv), filtered by `network`, `variant`, `operation=finalized_case_total/batch_finalized_total`, and `batch_size`; [latency CSV](../../results/E5_latency.csv) records only `D1.attest`. Gas totals exclude deployment, roster setup, proof reads and off-chain work. Sepolia N>=155 is a derived crossover; N=1000 on Sepolia/L2 is not a recorded gas measurement. The registered D1 ceiling fails; D3 N=100 passes Cancun/L2 and fails Sepolia.

**Merkle verification resources.** On local PyEVM/Cancun, `verify_inclusion_est` is **36,993–42,110 estimated gas per call** for N=1/10/100/1000 (proof lengths 0/4/7/10); N=100 uses **40,551**. `verify_case_inclusion_est`, including on-chain leaf hashing, is **38,004–43,134** (N=100: **41,563**). These are `view_estimate` rows in the same E5 CSV, not amortized write gas or live Sepolia measurements. An `eth_call` pays no on-chain transaction fee, while the node still executes EVM work and RPC/hosting can have operating costs. A verifier invoked inside a transaction consumes transaction gas.

**State and safety boundaries.** “Finalized” in the gas operation IDs denotes reaching quorum after registration and two votes. Eligible active auditors can subsequently replace their own votes and change status (`T5`); only removed-vote cleanup is blocked at Approved/Rejected. Commitments and event history remain bound, without an owner overwrite endpoint. The recorded **58/58 explicit assert guards** (D1 20, D2 20, D3 18) measure the reported guard coverage, not all paths, system security, ML truth or availability. Residual risks are compromise/collusion of **>=k auditors**, EOA governance of future cases and disruption of existing-case participation by auditor removal, RPC trust/availability, and loss of JSON or Merkle data from IPFS/Git. See [threat model](../design/threat_model.md) and [coverage report](contract_coverage.md).

Manual wallet evidence covers **1/5** planned flows. Interactive React/Starlette validation remains incomplete; [demo evidence boundaries](../guides/defi_firewall_demo_guide.md#ranh-giới-bằng-chứng-và-giao-diện-hiện-tại) distinguish CID creation, remote pinning and on-chain checks.

#### Detailed gas and live checks

| Variant & Operation | Cancun PyEVM Gas | Measured Sepolia Live | Mainnet Ref (`@ 0.9711 gwei`) | Stress (`@ 30 gwei`) | Verdict |
|---|---|---|---|---|---|
| `D1` deploy (constructor) | `1,400,866` | `9,751,010` | `$2.318054` | `$71.61` | Deployment |
| `D1` finalized case (`k=2`) | `484,818` | `1,881,226` | `$0.802242` | `$24.78` | **FAIL** (`> 250k`, `+93.93%`) |
| `D1` `remove_auditor` (warm) | `32,542` | `36,584` (live `T13`) | `$0.053848` | `$1.66` | Revocation |
| `D1` `revoke_removed_auditor_vote` | `46,864` | `63,402` (live `T13`) | `$0.077547` | `$2.40` | Open-case cleanup (`T13`) |
| `D2` `EventOnly` finalized (`k=2`) | `352,063` | `1,220,763` | `$0.582569` | `$18.00` | `-27.38%` vs `D1` (**FAIL** `> 250k`) |
| `D3` `MerkleBatch` (`N=100`, `/case`) | `4,148.10` | `15,474.70` | `$0.006864` | `$0.2121` | **PASS** (`<= 10,000` Cancun/L2); **FAIL** (Sepolia N=100) |
| `D3` `MerkleBatch` (`N=1,000`, `/case`) | `414.82` | — | `$0.000686` | `$0.0212` | **PASS** (`<= 10,000`) |

- **Receipt Inclusion Latency (`RQ3-04`, $n=30$ sequential `D1.attest` transactions):** Sepolia confirms in median `10.560 s` (`p95 = 11.699 s`, **`1.00 block`**, **PASS** `<= 2` blocks); Arbitrum Sepolia confirms in median **`1.212 s`** (`p95 = 1.756 s`, `4.0 L2 blocks`, `$0.016593` `D1` / `$0.000142/case` `D3` testnet reference only since `gasUsedForL1 = 0x0`).
- **Live Security Proofs & E2E DApp (`RQ3-05`):** All `5/5` Sepolia `T1`/`T6` exploit attempts reverted (`status=0`, e.g., owner attempting `attest` tx `0x686750805433...`), `T8` `verify_evidence` passes exact canonical JSON (`True`) and rejects 1-byte mutation (`False`), and live Sepolia `T13` confirmed post-creation Sybil rejection (`"Auditor added after case creation"`, tx `0x56d73080cfed...`) plus permissionless `revoke_removed_auditor_vote` (`63,402` gas, tx `0xcdf735c325aa...`). Recorded manual evidence covers one wallet flow (1/5 planned) for `xspide_00439`, logged in `results/raw/T6-01_e2e.csv` (`T6-01`).

![Gas Scaling: Cancun PyEVM and measured Sepolia](../../figures/gas_vs_batch.png)

---

## 7. Discussion: Negative Results & Threats to Validity

### 7.1 Negative Technical Results

1. **Observed `F-GSEM` / `F-BIGRAM` Difference:** Despite clear model utilization of loop+call indicators and fixing `cyclomatic` to the multi-component McCabe formula $M_C = |E_C|-|V_C|+2P$, scalar `F-GSEM` failed MDE/significance (`E4c = +0.0075`, `E4d vs E4b = +0.0017`) while sparse top-200 `F-BIGRAM` gained a confirmed `+0.0227` PR-AUC (`E3b = 0.9013` code-only). The cause of the performance gap is undetermined. `F-GSEM` compresses the graph into 15 scalar summaries, whereas `F-BIGRAM` retains 200 local opcode transitions (`CALLVALUE->DUP`, `DUP->REVERT`, `SLOAD->LT`). Static recovery also leaves unresolved jumps (`median 19.18%`; `526/7,446` contracts `> 50%`). These representation properties motivate further study, but the current ablations do not isolate their contribution to the PR-AUC difference. SHAP establishes model utilization of CFG descriptors, while predictive improvement remains non-significant for the CFG addition.
2. **Why `D1` Exceeded the `250k` Single-Case Ceiling:** Registering a 12-field `Case` struct (including `required_threshold` and `created_roster_nonce` snapshots) plus two cold `Attestation` storage slots incurs three cold `SSTORE` allocations (`484,818` Cancun gas). Honoring pre-registration flags `D1` as `FAIL` for strict `<= 250k` per-case storage and establishes `D3_MerkleBatch` (`4,148.10` gas/case at `N=100`, `414.82` at `N=1,000`) as the practical scaling mechanism.

### 7.2 Threats to Validity

- **Protocol and Attribution Limits:** Random/exact/near comparisons produce OOF predictions on the same corpus per seed with different training contexts. Approximate LSH retrieval and connected components do not establish exhaustive clone detection. The post-hoc audit covers four tested families, with exact-grouped baseline results for LightGBM only. Neither SHAP stability nor mixed-label clustering verifies labels or causal behavior.
- **Mixed-Label Clone Clusters:** `10` exact-clone and `24` near-clone groups contain both Ponzi and non-Ponzi labels (`13` FPs and `38` FNs in seed-42 `E4c`), identifying candidates for independent label auditing. Jaccard is computed over opcode-shingle sets and connected components may link pairs transitively; it is not a bound on bytecode variation. Label errors and post-deployment behavioral differences remain possible explanations that the current audit has not resolved.
- **Construct & Governance Limits:** Linear-sweep static disassembly lacks symbolic path resolution (`7.06%` high unresolved-jump rate); multi-component complexity uses $M_C = |E_C|-|V_C|+2P \ge 1$. On-chain, `T13` prevents mid-case threshold drops, post-creation Sybil injection, tie precedence bias, and stale open-case votes in bytecode; remaining risks include >=k auditor compromise/collusion, RPC trust/availability, loss of IPFS/Git JSON or Merkle data, removal-driven participation disruption, and testnet EOA ownership (`owner_type='eoa_demo_limit'`) for *future* cases, which production deployments must replace with a Safe multisig + timelock. Testnet accounting also differs from mainnet via measured Sepolia gas differences (fork attribution unverified) and zero testnet L1 fee calldata (`Arbitrum Sepolia`).
- **Temporal & External Scope:** `S3` evaluates a single 80/20 deployment-block holdout (`cutoff_block = 5,025,677`, higher test base rate `29.73%` vs `11.82%`, `242/1,490` cross-time near-clones; `near_isolated` `E1 = 0.8334`, `E4c = 0.8536`) rather than multi-origin rolling-origin CV. Temporal generalization to modern proxy/upgradeable Ponzi designs remains unverified. The `bytecode_opcode_8k.csv` filtering boundary has the recorded `Risk R2` shift, and `E6` contains only `10` independent Ponzis (`Risk R6`).

---

### 7.3 Synthesis

The corpus audit supports clone-aware protocol comparisons, with an observed random-over-near difference rather than an isolated causal effect. Fold-fitted bigrams meet the registered improvement gate; CFG attributions remain informative without a significant incremental predictive gain. The registry binds auditable evidence commitments to quorum decisions within the recorded threat model. D3 gas savings depend on the execution environment, and D1.attest receipt inclusion remains a separate benchmark. These findings retain the five registered verdicts: RQ1/RQ2b inconclusive, RQ2a/RQ3a supported, and RQ3b rejected. They motivate reporting protocol, representation, and attestation evidence together while preserving the limits below.

---

## 8. Limitations & Future Work

The following evidence gaps limit version 2.0 (`v2.0-final`) and define possible research or deployment extensions.

| Evidence limit | Possible extension outside the current version |
|---|---|
| `S3` evaluates a single 80/20 deployment-block cut (`cutoff_block = 5,025,677`) rather than rolling-origin CV | Conduct multi-origin rolling temporal (`P4`/`P4a`) or leave-cluster-out evaluation with creator/factory provenance |
| Grouping uses one recorded Jaccard setting and approximate LSH retrieval | Sweep 0.80/0.85/0.90/0.95, measure residual similarity, construct a common test set T*, or perform cluster bootstrap for a stronger attribution analysis |
| P2 baseline coverage is LightGBM-only | Add exact-grouped XGBoost/Random Forest/MLP runs or expand/retrain the model matrix |
| Mixed-label groups have no independent label audit; E6 has 10 Ponzi and remains sanity-only | Audit labels independently, estimate Cohen's kappa, or collect a broader external corpus |
| Manual UI is 1/5; recorded batch checks cover heterogeneous environments; D3 accumulation/full-pipeline latency is unmeasured | Complete additional interactive flows, independent batches, live E2E, gas, or D3 batch-latency measurements |
| Testnet governance uses `eoa_demo_limit`; static CFG recovery has unresolved jumps; evidence availability depends on pinning/mirrors | Evaluate Safe multisig/timelock governance, symbolic IR lifting, managed redundant pinning, or EIP-712 signature aggregation |

The recorded algorithms, hyperparameters, prediction/clone thresholds, contracts, and governance configuration remain fixed for this release. The report states missing experiments and failed acceptance criteria explicitly.

---

## 9. Unified References

- `[1]` L. Pennella, F. Pinelli, and L. Galletta, “X-SPIDE: An eXplainable Machine Learning Pipeline for Detecting Smart Ponzi Contracts in Ethereum,” *IEEE Access*, vol. 13, pp. 85037–85055, 2025. https://doi.org/10.1109/ACCESS.2025.3569565
- `[2]` R. Liang, J. Chen, C. Wu et al., “Towards Effective Detection of Ponzi Schemes on Ethereum with Contract Runtime Behavior Graph,” *ACM Trans. Softw. Eng. Methodol.*, vol. 34, no. 4, Art. 106, 2025. https://doi.org/10.1145/3707458
- `[3]` R. Liang, J. Chen, K. He et al., “PonziGuard: Detecting Ponzi Schemes on Ethereum with Contract Runtime Behavior Graph (CRBG),” in *Proc. ICSE*, 2024, Art. 64, pp. 1–12. https://doi.org/10.1145/3597503.3623318
- `[4]` G. C. Akor, L. A. C. Ahakonye, J. M. Lee, and D.-S. Kim, “ProvAuditChain: A Gas-Efficient On-Chain Provenance Framework for AI-Driven Smart Contract Audits,” in *Proc. ICTC*, 2025, pp. 1155–1157.
- `[5]` W. Chen, Z. Zheng, J. Cui, E. C.-H. Ngai, P. Zheng, and Y. Zhou, “Detecting Ponzi Schemes on Ethereum: Towards Healthier Blockchain Technology,” in *Proc. WWW*, 2018, pp. 1409–1418. https://doi.org/10.1145/3178876.3186046
- `[6]` M. Bartoletti, S. M. Carta, T. Cimoli, and R. Saia, “Dissecting Ponzi schemes on Ethereum: Identification, analysis, and impact,” *Future Gener. Comput. Syst.*, vol. 102, pp. 259–277, 2020.
- `[7]` S. Fan, S. Fu, H. Xu, and C. Zhu, “Expose Your Mask: Smart Ponzi Schemes Detection on Blockchain,” in *Proc. IJCNN*, 2020, pp. 1–7.
- `[8]` W. Chen, X. Li, Y. Sui, N. He, H. Wang, L. Wu, and X. Luo, “SADPonzi: Detecting and Characterizing Ponzi Schemes in Ethereum Smart Contracts,” *Proc. ACM Meas. Anal. Comput. Syst.*, vol. 5, no. 2, Art. 26, pp. 26:1–26:30, Jun. 2021. https://doi.org/10.1145/3460093
- `[9]` L. Pennella, “X-SPIDE Official Source Code and Dataset,” GitHub, 2025. https://github.com/LucaPennella/x-spide-smart-ponzi-detection
- `[10]` R. Liang et al., “PonziGuard Dataset and Tools,” GitHub. https://github.com/PonziDetection/PonziGuard/tree/main/dataset
- `[11]` Blockchain@Unica, “Ethereum Ponzi Address List,” GitHub. https://github.com/blockchain-unica/ethereum-ponzi/blob/master/ponzi-addresses.csv
- `[12]` scikit-learn developers, “StratifiedGroupKFold.” https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html
- `[13]` Solidity developers, “Contract Metadata.” https://docs.soliditylang.org/en/latest/metadata.html
- `[14]` T. Chen and C. Guestrin, “XGBoost: A Scalable Tree Boosting System,” in *Proc. 22nd ACM SIGKDD*, 2016, pp. 785–794. https://doi.org/10.1145/2939672.2939785
- `[15]` L. Breiman, “Random Forests,” *Machine Learning*, vol. 45, no. 1, pp. 5–32, 2001. https://doi.org/10.1023/A:1010933404324
