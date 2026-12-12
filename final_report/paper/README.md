# X-SPIDE-G 2.0 paper and slides

Edit [main.tex](main.tex), [references.bib](references.bib) and [scripts/build_slides_v2.cjs](../../scripts/build_slides_v2.cjs). The official Springer `llncs.cls` sets the layout. `splncs04-unsrt.bst` numbers references by first citation while retaining Springer entry formatting; `cite` sorts numeric citation groups. The limit is 15 pages including references, with no appendix.

The official presentation deck is **`slides_v2`** ([X-SPIDE-G_Slides_v2.pptx](../slides_v2/X-SPIDE-G_Slides_v2.pptx) / [X-SPIDE-G_Slides_v2.pdf](../slides_v2/X-SPIDE-G_Slides_v2.pdf); 16 main slides + 17 appendix slides). The legacy 23-slide `slides_source.pptx` and `scripts/build_slides.py` from `v1.0-report` were retired in `v2.0-final`.

The manuscript reads canonical figures from `results/figures/`; tables are backed by `results/tables/`. Build outputs belong under `build/release/2.0/`.

The software version is **2.0.1**; the final course submission tag is **`v2.0.1-final`** (inheriting immutable `v2.0-final` at `8134604`, `v1.0-report` at `d3e3523`, and `1.0`). Build from the submission checkout: both builders resolve its actual Git commit, populate the report's `release-info.tex` and the slides' reproducibility line, and reject a checkout that differs from an existing submission tag. The generated LaTeX sources include `release-info.tex` for Overleaf. The report prints the tag and seven-character commit in its abstract footnote, reproducibility subsection and availability statement.

## Build

Run from the repository root after the [artifact checks](../../doc/reproducibility.md#1-check-existing-artifacts):

```powershell
.\.venv\Scripts\python.exe -B scripts/prepare_release.py
node scripts/build_slides_v2.cjs --out build/release/2.0/slides_v2
.\.venv\Scripts\python.exe -B scripts/verify_slides_v2.py --dir build/release/2.0/slides_v2
.\.venv\Scripts\python.exe -B scripts/build_release.py --compile-only
.\.venv\Scripts\python.exe -B scripts/export_slides.py --input build/release/2.0/slides_v2/X-SPIDE-G_Slides_v2.pptx --pdf build/release/2.0/slides_v2/X-SPIDE-G_Slides_v2.pdf --images build/release/2.0/render/slides
# Render the report and inspect all pages and slides.
# Record reviewed page/slide lists and current hashes in build/release/2.0/visual_review.json.
.\.venv\Scripts\python.exe -B scripts/prepare_release.py --kit-only
.\.venv\Scripts\python.exe -B scripts/build_release.py --package-only
.\.venv\Scripts\python.exe -B scripts/verify_release.py
```

Compilation requires `pdflatex`, `bibtex` and `pdfinfo` on PATH. The builder calls the repository compile driver with shell escape disabled. Slide generation requires Node.js and `pptxgenjs` (resolved from `SLIDES_NODE_MODULES`, global/local Node modules, or `build/tools/slides-deps/node_modules`). Export requires Microsoft PowerPoint and pywin32.

## Package

`prepare_release.py` recreates its generated report and results-kit directories under `build/release/2.0/`. `--kit-only` keeps the compiled report. Validate the portable kit from its own directory with `python scripts/reproduce_all.py --validate-only`.

The submission ZIP contains report PDF, editable `slides_v2` PPTX and PDF, LaTeX ZIP, results-kit ZIP (including `results/DEVIATIONS.md`), `SOURCE_PROVENANCE.json` and `SUBMISSION_MANIFEST.json`. The manifest names submission tag `v2.0.1-final`, software version `2.0`, and hashes every member. The builder rejects changed compiled inputs, mismatched slide exports and incomplete or outdated visual reviews. Source provenance identifies actual input bytes and the base commit.

Recorded outcomes and limitations are stated in [results/DEVIATIONS.md](../../results/DEVIATIONS.md), [validation](../../doc/research/validation.md) and [limitations](../../doc/research/limitations.md). Packaging does not add ML, contract or UI evidence.
