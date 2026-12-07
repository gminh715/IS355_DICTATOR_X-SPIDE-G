# Documentation

This directory is the home for maintained project documentation, research manuscripts, and course archives. Commands in the guides run from the repository root unless stated otherwise.

## Start here

| Purpose | Document |
|---|---|
| Understand the study and its findings | [Research report](reports/final_report.md) |
| Install, reproduce experiments, or run tests | [Reproducibility and development](reproducibility.md) |
| Run the web demonstration | [DeFi Firewall guide](guides/defi_firewall_demo_guide.md) |
| Build the course submission | [Week 5 workflow](week5/README.md) |
| Find authors and responsibilities | [Team](team.md) |

## Design and research protocol

- [System design](design/design_v2.md)
- [Threat model](design/threat_model.md)
- [Contract specification](design/contract_spec.md)
- [Security review](design/security_review.md)
- [Canonical evidence schema](design/evidence_schema_v1.md)
- [Pre-registration](research/preregistration.md)
- [Claim–evidence matrix](research/CLAIM_EVIDENCE.md)
- [Deviations and evidence boundaries](research/DEVIATIONS.md)
- [Current evidence status and frozen annotations](research/evidence_status.md)
- [Historical Windows environment note](research/wdac_environment_note.txt)

## Detailed reports

- [Data audit](reports/data_audit.md)
- [RQ1: baseline reproduction and clone leakage](reports/rq1_reproduction.md)
- [RQ2: structural features and explainability](reports/rq2_results.md)
- [RQ3: on-chain evaluation](reports/rq3_onchain.md)
- [Contract coverage](reports/contract_coverage.md)
- [Traceability matrix](reports/traceability_matrix.md)
- [Defense Q&A](reports/defense_qa.md)
- [Feedback response and evidence/scope decisions](reports/feedback_response.md)

## Manuscripts and archives

- LNCS manuscript: [LaTeX source](week5/report/main.tex), [bibliography](week5/report/references.bib), and [build workflow](week5/README.md).
- Week 5 presentation: [editable slide source](week5/slides_source.pptx).
- Earlier course material: [Week 4 report](archive/4_DICTATOR_IS355_Week4.docx) and [Week 5 feedback and summaries](archive/week5/).

## Source ownership

Keep explanations and manuscript sources in `doc/`. Keep datasets, raw observations, machine-readable summaries, result tables, and generated scientific figures in their existing data directories. The data audit summary is [results/data_audit_summary.json](../results/data_audit_summary.json).

The root README is a short entry point. Research findings live in the reports; operating commands live in the guides. Submission mirrors, copied figures, compiled LNCS PDFs, and release ZIPs are generated under `build/week5/` instead of being maintained as duplicate sources.

Frozen raw observations and historical logs retain their original bytes and may mention old paths. Resolve those locators as follows:

| Historical path | Current source |
|---|---|
| `docs/<name>.md` | `doc/design/<name>.md`, except the protocol and demo guide listed above |
| `reports/<name>.md` | `doc/reports/<name>.md` |
| `reports/data_audit_summary.json` | `results/data_audit_summary.json` |
| `results/CLAIM_EVIDENCE.md`, `results/DEVIATIONS.md` | `doc/research/` |
| `results/logs/contract_coverage_v1.1.md` | `doc/reports/contract_coverage.md` |
| `final_report/IS355_Week5_Report_LNCS_Template/` | `doc/week5/report/` |
| `final_report/is355-week5-results/` | Generated `build/week5/is355-week5-results/` |
| `week5_report/` | `doc/archive/week5/` |
| `app/streamlit_app.py`, `signer/index.html` | Retired historical UI/signer, absent from the current checkout. Current interface sources are `web/src/` and `src/firewall_api/`; use the demo guide above. Historical UI evidence does not validate this replacement. |

Use [check_documentation.py](../scripts/check_documentation.py) to check local documentation links and manuscript assets after reorganizing files.

The [reproduction guide](reproducibility.md) separates artifact checks, regeneration and research execution. `scripts.run_all --mode verify` / `make verify` include E1 refitting and local gas/tests; the manifest-only command is `scripts/reproduce_all.py --validate-only` / `make validate-results`. Historical commands in archived logs are provenance, not current quick-start instructions.

Current local handoff: [Phase 8 execution](plans/phase8_execution.md), [feedback response and final artifact locators](reports/feedback_response.md#liên-kết-nguồn-và-bàn-giao-sau-phase-8), and [SHA-256 receipt](../build/completion/phase8_artifacts.json).
