# Week 5 report and submission

The LNCS manuscript source is in [report/](report/README.md); the editable slide source is [slides_source.pptx](slides_source.pptx). The [Week 4 report](../archive/4_DICTATOR_IS355_Week4.docx) is included in the submission archive.

Run these commands from the repository root, using the project's Python environment:

```powershell
python scripts/reproduce_all.py --validate-only
python scripts/prepare_week5_release.py
python scripts/update_week5_slides.py --fuzz-complete
python scripts/build_week5_submission.py
python scripts/verify_week5_consistency.py
```

To regenerate tables and figures first, run `python scripts/reproduce_all.py` or `make results`. Report compilation requires `pdflatex`, `bibtex`, and `pdfinfo` on PATH.

`prepare_week5_release.py` creates the portable results kit and stages the LNCS sources with the figures referenced by the manuscript. `update_week5_slides.py` builds the deck from its editable source. `build_week5_submission.py` stages the current report sources, compiles the PDF, pins the source commit in `release-info.tex`, and packages the hand-in archive. The optional `--commit <hash>` argument pins a specified source revision.

All generated deliverables go to `build/week5/`, including `report/`, `is355-week5-results/`, the report PDF, slide deck, LaTeX ZIP, and submission ZIP. A slide PDF is optional and is included if present there; the scripts do not generate it. Published PDFs and slides are available in the [v1.0.3-report release](https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G/releases/tag/v1.0.3-report).

The portable kit is generated from canonical `configs/`, standardized `results/`, the relevant `doc/` sources, and the reproduction scripts. Run its `scripts/reproduce_all.py` from inside the kit. Re-exporting observations from upstream model outputs uses `scripts/export_from_repo.py` in the full repository.

Evidence limits remain in [DEVIATIONS.md](../research/DEVIATIONS.md): manual MetaMask UI completion is 1/5; five local timing diagnostics are separate from historical live latency measurements; S3 was not run. Packaging does not perform new experiments or wallet signatures.
