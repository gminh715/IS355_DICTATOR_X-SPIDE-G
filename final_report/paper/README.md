# X-SPIDE-G paper and slides

The [compiled paper](main.pdf) accompanies [main.tex](main.tex) and [references.bib](references.bib). The official Springer `llncs.cls` sets the layout. `splncs04-unsrt.bst` numbers references by first citation while retaining Springer entry formatting; `cite` sorts numeric citation groups. The limit is 15 pages including references, with no appendix.

The [10-minute presentation](../slides_10min/X-SPIDE-G_10-Minute_Presentation_EN.pptx) and [web demo video](../demo_video/X-SPIDE-G_Web_Demo_EN.mp4) accompany this paper. The release tag `v2.0.1-final` contains the earlier `slides_v2` deck (16 main slides and 17 appendix slides) and its builder, `scripts/build_slides_v2.cjs`.

The manuscript reads canonical figures from `results/figures/`; tables are backed by `results/tables/`. Build outputs belong under `build/release/2.0/`.

The software version is **2.0.1** and the final course submission tag is **`v2.0.1-final`**. The builders resolve the submission checkout's Git commit, record it in the build metadata and on the slides' reproducibility page, and reject a checkout that differs from an existing submission tag. The paper links to the GitHub repository from the abstract footnote and the code and data availability statement.

## Tagged release build

For the `slides_v2` release workflow, run these commands from the `v2.0.1-final` checkout after the [artifact checks](../../doc/reproducibility.md#1-check-existing-artifacts).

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
