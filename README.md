# X-SPIDE-G: Clone-Aware Evaluation of Smart Ponzi Detection and On-Chain Risk Attestation

**IS355 (Blockchain Technology) · Group 4 – DICTATOR · Faculty of Information Systems, University of Information Technology (UIT), VNU-HCM**  
**Version:** `2.0.1` (`v2.0.1-final`) · **License:** MIT

---

## 1. Research Overview & Motivation

Machine learning detectors for Ethereum smart Ponzi schemes routinely report strong accuracy under random train–test splits over EVM opcode frequencies and account metadata. However, three structural weaknesses limit real-world auditability:

1. **Clone leakage in evaluation:** Bytecode duplication and near-cloning are widespread on Ethereum. Random splits can place near-identical contracts across both training and test folds, inflating perceived generalization.
2. **Loss of instruction order and control flow:** Unigram opcode frequency vectors discard instruction sequencing, call-loop coupling, and revert guard patterns.
3. **Off-chain record mutability:** Conventional explainable ML pipelines store risk scores and explanations off-chain, allowing operators to alter post-review outputs without cryptographic accountability.

**X-SPIDE-G** addresses these challenges across two complementary contributions separated by an explicit trust boundary:

- **I1 — Clone-Aware Evaluation & Structural Bytecode Representations:** Audits the `7,446`-contract X-SPIDE corpus, strips Solidity CBOR metadata trailers, recovers `100.0%` of deployment block numbers, compares random, exact-clone, MinHash near-clone ($J \ge 0.90$), and temporal holdout protocols, and benchmarks linear-time opcode bigrams (`F-BIGRAM`), transition-graph statistics (`F-GSTAT`), and static basic-block control-flow graph descriptors (`F-GSEM`).
- **I2 — Client-Signed Multi-Auditor On-Chain Attestation:** Serializes risk scores, decision thresholds, and $\text{top-}K$ TreeSHAP drivers into Canonical JSON v1.0 ($`h_{\text{ev}} = \text{keccak256}(\mathcal{J})`$) and anchors them via browser-signed EIP-1559 transactions (MetaMask + `ethers.js v6`, zero server private keys) to Vyper `0.4.3` $k\text{-of-}n$ quorum registries (`D1` full storage, `D2` event-minimized, `D3` verdict-homogeneous Merkle batching).

> **Trust Boundary:** Off-chain ML models and TreeSHAP attributions provide probabilistic decision support only. On-chain registries verify commitment integrity, replay protection, and authorized $k\text{-of-}n$ auditor agreement—not off-chain prediction accuracy or ground-truth label validity.

---

## 2. Research Questions & Pre-Registered Verdicts

All hypotheses, Minimum Detectable Effect thresholds ($\Delta\text{PR-AUC} \ge 0.0200$), Holm–Bonferroni correction families ($m = 8$), and on-chain gas/latency acceptance criteria were frozen prior to running experiments:

- **RQ1:** How do random and clone-grouped protocols compare on reproduced X-SPIDE benchmarks?
- **RQ2:** Do opcode bigrams, transition-graph statistics, and control-flow graph (CFG) loop semantics significantly improve clone-aware detection, and what are their runtime and attribution properties?
- **RQ3:** Can $k\text{-of-}n$ Vyper quorum registries enforce tamper-evident invariants while amortizing attestation gas below `10,000` gas per contract?

| Hypothesis | Verdict | Pre-Registered Gate & Empirical Summary |
|---|---|---|
| **RQ1** | **Inconclusive** | Clean 47-feature `E0` (`F1 = 0.8340`, `ROC-AUC = 0.9772`) trails published `0.8670` by `-0.0330` (exceeding `-0.03` rejection bound). A diagnostic control (`F1 = 0.8669`, `ROC-AUC = 0.9773`, $\Delta\text{F1} = -0.0001$) isolates the gap to a `72/76` opcode column-name swap in X-SPIDE's public feature-selection notebook, while clean 99-feature `E0` (`F1 = 0.8589 ± 0.0113`) passes `0.02` tolerance. Under matched `5×5` nested tuning (`E1-S0` $\to$ `E1`), random PR-AUC exceeds MinHash `group_near` by `+0.0484` (`95%` CI `[0.0180, 0.0787]`; replicated across LightGBM, XGBoost, Random Forest, and Tabular MLP). |
| **RQ2a** | **Supported** | Fold-fitted top-200 opcode bigrams (`E4b`: `PR-AUC = 0.8995 ± 0.0212`) gain `+0.0227` over `E1` (`95%` NB CI `[+0.0096, +0.0358]`, $p_{\text{Holm,NB}} = 0.0093$, `25/25` folds won; confirmed across all four model families). Adding 15-d static CFG `F-GSEM` (`E4c`: `+0.0075`, $p_{\text{Holm,NB}} = 0.6036$) or `F-GSTAT` (`E4`: `+0.0037`, $p_{\text{Holm,NB}} = 0.74$) yields no statistically significant gain. |
| **RQ2b** | **Inconclusive** | `call_block_ratio` and `n_loops_with_call` lead `F-GSEM` TreeSHAP across `5/5` seeds ($\rho = 0.9885$), but best global rank is `5–8` (`mean = 6.2`), failing the Top-5 acceptance gate without triggering Top-10 or parse-failure rejection (`0` parse errors). `S3` 80/20 temporal holdout (`cutoff_block = 5,025,677`, $n_{\text{test}} = 1,490$, `29.73%` base rate) yields `E1 = 0.8451` and `E4c = 0.8646` (`near-isolated`: `0.8334` / `0.8536`); `E6` PonziGuard remains sanity-only (`10` unique Ponzis, `PR-AUC = 0.6169`). |
| **RQ3a** | **Supported** | Vyper `0.4.3` registries `D1`–`D3` pass `61/61` automated tests (`46` contract, `9` evidence/E2E, `6` deliverable), `58/58` explicit `assert` guards, `27/27` quorum states ($k = 2/3$), `250` Hypothesis fuzz traces (`0` counterexamples), and live Sepolia `T1`/`T6`/`T8`/`T13` execution proofs. |
| **RQ3b** | **Rejected** | `D1` finalized cases consume `484,818` Cancun gas (`> 250k` ceiling). `D3` (`N = 100`) achieves `4,148.10` gas/case on Cancun and Arbitrum Sepolia (`-99.14%`, PASS `<= 10k`) but consumes `15,474.70` gas/case on live Sepolia (`> 10k` FAIL; fork attribution unverified). `D1.attest` inclusion median is `10.560 s` (`1.00` block) on Sepolia and `1.212 s` on Arbitrum Sepolia ($n = 30$ per network); manual MetaMask UI testing is `1/5` and `D3` batch-wait/full-pipeline latency is unmeasured. |

---

## 3. Methodology & System Architecture

```mermaid
flowchart LR
  subgraph OFF["Off-Chain Analysis Domain (Steps 1-5: Untrusted Decision Support)"]
    direction LR
    S1["1. Corpus Audit (7,446 Bytecodes, cbor2 Trim)"]
    S2["2. Clone Grouping [I1] (Exact & MinHash k=5, J >= 0.90)"]
    S3["3. Feature Engine [I1] (Bigram, GSTAT, 15 CFG)"]
    S4["4. ML + XAI [I1] (5x5 Nested CV + TreeSHAP)"]
    S5["5. Evidence [I2] (Canonical JSON v1.0, h_ev, case_id)"]
    S1 --> S2 --> S3 --> S4 --> S5
  end

  subgraph ON["Trust & Key Boundary / On-Chain Vyper 0.4.3 Domain (Step 6)"]
    direction LR
    SIGN["Client Signer [I2] (MetaMask + ethers v6, Zero Server Keys)"]
    D12["6a. D1 / D2 Registry (k-of-n Quorum, Threshold & Nonce)"]
    D3["6b. D3 Merkle Batch [I2] (N Leaves -> Root R, Sorted keccak256)"]
    CHAIN["Public Verifier (Sepolia & Arbitrum Sepolia)"]
    SIGN -->|"EIP-1559"| D12 --> D3 -->|"verify"| CHAIN
  end

  S5 --> SIGN
```

### Corpus Audit & Clone-Aware Splitting (`I1`)
- **Dataset & Selection Audit:** Audited `7,446` Ethereum contracts (`880` Ponzi, `6,566` non-Ponzi, `11.82%` prevalence, `0` label conflicts) across `23` account and `76` opcode features (`99` base features), with `100.0%` live RPC bytecode availability across all `880` Ponzi and `880` sampled non-Ponzi addresses. Comparing against the raw `7,962`-row archive confirms selection bias on `516` excluded records (`54` Ponzi, `462` non-Ponzi), including higher `tx_out`, shorter median lifetime (`2` vs. `15` days), and `308` empty `0x` bytecodes.
- **CBOR Trimming & Block Recovery:** Solidity CBOR metadata trailers were validated with `cbor2` and stripped from `6,417` bytecodes (`1,029` unchanged). Creation `block_number` was recovered for `7,446/7,446` (`100.0%`) contracts (`100/100` Mainnet RPC cross-check match; blocks `49,880`–`10,311,201`).
- **Grouping & Temporal Holdout:** On CBOR-stripped code, exact hashing (`group_exact`) forms `6,145` clusters (`5,696` singletons, max size `91`, `10` mixed-label, `25.57%` Ponzi grouped). Near-clone grouping (`group_near`) indexes 5-gram normalized opcode shingles with 128-permutation MinHash LSH and verifies exact Jaccard $\ge 0.90$, forming `4,711` clusters (`3,825` singletons, max size `99`, `24` mixed-label) that unite `520/880` (`59.09%`) Ponzi and `3,101/6,566` (`47.23%`) non-Ponzi contracts. Across `80` frozen CV splits (`25` each for `group_near`, `group_exact`, `random`, plus `5` random `E0` splits) and the `S3` 80/20 temporal holdout (`cutoff_block = 5,025,677`; $n_{\text{train}} = 5,956$ with `437` Ponzi [`7.34%`]; $n_{\text{test}} = 1,490$ with `443` Ponzi [`29.73%`]), chronological drift can be evaluated directly alongside clone leakage.

### Structural Features & Statistical Modeling (`I1`)
- **Push-Aware Cancun Disassembler:** Supports `PUSH0`, handles truncated pushes, and normalizes `PUSH1–32`, `DUP`, `SWAP`, and `LOG` families across all `7,446` contracts with `0` parse errors (`13.885 ms` median / `50.839 ms` p95 full extraction; `5.59 ms` median CFG extraction).
- **Three Feature Families:**
  - `F-BIGRAM` (`200` dims): Top-200 consecutive opcode-pair frequencies selected strictly inside each training fold.
  - `F-GSTAT` (`16` dims): Opcode transition-graph descriptors covering degree, density, self-loops, entropy, and length-normalized statistics.
  - `F-GSEM` (`15` dims): Static basic-block CFG descriptors covering call/storage loops (via Tarjan SCCs), jump ambiguity, call reachability, opcode PageRank, `SELFDESTRUCT`, multi-component McCabe complexity ($M_C = |E_C| - |V_C| + 2P$), and unresolved-jump ratio ($r_{\text{unres}} = J_{\text{unres}} / J_{\text{total}}$).
- **Nested CV & Inference:** Primary models train LightGBM inside `5×5` `StratifiedGroupKFold` (seeds `42–46`), with `30` Optuna TPE trials maximizing PR-AUC on 3-fold inner CV and decision threshold $\tau^*$ chosen on inner OOF F1. Post-hoc comparators mirror this protocol on XGBoost (`hist`), Random Forest, and Tabular MLP. Paired feature differences on identical splits use the Nadeau–Bengio corrected $t$-test ($\rho = 0.25$) with Holm–Bonferroni adjustment ($m = 8$).

### On-Chain Governance & Evidence Binding (`I2`)
- **Canonical Evidence & Replay Protection:** Risk score $p$, threshold $\tau^*$, and $\text{top-}K$ TreeSHAP drivers serialize into Canonical JSON v1.0 $\mathcal{J}$ (`15` sorted keys, lowercase addresses, 6-decimal strings) hashed as $h_{\text{ev}} = \text{keccak256}(\mathcal{J})$. Case IDs bind network and model identity via $`\text{case\_id} = \text{keccak256}(\text{abi\_encode}(\text{chain\_id}, \text{subject}, h_{\text{model}}, \text{run\_id}))`$, signed client-side via MetaMask and `ethers.js v6` (zero server private keys).
- **Vyper `0.4.3` Registries (`D1`–`D3`):** Compiled with `optimize='gas'`. Owner governance is strictly separated from auditor voting; `T13` snapshots threshold $k$ and roster nonce at case creation, rejects post-creation Sybil voters, handles ties symmetrically, and allows active auditors to revise votes (`T5`). `D1` stores full 12-field cases and votes; `D2` stores compact hashes/counters with event metadata; `D3` commits verdict-homogeneous Merkle batch roots with $O(\log_2 N)$ sorted-pair `keccak256` inclusion proofs.

---

## 4. Key Empirical Findings

### 4.1 Clone Leakage, Baseline Reproduction & Temporal Drift (`RQ1`)

| Experiment | Split Protocol | Features | PR-AUC [95% CI] | F1 | ROC-AUC | R@P0.9 |
|---|---|---:|---|---|---|---|
| Published X-SPIDE | 85/15 random | 47 | — | `0.8670` | `0.9770` | — |
| `E0` (clean 47 unbal.) | 85/15 random | 47 | `0.9173` | `0.8340` | `0.9772` | `0.8030` |
| `E0` (notebook bug ctrl) | 85/15 random | 47 | `0.9259` | `0.8669` | `0.9773` | `0.8258` |
| `E0` (clean 99, 5-fold) | Random 5-fold | 99 | `0.9149 ± 0.0111` | `0.8589 ± 0.0113` | `0.9768 ± 0.0075` | `0.8273` |
| `E1-S0` (random ctrl) | `random` 5×5 | 99 | `0.9251 ± 0.0110` `[0.921, 0.930]` | `0.8679 ± 0.0149` | `0.9785` | `0.8393` |
| `E1-Exact` | `group_exact` 5×5 | 99 | `0.9051 ± 0.0197` `[0.897, 0.913]` | `0.8379 ± 0.0243` | `0.9730` | `0.7895` |
| `E1` (grouped baseline) | `group_near` 5×5 | 99 | `0.8767 ± 0.0254` `[0.866, 0.887]` | `0.8118 ± 0.0275` | `0.9631` | `0.7141` |
| `S3-E1` (temporal) | `S3` 80/20 holdout | 99 | `0.8451` `[0.817, 0.875]` | `0.5723` | `0.9222` | `0.5418` |

- **Cross-Family Leakage:** Across all four model families (`n = 25` folds each), random PR-AUC exceeds MinHash `group_near` PR-AUC by `0.0436–0.0559` (LightGBM `-0.0484`, XGBoost `-0.049`, Random Forest `-0.056`, Tabular MLP `-0.044`).
- **Temporal Prevalence Shift (`S3`):** Chronological sampling shifts Ponzi prevalence from `7.34%` (train) to `29.73%` (test), making train-fitted thresholds conservative (precision `0.920–0.942`, recall `0.307–0.415`). On `S3`, PR-AUC reaches `0.8451` (`E1`), `0.8646` (`E4c`), and `0.8655` (`E4b`), or `0.8334` / `0.8536` / `0.8569` on `near-isolated` test contracts (`n = 1,248` excluding `242` cross-time near-clones).

### 4.2 Structural Representations, Explainability & Error Analysis (`RQ2`)

| Experiment | Features ($d$) | PR-AUC (`group_near`) | $\Delta\text{PR-AUC}$ vs. `E1` [95% NB CI] | F1 | R@P0.9 | $p_{\text{Holm,NB}}$ (Wins) |
|---|---|---:|---|---:|---:|---|
| `E1` | 99 base (`99`) | `0.8767 ± 0.0254` | ref. | `0.812 ± 0.028` | `0.714` | ref. |
| `E2` | RFECV (`71.4`) | `0.8768 ± 0.0237` | `+0.0000` `[-0.007, +0.007]` | `0.809 ± 0.026` | `0.715` | `1.00` (`12/25`) |
| `E3` | `GSTAT` (`16`) | `0.6000 ± 0.0629` | `-0.2767` `[-0.339, -0.214]` | `0.536 ± 0.070` | `0.271` | aux. (`0/25`) |
| `E3b` | `BIGRAM` (`200`) | `0.9013 ± 0.0191` | `+0.0246` `[+0.006, +0.043]` | `0.825 ± 0.024` | `0.752` | aux. (`23/25`) |
| `E3c` | `GSEM` (`15`) | `0.7832 ± 0.0421` | `-0.0935` `[-0.123, -0.064]` | `0.705 ± 0.040` | `0.508` | aux. (`0/25`) |
| `E4` | 99 + `GSTAT` (`115`) | `0.8805 ± 0.0242` | `+0.0037` `[-0.003, +0.010]` | `0.814 ± 0.024` | `0.724` | `0.74` (`18/25`) |
| **`E4b`** | **99 + `BIGRAM` (`299`)** | **`0.8995 ± 0.0212`** | **`+0.0227` `[+0.010, +0.036]`** | **`0.826 ± 0.027`** | **`0.755`** | **`0.0093` (`25/25`)** |
| `E4c` | 99 + `GSEM` (`114`) | `0.8842 ± 0.0237` | `+0.0075` `[-0.003, +0.018]` | `0.814 ± 0.030` | `0.737` | `0.60` (`20/25`) |
| `E4d` | 99 + `BIGRAM` + `GSEM` | `0.9011 ± 0.0191` | `+0.0244` `[+0.009, +0.040]` | `0.827 ± 0.024` | `0.768` | aux. (`25/25`) |

- **Cross-Family Gains & Sensitivity:** `F-BIGRAM` (`E4b`) wins over `E1` in every model family (`+0.0227` LightGBM, `+0.024` XGBoost, `+0.026` Random Forest, `+0.033` Tabular MLP; LightGBM runtime rises from `167.6 s` to `856.5 s`), whereas `F-GSEM` CIs include zero in every family. Sensitivity checks for CBOR stripping (`S2`, $|\Delta| \le 0.0032$, $p_{\text{NB}} \ge 0.536$) and raw vs. normalized opcodes (`S4`, $|\Delta| \le 0.0025$, $p_{\text{NB}} \ge 0.591$) are negligible.
- **Explainability & External Sanity Screen (`E6`):** Across 5-seed OOF TreeSHAP (`E4c`, $n = 7,446$), `call_block_ratio` (`0.3259 ± 0.0313`), `n_loops_with_call` (`0.2411 ± 0.0313`), and `unresolved_jump_ratio` (`0.1731 ± 0.0136`) top `F-GSEM` on `5/5` seeds ($\rho = 0.9885$ across all 114 features; global rank `5–8`, mean `6.2`), while `DUP|REVERT`, `JUMPI|INVALID`, and `DUP|CALL` lead `E4b`. On filtered external PonziGuard binaries (`E6`, $n = 107$: `10` unique Ponzi, `97` non-Ponzi), the code-only model achieves `0.6169` PR-AUC (`[0.3497, 0.8784]`), `0.7804` ROC-AUC, and `0.5882` F1.
- **24-Case Error Audit (Seed 42):** Across `TP = 678`, `FP = 99`, `TN = 6,467`, `FN = 202`, detailed inspection identifies benign payout loops (`3/12` FPs), transaction mimics (`6/12` FPs), fragmented dispatchers (`1/12` FPs), pull-based Ponzis without recovered CFG loops (`9/12` FNs), and `13/99` FPs + `38/202` FNs inside mixed-label clone groups.

### 4.3 On-Chain Security, Gas Amortization & Live Testnet Latency (`RQ3`)

| Variant | On-Chain Guarantee | Cancun Gas/Case ($k=2$) | Sepolia Gas/Case ($k=2$) | Arb. Sepolia Gas/Case | Mainnet USD (`0.9711` / `20 gwei`) | Recorded Latency ($n=30$) |
|---|---|---:|---:|---:|---|---|
| `D1` (`RiskAttestationRegistry`) | Full 12-field case, votes, $k$/nonce | `484,818` | `1,881,226` | `484,830` | `$0.80` / `$16.52` | `attest`: `10.560 s` Sepolia (`1.00` blk); `1.212 s` Arb. Sepolia |
| `D2` (`D2_EventOnly`) | Compact hash, counters, $k$/nonce + logs | `352,063` (`-27.38%`) | `1,220,763` | — | `$0.58` / `$12.00` | Unmeasured |
| `D3` (`D3_MerkleBatch`, $N=100$) | Homogeneous batch root + quorum | `4,148.10` (`-99.14%`) | `15,474.70` | `4,148.10` | `$0.007` / `$0.14` | Unmeasured (batch wait & pipeline) |
| `D3` (`D3_MerkleBatch`, $N=1000$) | Homogeneous batch root + quorum | `414.82` (`-99.91%`) | — | — | `$0.0007` / `$0.014` | Unmeasured |

- **Security & Invariant Verification:** `61/61` automated tests pass (`46` contract, `9` evidence/E2E, `6` deliverable; `0` failed/skipped), covering `58/58` explicit `assert` guards (`D1`: 20, `D2`: 20, `D3`: 18), `27/27` quorum combinations ($k = 2/3$), `250` Hypothesis fuzz traces (`0` counterexamples), `0/10` forged Merkle proofs accepted, 1-byte tamper detection (`verify_evidence == False`), and live Sepolia `T1`/`T6` non-auditor reverts (`5/5`) plus `T13` post-creation Sybil rejection (`25,371` gas).
- **Inclusion Verification & Latency:** On-chain `verify_inclusion` consumes `36,993–42,110` Cancun gas across $N = 1\text{–}1000$ (`40,551` at $N = 100$; `eth_call` queries incur no transaction fee). Across `n = 30` sequential `D1.attest` transactions per network (`15` cold + `15` warm, 1 confirmation), median inclusion is `10.560 s` (`p95 = 11.700 s`, `1.00` block) on Sepolia and `1.212 s` (`p95 = 1.756 s`, `4.00` L2 blocks) on Arbitrum Sepolia.

---

## 5. Scope Boundaries & Limitations

- **Off-Chain Ground Truth vs. On-Chain Provenance:** On-chain commitments verify recorded evidence integrity and quorum authorization, not prediction correctness or ground-truth label accuracy. Residual risks include $\ge k$ auditor key collusion, single-EOA owner disruption (`eoa_demo_limit`), RPC trust, and off-chain evidence loss.
- **Approximate LSH & Causal Interpretation:** MinHash LSH retrieves candidate pairs before exact Jaccard verification without measuring missed-pair recall or residual similarity; sequential score changes across different fold partitions do not isolate causal leakage effects.
- **Temporal & External Scope:** `S3` is a single chronological 80/20 split (`29.73%` test base rate, `242` cross-time near-clones) rather than rolling-origin CV; `E6` contains only `10` unique unseen Ponzis (sanity-only).
- **On-Chain Measurement Boundaries:** Live Sepolia gas (`3.47×–3.88×` Cancun; requiring $N \ge 155$ for `<= 10k` gas/case) has unverified fork attribution; `D3` requires verdict-homogeneous batches; latency measurements cover 1-block `D1.attest` inclusion rather than L1 finality or `D3` batch-wait/full-pipeline time; and manual MetaMask UI validation stands at `1/5` planned flows.

---

## 6. Authors & Citation

**Group 4 – DICTATOR** · Faculty of Information Systems, University of Information Technology (UIT), VNU-HCM:
- **Pham Vu Gia Minh** (`23520948@gm.uit.edu.vn`) — Team Leader; research design, literature review & pre-registration, corpus audit, creation-block recovery, CBOR stripping & MinHash LSH clone-aware/temporal splitting, `RQ1`–`RQ2` ML & statistical evaluation (`E0`–`E6`, multi-family baselines, `S3` temporal holdout, Nadeau–Bengio/Holm–Bonferroni testing), OOF TreeSHAP & error analysis, LNCS manuscript, technical report & reproducibility verification
- **Vu The Vinh** (`23521801@gm.uit.edu.vn`) — Co-Researcher; EVM bytecode disassembly & structural feature engineering (`F-BIGRAM`, `F-GSTAT`, `F-GSEM` CFG descriptors), Canonical JSON v1.0 evidence commitment schema, Vyper `0.4.3` $k\text{-of-}n$ quorum registries (`D1`–`D3`), client-signed EIP-1559 integration, threat model, `T1`–`T13` security/fuzz verification & `E5` gas/latency benchmarking (`RQ3`)

```bibtex
@software{pham2026xspideg,
  author       = {Pham, Vu Gia Minh and Vu, The Vinh},
  title        = {{X-SPIDE-G}: Clone-Aware Evaluation of Smart Ponzi Detection and On-Chain Risk Attestation},
  year         = {2026},
  version      = {2.0.1},
  url          = {https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G},
  license      = {MIT}
}
```

Released under the **MIT License**.
