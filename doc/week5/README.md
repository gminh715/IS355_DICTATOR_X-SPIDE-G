# Week 5 report and submission

The LNCS manuscript source is in [report/](report/README.md); the editable template is [slides_source.pptx](slides_source.pptx). The [Week 4 report](../archive/4_DICTATOR_IS355_Week4.docx) is included in the submission archive. [Phase 8 execution](../plans/phase8_execution.md) records the verified local handoff: **15 report pages and 23 slides**. [Artifact hashes](../../build/completion/phase8_artifacts.json) identify the final PDFs, PPTX, LaTeX/kit/submission ZIPs and provenance.

For artifact checks without regeneration, start with [reproducibility workflow 1](../reproducibility.md#1-check-existing-artifacts). Run from the full repository root:

```powershell
.\.venv\Scripts\python.exe -B scripts/reproduce_all.py --validate-only
.\.venv\Scripts\python.exe -B scripts/prepare_week5_release.py
.\.venv\Scripts\python.exe -B scripts/update_week5_slides.py --fuzz-complete
.\.venv\Scripts\python.exe -B scripts/build_week5_submission.py --compile-only
# Export the current PPTX to PDF/PNG, render the report and inspect every page.
.\.venv\Scripts\python.exe -B build/completion/export_slides_phase8.py --input build/week5/4_DICTATOR_IS355_Week5_Slides.pptx --pdf build/week5/4_DICTATOR_IS355_Week5_Slides.pdf --images build/completion/phase8_render/slides
# Record review results/hashes in build/completion/phase8_visual_review.json.
# After documentation changes, refresh only the kit, preserving the reviewed PDF:
.\.venv\Scripts\python.exe -B scripts/prepare_week5_release.py --kit-only
.\.venv\Scripts\python.exe -B scripts/build_week5_submission.py --package-only
.\.venv\Scripts\python.exe -B scripts/verify_week5_consistency.py --raw-baseline build/completion/raw_baseline.json
```

The export helper requires Microsoft PowerPoint and pywin32. Report compilation requires `pdflatex`, `bibtex`, and `pdfinfo` on PATH; the builder calls the repository compilation skill driver with shell escape disabled. The earlier sandbox MiKTeX/Office access errors remain historical; the final build/export succeeded with approved native user-cache/COM access, without changing machine security settings. Visual review is a manual gate: record only pages actually read. A changed report/PPTX invalidates the review hashes and requires renewed rendering/review.

`prepare_week5_release.py` deletes/recreates only its owned generated `build/week5/report/` and `build/week5/is355-week5-results/` directories. `--kit-only` refreshes the kit without touching the compiled report. Edit canonical sources first. `update_week5_slides.py --fuzz-complete` selects the historical 3 December confirmation, not a new fuzz run. Regeneration (`python scripts/reproduce_all.py` / `make results`) replaces derived outputs and is separate from validation; it was not needed for the final handoff.

The builder refuses stale compiled inputs, a slide PDF whose export receipt does not match the current PPTX, or an incomplete/outdated visual review. The final ZIP contains report PDF, current PPTX and slide PDF, LaTeX ZIP, results-kit ZIP, feedback response, Week 4 DOCX, `SOURCE_PROVENANCE.json` and `SUBMISSION_MANIFEST.json`. The latter hashes every member. Source provenance records the actual source-file hashes, aggregate snapshot hash, dirty state and build/render receipts. `--commit <hash>` supplies a base revision label; it does not check out that revision. The verifier allows a later commit only while all packaged source bytes still match and the base is an ancestor. The `v1.0.3-report` tag retained in manuscript metadata is a historical reference; this handoff creates no tag, push or published release.

The portable kit mirrors canonical configs, standardized raw/processed/table/figure/log results, current research/design/report/plan/guide documentation and three unchanged feedback PDFs. It is a results-only environment: run `python scripts/reproduce_all.py --validate-only` from inside the kit (31 entries). Documentation links to full-repository code/build receipts refer to the full checkout; the kit is not a clean-clone research environment. Full-repository `scripts/export_from_repo.py` rewrites standardized observations and is outside completion verification.

Evidence limits remain in [DEVIATIONS.md](../research/DEVIATIONS.md): manual MetaMask UI completion is 1/5; five local timing diagnostics are separate from historical live latency; S3 was not run. Packaging adds no new experiment, wallet signature or interactive React UI check.
