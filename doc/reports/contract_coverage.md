# X-SPIDE-G 1.0 contract verification and coverage

The recorded confirmation in [T4-05](../../results/raw/T4-05_fuzz_rerun.csv) and [JUnit](../../results/raw/T3_T4_tests.xml) has **61 passing checks**, **250 multi-step fuzz traces**, zero counterexamples and **58/58 explicit assert guards**. This supports the specified invariants under the [threat model](../design/threat_model.md), not all paths or absolute safety.

The contracts use Vyper 0.4.3 and the local test backend uses eth-tester/PyEVM with Cancun rules. Re-run contract checks with `python -m pytest tests/contracts tests/evidence --cov=src/contracts --cov-report=term-missing`. A new run produces its own result and may differ from the recorded test count.

## Contract test scope

| Area | Coverage |
|---|---|
| D1/D2 roles and state | T1–T10; owner/auditor separation, registration, commitment verification, vote replacement and status transitions |
| Stateful fuzz | T11; differential multi-actor traces against the Python reference model |
| Merkle batches | T12; leaf parity, proof/tamper checks and batch quorum |
| Quorum isolation | T13; threshold/roster snapshots, post-creation voter exclusion, ties and removed-vote cleanup |
| Explicit assert guards | D1 20/20, D2 20/20, D3 18/18; non-payable rejection |
| Live records | Sepolia T1/T6/T8/T13 receipts and E5 outputs in `results/E5_summary.json` |

Eligible active auditors can replace votes after quorum, including Approved to Disputed transitions. Only removed-vote cleanup is restricted to Open/Disputed. See the [contract specification](../design/contract_spec.md).

## Python contract helper coverage (`src/contracts/`)

| Module | Statements | Missed | Coverage |
|---|---:|---:|---:|
| `src/contracts/__init__.py` | 4 | 0 | 100% |
| `src/contracts/compiler.py` | 76 | 28 | 63% |
| `src/contracts/e5_benchmark.py` | 268 | 73 | 73% |
| `src/contracts/merkle.py` | 58 | 2 | 97% |
| `src/contracts/reference.py` | 143 | 20 | 86% |
| **Total (`src/contracts/`)** | **549** | **123** | **78%** |

> **Deployment & Environment Note (Option 4B Live Redeploy):** [`deployments.json`](../../deployments.json) records verified deployments (each configured with 3 auditors and `threshold = 2`) across all four targets:
> - `local-evm` (`PyEVMBackend` deterministic check + `D1` end-to-end smoke check, `total_finalization_gas = 482,652`): `D1`, `D2`, `D3`.
> - `anvil` (`chain_id = 31337`, served via the local `PyEVMBackend` JSON-RPC bridge because native `anvil.exe` is blocked by Windows Application Control policy): `D1` (`0x5FbDB2315678afecb367f032d93F642f64180aa3`), `D2` (`0x5FC8d32690cc91D4c39d9d3abcBD16989F875707`), `D3` (`0x610178dA211FEF7D417bC0e6FeD39F05609AD788`).
> - `sepolia` (`chain_id = 11155111`, EOA owner `0x950e0416b13153d542d07Bf7f9AB586B0e903465`, `owner_type = "eoa_demo_limit"`): `D1` (`0x9E01ed5Aa19f0758d8dEc7C461dc374AcDA52Fad`), `D2` (`0x33f7f3369A7b1fe3326032FeEbbdE873bD1E3f24`), and `D3` (`0xe71C0468c32bC8ae555624b07e4B3CFDE3fb88e0`), all `"Pass - Verified"` on Etherscan v2 via [`scripts/verify_contracts.py`](../../scripts/verify_contracts.py).
> - `arbitrum-sepolia` (`chain_id = 421614`, EOA owner `0x950e0416b13153d542d07Bf7f9AB586B0e903465`, `owner_type = "eoa_demo_limit"`): `D1` (`0x8D757ED6419C30117c497a921ee6b685995C96B7`) and `D3` (`0x93C99e7F0fe273fa9d9e45f43D4d24Fc8C6c70Ee`), both `"Pass - Verified"` on Etherscan v2 (`chainid=421614` / Arbiscan Sepolia) via [`scripts/verify_contracts.py`](../../scripts/verify_contracts.py).
