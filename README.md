# X-SPIDE-G 1.0

Clone-aware evaluation of smart Ponzi detection and on-chain risk attestation. IS355 · Group 4 – DICTATOR · UIT, VNU-HCM.

Version **1.0** includes the data/ML pipeline, frozen experiment outputs, Vyper registries, React/Starlette demonstration, LNCS manuscript and editable slides. The Week 5 submission tag is `v1.0-report`; the earlier `1.0` tag is retained unchanged.

Start with the [documentation index](doc/README.md), [research report](doc/reports/final_report.md), [reproduction guide](doc/reproducibility.md), or [demo guide](doc/guides/defi_firewall_demo_guide.md).

## Findings and scope

The study compares random and clone-grouped evaluation, opcode representations and explainability, and D1/D2/D3 risk-attestation designs. Registered verdicts are **RQ1/RQ2b inconclusive**, **RQ2a/RQ3a supported**, and **RQ3b rejected**. Exact-grouped E1 baseline results exist for LightGBM only. See [protocol coverage](doc/reports/final_report.md#completed-protocol-and-model-coverage).

[Validation status](doc/research/validation.md) records the evidence limits: S3 was not run, manual UI covers 1/5 planned flows, and D3 full-pipeline latency is unmeasured. Commitments and auditor agreement support evidence verification without certifying prediction accuracy.

## Quick start

Use Python 3.12 from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
.\.venv\Scripts\python.exe -B scripts/check_documentation.py
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
```

On Linux/macOS use `.venv/bin/python`. `make help` lists workflows. `make verify` refits E1 and executes local gas/contracts; use the [artifact checks](doc/reproducibility.md#1-check-existing-artifacts) for saved results. Build the frontend with `npm --prefix web run build` before running the demo or deliverable tests.

## Repository layout

| Path | Contents |
|---|---|
| [doc/](doc/README.md) | Design, protocol, results, guides, manuscript and slides |
| `src/`, `scripts/`, `tests/` | Pipeline, release tools and verification |
| `contracts/`, `web/` | Vyper registries and React demo |
| `data/`, `configs/`, `splits/` | Dataset provenance, settings and frozen partitions |
| `results/`, `figures/`, `models/`, `evidence/` | Measurements, tables, figures, frozen model and canonical evidence |
| `build/release/1.0/` | Generated version 1.0 packages and build/review receipts |

[Paper and slides](doc/paper/README.md) · [Results manifest](results/RESULTS_MANIFEST.csv) · [Claim–evidence matrix](doc/research/CLAIM_EVIDENCE.md) · [Limitations](doc/research/limitations.md) · [Citation](CITATION.cff) · [MIT license](LICENSE).
