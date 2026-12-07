# X-SPIDE-G 1.0 paper and slides

Edit [main.tex](main.tex), [references.bib](references.bib) and [slides_source.pptx](slides_source.pptx). The official Springer `llncs.cls` sets the layout. `splncs04-unsrt.bst` numbers references by first citation while retaining Springer entry formatting; `cite` sorts numeric citation groups. The limit is 15 pages including references, with no appendix.

The manuscript reads canonical figures from `results/figures/`; tables are backed by `results/tables/`. Build outputs belong under `build/release/1.0/`.

## Build

Run from the repository root after the [artifact checks](../reproducibility.md#1-check-existing-artifacts):

```powershell
.\.venv\Scripts\python.exe -B scripts/prepare_release.py
.\.venv\Scripts\python.exe -B scripts/build_slides.py
.\.venv\Scripts\python.exe -B scripts/build_release.py --compile-only
.\.venv\Scripts\python.exe -B scripts/export_slides.py --input build/release/1.0/X-SPIDE-G-1.0_Slides.pptx --pdf build/release/1.0/X-SPIDE-G-1.0_Slides.pdf --images build/release/1.0/render/slides
# Render the report and inspect all pages and slides.
# Record reviewed page/slide lists and current hashes in visual_review.json.
.\.venv\Scripts\python.exe -B scripts/prepare_release.py --kit-only
.\.venv\Scripts\python.exe -B scripts/build_release.py --package-only
.\.venv\Scripts\python.exe -B scripts/verify_release.py
```

Compilation requires `pdflatex`, `bibtex` and `pdfinfo` on PATH. The builder calls the repository compile driver with shell escape disabled. Export requires Microsoft PowerPoint and pywin32.

## Package

`prepare_release.py` recreates its generated report and results-kit directories. `--kit-only` keeps the compiled report. Validate the portable kit from its own directory with `python scripts/reproduce_all.py --validate-only`.

The submission ZIP contains report PDF, editable slides and slide PDF, LaTeX ZIP, results-kit ZIP, `SOURCE_PROVENANCE.json` and `SUBMISSION_MANIFEST.json`. The manifest names release `1.0` and hashes every member. The builder rejects changed compiled inputs, mismatched slide exports and incomplete or outdated visual reviews. Source provenance identifies actual input bytes and the base commit.

Recorded outcomes and limitations are stated in [validation](../research/validation.md) and [limitations](../research/limitations.md). Packaging does not add ML, contract or UI evidence.
