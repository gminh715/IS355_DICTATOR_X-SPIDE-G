# X-SPIDE-G: Week 5 LNCS source

The official Springer llncs class and splncs04 bibliography style are used without layout modifications. The report has at most 15 pages including references and has no appendix.

From the repository root, run `python scripts/build_week5_submission.py` to stage, compile, and package the report under `build/week5/`. The distributed source ZIP includes the figures, bibliography, official class/style files, and `release-info.tex` with the source commit.

The manuscript references canonical figures in `results/figures/` directly; the builder copies only the referenced figures into the standalone package. Tables are written in the manuscript and backed by canonical outputs in `results/tables/`. Detailed run counts, incomplete manual E2E measurements, hypotheses, and historical follow-up dates are stated in Discussion and [DEVIATIONS.md](../../research/DEVIATIONS.md).

For a manual build, run `pdflatex main`, `bibtex main`, `pdflatex main`, and `pdflatex main` from this directory or the generated standalone source directory.
