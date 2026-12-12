"""Exercise paper staging and results-kit assembly without retired course files."""
from pathlib import Path
import json
import zipfile

from scripts import prepare_release as release
from scripts import build_release as builder
from scripts import submission_provenance as provenance


def write(root: Path, name: str, content: str) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def configure(monkeypatch, root: Path) -> tuple[Path, Path]:
    paper = root / "build/release/2.0/report"
    kit = root / "build/release/2.0/results-kit"
    monkeypatch.setattr(release, "ROOT", root)
    monkeypatch.setattr(release, "SOURCE", root / "final_report/paper")
    monkeypatch.setattr(release, "PAPER", paper)
    monkeypatch.setattr(release, "KIT", kit)
    return paper, kit


def test_stage_paper_resolves_figures_from_flat_source_folder(tmp_path, monkeypatch):
    paper, _ = configure(monkeypatch, tmp_path)
    write(tmp_path, "final_report/paper/main.tex", r"\includegraphics{../../results/figures/chart.pdf}")
    for name in ("README.md", "references.bib", "llncs.cls", "splncs04-unsrt.bst"):
        write(tmp_path, f"final_report/paper/{name}", name)
    write(tmp_path, "final_report/paper/slides_v2/X-SPIDE-G_Slides_v2.pptx", "official slides")
    figure = write(tmp_path, "results/figures/chart.pdf", "canonical figure")
    write(tmp_path, "build/release/2.0/report/stale.tex", "previous staging")

    release.stage_paper()

    assert (paper / "main.tex").read_text() == r"\includegraphics{figures/chart.pdf}"
    assert (paper / "figures/chart.pdf").read_bytes() == figure.read_bytes()
    assert (paper / "splncs04-unsrt.bst").is_file()
    assert not (paper / "slides_v2").exists()
    assert not (paper / "stale.tex").exists()


def test_kit_only_assembles_current_docs_and_preserves_compiled_report(tmp_path, monkeypatch):
    paper, kit = configure(monkeypatch, tmp_path)
    for category in ("design", "research", "reports", "guides"):
        write(tmp_path, f"doc/{category}/current.md", category)
    for name in ("README.md", "reproducibility.md"):
        write(tmp_path, f"doc/{name}", name)
    for name in ("aggregate.py", "make_figures.py", "paper_style.py", "reproduce_all.py"):
        write(tmp_path, f"scripts/{name}", name)
    for name in ("requirements-results.txt", "Makefile"):
        write(tmp_path, name, name)
    write(tmp_path, "configs/T1.yaml", "frozen configuration")
    write(tmp_path, "results/RESULTS_MANIFEST.csv", "result_id,file")
    write(tmp_path, "results/DEVIATIONS.md", "dated deviations log")
    write(tmp_path, "results/raw/observations.csv", "archived observations")
    write(tmp_path, "results/unrelated_model_output.csv", "outside portable kit")
    write(tmp_path, "build/release/2.0/results-kit/doc/plans/stale.md", "old plan")
    compiled = write(tmp_path, "build/release/2.0/report/main.pdf", "reviewed PDF")

    release.sync_package(stage_report=False)

    assert compiled.read_text() == "reviewed PDF"
    for category in ("design", "research", "reports", "guides"):
        assert (kit / f"doc/{category}/current.md").read_text() == category
    assert (kit / "results/raw/observations.csv").read_text() == "archived observations"
    assert (kit / "results/DEVIATIONS.md").read_text() == "dated deviations log"
    assert not (kit / "results/unrelated_model_output.csv").exists()
    assert not (kit / "doc/plans").exists()
    assert not (kit / "doc/archive").exists()
    assert not (kit / "doc/team.md").exists()


def test_release_package_needs_only_current_sources(tmp_path, monkeypatch):
    paper, kit = configure(monkeypatch, tmp_path)
    final = paper.parent
    monkeypatch.setattr(builder, "ROOT", tmp_path)
    monkeypatch.setattr(builder, "PAPER", paper)
    monkeypatch.setattr(builder, "FINAL", final)
    monkeypatch.setattr(builder, "capture_source", lambda root, commit: {"sha256": "test-source", "dirty": False})
    write(tmp_path, "final_report/paper/main.tex", r"\newcommand{\repotag}{v2.0-final}")
    write(tmp_path, "final_report/paper/README.md", "Version 2.0")
    release.stage_paper()
    report = write(tmp_path, "build/release/2.0/report/main.pdf", "synthetic compiled test fixture")
    write(tmp_path, "build/release/2.0/results-kit/results/RESULTS_MANIFEST.csv", "result_id,file")
    slides = write(tmp_path, "final_report/slides_v2/X-SPIDE-G_Slides_v2.pptx", "")
    with zipfile.ZipFile(slides, "w") as package:
        package.writestr("ppt/slides/slide1.xml", "<slide/>")
    slide_pdf = write(tmp_path, "final_report/slides_v2/X-SPIDE-G_Slides_v2.pdf", "synthetic export fixture")
    build = {"inputs": provenance.paper_inputs(paper), "pdf_sha256": provenance.sha256(report), "pages": 1, "references_resolved": True}
    (final / "BUILD_RECEIPT.json").write_text(json.dumps(build))
    export = {"pptx_sha256": provenance.sha256(slides), "pdf_sha256": provenance.sha256(slide_pdf), "images": {"slide-01.png": "test-image"}}
    review = {"report_sha256": provenance.sha256(report), "pptx_sha256": provenance.sha256(slides), "slides_pdf_sha256": provenance.sha256(slide_pdf), "report_pages": 1, "report_pages_reviewed": [1], "slides_reviewed": [1], "status": "PASS"}
    export_path = write(tmp_path, "export.json", json.dumps(export))
    review_path = write(tmp_path, "review.json", json.dumps(review))

    archive = builder.package("test-base", export_path, review_path)

    with zipfile.ZipFile(archive) as package:
        receipt = json.loads(package.read("SUBMISSION_MANIFEST.json"))
        assert receipt["release_tag"] == "v2.0-final"
        assert receipt["release_kind"] == "X-SPIDE-G 2.0"
        assert len(package.namelist()) == 7
        assert not any("Week4" in name or "FEEDBACK" in name for name in package.namelist())
        for name, digest in receipt["files"].items():
            assert provenance.sha256(final / name) == digest
