# X-SPIDE-G 2.0 limitations and protocol deviations

The [evaluation protocol](preregistration.md) defines the registered criteria. This page states the implemented settings, evidence gaps and resulting interpretation for version 2.0 (`v2.0-final`); chronological deviations, milestone status (M1–M4), and feedback responses are recorded in the [deviation log](../../results/DEVIATIONS.md).

| Topic | Implemented or measured scope | Interpretation |
|---|---|---|
| Clone grouping | Opcode 5-grams, 128 permutations, Jaccard 0.90; exact checks only on LSH candidates | The implemented threshold is 0.90. No threshold sweep, retrieval-recall or residual-similarity bound establishes optimality or exhaustive isolation. |
| Protocol comparisons | Matched tuning budget; OOF predictions on the same corpus with different folds/training contexts | Random-to-near PR-AUC difference is descriptive. Common-test causal isolation and cluster bootstrap are absent. |
| CFG | `M_C = E - V + 2P`; 526/7,446 contracts have more than 50% unresolved jumps | Static descriptors have limited indirect-jump recovery. SHAP ranks describe model attribution rather than causal behavior. |
| Exact-grouped family coverage | E1 baseline exists for LightGBM | XGBoost, Random Forest and MLP exact-grouped E1 cells are absent. |
| Temporal S3 | Creation-block coverage 7,446/7,446 (100.0%) via Etherscan API V2 (`100/100` RPC match); single 80/20 holdout at `cutoff_block = 5,025,677` (`n_test = 1,490`, `29.73%` base rate; `242` cross-time near-clones) | Removes the missing-timestamp blind spot (`E1 = 0.8451`, `E4c = 0.8646`, `near_isolated`: `0.8334` / `0.8536`); multi-origin rolling CV remains outside this version. |
| External E6 | 10 unique Ponzi + 97 non-Ponzi after overlap filtering | Registered Risk R6 limits this to a sanity screen; PR-AUC 0.6169, bootstrap CI [0.3497, 0.8784]. |
| Labels | Mixed-label clone groups and a 24-case error audit | Independent label audit and inter-annotator agreement are absent. |
| Contract checks | Recorded 250-trace confirmation: 61 passing tests, zero counterexamples; 58/58 explicit assert guards | Bounded tests support specified invariants, not all execution paths or absolute safety. |
| Gas | D1 484,818 Cancun gas; D3 N=100 4,148.10/case on Cancun/L2 and 15,474.70/case on Sepolia | D1 fails 250k; D3 passes 10k on Cancun/L2 and fails on Sepolia. EIP-8037 labels in observations do not establish fork attribution. |
| Latency | 30 sequential D1.attest receipts per network, one window per network | Inclusion is separate from finality. p95 is indicative; D3 accumulation/full-pipeline latency is unmeasured. |
| Mainnet cost | Fixed-date mainnet price anchor applied to Cancun gas | These are reference estimates. Testnet fees do not establish mainnet costs. |
| Manual UI | 1/5 planned flows; batch checks span heterogeneous environments | Independent repetitions and interactive React/Starlette validation remain incomplete. Local stage timings do not fill live/UI counts. |
| Governance and availability | EOA testnet owner; quorum, RPC and retained evidence dependencies | Auditor collusion, roster removal, RPC failure and loss of JSON/Merkle data remain risks. A CID alone does not establish remote persistence. |

## Registered outcomes

**RQ1 inconclusive; RQ2a supported; RQ2b inconclusive; RQ3a supported; RQ3b rejected.** Clean `E0` (`F1 = 0.8340`) deviates by `-0.0330`; diagnostic control `E0_1009_47feats_notebook_bug` (`F1 = 0.8669`) isolates this to X-SPIDE's `72/76` opcode column-name swap while clean `E0` retains the conservative `RQ1 = Inconclusive` verdict. CFG top-5 acceptance fails without satisfying the registered rejection condition, and `S3` remains a single 80/20 temporal cut. Conditional Cancun/L2 batch success does not change the Sepolia verdict.

## Reproduction boundaries

Saved observations, splits, models and experiment identities support the reported findings. New training, data collection, gas/latency runs or deployments create new observations and require an explicit output plan. The [reproduction guide](../reproducibility.md) distinguishes validation, regeneration and research execution.
