# Reproducibility and development

Run all commands from the repository root.

## Installation and quick start

**Requirements & Pinned Versions:** Python **3.12.13**, `LightGBM 4.7.0`, `XGBoost 3.4.1`, `scikit-learn 1.9.1`, `Optuna 5.0.0`, `SHAP 0.54.1`, `Vyper 0.4.3`, `web3.py 8.0.0`, `eth-tester 0.14.0b1`, `hypothesis 6.170.15`, `pytest 9.2.0` (exact runtime environment recorded in [`results/logs/environment_and_machine.json`](../results/logs/environment_and_machine.json)). Internet access is needed only for initial dataset download or live testnet RPC calls. Results were produced on Windows 11 (64-bit) with an Intel Core i5-12450H (12 threads) and 15.63 GB RAM.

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

This single command regenerates all **17 CSV + LaTeX (`booktabs`) tables** in `results/tables/`, all **8 vector PDF + 300-dpi PNG figures** in `results/figures/`, and validates every `R1`–`R31` entry in [`results/RESULTS_MANIFEST.csv`](../results/RESULTS_MANIFEST.csv).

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

# 4. Launch the DeFi Firewall Web Demo (Web UI & API :8000, local PyEVM Anvil RPC :8545)
.\.venv\Scripts\python.exe -m scripts.run_firewall_demo --with-anvil-rpc --seed-demo-state --open-browser
```

`make` shortcuts are available (`make help`): `install`, `verify`, `clean-clone-e1`, `test`, `dapp`, `phase1` … `phase8-trace`.

---

## Reproducing Each Phase

| Phase | Deliverable | Command |
|---|---|---|
| 0 | Design freeze, threat model, pre-registration | [Design and research protocol](README.md) |
| 1 | Data audit, CBOR strip, clone clusters, 80 splits | `python -m src.data.download` → `python -m src.data.pipeline --skip-rpc` |
| 2 | `E0`–`E2`, frozen `baseline_v1` | `python -m src.models.run_phase2` |
| 3 | `F-BIGRAM` / `F-GSTAT` / `F-GSEM` + cost table | `python -m src.features.pipeline` |
| 4 | `E3`–`E4d`, `S0`–`S4`, `E6`, stats | `python -m src.models.run_phase4_experiments` |
| 4 (Multi) | Multi-family baselines (`xgb`, `rf`, `mlp`), TreeSHAP agreement & LNCS figures | `python -m src.models.run_multi_baselines --configs E1_S0_random_5x5 E1 E4b E4c` → `python -m src.models.phase4_xai --multi-baseline-shap` → `python scripts/make_figures.py multi-baseline` |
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

## Configuration & Secrets

Copy [`.env.example`](../.env.example) to `.env` (git-ignored) and fill in only what you need. Optional IPFS pinning variables (`IPFS_API_URL`, `PINATA_JWT`) are read by `src/evidence/storage.py` and are not part of the template:

| Variable group | Purpose |
|---|---|
| `ANVIL_*` | Local dev RPC and the **well-known public Foundry test keys** (`TEST KEY – ANVIL ONLY`) |
| `SEPOLIA_*` | RPC URL, deployer key, owner address/type, 3 auditor addresses, `ETHERSCAN_API_KEY` |
| `L2_*` | L2 network name (`arbitrum-sepolia` / Base Sepolia), RPC URL, deployer, owner, auditors |

> 🔐 **Never commit a real `.env` or any Sepolia/mainnet private key.** The DApp server never needs live keys; use the browser signer for any non-Anvil network.

---

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -v                                   # full suite
.\.venv\Scripts\python.exe -m pytest tests/contracts -v                   # T1–T13, fuzz, Merkle, E5, deploy scripts
.\.venv\Scripts\python.exe -m pytest tests/evidence -v                    # canonical vectors, tamper, security, Anvil E2E
```

Coverage of the suite by area: data & clone splits (leak-free invariant), disassembler / bigram / GSTAT / GSEM, Phase 2 & 4 outputs, statistical routines, contracts, evidence vectors, and Phase 8 deliverables.

> **Windows note.** On machines with *Application Control* policies, importing native DLLs (e.g. `scikit-learn`/`shap`) or running `anvil.exe` can be blocked. The repo therefore ships a local **PyEVM JSON-RPC bridge** (`scripts/local_rpc_server.py`) in place of Anvil; `tests/evidence/test_integration_e2e.py` needs `shap` to import successfully.

---

