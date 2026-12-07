# X-SPIDE-G 1.0 limitations and protocol deviations

The [evaluation protocol](preregistration.md) defines the registered criteria. This page states the implemented settings, evidence gaps and resulting interpretation for version 1.0.

| Topic | Implemented or measured scope | Interpretation |
|---|---|---|
| Clone grouping | Opcode 5-grams, 128 permutations, Jaccard 0.90; exact checks only on LSH candidates | The protocol's stated 0.85 target differs from the executed 0.90 setting. No threshold sweep, retrieval-recall or residual-similarity bound establishes optimality or exhaustive isolation. |
| Protocol comparisons | Matched tuning budget; OOF predictions on the same corpus with different folds/training contexts | Random-to-near PR-AUC difference is descriptive. Common-test causal isolation and cluster bootstrap are absent. |
| CFG | `M_C = E - V + 2P`; 526/7,446 contracts have more than 50% unresolved jumps | Static descriptors have limited indirect-jump recovery. SHAP ranks describe model attribution rather than causal behavior. |
| Exact-grouped family coverage | E1 baseline exists for LightGBM | XGBoost, Random Forest and MLP exact-grouped E1 cells are absent. |
| Temporal S3 | Creation-block coverage 0/7,446; S3 not run | Timestamp/creator/factory recovery and temporal generalization remain unmeasured. |
| External E6 | 10 unique Ponzi + 97 non-Ponzi after overlap filtering | Registered Risk R6 limits this to a sanity screen; PR-AUC 0.6169, bootstrap CI [0.3497, 0.8784]. |
| Labels | Mixed-label clone groups and a 24-case error audit | Independent label audit and inter-annotator agreement are absent. |
| Contract checks | Recorded 250-trace confirmation: 61 passing tests, zero counterexamples; 58/58 explicit assert guards | Bounded tests support specified invariants, not all execution paths or absolute safety. |
| Gas | D1 484,818 Cancun gas; D3 N=100 4,148.10/case on Cancun/L2 and 15,474.70/case on Sepolia | D1 fails 250k; D3 passes 10k on Cancun/L2 and fails on Sepolia. EIP-8037 labels in observations do not establish fork attribution. |
| Latency | 30 sequential D1.attest receipts per network, one window per network | Inclusion is separate from finality. p95 is indicative; D3 accumulation/full-pipeline latency is unmeasured. |
| Mainnet cost | Fixed-date mainnet price anchor applied to Cancun gas | These are reference estimates. Testnet fees do not establish mainnet costs. |
| Manual UI | 1/5 planned flows; batch checks span heterogeneous environments | Independent repetitions and interactive React/Starlette validation remain incomplete. Local stage timings do not fill live/UI counts. |
| Governance and availability | EOA testnet owner; quorum, RPC and retained evidence dependencies | Auditor collusion, roster removal, RPC failure and loss of JSON/Merkle data remain risks. A CID alone does not establish remote persistence. |

## Registered outcomes

**RQ1 inconclusive; RQ2a supported; RQ2b inconclusive; RQ3a supported; RQ3b rejected.** Alternative E0 reproductions do not explain the primary F1 gap. CFG top-5 acceptance fails without satisfying the registered rejection condition. Conditional Cancun/L2 batch success does not change the Sepolia verdict.

## Reproduction boundaries

Saved observations, splits, models and experiment identities support the reported findings. New training, data collection, gas/latency runs or deployments create new observations and require an explicit output plan. The [reproduction guide](../reproducibility.md) distinguishes validation, regeneration and research execution.
