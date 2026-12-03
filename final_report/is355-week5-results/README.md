# X-SPIDE-G · IS355 Week 5 Reproducible Results Package (Group 4 – DICTATOR)

Part 4 reproducible results package for **X-SPIDE-G: Graph-Enhanced Explainable Smart Ponzi Detection and Tamper-Evident On-Chain Risk Attestation** (`IS355 – Blockchain Technology`, Group 4 – DICTATOR).

Every table (`.csv` + `.tex`), figure (`.pdf` + `.png`), and headline number in the slides and Springer LNCS report is generated deterministically from `results/raw/` and traced via `results/RESULTS_MANIFEST.csv`.

## 1. Folder Structure

```text
is355-week5-results/
├── configs/                     Frozen YAML configuration per scenario (T1-01..T7-01)
├── results/
│   ├── raw/                     Standardized long-format CSVs exported from repo outputs (never edited by hand)
│   ├── processed/               Regenerable intermediate CSV summaries
│   ├── tables/                  17 paper-ready tables (.csv + LaTeX booktabs .tex)
│   ├── figures/                 8 paper-ready figures (vector .pdf + 300 dpi .png)
│   ├── logs/                    Environment metadata, dataset SHA-256 checksums, contract coverage & sanitized tx receipts
│   ├── RESULTS_MANIFEST.csv     R1..R30 traceability index (ID -> file -> raw source -> command -> commit -> slide)
│   ├── DEVIATIONS.md            10 documented deviations from Week 4 plan + M1–M4 milestone status
│   └── CLAIM_EVIDENCE.md        Part 4g Claim–Evidence matrix (C1–C5)
├── scripts/
│   ├── export_from_repo.py      Exports verified repo outputs into results/raw/ and results/logs/
│   ├── aggregate.py             Generates all results/tables/*.{csv,tex} and results/processed/*.csv
│   ├── make_figures.py          Generates all results/figures/*.{pdf,png}
│   ├── paper_style.py           Shared Okabe–Ito palette, markers/linestyles, serif >= 7–8 pt typography
│   └── reproduce_all.py         One-command cross-platform regeneration & manifest validation
├── Makefile                     `make results` regenerates all tables and figures
├── reproduce.sh                 POSIX shell equivalent of `make results`
└── requirements-results.txt     Pinned Python dependencies for table/figure regeneration
```

## 2. Environment & Versions

- **OS & Hardware:** Windows 11 64-bit, 12th Gen Intel Core i5-12450H (12 logical threads), 15.63 GB RAM.
- **Python & Results Stack:** Python `3.12.13`, `numpy`, `pandas`, `scipy`, `matplotlib`, `jinja2`, `pyyaml` (see `results/logs/environment_and_machine.json` for exact versions).
- **ML & Blockchain Stack:** `LightGBM 4.7.0`, `XGBoost`, `scikit-learn 1.9.1`, `Optuna 5.0.0`, `SHAP 0.54.1`, `Vyper 0.4.3`, `web3.py 8.0.0`, `hypothesis 6.170.15`, `pytest 9.2.0`.
- **WDAC Note on Local PyEVM Re-runs:** On this workstation, Windows Application Control blocks loading `.venv/Lib/site-packages/Crypto/Protocol/_scrypt.pyd` (`WinError 4551`). Therefore, `T3-01_functional.csv` and `T4_security.csv` use the sanctioned Part 4c CSV format derived verbatim from `reports/contract_coverage.md` (`5120e68`, `2026-11-21`: 61 passed in 286.28 s) and live Sepolia receipts (`results/E5_summary.json`). See `results/logs/wdac_environment_note.txt`.

## 3. One-Command Regeneration

From inside `final_report/is355-week5-results/`:

```bash
# Cross-platform Python (recommended on Windows & Linux/macOS)
../../.venv/Scripts/python.exe scripts/reproduce_all.py

# Or via GNU Make / bash
make results
bash reproduce.sh
```

To re-export `results/raw/` and `results/logs/` from the parent repository's outputs:

```bash
../../.venv/Scripts/python.exe scripts/export_from_repo.py
```

## 4. Dataset Provenance (Large Raw Data Excluded)

Large source CSVs/archives stay outside this results package (`data/raw/` in the main repository). Exact SHA-256 hashes and sizes are recorded in `results/logs/dataset_checksums.json`:

| Dataset | Version / Commit | Download Date | SHA-256 (first 16 hex) | Source |
|---|---|---|---|---|
| `DS_deployed_bytecode.csv` (7,446 contracts) | `dcf6027` | 2026-11-13 | `73e182618d267390...` | [x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) |
| `DS_full_bytecode.csv` (7,446 contracts) | `dcf6027` | 2026-11-13 | `4d379f8593d9392c...` | [x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) |
| `bytecode_opcode_8k.csv` (7,962 contracts) | `dcf6027` | 2026-11-13 | `e6d867b930409081...` | [x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) |
| `address_without_byt.csv` (209 rows) | `dcf6027` | 2026-11-13 | `2b269b8d1bda46f1...` | [x-spide-smart-ponzi-detection](https://github.com/LucaPennella/x-spide-smart-ponzi-detection) |
| `ponzi-addresses.csv` (184 rows) | `master` | 2026-11-13 | `306af856423eae51...` | [ethereum-ponzi](https://github.com/blockchain-unica/ethereum-ponzi/blob/master/ponzi-addresses.csv) |
| `Ponzi.zip` / `non-Ponzi.zip` | `main` | 2026-11-13 | Recorded in `dataset_checksums.json` | [PonziGuard](https://github.com/PonziDetection/PonziGuard/tree/main/dataset) |

## 5. Result Inventory & GitHub Tagging

See `results/RESULTS_MANIFEST.csv` for all **31 Result IDs (`R1`–`R31`)** spanning 17 tables, 8 figures, and 6 headline numbers.
Before final Week 5 submission on GitHub (`https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G`), commit the results package cleanly and create the immutable tag `v1.0-report`.

Current 3 December validation supersedes the historical WDAC note above: 61 tests pass with 250 fuzz traces; JUnit and repetition metadata are included. Manual UI remains 1/5, and local five-case stage timings are separate diagnostics (R31).
