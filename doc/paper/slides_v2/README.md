# X-SPIDE-G Week 5 slides, revision 2

Open [the editable deck](X-SPIDE-G_Slides_v2.pptx) or [the presentation PDF](X-SPIDE-G_Slides_v2.pdf).

The deck has **16 main slides** for a suggested **12-minute talk**, followed by **17 appendix slides**. It follows the Part 5 sequence of the Week 5 requirements. Headings use Trebuchet MS and body text uses Calibri, with the navy/blue palette, light panels and academic cover treatment of the supplied SeRel-LightFM PDF. The two institutional marks come from that reference's cover. Tables, text and the workflow remain editable; the eight result figures embed the canonical PNGs unchanged.

The research evidence comes from **`v1.0-report`, commit `d3e3523`**. This is a slide revision, not a new experiment release. The original slide deck, research results, paper and Git tags remain unchanged. The audited deck corrects **RQ1 to Rejected**: the primary E0 F1 gap is 0.033, above the original Week 4 rejection threshold of 0.03. The frozen paper still says Inconclusive; alternative E0 settings do not replace the primary reproduction. The deck therefore reports two Supported, one Inconclusive and two Rejected hypotheses.

The audit also adds an actual T6 result table, separates heterogeneous backend checks from the registered independent UI/batch targets, restores cold/warm gas operations, and adds full T1 metrics (PR-AUC, F1 and positive recall with mean/SD/95% CI), T2 sensitivity and canonical functional groups. A proposed documentation schedule is clearly distinguished from completed work.

**Remaining source gaps:** feedback priorities, deviation decision dates and milestone completion dates are unrecorded in the supplied sources. A dated `results/DEVIATIONS.md` is still absent. S3 is unrun, manual UI is 1/5 planned and the batch records are heterogeneous; these are not repaired by reformatting slides. E6 is a registered sanity-only screen. The deck discloses these limits and does not claim complete Week 5 compliance for the underlying project records.

## Rebuild

Run `scripts/build_slides_v2.cjs` from the repository with Node.js and PptxGenJS available. `SLIDES_NODE_MODULES` may point to a directory containing `pptxgenjs`; `SLIDES_THEME_HELPER` may point to the PPTX skill's `scripts/apply_theme.js` with that module directory also on `NODE_PATH`.

```powershell
node scripts/build_slides_v2.cjs
.\.venv\Scripts\python.exe -B scripts/export_slides.py --input doc/paper/slides_v2/X-SPIDE-G_Slides_v2.pptx --pdf doc/paper/slides_v2/X-SPIDE-G_Slides_v2.pdf --images build/slides-v2/render
```

Export uses Microsoft PowerPoint read-only with macros disabled. Rebuilding replaces only revision 2 outputs and does not fit models or send transactions. The builder checks that tracked results, configurations, contracts and implementation still match the research tag.

Run `python scripts/verify_slides_v2.py` to compare generated PPTX tables and key numbers with canonical evidence, check slide structure and verify all eight embedded result figures. [AUDIT_v2.json](AUDIT_v2.json) records those checks and the remaining source gaps. Office schema, native PowerPoint text-fit and rendered-page inspections complement the data checks.

[RESULTS_MANIFEST_v2.csv](RESULTS_MANIFEST_v2.csv) preserves every original manifest field and adds the v2 slide map. [BUILD_RECEIPT_v2.json](BUILD_RECEIPT_v2.json) records the evidence commit, source hashes, slide plan and suggested presentation durations. Native export and validation records live under `build/slides-v2/`.
