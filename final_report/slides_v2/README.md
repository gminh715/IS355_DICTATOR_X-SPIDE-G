# X-SPIDE-G 2.0 Official Slides (`slides_v2`)

Open [the editable deck](X-SPIDE-G_Slides_v2.pptx) or [the presentation PDF](X-SPIDE-G_Slides_v2.pdf).

The deck has **16 main slides** for a suggested **12-minute talk**, followed by **17 appendix slides**. It follows the Part 5 sequence of the Week 5 requirements and serves as the sole official deck for release `v2.0-final`. Headings use Trebuchet MS and body text uses Calibri, with the navy/blue palette, light panels and academic cover treatment of the supplied SeRel-LightFM PDF. Tables, text and the workflow remain editable; the eight result figures embed the canonical PNGs unchanged.

The `v2.0-final` build synchronizes **RQ1 = `Inconclusive`** with `final_report/paper/main.tex` after isolating X-SPIDE's `-0.033` primary F1 gap to the 72/76 opcode column-name swap in `1009_best_features_SHAP.ipynb` (`E0_1009_47feats_notebook_bug`: `F1 = 0.8669`, `ROC-AUC = 0.9773`), incorporates the completed **`S3` temporal holdout** (`100%` creation-block coverage, `E1 PR-AUC = 0.8451`, `E4c PR-AUC = 0.8646`), exports all `24/24` mixed-label near-clone groups, drops unverified `EIP-8037` causal attribution, and links directly to the dated [results/DEVIATIONS.md](../../results/DEVIATIONS.md). The deck therefore reports two Supported (`RQ2a`, `RQ3a`), two Inconclusive (`RQ1`, `RQ2b`) and one Rejected (`RQ3b`) hypotheses.

**Remaining boundaries:** no separate Week 4 lecturer feedback file was archived (tracked via `4_DICTATOR_IS355_Week4.docx`); `S3` is a single 80/20 deployment-block cut rather than multi-origin rolling CV; manual UI remains `1/5` planned and `T6-02` batch records span heterogeneous environments; `E6` remains a registered sanity-only screen (`10` unseen Ponzi); and `D3` batch-accumulation latency remains unmeasured.

## Rebuild

Run `scripts/build_slides_v2.cjs` from the repository root with Node.js and `pptxgenjs` available (`SLIDES_NODE_MODULES`, global/local Node modules, or `build/tools/slides-deps/node_modules`):

```powershell
node scripts/build_slides_v2.cjs
.\.venv\Scripts\python.exe -B scripts/verify_slides_v2.py
.\.venv\Scripts\python.exe -B scripts/export_slides.py --input final_report/slides_v2/X-SPIDE-G_Slides_v2.pptx --pdf final_report/slides_v2/X-SPIDE-G_Slides_v2.pdf --images build/release/2.0/render/slides
```

Export uses Microsoft PowerPoint read-only with macros disabled. Rebuilding updates `slides_v2` outputs and does not fit models or send transactions.

`verify_slides_v2.py` compares generated PPTX tables and key numbers with canonical evidence, checks slide structure and verifies all eight embedded result figures. [AUDIT_v2.json](AUDIT_v2.json) records those checks and remaining boundaries. [RESULTS_MANIFEST_v2.csv](RESULTS_MANIFEST_v2.csv) preserves all 32 canonical manifest fields and adds the `v2` slide positions. [BUILD_RECEIPT_v2.json](BUILD_RECEIPT_v2.json) records the release tag, evidence commit, source hashes, slide plan and suggested presentation durations.
