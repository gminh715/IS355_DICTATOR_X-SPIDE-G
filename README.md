# X-SPIDE-G 2.0

Clone-aware evaluation of smart Ponzi detection and on-chain risk attestation. IS355 (Blockchain Technology) · Group 4 – DICTATOR · UIT, VNU-HCM.

Version **2.0.1** (release tag `v2.0.1-final`; inheriting immutable `v2.0-final` at `8134604`, `v1.0-report` at `d3e3523`, and `1.0`) delivers the audited data/ML pipeline, X-SPIDE column-swap diagnostic control, full 7,446-contract `block_number` recovery with `S3` temporal holdout, Vyper `0.4.3` registries (`D1`–`D3`), React/Starlette DApp, LNCS manuscript (≤ 15 pages), and official `slides_v2` deck.

Start with the [documentation index](doc/README.md), [research report](doc/reports/final_report.md), [reproduction guide](doc/reproducibility.md), [deviation log](results/DEVIATIONS.md), or [demo guide](doc/guides/defi_firewall_demo_guide.md).

---

## 1. Summary of Findings & Registered Verdicts

| Hypothesis | Verdict | Key Empirical Summary |
|---|---|---|
| **RQ1** | **Inconclusive** | Clean `E0` (`F1 = 0.8340`, `ROC-AUC = 0.9772`) trails published `0.867` by `-0.0330` (`> 0.03`); diagnostic control `E0_1009_47feats_notebook_bug` (`F1 = 0.8669`, `ROC-AUC = 0.9773`, $\Delta\text{F1} = -0.0001$) isolates the cause to a `72/76` opcode column-name swap in X-SPIDE's `1009_best_features_SHAP.ipynb`. Under matched 5×5 nested tuning (`E1_S0` → `E1`), random PR-AUC exceeds MinHash `group_near` by `+0.0484` (`0.9251` vs `0.8767`; replicated across XGB/RF/MLP). |
| **RQ2a** | **Supported** | Fold-fitted top-200 opcode bigrams (`E4b`: `PR-AUC = 0.8995 ± 0.0212`) gain `+0.0227` over `E1` (`95%` NB CI `[+0.0096, +0.0358]`, $p_{\text{Holm,NB}} = 0.0093$, `25/25` wins; confirmed across XGB/RF/MLP). Static 15-d CFG `F-GSEM` (`E4c`: `+0.0075`, $p_{\text{Holm,NB}} = 0.6036$) adds no significant gain. |
| **RQ2b** | **Inconclusive** | `call_block_ratio` and `n_loops_with_call` lead `F-GSEM` TreeSHAP (`5/5` seeds, $\rho = 0.9885$), but best global rank is `5–8` (`mean 6.2`, failing Top-5 gate). `S3` 80/20 temporal holdout (`cutoff_block = 5,025,677`, `n_test = 1,490`, `29.73%` base rate) yields `E1 = 0.8451 [0.8170, 0.8745]` and `E4c = 0.8646 [0.8366, 0.8930]` (`near-isolated`: `0.8334` / `0.8536`); `E6` PonziGuard remains sanity-only (`10` Ponzi, `PR-AUC = 0.6169`). |
| **RQ3a** | **Supported** | Vyper `0.4.3` `D1`–`D3` pass `61/61` automated tests (`46` contract, `9` E2E, `6` deliverable), `58/58` explicit `assert` branches, `250` Hypothesis fuzz traces (`0` counterexamples), and live Sepolia `T1`/`T6`/`T8`/`T13` proofs. |
| **RQ3b** | **Rejected** | `D1` uses `484,818` Cancun gas (`> 250k` FAIL); `D3` (`N=100`) uses `4,148.10` gas/case on Cancun and Arbitrum Sepolia (`-99.1%`, PASS `<= 10k`) but `15,474.70` gas/case on live Sepolia (`> 10k` FAIL; fork attribution unverified). `D1.attest` inclusion median is `10.560 s` (`1.0` block) on Sepolia and `1.212 s` on Arbitrum Sepolia (`n=30/network`); manual MetaMask UI is `1/5` and `D3` accumulation/full-pipeline latency is unmeasured. |

See [CLAIM_EVIDENCE.md](doc/research/CLAIM_EVIDENCE.md), [validation.md](doc/research/validation.md), and [limitations.md](doc/research/limitations.md) for full evidence boundaries.

---

## 2. Repository Structure

| Path | Contents |
|---|---|
| [contracts/](contracts/) | Vyper `0.4.3` registries (`D1` `RiskAttestationRegistry`, `D2_EventOnly`, `D3_MerkleBatch`) |
| `src/` | Data audit/splits (`src/data/`), disassembler/CFG/bigrams (`src/features/`), ML/XAI (`src/models/`), stats (`src/stats/`), contract & evidence helpers (`src/contracts/`, `src/evidence/`) |
| `scripts/` | Pipeline runners, Etherscan block fetcher (`fetch_creation_blocks.py`), table/figure builders (`aggregate.py`, `make_figures.py`, `reproduce_all.py`), release/slide scripts |
| `configs/` | Frozen scenario YAML specs (`T1-01.yaml`..`T7-01.yaml`) |
| `splits/` | `80` frozen CV split JSONs (`group_near`, `group_exact`, `random`, `S_full_E0_random`) + `S_code_temporal_holdout.json` |
| `data/` | Dataset provenance [manifest.json](data/manifest.json) (raw archives in `data/raw/` and parquet in `data/processed/` are gitignored) |
| `results/` | Raw CSVs (`results/raw/`), fold CSVs, `E0_reproduction.csv`, `S3_temporal_holdout.csv`, generated `tables/` & `figures/`, [DEVIATIONS.md](results/DEVIATIONS.md), [RESULTS_MANIFEST.csv](results/RESULTS_MANIFEST.csv) |
| `tests/` | `pytest` suites covering data/splits, ML/stats, `S3` temporal holdout, Vyper contracts/fuzz, deliverables, and release packaging |
| [doc/](doc/README.md) | Design specs, pre-registration, technical reports, Q&A, and guides (`results-kit/doc/` mirror) |
| [final_report/](final_report/paper/README.md) | LNCS report source ([main.tex](final_report/paper/main.tex)) and official `slides_v2` ([X-SPIDE-G_Slides_v2.pptx](final_report/slides_v2/X-SPIDE-G_Slides_v2.pptx)) |
| `web/` | React + TypeScript + Vite + `ethers.js v6` DeFi Firewall UI |
| `build/release/2.0/` | Generated release directory for report PDF/LaTeX ZIP, slides, `Results_Kit`, and `SUBMISSION_MANIFEST.json` |

---

## 3. Environment & Pinned Versions

- **Python:** `3.12.13` (pinned dependencies in [requirements.txt](requirements.txt) and [pyproject.toml](pyproject.toml))
- **Smart Contracts:** `Vyper 0.4.3` (`optimize='gas'`), `web3 8.0.0`, `py-evm`, `eth-tester`, `hypothesis 6.170.15`
- **ML & Explainability:** `lightgbm 4.7.0`, `xgboost 3.4.1`, `scikit-learn 1.9.1`, `optuna 5.0.0`, `shap 0.54.1`, `networkx 3.7`, `numpy 2.5.4`, `pandas 3.1.1`, `scipy 1.18.1`
- **Frontend & Slides:** `Node.js` (Vite + React + TypeScript in `web/`; `pptxgenjs` for `slides_v2`)

---

## 4. Installation & One-Command Table/Figure Regeneration

```powershell
# 1. Create virtual environment and install pinned packages (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps

# 2. Regenerate ALL paper/slide tables & figures from results/raw/ and validate 32 manifest entries
make results

# Or run directly without make:
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
```

On Linux/macOS, substitute `.venv/bin/python`. To check documentation links and LaTeX assets without modifying files:

```powershell
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
```

---

## 5. Experiment, Testing & Demo Commands

| Task | Command |
|---|---|
| **Validate manifest & saved outputs** | `make validate-results` (`32` entries `R1..R32` in [RESULTS_MANIFEST.csv](results/RESULTS_MANIFEST.csv)) |
| **Phase 1: Data download, audit & 80 CV splits** | `make phase1` |
| **Fetch 7,446 `block_number`s + 100-sample RPC check** | `.\.venv\Scripts\python.exe -B scripts/fetch_creation_blocks.py --verify-sample 100` |
| **Assign `block_number` & freeze `S3` temporal split** | `.\.venv\Scripts\python.exe -m src.data.pipeline --skip-rpc --temporal-only` |
| **Phase 2: `E0` (incl. bug control), `E1`, `E2` & `baseline_v1`** | `make phase2` |
| **Phase 3: Extract `F-BIGRAM`, `F-GSTAT`, `F-GSEM`** | `make phase3` |
| **Phase 4: `E3`–`E4d`, `S1`–`S4`, `E6` & stats** | `make phase4` |
| **Run `S3` temporal holdout (`E1`, `E4c`, `E4b`)** | `.\.venv\Scripts\python.exe -m src.models.run_phase4_experiments --only-s3` |
| **Phase 4 XAI: TreeSHAP, CFG & 24-case error audit** | `make phase4-xai` |
| **Phase 5: Vyper `D1`–`D3` tests (`T1`–`T13`) + coverage** | `make phase5-test` |
| **Phase 6: Local Anvil CLI E2E + tamper demo** | `make phase6-demo` |
| **Phase 7: Offline Anvil E5 gas benchmark** | `make phase7-e5-offline` |
| **Phase 8: Rebuild traceability matrix** | `make phase8-trace` |
| **Build React frontend** | `npm --prefix web run build` |
| **Run full pytest suite** | `make test` |
| **Launch Web DApp + Anvil RPC demo** | `make dapp` |

---

## 6. Deploying & Verifying Smart Contracts (`Anvil`, `Sepolia`, `Arbitrum Sepolia`)

Copy [.env.example](.env.example) to `.env` locally (never commit `.env` or any real private/API key; `.env` is gitignored and verified by `test_no_secrets_committed_or_staged_in_text_files`).

- **Local Anvil (`chainId = 31337`):** Start a local Anvil RPC (`http://127.0.0.1:8545`, strictly using Anvil default test accounts in `.env.example`), then deploy `D1`, `D2`, and `D3`:
  ```powershell
  .\.venv\Scripts\python.exe -m scripts.deploy_contracts --network anvil
  ```
- **Ethereum Sepolia (`chainId = 11155111`) & Arbitrum Sepolia (`chainId = 421614`):** Set `SEPOLIA_RPC_URL`, `SEPOLIA_DEPLOYER_PRIVATE_KEY`, `SEPOLIA_OWNER_ADDRESS`, `SEPOLIA_AUDITOR1..3_ADDRESS`, `ETHERSCAN_API_KEY` (and `L2_RPC_URL` / `L2_DEPLOYER_PRIVATE_KEY` for Arbitrum Sepolia) in `.env`, then deploy and verify source code on Etherscan:
  ```powershell
  .\.venv\Scripts\python.exe -m scripts.deploy_contracts --network sepolia
  .\.venv\Scripts\python.exe -m scripts.deploy_contracts --network arbitrum-sepolia
  .\.venv\Scripts\python.exe -m scripts.verify_contracts --network sepolia
  ```
  Recorded live deployment addresses and smoke checks are logged in [deployments.json](deployments.json).

---

## 7. Data Sources & Checksums

Raw datasets live under `data/raw/` (excluded from Git; metadata locked in [data/manifest.json](data/manifest.json) and [results/logs/dataset_checksums.json](results/logs/dataset_checksums.json)):

| Dataset / File | Source & Version / Commit | Download Date | SHA-256 |
|---|---|---|---|
| **X-SPIDE** `DS_deployed_bytecode.csv` | [LucaPennella/x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`, MIT) | `2026-11-13` | `73e182618d267390521bcdf9390a186b8389335220c8f3c6bef90ddff94500d8` |
| **X-SPIDE** `DS_full_bytecode.csv` | [LucaPennella/x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`, MIT) | `2026-11-13` | `4d379f8593d9392c0b98864d9c96cdd1bb7a3878cf1949951167affa66b8b085` |
| **X-SPIDE** `bytecode_opcode_8k.csv` | [LucaPennella/x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`, MIT) | `2026-11-13` | `e6d867b93040908158d6fcd1a4bc4e9b55f9bf3f9bb3cc66360f456df49af008` |
| **X-SPIDE** `address_without_byt.csv` | [LucaPennella/x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) (`dcf6027`, MIT) | `2026-11-13` | `2b269b8d1bda46f1dd012f7c3dca9a1c803c575790765ac9c7b8402c3d663371` |
| **PonziGuard** `Ponzi.zip` | [PonziDetection/PonziGuard](https://github.com/PonziDetection/PonziGuard/tree/main/dataset) (`e748f46`) | `2026-11-13` | `cb6431c4847e37bd6a5c616d1208d5c84084b6c4a1ae1872f62e9050e282f9eb` |
| **PonziGuard** `non-Ponzi.zip` | [PonziDetection/PonziGuard](https://github.com/PonziDetection/PonziGuard/tree/main/dataset) (`e748f46`) | `2026-11-13` | `d3a610ee7c446707c562128b72ff90014327e0699ba384d1c4053a6a1bb7240a` |
| **Blockchain@Unica** `ponzi-addresses.csv` | [blockchain-unica/ethereum-ponzi](https://github.com/blockchain-unica/ethereum-ponzi/blob/master/ponzi-addresses.csv) (`e083ce7`, GPL) | `2026-11-13` | `306af856423eae51128ecafe295c8fe3b613d81dddcae8333b7820c8bab755f9` |

Deployment `block_number` coverage (`7,446/7,446`, `100.0%`, blocks `49,880`–`10,311,201`, `100/100` Mainnet RPC match) was collected via Etherscan API V2 and audited in [results/logs/creation_blocks_audit.json](results/logs/creation_blocks_audit.json) (`creation_blocks_cache.json` SHA-256 `6f91a95b2133db2d3c419c906957a9d3a131690ed5c35d39b185da3e25270b48`).

---

## 8. Deliverables & Governance Links

- **LNCS Report (≤ 15 pages):** [final_report/paper/main.tex](final_report/paper/main.tex) · [final_report/paper/references.bib](final_report/paper/references.bib) (compiled PDF/LaTeX ZIP published under release tag `v2.0.1-final`)
- **Official Slides & Workflow:** [final_report/paper/README.md](final_report/paper/README.md) (`slides_v2`: 16 main + 17 appendix)
- **Governance & Traceability:** [Deviation log](results/DEVIATIONS.md) · [Results manifest](results/RESULTS_MANIFEST.csv) · [Traceability matrix](doc/reports/traceability_matrix.md) · [Claim–evidence matrix](doc/research/CLAIM_EVIDENCE.md) · [Limitations](doc/research/limitations.md) · [Defense Q&A](doc/reports/defense_qa.md) · [Citation](CITATION.cff) · [MIT license](LICENSE)
