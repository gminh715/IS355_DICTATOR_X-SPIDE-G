# X-SPIDE-G 2.0 documentation

| Purpose | Document |
|---|---|
| Study, authors, contributions and results | [Research report](reports/final_report.md) |
| Install, validate or reproduce | [Reproduction guide](reproducibility.md) |
| Run the application | [Demo guide](guides/defi_firewall_demo_guide.md) |
| Build the paper and slides | [Paper workflow](../final_report/paper/README.md) |

## Design and protocol

- [System architecture](design/system.md)
- [Threat model](design/threat_model.md)
- [Contract specification](design/contract_spec.md)
- [Security review](design/security_review.md)
- [Evidence schema](design/evidence_schema.md)
- [Evaluation protocol and acceptance criteria](research/preregistration.md)
- [Claim–evidence matrix](research/CLAIM_EVIDENCE.md)
- [Validation status](research/validation.md)
- [Limitations and protocol deviations](research/limitations.md)
- [Deviation log and Part 0 governance record](../results/DEVIATIONS.md)

## Results

- [Data audit](reports/data_audit.md)
- [RQ1: reproduction and clone-aware evaluation](reports/rq1_reproduction.md)
- [RQ2: representations and explainability](reports/rq2_results.md)
- [RQ3: on-chain evaluation](reports/rq3_onchain.md)
- [Contract coverage](reports/contract_coverage.md)
- [Traceability matrix](reports/traceability_matrix.md)
- [Defense Q&A](reports/defense_qa.md)

Run commands from the repository root. Scientific outputs live in `results/`, `figures/`, `models/` and `evidence/`; generated release files live in `build/release/2.0/`. Check local links and manuscript assets with `python -B scripts/check_documentation.py`.
