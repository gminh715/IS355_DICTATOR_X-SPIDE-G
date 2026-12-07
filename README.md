# X-SPIDE-G

**Graph-Enhanced Explainable Ponzi Detection and On-Chain Risk Attestation for Ethereum Smart Contracts**

IS355 – Blockchain Technology · Group 4 – DICTATOR · UIT, VNU-HCM.

X-SPIDE-G studies clone leakage and explainable bytecode features for Ethereum Ponzi detection, and records risk evidence through a multi-auditor Vyper registry. The repository includes the research pipeline, frozen experiment outputs, contracts, and a React demonstration app.

Start with the [documentation index](doc/README.md), [research report](doc/reports/final_report.md), or [installation and reproduction guide](doc/reproducibility.md). To run the demonstration, see the [DeFi Firewall guide](doc/guides/defi_firewall_demo_guide.md).

## Quick start

Run from the repository root with Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
.\.venv\Scripts\python.exe scripts/reproduce_all.py --validate-only
```

On Linux/macOS, use `.venv/bin/python` after creating the environment. `make help` lists the available workflows.

## Repository layout

| Path | Contents |
|---|---|
| [doc/](doc/README.md) | Design, research protocol, reports, paper sources, demo guide, and course archives |
| `src/`, `scripts/`, `tests/` | Pipeline, build tools, and verification |
| `contracts/`, `web/` | Vyper registries and React demo |
| `data/`, `configs/`, `splits/` | Dataset provenance, experiment settings, and frozen splits |
| `results/`, `figures/`, `models/`, `evidence/` | Empirical outputs, diagnostics, frozen model, and canonical evidence |
| `build/` | Generated submission packages and local build files (ignored by Git) |

## Research artifacts

- [LNCS manuscript](doc/week5/report/main.tex), [bibliography](doc/week5/report/references.bib), and [submission workflow](doc/week5/README.md).
- [Results manifest](results/RESULTS_MANIFEST.csv), [claim–evidence matrix](doc/research/CLAIM_EVIDENCE.md), and [deviations and evidence boundaries](doc/research/DEVIATIONS.md).
- [Team](doc/team.md), [citation metadata](CITATION.cff), and [MIT license](LICENSE).

Released report and slide binaries are available in the [v1.0.3-report release](https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G/releases/tag/v1.0.3-report).
