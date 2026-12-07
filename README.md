# X-SPIDE-G: Clone-Aware Evaluation of Smart Ponzi Detection and On-Chain Risk Attestation

IS355 – Blockchain Technology · Group 4 – DICTATOR · UIT, VNU-HCM.

X-SPIDE-G studies clone leakage and explainable bytecode features for Ethereum Ponzi detection, and records risk evidence through a multi-auditor Vyper registry. The repository includes the research pipeline, frozen experiment outputs, contracts, and a React demonstration app.

Start with the [documentation index](doc/README.md), [research report](doc/reports/final_report.md), or [installation and reproduction guide](doc/reproducibility.md). To run the demonstration, see the [DeFi Firewall guide](doc/guides/defi_firewall_demo_guide.md).

## Current completion scope

The current version completes the LNCS course report and its supporting artifacts using the existing datasets, frozen splits/models, ML outputs, gas/latency records, security logs, and evidence. Its three contributions are clone-aware evaluation, representation comparisons on the configurations already run, and verifiable on-chain risk attestation. New experiments, data collection, model training, and contract deployments are outside this completion scope.

Artifact completion is assessed through traceability, numerical consistency, preservation, verification, and synchronized deliverables. The historical hypothesis verdicts remain RQ1/RQ2b **inconclusive**, RQ2a/RQ3a **supported**, and RQ3b **rejected** under their registered criteria. See the report's [scope and verdicts](doc/reports/final_report.md#version-scope-contributions-and-completion) and [protocol-by-model coverage](doc/reports/final_report.md#completed-protocol-and-model-coverage); P2 exact has recorded baseline results for LightGBM only.

The [current evidence status](doc/research/evidence_status.md) distinguishes historical checks from completion checks: S3 was not run (0% creation-block coverage), manual UI remains 1/5, and the 25-trace and 250-trace fuzz records are separate runs. Frozen EIP-8037 annotations do not verify the cause of measured Sepolia gas. Claim/traceability prose is regenerated with unchanged numerical results; final PDF/render/package verification passed in [completion Phase 8](doc/plans/phase8_execution.md) (15 LNCS pages, 23 slides). The [handoff and SHA-256 receipt](build/completion/phase8_artifacts.json) identifies the current local submission bytes.

## Quick start

Run from the repository root with Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe scripts/reproduce_all.py --validate-only
```

On Linux/macOS, use `.venv/bin/python` after creating the environment. `make help` lists the available workflows.

The [three reproduction workflows](doc/reproducibility.md) distinguish artifact checks, table/figure regeneration and research reruns. `make verify` / `scripts.run_all --mode verify` refit E1 by default and execute local gas/contracts; use the documented artifact checks for this completion version. Build React with `npm --prefix web run build` before the deliverable tests; this does not verify an interactive wallet flow.

## Repository layout

| Path | Contents |
|---|---|
| [doc/](doc/README.md) | Design, research protocol, reports, paper sources, demo guide, and course archives |
| `src/`, `scripts/`, `tests/` | Pipeline, build tools, and verification |
| `contracts/`, `web/` | Vyper registries and React demo |
| `data/`, `configs/`, `splits/` | Dataset provenance, experiment settings, and frozen splits |
| `results/`, `figures/`, `models/`, `evidence/` | Empirical outputs, diagnostics, frozen model, and canonical evidence |
| `build/` | Generated submission packages and local build files; selected completion baseline/log files are versioned under `build/completion/` |

## Research artifacts

- [LNCS manuscript](doc/week5/report/main.tex), [bibliography](doc/week5/report/references.bib), and [submission workflow](doc/week5/README.md).
- [Results manifest](results/RESULTS_MANIFEST.csv), [claim–evidence matrix](doc/research/CLAIM_EVIDENCE.md), and [deviations and evidence boundaries](doc/research/DEVIATIONS.md).
- [Team](doc/team.md), [citation metadata](CITATION.cff), and [MIT license](LICENSE).

Released report and slide binaries are available in the [v1.0.3-report release](https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G/releases/tag/v1.0.3-report).
