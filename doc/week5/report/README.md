# X-SPIDE-G: Week 5 LNCS source

The official Springer llncs class and splncs04 bibliography style are used without layout modifications. The course limit is 15 pages including references, with no appendix. The current PDF/page count and layout remain unverified until the final build/render gate; the earlier MiKTeX failure is recorded in the completion execution notes.

From the repository root, run `python scripts/build_week5_submission.py` to stage, compile, and package the report under `build/week5/`. The distributed source ZIP includes the figures, bibliography, official class/style files, and `release-info.tex` with the source commit.

The manuscript references canonical figures in `results/figures/` directly; the builder copies only the referenced figures into the standalone package. Tables are written in the manuscript and backed by canonical outputs in `results/tables/`. Detailed run counts, incomplete manual E2E measurements, hypotheses, and historical follow-up dates are stated in Discussion and [DEVIATIONS.md](../../research/DEVIATIONS.md).

Follow the [submission workflow](../README.md) to stage/build under `build/week5/`; it records the build logs and checks the page limit. Artifact-only checks are in the [reproduction guide](../../reproducibility.md#1-check-existing-artifacts). A successful source/link test does not verify a compiled PDF or final ZIP provenance.
