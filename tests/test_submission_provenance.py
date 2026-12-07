"""Reject stale outputs and source drift without running TeX, Office or research."""
import json
import zipfile
from types import SimpleNamespace

import pytest

from scripts import submission_provenance as provenance


def write_deck(path, count=23):
    with zipfile.ZipFile(path, "w") as package:
        for i in range(1, count + 1):
            package.writestr(f"ppt/slides/slide{i}.xml", "<slide/>")


@pytest.mark.parametrize("count", [1, 21])
def test_slide_export_requires_one_render_per_actual_slide(tmp_path, count):
    pptx, pdf = tmp_path / "deck.pptx", tmp_path / "deck.pdf"
    write_deck(pptx, count)
    pdf.write_bytes(b"test export")
    receipt = {"pptx_sha256": provenance.sha256(pptx), "pdf_sha256": provenance.sha256(pdf), "images": {str(i): "hash" for i in range(count)}}
    provenance.validate_slide_export(pptx, pdf, receipt)
    receipt["images"].pop("0")
    with pytest.raises(AssertionError, match="every slide"):
        provenance.validate_slide_export(pptx, pdf, receipt)


def test_source_snapshot_detects_changed_bytes_and_survives_later_commit(tmp_path, monkeypatch):
    (tmp_path / "input.txt").write_text("recorded source", encoding="utf-8")
    monkeypatch.setattr(provenance.subprocess, "check_output", lambda *a, **kw: b"input.txt\0")
    monkeypatch.setattr(provenance.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0))
    files = provenance.source_files(tmp_path)
    snapshot = {"files": files, "sha256": provenance.snapshot_digest(files), "base_commit": "ancestor-label"}
    provenance.validate_source(tmp_path, snapshot)
    (tmp_path / "input.txt").write_text("changed source", encoding="utf-8")
    with pytest.raises(AssertionError, match="sources differ"):
        provenance.validate_source(tmp_path, snapshot)


def test_snapshot_digest_is_order_independent_and_checks_metadata():
    assert provenance.snapshot_digest({"b": "2", "a": "1"}) == provenance.snapshot_digest({"a": "1", "b": "2"})
    assert provenance.snapshot_digest({"a": "1"}) != provenance.snapshot_digest({"a": "2"})


def test_compiled_report_rejects_input_drift_even_when_pdf_is_unchanged(tmp_path):
    (tmp_path / "main.tex").write_text("source", encoding="utf-8")
    (tmp_path / "main.pdf").write_bytes(b"%PDF-current")
    receipt = {"inputs": provenance.paper_inputs(tmp_path), "pdf_sha256": provenance.sha256(tmp_path/"main.pdf"), "pages": 15, "references_resolved": True}
    provenance.validate_paper(tmp_path, receipt)
    (tmp_path / "main.tex").write_text("edited source", encoding="utf-8")
    with pytest.raises(AssertionError, match="inputs changed"):
        provenance.validate_paper(tmp_path, receipt)


def test_slide_pdf_rejects_rebuilt_pptx_with_old_render(tmp_path):
    pptx, pdf = tmp_path/"deck.pptx", tmp_path/"deck.pdf"
    write_deck(pptx)
    pdf.write_bytes(b"current PDF export")
    receipt = {"pptx_sha256": provenance.sha256(pptx), "pdf_sha256": provenance.sha256(pdf), "images": {str(i): "image-hash" for i in range(23)}}
    provenance.validate_slide_export(pptx, pdf, receipt)
    pptx.write_bytes(b"rebuilt deck after a correction")
    with pytest.raises(AssertionError, match="different PPTX"):
        provenance.validate_slide_export(pptx, pdf, receipt)


def test_visual_review_rejects_missing_pages_and_changed_report(tmp_path):
    report, pptx, slides_pdf = [tmp_path/p for p in ("report.pdf", "deck.pptx", "deck.pdf")]
    for p in (report, pptx, slides_pdf):
        p.write_bytes(p.name.encode())
    write_deck(pptx)
    review = {"report_sha256": provenance.sha256(report), "pptx_sha256": provenance.sha256(pptx), "slides_pdf_sha256": provenance.sha256(slides_pdf), "report_pages": 15, "report_pages_reviewed": list(range(1, 16)), "slides_reviewed": list(range(1, 24)), "status": "PASS"}
    provenance.validate_visual_review(report, pptx, slides_pdf, review)
    review["report_pages_reviewed"].pop()
    with pytest.raises(AssertionError, match="review incomplete"):
        provenance.validate_visual_review(report, pptx, slides_pdf, review)
    review["report_pages_reviewed"].append(15)
    report.write_bytes(b"new report")
    with pytest.raises(AssertionError, match="changed since visual"):
        provenance.validate_visual_review(report, pptx, slides_pdf, review)
