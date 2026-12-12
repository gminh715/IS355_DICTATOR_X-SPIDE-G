# X-SPIDE-G 2.0 reproducibility and development

Run commands from the repository root. Use Python 3.12. Dependencies are pinned in [requirements.txt](../requirements.txt) and [pyproject.toml](../pyproject.toml). The research machine and environment are recorded in [environment_and_machine.json](../results/logs/environment_and_machine.json).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
```

Use the existing environment when available. On Linux/macOS use `python3.12 -m venv .venv` and `.venv/bin/python`. Artifact checks require the local datasets, splits and frozen model; report missing inputs before choosing a download or rebuild workflow.

## 1. Check existing artifacts

```powershell
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -B -m pytest tests/stats tests/models/test_phase2_outputs.py tests/models/test_phase4_outputs.py tests/models/test_multi_baseline_outputs.py tests/data/test_phase1_outputs.py tests/contracts/test_phase7_outputs.py tests/test_submission_provenance.py tests/test_submission_staging.py -q -p no:cacheprovider
```

These commands read saved outputs and exercise statistical/source checks without training or sending transactions. `make validate-results` checks 32 manifest entries (`R1..R32`) and companion files. The frozen-model test evaluates the saved artifact. See [validation status](research/validation.md) for evidence boundaries.

Build the frontend before deliverable tests:

```powershell
# If dependencies are missing: npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\python.exe -B -m pytest tests/test_phase8_deliverables.py -q -p no:cacheprovider
```

The build runs TypeScript checking and Vite and replaces `web/dist/`. It does not verify wallet interaction, PDF layout or release ZIPs. Use the [paper workflow](paper/README.md) for compilation, rendering and packaging checks.

## 2. Regenerate tables and figures

`python scripts/reproduce_all.py`, `make results` or `bash reproduce.sh` regenerates derived tables, summaries and figures from `results/raw/`. This writes outputs but runs no model training or live transaction. Compare numeric values and IDs before replacing canonical files. To regenerate only claim/traceability prose:

```powershell
.\.venv\Scripts\python.exe -B scripts/aggregate.py claim-evidence
.\.venv\Scripts\python.exe -B scripts/build_traceability.py
```

`make export-raw` rebuilds standardized observations from upstream outputs and can overwrite provenance. It is separate from validation and derived-output regeneration.

## 3. Research execution

| Workflow | Command | Effects |
|---|---|---|
| Data | `python -m src.data.download` then `python -m src.data.pipeline --skip-rpc` | Download/audit data and write splits |
| Creation blocks & `S3` split | `python -B scripts/fetch_creation_blocks.py --verify-sample 100` then `python -m src.data.pipeline --skip-rpc --temporal-only` | Recover 7,446 `block_number`s via Etherscan V2 & freeze `S3` split |
| Baselines | `python -m src.models.run_phase2` | Fit E0 (incl. bug control)–E2 and write model/results |
| Features | `python -m src.features.pipeline` | Extract features and timing observations |
| Main experiments | `python -m src.models.run_phase4_experiments` (`--only-s3` for `S3` only) | Fit configurations, statistics, sensitivity, `S3` temporal holdout and E6 |
| Other model families | `python -m src.models.run_multi_baselines --configs E1_S0_random_5x5 E1 E4b E4c` | Fit XGB/RF/MLP comparisons |
| Explainability | `python -m src.models.phase4_xai` | Write SHAP, CFG and error diagnostics |
| Contract tests | `python -m pytest tests/contracts --cov=src/contracts --cov-report=term-missing` | Execute EVM/fuzz tests and coverage |
| CLI evidence flow | `python -m scripts.run_phase6_e2e_demo` | Execute local contracts and create evidence |
| Local gas | `python -m scripts.run_phase7_e5 --skip-live` | Execute E5 and replace local measurement outputs |
| Full research | `python -m scripts.run_all --mode full` | Training, tests, evidence and gas writes |

`make verify` / `scripts.run_all --mode verify` refits E1 by default, executes local gas/contracts and may bootstrap data. `--no-refit` skips only refitting. A run without `--skip-live` may send testnet transactions. Deployment and explorer verification use `scripts.deploy_contracts` and `scripts.verify_contracts`. Choose isolated outputs before creating new research observations.

## Application and configuration

The [demo guide](guides/defi_firewall_demo_guide.md) describes React/Vite and Starlette. The launcher serves `127.0.0.1:8000`; development Vite uses `:5173` with an API proxy. `--with-anvil-rpc --seed-demo-state` deploys and seeds local contracts. `--check-only` initializes the chosen RPC/seed/app path before exiting.

Use [`.env.example`](../.env.example). Keep live credentials in ignored `.env`. Browser wallets sign testnet actions; well-known local keys apply only to chain 31337. CID creation, remote pinning, off-chain hash matching and on-chain verification are separate statuses.
