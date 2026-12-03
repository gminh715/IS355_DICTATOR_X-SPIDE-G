<div align="center">

# X-SPIDE-G

**Graph-Enhanced Explainable Ponzi Detection and On-Chain Risk Attestation for Ethereum Smart Contracts**

*IS355 – Blockchain Technology (`IS355.R11.CTTT.2`) · Group 4 – DICTATOR · University of Information Technology (UIT), VNU-HCM*

![Python](https://img.shields.io/badge/python-3.12.13-blue)
![Vyper](https://img.shields.io/badge/vyper-0.4.3-8a2be2)
![LightGBM](https://img.shields.io/badge/model-LightGBM%20%2B%20SHAP-green)
![Networks](https://img.shields.io/badge/testnets-Sepolia%20%7C%20Arbitrum%20Sepolia-orange)
![Release](https://img.shields.io/badge/release-v1.0--report-success)

[📄 Week 5 LNCS Report (PDF)](https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G/releases/download/v1.0.3-report/4_DICTATOR_IS355_Week5_Report.pdf) · [📊 Week 5 Slides (PPTX)](https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G/releases/download/v1.0.3-report/4_DICTATOR_IS355_Week5_Slides.pptx) · [📋 Results Manifest](results/RESULTS_MANIFEST.csv) · [📄 IEEE Paper (PDF)](paper/main.pdf) · [📘 Final Report](reports/final_report.md) · [🎬 Demo Video](demo/X-SPIDE-G_demo.mp4)

</div>

---

## Table of Contents

1. [Overview](#1-overview)
2. [Key Findings](#2-key-findings)
3. [System Architecture](#3-system-architecture)
4. [Research Questions & Experiment Matrix](#4-research-questions--experiment-matrix)
5. [Data, Clone Audit & Anti-Leakage Splits](#5-data-clone-audit--anti-leakage-splits)
6. [Feature Families](#6-feature-families)
7. [ML Evaluation Protocol & Statistics](#7-ml-evaluation-protocol--statistics)
8. [Results](#8-results)
9. [Smart Contracts (Vyper `D1`/`D2`/`D3`)](#9-smart-contracts-vyper-d1d2d3)
10. [Canonical Evidence & DApp](#10-canonical-evidence--dapp)
11. [Threat Model & "Why Blockchain?"](#11-threat-model--why-blockchain)
12. [Deployed Contracts](#12-deployed-contracts)
13. [Repository Structure](#13-repository-structure)
14. [Installation & Quick Start](#14-installation--quick-start)
15. [Reproducing Each Phase](#15-reproducing-each-phase)
16. [Configuration & Secrets](#16-configuration--secrets)
17. [Testing](#17-testing)
18. [Limitations & Negative Results](#18-limitations--negative-results)
19. [Documentation Index](#19-documentation-index)
20. [Team](#20-team)
21. [Citation & References](#21-citation--references)

---

## 1. Overview

Smart Ponzi schemes disguise investor-funded redistribution loops as staking, yield, or gaming DApps on Ethereum. Published ML detectors report very high headline scores, but two practical problems remain:

1. **Clone leakage.** Ethereum bytecode is heavily cloned. Random train/test splits place near-identical Ponzi contracts on both sides, which inflates reported metrics. Ordered opcode information (n-grams, control flow) is also ignored by unigram-frequency models.
2. **No tamper-evident provenance.** Off-chain model predictions and SHAP explanations live in mutable databases, with no neutral multi-auditor quorum and no client-controlled signing.

**X-SPIDE-G** addresses both with a single, pre-registered pipeline:

| Track | What it does |
|---|---|
| **A – ML & Data** | Re-audits the X-SPIDE corpus (7,446 contracts, 880 Ponzi), strips CBOR compiler metadata, clusters clones (exact `keccak256` + MinHash-LSH near-duplicates), reproduces the X-SPIDE LightGBM baseline, and evaluates three bytecode feature families (`F-BIGRAM`, `F-GSTAT`, `F-GSEM`) under strict `5 × 5` clone-grouped nested CV with Nadeau–Bengio / Holm statistics. |
| **B – Blockchain & DApp** | Anchors canonical SHAP-backed risk evidence in a **k-of-n (default 2-of-3) Vyper `RiskAttestationRegistry`**, in three storage variants (full / event-only / Merkle-batch), evaluated for gas, USD cost, latency and security on local EVM, Ethereum Sepolia and Arbitrum Sepolia. Signing is done **client-side** (`ethers.js v6` + MetaMask); the server holds no live keys. |

> **Scientific principles.** (1) No result is reported without an executed script, fixed seed and verifiable commit/tx hash. (2) Negative results are valid and reported verbatim. (3) All hypotheses, thresholds and statistical rules were frozen in [`docs/preregistration.md`](docs/preregistration.md) before the structural-feature (`E3`–`E4d`) and on-chain (`E5`) experiments were run.

> **Disclaimer.** Risk scores are *indicators, not legal fraud verdicts*. A `2-of-3 Approved` on-chain status means two authorized reviewers agreed with the recorded ML assessment, not that a contract is proven fraudulent. Testnets are used exclusively for evaluation.

---

## 2. Key Findings

| RQ | Finding | Key numbers |
|---|---|---|
| **RQ1** – Clone leakage | **59.09 %** of Ponzi contracts (`520/880`) have near-duplicate bytecode. Under identical `5 × 5` nested Optuna + $\tau^*$ tuning (`E1_S0_random_5x5 → E1`), pure clone leakage is **−0.0484** PR-AUC (**−0.0201** exact + **−0.0283** near-clone), while net `E0 → E1` is −0.0382. | `E1_S0 → E1`: PR-AUC `0.9251 → 0.8767` (**−0.0484**), F1 `0.8679 → 0.8118` (**−0.0561**) · `E0 → E1`: `0.9149 → 0.8767` (**−0.0382**) |
| **RQ2** – Structural features | Explicit in-fold top-200 **opcode bigrams** give a *Confirmed Improvement*. Lightweight static **CFG semantics** (`F-GSEM`, with exact multi-component $M_C = |E_C|-|V_C|+2P$) do **not** reach the pre-registered MDE. | `E4b vs E1`: **+0.0227** PR-AUC, 95 % NB CI `[+0.0096, +0.0358]`, `p_Holm,NB = 9.27e-3` (`p_Holm,W = 4.77e-7`) · `E4c vs E1`: `+0.0075`, CI `[−0.0029, +0.0179]` (n.s.) |
| **RQ3** – On-chain registry (`v1.1`) | Hardened with on-chain `T13` quorum isolation. Full-storage `D1` **fails** the 250k-gas/case ceiling. Merkle-batch `D3` passes on Cancun/L2; measured Sepolia at N=100 fails the registered gas bound. Receipt inclusion latency target met on Sepolia (`D1.attest`); ~1.2 s on Arbitrum Sepolia. | `D1` `484,818` gas (FAIL) · `D2` `352,063` (−27.38 %) · `D3` `4,148.10`/case @ N=100, `414.82` @ N=1000 (PASS ≤ 10,000) |

Additional facts: median end-to-end feature extraction `13.88 ms/contract` (0 errors on 7,446); `100 %` revert-branch coverage on all three `v1.1` contracts (`D1` 20/20, `D2` 20/20, `D3` 18/18, `T1`–`T13`); verified deployments on two public testnets; 1-byte evidence tamper and post-creation Sybil votes are rejected on-chain.

---

## 3. System Architecture

```mermaid
flowchart TD
    subgraph A["Track A - ML and Data"]
        D1["1. Data audit and bytecode recovery<br/>X-SPIDE, PonziGuard, Unica"] --> D2["CBOR strip + group_exact / MinHash group_near<br/>5x5 StratifiedGroupKFold (80 frozen splits)"]
        D2 --> F["2. Features<br/>99 X-SPIDE + F-BIGRAM + F-GSTAT + F-GSEM"]
        F --> M["3. Nested-CV LightGBM, stats, SHAP/XAI<br/>E0-E4d, S0-S4, E6"]
    end
    subgraph B["Track B - Blockchain and DApp"]
        M --> E["4. Canonical evidence JSON<br/>keccak256 evidence_hash, case_id, IPFS CIDv1 + Git mirror"]
        E --> UI["Streamlit DApp (4 pages)<br/>no server keys"]
        UI --> S["Static signer: ethers.js v6 + MetaMask<br/>client-side signing"]
        S --> C["5. Vyper k-of-n registry<br/>D1 full / D2 event-only / D3 Merkle batch"]
        C --> V["Public verifier<br/>recompute keccak256, verify_evidence"]
    end
```

**Trust boundary.** The ML/DApp service is *untrusted*: it cannot sign for auditors and cannot rewrite history. Final state lives in the immutable EVM registry; any third party can recompute the evidence hash from the JSON artifact.

---

## 4. Research Questions & Experiment Matrix

| RQ | Question |
|---|---|
| **RQ1** | Can the published X-SPIDE LightGBM baseline be reproduced, and how much does performance shift under CBOR-stripped, clone-grouped validation? |
| **RQ2** | Do opcode bigrams (`F-BIGRAM`), transition-graph statistics (`F-GSTAT`) or basic-block CFG semantics (`F-GSEM`) improve PR-AUC over the 99-feature baseline by **ΔPR-AUC ≥ 0.02** (MDE) under `5 × 5` grouped CV? What is the per-contract extraction cost? Are SHAP attributions domain-faithful? |
| **RQ3** | Does the k-of-n Vyper registry enforce role separation, quorum-snapshot isolation, and append-only immutability (`T1`–`T13`), and which of `D1`/`D2`/`D3` meets the pre-registered gas and latency thresholds? |

| ID | Purpose | Subset | Features | Setup |
|---|---|---|---|---|
| `E0` | Paper reproduction | `S_full` | 47 (paper) / 99 | Paper random split & random 5-fold |
| `E1_S0` | Controlled random 5×5 (`v1.1`) | `S_code_random` | 99 | Random `5 × 5` nested Optuna + τ* |
| `E1-full`, **`E1`** | Grouped baseline (**primary**) | `S_full` / `S_code` | 99 | `group_near` `5 × 5` CV |
| `E2` | In-fold feature selection | `S_code` | RFECV in-fold | `group_near` `5 × 5` CV |
| `E3` / `E3b` / `E3c` | Code-only: GSTAT / BIGRAM / GSEM | `S_code` | 16 / 200 / 15 | `group_near` `5 × 5` CV |
| `E4` / `E4b` / `E4c` / `E4d` | Baseline + GSTAT / BIGRAM / GSEM / BIGRAM+GSEM | `S_code` | 115 / 299 / 114 / 314 | `group_near` `5 × 5` CV |
| `S0`–`S4` | Sensitivity: random 5×5; `group_exact`; ±CBOR; temporal holdout; ±opcode norm | `S_code` | `E1`, `E4c` (`E4b`) | see [reports/rq2_results.md](reports/rq2_results.md) |
| `E5` | On-chain benchmark | — | — | `D1`/`D2`/`D3` × local EVM / Sepolia / Arbitrum Sepolia |
| `E6` | External transfer (conditional → sanity check) | PonziGuard (deduped) | code-only | Train `S_code`, test external |

---

## 5. Data, Clone Audit & Anti-Leakage Splits

**Corpus.** X-SPIDE official release (commit `dcf6027c2bd1…`): `7,446` unique valid contracts, **`880` Ponzi / `6,566` non-Ponzi**, 0 label conflicts, 99 baseline features (`23` account/transaction + `76` opcode-frequency). Deployed bytecode coverage is 100 %, so `|S_code| = |S_full| = 7,446`. PonziGuard/XBlock and Blockchain@Unica are used only for overlap checks and an external sanity check.

**Clone pipeline** (`src/data/`):

1. **CBOR metadata stripping** – strict decoding of the trailing Solidity/Vyper metadata (`6,417` stripped; `1,029` pre-0.4.7 / no footer).
2. **`group_exact`** – `keccak256(stripped_runtime_bytecode)` → `6,145` groups (25.6 % of Ponzi in multi-groups, 10 mixed-label groups).
3. **`group_near`** – 5-gram normalized-opcode shingles, MinHash (`128` permutations), LSH Jaccard ≥ **0.90**, union-find → **`4,711` groups** (max size 99, 24 mixed-label groups, **520/880 = 59.09 % of Ponzi** in multi-member families).

**Frozen splits** (`splits/`, 80 JSONs, leak-free invariant unit-tested): `25` × `S_code_group_near`, `25` × `S_code_group_exact`, `25` × `S_code_random` (`v1.1` `S0` control), `5` × `S_full_E0_random`; seeds `42..46`.

**Selection-bias audit (Risk R2).** The 516 rows dropped from the raw 8k table differ significantly from the kept ones (e.g. `lifetime` median 15 vs 2 days, KS = 0.138; `tx_out` KS = 0.247). See [reports/data_audit.md](reports/data_audit.md).

> `S3` (temporal holdout) was **not run**: `block_number` is absent and BigQuery credentials were unavailable (documented as `N/A`).

Raw/processed datasets are **not committed** (`data/raw/`, `data/processed/` are git-ignored); [`data/manifest.json`](data/manifest.json) and [`results/logs/dataset_checksums.json`](results/logs/dataset_checksums.json) pin every external source file, version, download date, and SHA-256 hash:

| Dataset File (Excluded from Git) | Source & Version | Download Date | SHA-256 Checksum |
|---|---|---|---|
| `DS_deployed_bytecode.csv` (7,446 rows) | [X-SPIDE](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`) | `2026-11-13` | `73e182618d267390521bcdf9390a186b8389335220c8f3c6bef90ddff94500d8` |
| `DS_full_bytecode.csv` (7,446 rows) | [X-SPIDE](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`) | `2026-11-13` | `4d379f8593d9392c0b98864d9c96cdd1bb7a3878cf1949951167affa66b8b085` |
| `bytecode_opcode_8k.csv` (7,962 rows) | [X-SPIDE](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`) | `2026-11-13` | `e6d867b93040908158d6fcd1a4bc4e9b55f9bf3f9bb3cc66360f456df49af008` |
| `address_without_byt.csv` (209 rows) | [X-SPIDE](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`) | `2026-11-13` | `2b269b8d1bda46f1dd012f7c3dca9a1c803c575790765ac9c7b8402c3d663371` |
| `ponzi-addresses.csv` (184 rows) | [Blockchain@Unica](https://github.com/blockchain-unica/ethereum-ponzi/blob/master/ponzi-addresses.csv) (`master`) | `2026-11-13` | `306af856423eae51128ecafe295c8fe3b613d81dddcae8333b7820c8bab755f9` |
| `Ponzi.zip` (421 KB) | [PonziGuard](https://github.com/PonziDetection/PonziGuard/tree/main/dataset) (`main`) | `2026-11-13` | `cb6431c4847e37bd6a5c616d1208d5c84084b6c4a1ae1872f62e9050e282f9eb` |
| `non-Ponzi.zip` (4.46 MB) | [PonziGuard](https://github.com/PonziDetection/PonziGuard/tree/main/dataset) (`main`) | `2026-11-13` | `d3a610ee7c446707c562128b72ff90014327e0699ba384d1c4053a6a1bb7240a` |

---

## 6. Feature Families

Implemented in `src/features/` on CBOR-stripped bytecode via a linear-sweep EVM disassembler (supports `PUSH0`, truncated `PUSH` handling; `PUSH*/DUP*/SWAP*/LOG*` normalized):

| Family | Dim. | Description |
|---|---:|---|
| **Baseline (X-SPIDE)** | 99 | 23 account/transaction features + 76 normalized opcode unigram frequencies. |
| **`F-BIGRAM`** | 200 | Relative frequency of consecutive normalized opcode pairs; **top-200 by document frequency selected strictly inside each training fold** (`BigramTopKVectorizer`). |
| **`F-GSTAT`** | 16 | Transition-graph statistics: node/edge counts, self-loop-aware density (`\|E\|/\|V\|^2`), total transitions, mean/max weighted in-degree & out-degree, transition Shannon entropy, self-loop ratio, and 6 `/L`-normalized variants. |
| **`F-GSEM`** | 15 | Basic-block CFG (stack-local `JUMP/JUMPI` resolution): `n_blocks`, `n_cfg_edges`, `cyclomatic` (multi-component McCabe $\|E\|-\|V\|+2P \ge 1$), `n_scc_cycles`, `has_loop_with_call`, `n_loops_with_call`, `n_loops_with_sstore`, `path_callvalue_to_call`, `call_block_ratio`, `unresolved_jump_ratio`, `has_selfdestruct`, `selfdestruct_reachable`, `pagerank_CALL`, `pagerank_SSTORE`, … |

**Extraction cost** (i5-12450H, 15.6 GB, Python 3.12.13; 7,446 contracts, 0 errors; [`results/feature_extraction_cost.csv`](results/feature_extraction_cost.csv)):

| Stage | Median (ms) | p95 (ms) |
|---|---:|---:|
| `disasm` | 3.30 | 12.00 |
| `bigram` | 3.07 | 9.22 |
| `gstat` | 1.62 | 4.76 |
| `gsem` | 5.59 | 15.98 |
| **end-to-end** | **13.88** | **50.84** |

---

## 7. ML Evaluation Protocol & Statistics

- **Model:** LightGBM, with **30 Optuna TPE trials** per outer fold over a `3`-fold inner `StratifiedGroupKFold` (identical budget for every configuration). `RFECV` (`E2`) and bigram top-k are fit *inside* the fold via `sklearn.Pipeline`.
- **Threshold:** τ* maximizes F1 on inner out-of-fold predictions; the outer test fold is never used for tuning.
- **Metrics:** primary **PR-AUC** (minority class ≈ 11.8 %); secondary F1, precision, recall, ROC-AUC, `Recall@Precision ≥ 0.90`.
- **Inference (pre-registered, 8 comparisons):** Nadeau–Bengio corrected resampled paired *t*-test (`df = 24`, ρ = 0.25), exact Wilcoxon signed-rank, Holm–Bonferroni step-down.
- **Decision rule (MDE = 0.02):**
  - **Confirmed Improvement** ⇔ `ΔPR-AUC ≥ 0.02` ∧ NB 95 % CI lower bound `> 0` ∧ `p_Holm < 0.05`
  - **No Significant Difference** ⇔ NB 95 % CI contains 0
  - **Inconclusive** otherwise

---

## 8. Results

### 8.1 RQ1 – Baseline reproduction & controlled clone leakage (`E0`–`E2`)

| Run | Split | Feats | PR-AUC | ROC-AUC | F1 |
|---|---|---:|---:|---:|---:|
| Published X-SPIDE (Pennella et al., 2025) | paper 85/15 random | 47 | — | 0.9770 | 0.8670 |
| `E0` | random 5-fold (`S_full`, fixed `0.5`) | 99 | 0.9149 | 0.9768 | 0.8589 |
| `E1_S0_random_5x5` (`v1.1` control) | random 5×5 (`S_code_random`, Nested Optuna + τ*) | 99 | 0.9251 ± 0.0110 | 0.9785 | 0.8679 ± 0.0149 |
| `E1_S1_group_exact` | `group_exact` 5×5 (`S_code`, Nested Optuna + τ*) | 99 | 0.9051 ± 0.0197 | 0.9730 | 0.8379 ± 0.0243 |
| **`E1`** | `group_near` 5×5 (`S_code`, Nested Optuna + τ*) | 99 | **0.8767 ± 0.0254** | 0.9631 | 0.8118 ± 0.0275 |
| `E2` (in-fold RFECV) | `group_near` 5×5 | 71.4 | 0.8768 ± 0.0237 | 0.9638 | 0.8095 ± 0.0264 |

The frozen demo artifact [`models/baseline_v1/`](models/baseline_v1) (seed 42 / fold 0, τ* = `0.256746`) reaches PR-AUC `0.8956`, F1 `0.8222`. Detailed 3-step causal decomposition (`+0.0102` protocol, `−0.0201` exact-clone, `−0.0283` near-clone = `−0.0484` total pure clone leakage) and reproduction gaps vs. the paper: [reports/rq1_reproduction.md](reports/rq1_reproduction.md).

### 8.2 RQ2 – Feature ablations (`5 × 5` grouped CV, 25 folds)

| Exp | Feature set | #Feats | PR-AUC | Δ vs `E1` | F1 | ROC-AUC |
|---|---|---:|---:|---:|---:|---:|
| `E1` | 99 baseline | 99 | 0.8767 ± 0.0254 | — | 0.8118 | 0.9631 |
| `E3` | `F-GSTAT` only | 16 | 0.6000 ± 0.0629 | −0.2767 | 0.5364 | 0.8402 |
| `E3b` | `F-BIGRAM` only | 200 | **0.9013 ± 0.0191** | +0.0246 | 0.8247 | 0.9736 |
| `E3c` | `F-GSEM` only | 15 | 0.7832 ± 0.0421 | −0.0935 | 0.7049 | 0.9269 |
| `E4` | 99 + `F-GSTAT` | 115 | 0.8805 ± 0.0242 | +0.0037 | 0.8140 | 0.9641 |
| **`E4b`** | 99 + `F-BIGRAM` | 299 | 0.8995 ± 0.0212 | **+0.0227** | 0.8263 | **0.9738** |
| `E4c` | 99 + `F-GSEM` | 114 | 0.8842 ± 0.0237 | +0.0075 | 0.8144 | 0.9657 |
| `E4d` | 99 + `F-BIGRAM` + `F-GSEM` | 314 | 0.9011 ± 0.0191 | +0.0244 | **0.8267** | 0.9738 |

Pre-registered hypothesis tests (Holm family of 8; `p_Holm,NB` from Nadeau–Bengio paired *t*-test and `p_Holm,W` from exact Wilcoxon; full table in [`results/stat_tests.csv`](results/stat_tests.csv)):

| Comparison | ΔPR-AUC | 95 % NB CI | `p_Holm,NB` (`p_Holm,W`) | Verdict |
|---|---:|---|---:|---|
| `E4b vs E1` | **+0.0227** | `[+0.0096, +0.0358]` | `9.27e-3` (`4.77e-7`) | **Confirmed Improvement** |
| `E3c vs E3` | +0.1832 | `[+0.1271, +0.2394]` | `4.04e-6` (`4.77e-7`) | **Confirmed Improvement** |
| `E4 vs E1` | +0.0037 | `[−0.0027, +0.0102]` | `7.37e-1` (`1.38e-2`) | No Significant Difference |
| `E4c vs E1` | +0.0075 | `[−0.0029, +0.0179]` | `6.04e-1` (`2.53e-3`) | No Significant Difference |
| `E4d vs E4b` | +0.0017 | `[−0.0091, +0.0125]` | `1.00` (`5.99e-1`) | No Significant Difference |
| `E2 vs E1` | +0.0000 | `[−0.0070, +0.0071]` | `1.00` (`1.00`) | No Significant Difference |
| `E4c vs E4b` | −0.0152 | `[−0.0275, −0.0030]` | `8.53e-2` (`9.83e-6`) | Inconclusive (degradation) |
| `E3c vs E3b` | −0.1181 | `[−0.1524, −0.0838]` | `1.93e-6` (`4.77e-7`) | Inconclusive (degradation) |

> Naive Wilcoxon alone would flag `E4`/`E4c` vs `E1` as significant (`p_Holm,W < 0.05`) because it treats the 25 overlapping CV folds as independent. Applying Holm–Bonferroni to the Nadeau–Bengio *t*-test (`p_Holm,NB = 0.737` and `0.604`) and 95 % CIs corrects for shared training folds, and both effects stay far below the 0.02 MDE.

<p align="center">
  <img src="figures/pr_curves.png" width="46%" alt="Precision-Recall curves"/>
  <img src="figures/delta_pr_auc_ci.png" width="46%" alt="Delta PR-AUC Nadeau-Bengio confidence intervals"/>
</p>

**Sensitivity (`S0`–`S4`).**
- `S0` & `S1` – under identical `5 × 5` nested tuning, random splitting (`E1_S0 = 0.9251`) inflates PR-AUC by **+0.0484** over `group_near` (`0.8767`), while `group_exact` (`E1 = 0.9051`, `E4c = 0.9104`) still leaves **+0.026–0.028** near-clone bias: near-clone grouping matters.
- `S2` (CBOR stripping, max |Δ| = 0.0032) and `S4` (raw vs normalized opcodes, max |Δ| = 0.0025): negligible.
- `S3` (temporal): `N/A` (see §5).

**External sanity check (`E6`).** Only `10` non-overlapping unique PonziGuard Ponzi runtimes remain (< 30), so Risk **R6** downgrades `E6` to `SANITY_CHECK_ONLY`: PR-AUC `0.6169` (95 % bootstrap CI `[0.3497, 0.8784]`), F1 `0.5882` (`TP=5, FP=2, TN=95, FN=5`), `n_test = 107`.

**Explainability & error audit.** OOF TreeExplainer SHAP on `E4c` ranks `call_block_ratio` (0.280), `n_loops_with_call` (0.221), `unresolved_jump_ratio` (0.158), `n_blocks_with_call` (0.149) highest among `F-GSEM` descriptors (note that `has_loop_with_call` is a static `CALL`-in-SCC heuristic rather than proof of a Ponzi payout loop). Manual audit of 12 FP + 12 FN ([`results/error_analysis_cases.csv`](results/error_analysis_cases.csv)) links errors to transaction-asymmetry mimics, legitimate distributor loops, and mixed-label clone clusters (13 FP / 38 FN across `TP=678, FP=99, TN=6,467, FN=202`). Figures: [`figures/`](figures) (SHAP beeswarm/waterfall, CFG visualizations).

**Why did `F-GSEM` underperform `F-BIGRAM`?** Plausibly because (1) `F-GSEM` compresses the graph into 15 coarse scalar summaries whereas `F-BIGRAM` retains 200 fine-grained local transitions (`CALLVALUE→DUP`, `DUP→REVERT`, `SLOAD→LT`), and (2) Solidity 0.4–0.5 bytecode routes some dispatchers and loop exits through indirect stack/memory jumps (median `19.18 %` unresolved jumps; `526/7,446 = 7.06 %` of contracts > 50 %), which can fragment static loop back-edges. Full discussion: [reports/rq2_results.md](reports/rq2_results.md).

#### Post-Hoc Multi-Family Robustness Audit (`XGBoost`, `Random Forest`, `Tabular MLP`)

To verify cross-family invariance while keeping the pre-registered LightGBM outputs untouched, we repeated `E1_S0`, `E1`, `E4b`, and `E4c` across the exact 25 frozen splits (`30` Optuna TPE trials) for `XGBoost` (`hist`), `Random Forest`, and a leakage-free `Tabular MLP` (`ClippedYeoJohnsonScaler`) in `results/baselines/`:

| Model Family | `E1_S0` PR-AUC | `E1` PR-AUC | Δ_leak | `E4b` (`+F-BIGRAM`) | Δ (`E4b−E1`) | `E4c` (`+F-GSEM`) | Δ (`E4c−E1`) | `E4b` `Recall@P≥0.9` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **LightGBM** *(pre-reg.)* | 0.9251 | 0.8767 | −0.0484 | **0.8995** | +0.0227* | 0.8842 | +0.0075 | **0.7548** |
| **XGBoost** (`hist`) | 0.9229 | 0.8744 | −0.0485 | 0.8981 | +0.0237* | 0.8766 | +0.0021 | 0.7505 |
| **Random Forest** | 0.9190 | 0.8631 | −0.0559 | 0.8892 | +0.0261* | 0.8701 | +0.0070 | 0.7123 |
| **Tabular MLP** | 0.8829 | 0.8393 | −0.0436 | 0.8724 | +0.0331* | 0.8462 | +0.0069 | 0.6773 |

*\*Confirmed Improvement under within-family $m=3$ Holm–Bonferroni NB ($p < 0.05$, $\Delta \ge 0.02$, $\text{CI}_{\text{low}} > 0$); all `+F-GSEM` gains remain non-significant. Cross-model TreeSHAP (`seed=42, fold=0`, `results/multi_baseline_shap_agreement.json`) shows strong rank alignment between XGBoost/RF and LightGBM (`E4b` $\rho = 0.7861$ XGB/LGBM; `E4c` $\rho = 0.9301$ with `10/10` `F-GSEM` Top-10 overlap).*

<p align="center"><img src="figures/multi_baseline_rq1_rq2.png" width="88%" alt="Multi-family RQ1 clone leakage and RQ2 structural ablations"/></p>

### 8.3 RQ3 – On-chain gas, cost, latency & security (`E5`, `v1.1`)

Deterministic gas is measured on a Cancun-rules `PyEVMBackend` (native `anvil.exe` is blocked by Windows Application Control on the dev machine); live spot-checks run on Sepolia and Arbitrum Sepolia. USD reference: `0.971057 gwei` median Ethereum mainnet gas price (blocks `26463858..26463957`) × `ETH = $1,704.05` (fixed anchor `2026-11-21`).

| Variant / operation | Cancun PyEVM gas | Measured Sepolia live | Mainnet ref. | Pre-registered target | Verdict |
|---|---:|---:|---:|---|---|
| `D1` deploy | 1,400,866 | 9,751,010 | \$2.318 | — | — |
| `D1` finalized case (`register` + 2×`attest`) | **484,818** | 1,881,226 | \$0.8022 | ≤ 250,000 | **FAIL** (+93.93 %) |
| `D1` `revoke_removed_auditor_vote` (`v1.1`) | 46,864 | 63,402 (live `T13`) | \$0.0775 | — | Open-case cleanup |
| `D2` finalized case | 352,063 | 1,220,763 | \$0.5826 | ≤ 250,000 | **FAIL** (−27.38 % vs `D1`) |
| `D3` batch, per case, `N = 10` | 41,477.4 | — | \$0.0686 | — | — |
| `D3` batch, per case, **`N = 100`** | **4,148.10** | 15,474.70 | \$0.006864 | ≤ 10,000 | **PASS** |
| `D3` batch, per case, **`N = 1,000`** | **414.82** | — | \$0.000686 | ≤ 10,000 | **PASS** |

- **Latency** (30 sequential `attest` txs per network): Sepolia median **`10.560 s` / 1.00 block** (p95 `11.699 s`) → **PASS** (≤ 2 blocks). Arbitrum Sepolia median **`1.212 s`** (p95 `1.756 s`).
- **Security proofs:** `T1`/`T6`/`T8`/`T13` exploit attempts revert (owner cannot `attest`, non-auditor cannot register, post-creation Sybil auditor reverts `"Auditor added after case creation"`) and tamper + permissionless open-case vote revocation checks pass on live Sepolia, without mutating the main `D1` instance.
- **Caveats:** Measured Sepolia gas differs from Cancun (about 3.47×–3.88× for finalizations; fork attribution is unverified), and `D3` at `N = 100` is `15,474.70` gas/case there and passes only for `N ≥ 155`. Arbitrum Sepolia reports `gasUsedForL1 = 0x0`, so its USD figures are testnet references only.
- **Related work comparison** with ProvAuditChain [4] is qualitative (not head-to-head).

<p align="center"><img src="figures/gas_vs_batch.png" width="70%" alt="Gas vs batch size"/></p>

Full report: [reports/rq3_onchain.md](reports/rq3_onchain.md) · data: [`E5_gas.csv`](results/E5_gas.csv), [`E5_latency.csv`](results/E5_latency.csv), [`E5_summary.json`](results/E5_summary.json).

---

## 9. Smart Contracts (Vyper `D1`/`D2`/`D3` — `v1.1`)

All contracts are written in **Vyper `0.4.3`** and share the same `v1.1` governance model: **k-of-n** attestation (default `k = 2`, `n = 3`), strict `owner ≠ auditor`, **zero admin override** (no function can edit/delete cases, hashes, or finalized verdicts), on-chain **`T13` quorum isolation** (per-case `required_threshold` snapshot, `created_roster_nonce` Sybil guard, tie-safe `Disputed`, and permissionless non-finalized `revoke_removed_auditor_vote`), no `payable`/`__default__`, no `raw_call`/`delegatecall`/`selfdestruct`, and bounded `String[128]` URIs.

| Variant | File | Stored state | Purpose |
|---|---|---|---|
| **`D1`** | [`contracts/RiskAttestationRegistry.vy`](contracts/RiskAttestationRegistry.vy) | Full `Case` (12 fields, incl. `required_threshold` & `created_roster_nonce`) + per-auditor `Attestation` | Primary full-storage baseline |
| **`D2`** | [`contracts/variants/D2_EventOnly.vy`](contracts/variants/D2_EventOnly.vy) | Compact case (`exists`, `evidence_hash`, tallies, `status`, `required_threshold`, `created_roster_nonce`); metadata in events | Minimal-storage variant |
| **`D3`** | [`contracts/variants/D3_MerkleBatch.vy`](contracts/variants/D3_MerkleBatch.vy) | `Batch` keyed by Merkle `root` (incl. `required_threshold`, `created_roster_nonce`) + batch-level attestation | Gas amortization (OpenZeppelin-compatible sorted-pair `keccak256` trees) |

**Roles & functions**

| Role | Functions |
|---|---|
| `owner` | `add_auditor` (increments `roster_nonce`), `remove_auditor`, `set_threshold` (future cases only) |
| `auditor` | `register_case(case_id, subject, subject_chain_id, evidence_hash, model_version_hash, evidence_uri)`, `attest(case_id, decision, reason_hash)` · `D3`: `register_batch`, `attest_batch` |
| public (permissionless) | `revoke_removed_auditor_vote(case_id / root, auditor)` (non-finalized `Open`/`Disputed` only) |
| public (view) | `verify_evidence(case_id, h) → bool`, `get_case`, `get_attestation` · `D3`: `verify_inclusion(leaf, proof, root)`, `compute_leaf` |

**Decision / status enums.** Decision `0 Unset · 1 Approve · 2 Reject · 3 NeedsReview`. Status is recomputed against the case/batch's snapshotted `required_threshold`: `3 Disputed` if both `approve ≥ k` and `reject ≥ k` (tie-safe); else `1 Approved` if `approve ≥ k`; else `2 Rejected` if `reject ≥ k`; else `3 Disputed` if both ≥ 1; else `0 Open`.

**Events (append-only ledger):** `AuditorAdded`, `AuditorRemoved`, `ThresholdChanged`, `CaseRegistered`, `Attested`, `StatusChanged`, `RemovedAuditorVoteRevoked` (+ `BatchRegistered`, `BatchAttested`, `BatchStatusChanged`, `RemovedAuditorBatchVoteRevoked` in `D3`).

**Verification suite `T1`–`T13`** (`tests/contracts/`, `46` contract tests, `PyEVMBackend`):

| ID | Target | ID | Target |
|---|---|---|---|
| `T1` | Non-auditor `register_case`/`attest` reverts | `T8` | `verify_evidence`: exact → `True`, 1-byte tamper → `False` |
| `T2` | Duplicate `case_id` reverts | `T9` | All event types emit exact args |
| `T3` | Invalid decision reverts | `T10` | Invalid `set_threshold` / `remove_auditor` revert |
| `T4` | Exhaustive `k=2, n=3` quorum sequences | `T11` | Hypothesis differential fuzz vs. Python reference |
| `T5` | Attestation replacement increments `revision` | `T12` | `D3` Merkle leaf/proof (valid, tampered, unregistered) |
| `T6` | Owner cannot alter/delete anything | `T13` | `v1.1` Threshold snapshot, Sybil roster-nonce guard, tie-safe `Disputed` & non-finalized vote revocation (`D1`/`D2`/`D3`) |
| `T7` | Removed auditor reverts; finalized history intact | — | — |

**Coverage:** every explicit `assert` revert guard is exercised – `D1` 20/20, `D2` 20/20, `D3` 18/18 (100 %). See [docs/contract_spec.md](docs/contract_spec.md), [docs/security_review.md](docs/security_review.md), [reports/contract_coverage.md](reports/contract_coverage.md). Third-party Vyper static analyzers (e.g. Slither) were **not** run; assurance comes from manual audit, exhaustive sequences, and differential fuzzing.

---

## 10. Canonical Evidence & DApp

**Canonical evidence bundle** ([`docs/evidence_schema_v1.md`](docs/evidence_schema_v1.md), `src/evidence/`):

- Deterministic JSON: UTF-8, `sort_keys=True`, `separators=(",",":")`, `allow_nan=False`, reals as fixed **6-decimal strings**, lowercase addresses/hashes, UTC `…Z` timestamps.
- `evidence_hash = keccak256(canonical_bytes(evidence))`
- `case_id = keccak256(abi.encode(chain_id, subject, model_version_hash, run_id))` (strict `abi.encode`, never `encodePacked`)
- `model_version_hash = keccak256(model_file_bytes ‖ feature_schema_json)` (recorded in [`model_card.json`](models/baseline_v1/model_card.json))
- `shap_digest = keccak256(canonical(shap_top_k))` over the top-10 SHAP contributors
- **Persistence:** deterministic IPFS **CIDv1** (`ipfs://bafkrei…`; pinned via Kubo/Pinata if configured, otherwise explicitly marked `local_content_addressed_unpinned`) **plus** a Git mirror in [`evidence/`](evidence) (`<case_id>.json` + `cid_index.json`).
- **Public verification:** fetch bytes → `keccak256` → compare with on-chain `evidence_hash`, `verify_evidence(...)`, and on-chain `Case` identity fields (`subject`, `subject_chain_id`, `model_version_hash`, `case_id`); any 1-byte change or identity mismatch flips to `❌ TAMPERED / MISMATCH`.

**4-page Streamlit DApp** (`app/streamlit_app.py`):

| Page | Function |
|---|---|
| 1. Risk Analysis | Score a dataset sample, custom bytecode or RPC-fetched address with frozen `baseline_v1`; SHAP waterfall, static CFG & transition-graph views; explicit *"prediction, not legal verdict"* notice |
| 2. Evidence Packaging | Build canonical JSON, `case_id`, `evidence_hash`, CIDv1, Git mirror |
| 3. Sign & Submit | Multi-auditor quorum flow; Anvil test keys only under an explicit `TEST KEY – ANVIL ONLY` guard; Sepolia/Arbitrum signing via the client-side signer link |
| 4. Public Verifier | Quorum status, event history, ✅ verified / ❌ tampered (with a *Simulate 1-byte tamper* button) |

**Client-side signer** ([`signer/index.html`](signer/index.html), vendored `ethers.js v6`): a static page that signs with MetaMask in the browser, so **no live private key ever touches the server**.

<p align="center">
  <img src="demo/screenshots/02_page1_shap_cfg.png" width="32%" alt="Risk analysis with SHAP and CFG"/>
  <img src="demo/screenshots/06_page3_quorum_approved.png" width="32%" alt="Quorum approved"/>
  <img src="demo/screenshots/09_page4_tampered_reject.png" width="32%" alt="Tamper rejected"/>
</p>

The full walkthrough (holdout contract `xspide_00439`, score `0.998390 ≥ τ* = 0.256746`) is in [`demo/X-SPIDE-G_demo.mp4`](demo/X-SPIDE-G_demo.mp4) (3:34, 1080p), [`demo/screenshots/`](demo/screenshots) (10 PNGs) and [`reports/demo_script.md`](reports/demo_script.md).

---

## 11. Threat Model & "Why Blockchain?"

| Actor | Role | Cannot |
|---|---|---|
| **Model operator / DApp** (untrusted) | Runs inference, packages evidence | Sign for auditors; rewrite anchored history |
| **Auditors** (`n = 3`, `k = 2`) | Register cases, vote `Approve/Reject/NeedsReview` | Finalize alone; be the owner |
| **Owner** | Manages auditor roster & threshold | Register/attest, edit/delete cases or attestations |
| **Public verifier** | Reads chain state + evidence JSON | Write anything |

| Threat | Signed DB only | X-SPIDE-G registry | Proof |
|---|---|---|---|
| Operator alters score/SHAP after publication | Undetectable without external anchor | Recomputed `keccak256` ≠ on-chain `evidence_hash` | `T8`, DApp page 4 |
| Single compromised auditor | Accepted immediately | Stays `Open` until `k = 2` agree | `T4`, `T5` |
| Owner tries direct attestation or mid-case Sybil/threshold attack | Can override rows | Reverts (`T6` not an auditor; `T13` post-creation Sybil rejected, threshold snapshotted per case) | `T6` (`0x686750805433…`), `T13` (`0x56d73080cfed…`) |
| Replay / overwrite of `case_id` | Possible with upsert | Duplicate reverts; roots append-only | `T2`, `T12` |

**Explicit non-goals:** no on-chain inference, no storage of arbitrary JSON on-chain, no legal finality, no defense against ≥ `k` colluding auditors, and availability of off-chain JSON depends on IPFS pinning / the Git mirror. Details: [docs/threat_model.md](docs/threat_model.md).

---

## 12. Deployed Contracts (`v1.1`)

Source of truth: [`deployments.json`](deployments.json). Each deployment has `3` auditors and `threshold = 2`.

| Network | Chain ID | Variant | Address (`v1.1`) | Etherscan |
|---|---:|---|---|---|
| Ethereum Sepolia | `11155111` | `D1` | `0x9E01ed5Aa19f0758d8dEc7C461dc374AcDA52Fad` | Pass – Verified |
| Ethereum Sepolia | `11155111` | `D2` | `0x33f7f3369A7b1fe3326032FeEbbdE873bD1E3f24` | Pass – Verified |
| Ethereum Sepolia | `11155111` | `D3` | `0xe71C0468c32bC8ae555624b07e4B3CFDE3fb88e0` | Pass – Verified |
| Arbitrum Sepolia | `421614` | `D1` | `0x8D757ED6419C30117c497a921ee6b685995C96B7` | Pass – Verified |
| Arbitrum Sepolia | `421614` | `D3` | `0x93C99e7F0fe273fa9d9e45f43D4d24Fc8C6c70Ee` | Pass – Verified |
| Anvil (local PyEVM RPC) | `31337` | `D1`/`D2`/`D3` | `0x5FbDB…0aa3` / `0x5FC8d…5707` / `0x61017…D788` | Local dev |

> **Governance limitation.** Live deployments use an EOA owner (`0x950e0416b13153d542d07Bf7f9AB586B0e903465`, recorded as `owner_type = "eoa_demo_limit"`) instead of a Safe multisig. In `v1.1` (`T13`), on-chain `required_threshold` snapshotting, `created_roster_nonce` Sybil isolation, tie-safe `Disputed`, and permissionless non-finalized vote revocation protect all existing/open cases from retroactive owner manipulation; however, a compromised EOA owner still controls rosters/thresholds for *future* cases, so production deployments must use a Safe multisig + timelock. Live Sepolia auditor accounts hold `0 ETH`; Sepolia writes via the DApp use the MetaMask signer once funded from a faucet (read-only verification is live).

---

## 13. Repository Structure

```text
.
├── app/streamlit_app.py            # 4-page Streamlit DApp
├── signer/                         # Static ethers.js v6 + MetaMask signer (index.html, vendor/)
├── contracts/
│   ├── RiskAttestationRegistry.vy  # D1 – full storage
│   ├── variants/                   # D2_EventOnly.vy, D3_MerkleBatch.vy
│   └── artifacts/                  # Compiled ABI/bytecode JSON
├── src/
│   ├── data/                       # download, CBOR strip, clones (exact + MinHash), splits, audit, pipeline
│   ├── features/                   # disasm, bigram (F-BIGRAM), gstat (F-GSTAT), gsem (F-GSEM), pipeline
│   ├── models/                     # E0–E2 (run_phase2), baselines (XGB/RF/MLP), tuning (Optuna), E3–E4d + S1–S4 + E6, SHAP/XAI
│   ├── stats/                      # Nadeau–Bengio, Wilcoxon, Holm
│   ├── contracts/                  # compiler, Python reference model, Merkle, E5 benchmark
│   └── evidence/                   # canonical JSON, IPFS/Git storage, inference, chain client
├── configs/                        # Frozen Part 4 YAML scenario configs (T1-01.yaml .. T7-01.yaml)
├── scripts/                        # aggregate.py, make_figures.py, paper_style.py, reproduce_all.py, deploy/verify, run_all
├── tests/                          # data / features / models / stats / contracts / evidence / deliverables
├── splits/                         # 80 frozen CV split JSONs (incl. S_code_random)
├── models/baseline_v1/             # Frozen LightGBM baseline + model_card.json + feature_schema.json
├── data/manifest.json              # Pinned dataset sources (raw/processed data git-ignored)
├── results/
│   ├── raw/                        # Part 4c standardized raw CSVs (T1-01 .. T7-01, never edited by hand)
│   ├── processed/                  # Regenerable intermediate CSV summaries
│   ├── tables/                     # 16 paper-ready tables (.csv + LaTeX booktabs .tex)
│   ├── figures/                    # 8 paper-ready figures (vector .pdf + 300 dpi .png, Fig_<ScenarioID>_*)
│   ├── logs/                       # Environment metadata, dataset SHA-256 checksums, coverage & sanitized tx receipts
│   ├── RESULTS_MANIFEST.csv        # R1..R31 traceability index (ID -> file -> raw source -> command -> commit -> slide/paper)
│   ├── DEVIATIONS.md               # Milestone status (M1–M4) & 10 logged deviations from Week 4 plan
│   ├── CLAIM_EVIDENCE.md           # Part 4g Claim–Evidence matrix (C1–C5)
│   └── E0..E6, baselines/          # Primary fold-level and multi-family outputs
├── figures/                        # Supplementary diagnostic figures (CFG visuals, SHAP beeswarms)
├── evidence/                       # Canonical evidence JSON mirror + cid_index.json
├── reports/                        # Phase reports (audit, RQ1/2/3, final report, QA, demo script, traceability)
├── docs/                           # design_v2, threat_model, preregistration, contract_spec, security_review, evidence_schema_v1
├── final_report/                   # Week 5 Springer LNCS source/PDF, Week 5 slides (.pptx/.pdf), submission builder
├── paper/                          # Companion IEEEtran 2-column LaTeX source & main.pdf (10 pages)
├── demo/                           # 1080p walkthrough video + 10 screenshots
├── deployments.json                # Recorded deployments & verification status
├── Makefile · reproduce.sh · pyproject.toml · requirements.txt · LICENSE · CITATION.cff · .env.example
```

---

## 14. Installation & Quick Start

**Requirements & Pinned Versions:** Python **3.12.13**, `LightGBM 4.7.0`, `XGBoost 3.4.1`, `scikit-learn 1.9.1`, `Optuna 5.0.0`, `SHAP 0.54.1`, `Vyper 0.4.3`, `web3.py 8.0.0`, `eth-tester 0.14.0b1`, `hypothesis 6.170.15`, `pytest 9.2.0` (exact runtime environment recorded in [`results/logs/environment_and_machine.json`](results/logs/environment_and_machine.json)). Internet access is needed only for initial dataset download or live testnet RPC calls. Results were produced on Windows 11 (64-bit) with an Intel Core i5-12450H (12 threads) and 15.63 GB RAM.

### One-Command Regeneration of All Week 5 Tables & Figures (`results/raw/` → `results/tables/` & `results/figures/`)

```bash
# Linux / macOS / Git Bash (GNU Make or POSIX shell)
make results
# or:
bash reproduce.sh
```

```powershell
# Windows PowerShell (without GNU Make)
.\.venv\Scripts\python.exe scripts\reproduce_all.py
```

This single command regenerates all **17 CSV + LaTeX (`booktabs`) tables** in `results/tables/`, all **8 vector PDF + 300-dpi PNG figures** in `results/figures/`, and validates every `R1`–`R31` entry in [`results/RESULTS_MANIFEST.csv`](results/RESULTS_MANIFEST.csv).

```powershell
# 1. Create environment and install pinned dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
```

```bash
# Linux / macOS equivalent
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e . --no-deps
```

> `requirements.txt` contains a Windows-only gated `pywin32` line (used for report generation); it is skipped on other platforms.

```powershell
# 2. Clean-clone bootstrap: download public datasets, verify manifest SHA-256,
#    rebuild processed parquet, reproduce frozen E1, run contract + evidence tests
.\.venv\Scripts\python.exe -m scripts.run_all --mode clean-clone

# 3. Non-destructive verification of committed artifacts (E1 refit, E5 gas determinism, tests)
.\.venv\Scripts\python.exe -m scripts.run_all --mode verify

# 4. Launch the DApp (Streamlit :8501, signer :8502, local PyEVM RPC :8545)
.\.venv\Scripts\python.exe -m scripts.run_dapp --with-anvil-rpc
```

`make` shortcuts are available (`make help`): `install`, `verify`, `clean-clone-e1`, `test`, `dapp`, `phase1` … `phase8-trace`.

---

## 15. Reproducing Each Phase

| Phase | Deliverable | Command |
|---|---|---|
| 0 | Design freeze, threat model, pre-registration | [`docs/`](docs) |
| 1 | Data audit, CBOR strip, clone clusters, 80 splits | `python -m src.data.download` → `python -m src.data.pipeline --skip-rpc` |
| 2 | `E0`–`E2`, frozen `baseline_v1` | `python -m src.models.run_phase2` |
| 3 | `F-BIGRAM` / `F-GSTAT` / `F-GSEM` + cost table | `python -m src.features.pipeline` |
| 4 | `E3`–`E4d`, `S0`–`S4`, `E6`, stats | `python -m src.models.run_phase4_experiments` |
| 4 (Multi) | Multi-family baselines (`xgb`, `rf`, `mlp`) & figures | `python -m src.models.run_multi_baselines --configs E1_S0_random_5x5 E1 E4b E4c` → `python scripts/build_paper_figures.py --only multi_baseline shap_agreement` |
| 4 (XAI) | SHAP, CFG figures, error audit | `python -m src.models.phase4_xai` |
| 5 | Contracts + `T1`–`T13` + coverage | `python -m pytest tests/contracts --cov=src/contracts --cov-report=term-missing -v` |
| 5 | Deploy / verify | `python -m scripts.deploy_contracts --network <local-evm\|sepolia\|arbitrum-sepolia>` · `python -m scripts.verify_contracts --network arbitrum-sepolia --variants D1 D3` |
| 6 | Evidence + DApp E2E demo | `python -m scripts.run_phase6_e2e_demo` |
| 7 | `E5` (offline, deterministic) | `python -m scripts.run_phase7_e5 --skip-live` |
| 8 | Traceability matrix, report/slides builders | `python -m scripts.build_phase8_traceability` |
| All | Sequential full run | `python -m scripts.run_all --mode full [--run-live-e5]` |

(Prefix each with `.\.venv\Scripts\python.exe` on Windows, e.g. `.\.venv\Scripts\python.exe -m src.models.run_phase2`.)

> ⚠️ Full ML runs are long (the 25-fold, 30-trial Optuna experiments take hours; mean per-fold train time ranges from ~110 s to ~857 s depending on configuration). `run_phase7_e5` **without** `--skip-live` sends real testnet transactions and overwrites live E5 metrics; `--mode verify` is the safe, non-destructive option.

---

## 16. Configuration & Secrets

Copy [`.env.example`](.env.example) to `.env` (git-ignored) and fill in only what you need. Optional IPFS pinning variables (`IPFS_API_URL`, `PINATA_JWT`) are read by `src/evidence/storage.py` and are not part of the template:

| Variable group | Purpose |
|---|---|
| `ANVIL_*` | Local dev RPC and the **well-known public Foundry test keys** (`TEST KEY – ANVIL ONLY`) |
| `SEPOLIA_*` | RPC URL, deployer key, owner address/type, 3 auditor addresses, `ETHERSCAN_API_KEY` |
| `L2_*` | L2 network name (`arbitrum-sepolia` / Base Sepolia), RPC URL, deployer, owner, auditors |

> 🔐 **Never commit a real `.env` or any Sepolia/mainnet private key.** The DApp server never needs live keys; use the browser signer for any non-Anvil network.

---

## 17. Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -v                                   # full suite (138 tests)
.\.venv\Scripts\python.exe -m pytest tests/contracts -v                   # T1–T13, fuzz, Merkle, E5, deploy scripts
.\.venv\Scripts\python.exe -m pytest tests/evidence -v                    # canonical vectors, tamper, security, Anvil E2E
```

Coverage of the suite by area: data & clone splits (leak-free invariant), disassembler / bigram / GSTAT / GSEM, Phase 2 & 4 outputs, statistical routines, contracts, evidence vectors, and Phase 8 deliverables.

> **Windows note.** On machines with *Application Control* policies, importing native DLLs (e.g. `scikit-learn`/`shap`) or running `anvil.exe` can be blocked. The repo therefore ships a local **PyEVM JSON-RPC bridge** (`scripts/local_rpc_server.py`) in place of Anvil; `tests/evidence/test_integration_e2e.py` needs `shap` to import successfully.

---

## 18. Limitations & Negative Results

All of the following are reported *without* post-hoc changes to pre-registered thresholds:

1. **`F-GSEM` failed the MDE** (`E4c` +0.0075, `E4d vs E4b` +0.0017) despite plausible SHAP attributions and the `v1.1` multi-component McCabe fix ($M_C = |E_C|-|V_C|+2P$); static CFG recovery is limited by indirect jumps.
2. **`D1` fails the 250k-gas ceiling** (`484,818` in `v1.1`); `D2` also fails (`352,063`). Only `D3` batching meets the budget (`4,148.10` gas/case at `N = 100`). Under the measured Sepolia gas costs, `D3` needs `N ≥ 155`.
3. **`S3` temporal holdout infeasible** (`block_number` missing, no BigQuery access).
4. **`E6` downgraded to a sanity check** (Risk R6; only 10 non-overlapping Ponzi contracts, wide CI).
5. **Label & clone noise:** 10 exact-clone and 24 near-clone groups contain conflicting labels, directly causing FP/FN.
6. **Selection bias (R2)** from the 8k-table filtering; labels derive from the X-SPIDE corpus.
7. **Governance & infra:** EOA owner on testnets (`eoa_demo_limit`, scoped to *future* cases after `v1.1` `T13` open-case isolation); Anvil replaced by PyEVM bridge on the dev machine; Arbitrum Sepolia has no L1 fee data; no Slither run; IPFS evidence may be unpinned locally.
8. **Scope:** testnet-only; the project does not publish accusations against live mainnet contracts.

**Future work:** Safe 2-of-3 multisig owner and `D3`-based anchoring on Arbitrum One; symbolic/abstract-interpretation CFG lifting (Gigahorse/Vandal-style) and post-2024 timestamped corpora for `S3`; redundant pinning (Pinata/Web3.Storage) and EIP-712 off-chain quorum signature aggregation.

---

## 19. Documentation Index

| Topic | Document |
|---|---|
| Unified design (RQs, architecture, experiment matrix) | [docs/design_v2.md](docs/design_v2.md) |
| Threat model & "Why Blockchain?" | [docs/threat_model.md](docs/threat_model.md) |
| Pre-registered protocol & acceptance criteria | [docs/preregistration.md](docs/preregistration.md) |
| Phase 1 data audit | [reports/data_audit.md](reports/data_audit.md) · [JSON](reports/data_audit_summary.json) |
| Phase 2 RQ1 reproduction | [reports/rq1_reproduction.md](reports/rq1_reproduction.md) |
| Phase 3 extraction cost | [results/feature_extraction_cost.csv](results/feature_extraction_cost.csv) |
| Phase 4 RQ2 results & XAI | [reports/rq2_results.md](reports/rq2_results.md) |
| Phase 5 contract spec / security / coverage | [docs/contract_spec.md](docs/contract_spec.md) · [docs/security_review.md](docs/security_review.md) · [reports/contract_coverage.md](reports/contract_coverage.md) |
| Phase 6 evidence schema | [docs/evidence_schema_v1.md](docs/evidence_schema_v1.md) · [tests/evidence/vectors.json](tests/evidence/vectors.json) |
| Phase 7 RQ3 on-chain report | [reports/rq3_onchain.md](reports/rq3_onchain.md) |
| Phase 8 final synthesis | [reports/final_report.md](reports/final_report.md) · [paper/main.pdf](paper/main.pdf) · [traceability](reports/traceability_matrix.md) · [defense Q&A](reports/defense_qa.md) · [demo script](reports/demo_script.md) |
| Frozen baseline model card | [models/baseline_v1/model_card.json](models/baseline_v1/model_card.json) |

**Project status:** all phases (0–8 + `v1.1` hardening + post-hoc multi-family audit) are complete; every headline claim is mapped to a script/output in the 44-row [traceability matrix](results/traceability_matrix.csv).

---

## 20. Team

**Group 4 – DICTATOR** · IS355 – Blockchain Technology · Faculty of Information Systems, UIT – VNU-HCM

| Member | Student ID | Role | Main contributions |
|---|---|---|---|
| Phạm Vũ Gia Minh | 23520948 | Leader | Project lead; ML pipeline, `5 × 5` nested Optuna CV, 4-family baseline audit, Nadeau–Bengio & Holm-8 statistical tests, Springer LNCS report & Part 4 results package |
| Vũ Thế Vinh | 23521801 | Member | 7,446-contract corpus & RPC audit, CBOR stripping, exact & MinHash LSH clone clustering (`splits/`), `F-GSTAT` & `F-GSEM` CFG feature extraction |
| Hoàng Phan Anh Sơn | 23521354 | Member | Vyper `0.4.3` smart contracts (`D1`/`D2`/`D3`), `v1.1` `T13` quorum hardening, `T1`–`T13` functional & Hypothesis fuzz suite, Sepolia & Arbitrum Sepolia `E5` benchmarks |
| Nguyễn Thiện Nhân | 23521084 | Member | Canonical JSON v1.0 schema, multi-seed OOF TreeSHAP & cross-family agreement pipeline, `E0` X-SPIDE reproduction, PonziGuard `E6` screen & `RESULTS_MANIFEST.csv` |
| Võ Minh Quân | 23521274 | Member | Client-side `ethers.js v6` + MetaMask EIP-1559 signer (`signer/`), 4-page Streamlit verifier DApp, `T6` end-to-end verification (`xspide_00439`), 24-case error & threat audit |

Repository: <https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G> (tag & release `v1.0-report`). Released under the [MIT License](LICENSE); machine-readable metadata in [`CITATION.cff`](CITATION.cff).

---

## 21. Citation & References

```bibtex
@misc{xspideg2026,
  title  = {X-SPIDE-G: Clone-Leakage-Free Smart Ponzi Detection and Auditable On-Chain Risk Attestation},
  author = {Pham, Vu Gia Minh and Vu, The Vinh and Hoang, Phan Anh Son and Nguyen, Thien Nhan and Vo, Minh Quan},
  year   = {2026},
  note   = {IS355 Blockchain Technology, UIT -- VNU-HCM. Release v1.0-report},
  url    = {https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G}
}
```

Key references (full list in [reports/final_report.md](reports/final_report.md) and [paper/references.bib](paper/references.bib)):

1. L. Pennella, F. Pinelli, L. Galletta, "X-SPIDE: An eXplainable ML Pipeline for Detecting Smart Ponzi Contracts in Ethereum," *IEEE Access*, vol. 13, 2025. doi:10.1109/ACCESS.2025.3569565 — [code & dataset](https://github.com/LucaPennella/x-spide-smart-ponzi-detection)
2. R. Liang et al., "Towards Effective Detection of Ponzi Schemes on Ethereum with Contract Runtime Behavior Graph," *ACM TOSEM*, 34(4), 2025. doi:10.1145/3707458
3. R. Liang et al., "PonziGuard," *ICSE*, 2024. doi:10.1145/3597503.3623318
4. G. C. Akor et al., "ProvAuditChain: A Gas-Efficient On-Chain Provenance Framework for AI-Driven Smart Contract Audits," *ICTC*, 2025.
5. W. Chen et al., "Detecting Ponzi Schemes on Ethereum: Towards Healthier Blockchain Technology," *WWW*, 2018. doi:10.1145/3178876.3186046
6. M. Bartoletti et al., "Dissecting Ponzi schemes on Ethereum," *FGCS*, 102, 2020.
7. S. Fan et al., "Expose Your Mask: Smart Ponzi Schemes Detection on Blockchain," *IJCNN*, 2020.
8. W. Chen et al., "SADPonzi," *Proc. ACM Meas. Anal. Comput. Syst.*, 5(2), 2021.

---


## Week 5 submission and evidence boundaries

The consistency-corrected release `v1.0.3-report` contains `4_DICTATOR_IS355_Week5.zip` (15-page LNCS PDF, LaTeX source ZIP, slides, and the Week 4 report). The editable paper source is under `final_report/IS355_Week5_Report_LNCS_Template/`. Build the PDF with `python scripts/build_week5_submission.py` after installing pdfLaTeX/BibTeX. The generated `release-info.tex` pins the source commit. PDF/PPTX release assets are generated from the tagged source, so the source commit does not self-reference its own hash.

Use `python scripts/reproduce_all.py` (or `make results`) to regenerate the 17 tables and 8 figures. `python scripts/prepare_week5_release.py` mirrors canonical results into the portable kit and the paper. `python final_report/update_week5_slides.py --commit <source-hash> --fuzz-complete` updates the preserved editable source deck. The prebuilt slides PDF is distributed with the release.

Read `results/DEVIATIONS.md` for the five original Week 4 hypotheses, incomplete manual E2E counts and follow-up schedule. Five local timing diagnostics (`R31`) are separate from registered manual Sepolia flows; local client elapsed time is never labelled blockchain latency. The full contract/evidence test re-run is preserved in `results/raw/T3_T4_tests.xml`. No additional live wallet signatures are claimed.

Citation checks and corrections: [Week 5 citation audit](reports/week5_citation_audit.md). The original `v1.0-report` tag remains unchanged.

Presentation cleanup: visible commit hashes and internal file locators were removed from the LNCS paper and slides at the group's request. Detailed provenance remains in the repository and submission manifest.

Consistency verification: `python scripts/verify_week5_consistency.py` checks the report/deck labels, raw repetition counts, figure sources, manifest references and submission hashes.
