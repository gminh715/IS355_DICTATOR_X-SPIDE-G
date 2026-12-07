# X-SPIDE-G 1.0 system architecture

X-SPIDE-G combines bytecode classification, reproducible evaluation and verifiable risk attestation. The [research report](../reports/final_report.md) gives findings and references; the [evaluation protocol](../research/preregistration.md) defines acceptance criteria.

## Data and evaluation

The X-SPIDE corpus has **7,446 contracts**: 880 Ponzi and 6,566 non-Ponzi. `data/manifest.json` records acquisition sources and hashes. The audit distinguishes snapshot bytecode from latest-state RPC queries; the dataset already has complete non-empty deployed bytecode coverage.

CBOR stripping precedes exact hashing and approximate near-clone retrieval. Near grouping uses opcode 5-grams, 128 MinHash permutations, Jaccard threshold **0.90** and connected components. Exact Jaccard checks apply to retrieved candidates. Group-ID separation does not establish exhaustive near-clone retrieval or an isolated causal leakage effect.

The repository contains 80 frozen splits: 25 near-grouped, 25 exact-grouped, 25 random and five E0 splits. Main evaluation uses five seeds × five outer folds, nested Optuna tuning and in-fold threshold selection. Random/exact/near protocols use the same corpus with different folds and fitted training contexts. Temporal S3 is unexecuted because creation-block coverage is 0/7,446. PonziGuard E6 retains 10 Ponzi and 97 non-Ponzi after overlap filtering and is a sanity screen.

## Feature and model pipeline

```text
Snapshot bytecode and account features
  -> CBOR stripping and frozen clone-aware splits
  -> opcode unigrams / in-fold bigrams / transition statistics / static CFG
  -> nested cross-validation, corrected statistics and OOF TreeSHAP
  -> frozen model and canonical risk evidence
```

- `F-BIGRAM`: top-200 consecutive opcode pairs selected within training folds.
- `F-GSTAT`: normalized opcode-transition graph descriptors.
- `F-GSEM`: basic-block CFG, SCC/loop and call-related descriptors, including multi-component McCabe complexity `M_C = E - V + 2P`.
- Preprocessing, tuning and decision thresholds fit within training data. Nadeau–Bengio correction and Holm–Bonferroni implement the registered decision rule; Wilcoxon is a companion analysis.

`models/baseline_v1/` supplies the frozen demo model. Model identity hashes model bytes and the feature schema. The folder name identifies an artifact, while the repository release is `1.0`.

## Application and evidence

```text
React/Vite UI <-> Starlette API
  -> bytecode features and frozen-model score
  -> canonical JSON and evidence/model hashes
  -> browser MetaMask signatures
  -> D1/D2 case attestation or D3 Merkle-batch attestation
  -> content, state and inclusion verification
```

The API is in `src/firewall_api/`; the UI is in `web/src/`. The launcher serves the production SPA and `/api/*` at `127.0.0.1:8000`. Local Anvil/PyEVM conveniences require chain 31337. Testnet auditor signing uses the browser wallet.

[Canonical JSON](evidence_schema.md) uses sorted UTF-8 keys, lowercase addresses, fixed six-decimal strings and explicit schema version `1.0`. `case_id` binds chain, subject, model and run identifiers with ABI encoding. Evidence hashes commit to canonical bytes. CID generation and confirmed remote pinning are separate statuses; availability requires actual persistence and retained content.

## Registry designs

| Design | Attested unit | Verification dependencies |
|---|---|---|
| D1 full storage | One case | Canonical evidence and on-chain case commitments/status |
| D2 event-oriented | One case | Canonical evidence, compact state and event metadata |
| D3 Merkle batch | Verdict-homogeneous batch | Leaf tuples, proofs, canonical evidence and batch status |

Vyper 0.4.3 enforces owner/auditor role separation, per-case/batch threshold and roster snapshots, post-creation voter exclusion and symmetric disputed states. Eligible active auditors may replace their own votes after quorum. Removed-vote cleanup is restricted to Open/Disputed. There is no owner endpoint for rewriting case identity, commitments or event history. See the [contract specification](contract_spec.md).

Testnet ownership uses an EOA (`eoa_demo_limit`). Compromised/colluding auditors, roster removal, RPC trust and evidence loss remain risks. The registry records commitments and agreement; prediction and label correctness remain off-chain evidence questions.

## Evidence limits

Bigram gains meet the registered improvement gate. The incremental CFG gain remains non-significant. D1 exceeds the single-case gas ceiling; D3 N=100 meets the batch ceiling on Cancun/Arbitrum Sepolia and exceeds it on Sepolia. D1.attest receipt-inclusion latency is separate from unmeasured D3 accumulation/full-pipeline latency. Interactive React validation remains incomplete. See [validation](../research/validation.md), [limitations](../research/limitations.md) and the [demo guide](../guides/defi_firewall_demo_guide.md).
