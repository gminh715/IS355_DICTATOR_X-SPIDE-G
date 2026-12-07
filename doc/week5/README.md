# Week 5 report and submission

The LNCS manuscript source is in [report/](report/README.md); the editable slide source is [slides_source.pptx](slides_source.pptx). The [Week 4 report](../archive/4_DICTATOR_IS355_Week4.docx) is included in the submission archive.

For artifact checks without regeneration, start with [reproducibility workflow 1](../reproducibility.md#1-check-existing-artifacts). The sequence below belongs to completion Phase 8, after source edits and the feedback-response matrix. Run from the repository root with the project environment:

```powershell
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -B scripts/prepare_week5_release.py
.\.venv\Scripts\python.exe -B scripts/update_week5_slides.py --fuzz-complete
.\.venv\Scripts\python.exe -B scripts/build_week5_submission.py
.\.venv\Scripts\python.exe -B scripts/verify_week5_consistency.py --raw-baseline build/completion/raw_baseline.json
```

Regeneration is a separate writing workflow: `python scripts/reproduce_all.py` / `make results` replaces derived tables, processed summaries and figures. It is not needed for artifact validation. Report compilation requires `pdflatex`, `bibtex`, and `pdfinfo` on PATH. The prior MiKTeX failure remains recorded; existence of source or an older PDF does not verify the current build or 15-page limit.

`prepare_week5_release.py` deletes/recreates only its generated `build/week5/report/` and `build/week5/is355-week5-results/` staging directories, then copies sources and archived results. Edit canonical sources first. `update_week5_slides.py` builds the deck from its editable source; `--fuzz-complete` selects the historical 3 December confirmation, not a new fuzz run. `build_week5_submission.py` stages/compiles/packages the current source bytes and records a commit label. `--commit <hash>` supplies that label; it does not check out the revision. A dirty source tree therefore needs its actual hashes/state recorded for final provenance.

All generated deliverables go to `build/week5/`, including `report/`, `is355-week5-results/`, the report PDF, slide deck, LaTeX ZIP, and submission ZIP. The builder includes an optional slide PDF if present; it does not generate or verify its freshness. Only retain it for packaging after confirming it matches the current deck. Final PDF/slide rendering, page limits, portable-kit checks and ZIP provenance remain Phase 8 gates. Published historical binaries are in the [v1.0.3-report release](https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G/releases/tag/v1.0.3-report).

The portable kit is generated from canonical `configs/`, standardized `results/`, relevant `doc/` sources and reproduction scripts. Run `python scripts/reproduce_all.py --validate-only` from inside the kit to check existing outputs; omit the flag only to regenerate them. Full-repository `scripts/export_from_repo.py` rewrites standardized raw/log records and is outside completion verification.

Evidence limits remain in [DEVIATIONS.md](../research/DEVIATIONS.md): manual MetaMask UI completion is 1/5; five local timing diagnostics are separate from historical live latency measurements; S3 was not run. Packaging does not perform new experiments or wallet signatures.
