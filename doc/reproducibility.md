# Reproducibility and development

Run commands from the repository root. The three workflows below have different effects: checking archived artifacts, regenerating derived files, and rerunning research. Completion uses the first workflow. Original development phase numbers differ from the [completion plan](plans/implementation_plan_existing_results.md).

## Environment

The recorded research environment is Python 3.12.13 on Windows 11, Intel Core i5-12450H (12 threads), 15.63 GB RAM. Recorded versions are in [environment_and_machine.json](../results/logs/environment_and_machine.json); project dependencies are pinned in [requirements.txt](../requirements.txt) and [pyproject.toml](../pyproject.toml). A historical environment record does not verify a later machine.

Use the existing `.venv` when available. For a fresh development environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
```

On Linux/macOS, create the environment with `python3.12 -m venv .venv`, then use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`. The Windows-only `pywin32` dependency is gated by platform. Installing dependencies may require network access; artifact checks need the archived datasets, splits and models already present locally. Report missing inputs instead of downloading or rebuilding them during completion.

## 1. Check existing artifacts

These commands check documentation, manifest existence, saved data/model outputs and statistical routines. They do not fit models, regenerate observations or contact a live blockchain. The model-card test evaluates the frozen model; statistical tests use saved folds or synthetic vectors rather than creating new research results.

```powershell
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -B -m pytest tests/stats tests/models/test_phase2_outputs.py tests/models/test_phase4_outputs.py tests/models/test_multi_baseline_outputs.py tests/data/test_phase1_outputs.py -q -p no:cacheprovider --disable-warnings

# Read E5 artifacts; does not invoke the EVM fixture.
.\.venv\Scripts\python.exe -B -m pytest tests/contracts/test_phase7_outputs.py -q -p no:cacheprovider --disable-warnings
```

`make validate-results` is the manifest-only shortcut. The validator checks 31 entries and companion files; it does not validate every scientific claim or final package. See [evidence status](research/evidence_status.md) for semantic limits. Completion command logs and preservation receipts belong under `build/completion/`, separate from historical JUnit/validation logs in `results/`.

The [Phase 6 execution record](plans/phase6_execution.md) lists the checks actually run, their results and the preservation scope.

Build the current React frontend **before** deliverable tests, which require `web/dist/index.html`:

```powershell
# If web/node_modules is missing, install the locked dependencies first:
# npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\python.exe -B -m pytest tests/test_phase8_deliverables.py -q -p no:cacheprovider --disable-warnings
```

`web/package.json` runs `tsc --noEmit && vite build`; Vite replaces its generated `web/dist/`. This is a build check, not a wallet/UI walkthrough. The deliverable module checks source sections, traceability, web artifact existence and secret patterns; it does not compile/render the LNCS PDF or validate release ZIPs.

The existing `scripts.run_all --mode verify` and `make verify` perform **research execution checks**: default E1 fold-0 refit, fresh local E5 gas execution, contract/evidence tests, and data bootstrap if processed inputs are absent. `--no-refit` skips only the refit; it still executes gas/tests and may bootstrap missing data. They are not the artifact-only workflow above and are not run during completion.

## 2. Regenerate tables and figures from archived measurements

This workflow writes derived CSV/TeX tables, processed summaries and PDF/PNG figures using existing standardized observations. It runs no model training or live transactions, but it is not read-only. Preserve the original baseline, use a scratch copy for comparisons, and inspect numeric values/IDs before replacing canonical files. Re-rendered binaries can differ in metadata/bytes even if their data are unchanged.

```powershell
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py
```

On Linux/macOS/Git Bash use `make results` or `bash reproduce.sh`. The command regenerates 17 CSV/TeX tables and eight PDF/PNG figures and validates R1–R31. It also updates selected `results/processed/` summaries. For a prose-only change use the owning narrow generator, for example:

```powershell
.\.venv\Scripts\python.exe -B scripts/aggregate.py claim-evidence
.\.venv\Scripts\python.exe -B scripts/build_phase8_traceability.py
```

`aggregate.py claim-evidence` writes its CSV/TeX; the traceability builder writes CSV/Markdown. `scripts/export_from_repo.py` / `make export-raw` rebuild standardized raw/log records from upstream outputs and can overwrite provenance. Export is not a prerequisite for checking or regenerating the existing kit. The [submission workflow](week5/README.md) describes staging/build/package writes, which belong to completion Phase 8.

## 3. Rerun research and development outside completion scope

These commands describe repository capabilities. They can download/rebuild data, refit models, rerun gas, deploy contracts or rewrite canonical outputs; do not use them as a completion quick start. Additional execution needs a separate scope decision and isolated output plan. Historical results do not promise identical outcomes on a different environment.

| Original development phase | Output | Command / effects |
|---|---|---|
| 1 | Data audit, CBOR strip, clusters and splits | `python -m src.data.download` then `python -m src.data.pipeline --skip-rpc`; writes data/audit/splits |
| 2 | E0–E2 and baseline | `python -m src.models.run_phase2`; fits models and writes outputs/model card |
| 3 | Structural features and timings | `python -m src.features.pipeline`; writes features/timing observations |
| 4 | E3–E4d, sensitivities, E6, statistics | `python -m src.models.run_phase4_experiments`; trains and rewrites results |
| 4 (multi-family) | XGB/RF/MLP and SHAP | `python -m src.models.run_multi_baselines --configs E1_S0_random_5x5 E1 E4b E4c` then `python -m src.models.phase4_xai --multi-baseline-shap` |
| 4 (XAI) | SHAP/CFG/error diagnostics | `python -m src.models.phase4_xai`; writes diagnostics |
| 5 | Contract/fuzz execution | `python -m pytest tests/contracts --cov=src/contracts --cov-report=term-missing -v`; executes EVM/tests, writes coverage |
| 5 | Deployment / explorer verification | `python -m scripts.deploy_contracts --network <network>` / `python -m scripts.verify_contracts --network <network>`; testnet deployment sends transactions and updates records |
| 6 | Local CLI evidence/E2E | `python -m scripts.run_phase6_e2e_demo`; executes local contracts and creates evidence |
| 7 | Local E5 measurements | `python -m scripts.run_phase7_e5 --skip-live`; executes fresh local gas measurements and writes E5 outputs |
| All | Full pipeline | `python -m scripts.run_all --mode full`; includes training, tests, E2E and E5 writes; `--run-live-e5` adds live transactions |

Use the environment Python in place of `python`. `run_phase7_e5` without `--skip-live` sends testnet transactions and overwrites E5 records. `--mode clean-clone` bootstraps data, refits E1 and runs contract/evidence tests; `--mode e1-repro` also refits. Full ML runs can take hours. These descriptions retain original IDs and do not add runs to the results matrix.

## Current web demo

The maintained UI is React/Vite with a Starlette API. `npm --prefix web run build` creates the SPA; the [launcher](../scripts/run_firewall_demo.py) serves the SPA and `/api/*` at `127.0.0.1:8000`. Development mode runs Vite at `:5173` with an API proxy to `:8000`.

See the [demo guide](guides/defi_firewall_demo_guide.md) for interactive launch options, isolated `build/firewall_demo_evidence/`, and Anvil/MetaMask paths. `--with-anvil-rpc --seed-demo-state` deploys/seeds local contracts; `--check-only` initializes the selected RPC/seed/app path before exiting and is not a source-only check. The historical Streamlit walkthrough remains manual UI 1/5 and does not validate React interaction. A successful web build does not fill that evidence gap.

## Configuration and historical paths

Use [`.env.example`](../.env.example) for local configuration. Optional `IPFS_API_URL` / `PINATA_JWT` are read by `src/evidence/storage.py`; keep credentials in ignored `.env`. Browser signing is used for live auditor actions; well-known Anvil test keys apply only to the local test chain.

The [documentation index path map](README.md#source-ownership) resolves historical `docs/`, `reports/`, `final_report/`, `week5_report/` and retired Streamlit/signer references. Preserve original paths and bytes in frozen raw/log/archive files. Recorded group-ID separation is an artifact invariant, not a guarantee of exhaustive near-clone retrieval. Log native-runtime restrictions, missing inputs or unavailable tools as blocked/unverified for the specific check; do not replace them with a historical PASS.
