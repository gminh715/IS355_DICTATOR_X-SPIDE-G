# X-SPIDE-G: Week 5 LNCS source

The official Springer llncs class and splncs04 bibliography style are used without layout modifications. The course limit is 15 pages including references, with no appendix. The current local PDF passed the [Phase 8 build/render gate](../../plans/phase8_execution.md): 15 pages including references, all pages visually reviewed. Earlier MiKTeX sandbox failures remain in the historical execution notes.

From the repository root, run `python scripts/build_week5_submission.py --compile-only` to stage and compile the report under `build/week5/`. The distributed source ZIP includes the figures, bibliography, official class/style files, and `release-info.tex` with a base revision label. The submission provenance separately hashes actual source bytes and records dirty state.

The manuscript references canonical figures in `results/figures/` directly; the builder copies only the referenced figures into the standalone package. Tables are written in the manuscript and backed by canonical outputs in `results/tables/`. Detailed run counts, incomplete manual E2E measurements, hypotheses, and historical follow-up dates are stated in Discussion and [DEVIATIONS.md](../../research/DEVIATIONS.md).

Follow the [submission workflow](../README.md) to stage/build under `build/week5/`; it records the build logs and checks the page limit. Artifact-only checks are in the [reproduction guide](../../reproducibility.md#1-check-existing-artifacts). Use `--package-only` after exporting/reviewing slides and recording review hashes; see the workflow for the enforced compilation/export/review receipts. [Artifact SHA-256 values](../../../build/completion/phase8_artifacts.json) identify the final local files.
