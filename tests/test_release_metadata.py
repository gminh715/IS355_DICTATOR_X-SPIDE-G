"""Submission builds must identify the actual checkout and preserve existing tags."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import release_metadata as metadata

ROOT = Path(__file__).resolve().parents[1]


def configure_git(monkeypatch, tmp_path, *, tagged=None, dirty=False):
    head = "a" * 40
    paper = tmp_path / "final_report/paper"
    paper.mkdir(parents=True)
    (paper / "main.tex").write_text(r"\newcommand{\repotag}{v2.0-final}", encoding="utf-8")

    def output(command, **kwargs):
        if command[-1] == "refs/tags/v2.0-final^{commit}":
            return tagged
        if command[-1] == "other^{commit}":
            return "b" * 40
        return head

    def run(command, **kwargs):
        code = int(dirty) if command[1] == "diff" else int(tagged is None)
        return SimpleNamespace(returncode=code)

    monkeypatch.setattr(metadata.subprocess, "check_output", output)
    monkeypatch.setattr(metadata.subprocess, "run", run)
    return head


def test_annotated_submission_tag_resolves_to_checkout(monkeypatch, tmp_path):
    head = configure_git(monkeypatch, tmp_path, tagged="a" * 40)
    assert metadata.release_identity(tmp_path) == ("v2.0-final", head)


def test_build_rejects_commit_different_from_checkout(monkeypatch, tmp_path):
    configure_git(monkeypatch, tmp_path)
    with pytest.raises(ValueError, match="Check out"):
        metadata.release_identity(tmp_path, "other")


@pytest.mark.parametrize("tagged,dirty,message", [
    ("b" * 40, False, "another commit"),
    ("a" * 40, True, "Tracked sources differ"),
])
def test_existing_submission_tag_cannot_label_other_sources(monkeypatch, tmp_path, tagged, dirty, message):
    configure_git(monkeypatch, tmp_path, tagged=tagged, dirty=dirty)
    with pytest.raises(ValueError, match=message):
        metadata.release_identity(tmp_path)


def test_slides_v2_receipt_matches_paper_repotag():
    tex = (ROOT / "final_report/paper/main.tex").read_text(encoding="utf-8")
    receipt = json.loads((ROOT / "final_report/slides_v2/BUILD_RECEIPT_v2.json").read_text(encoding="utf-8"))
    tag = receipt["evidence_tag"]
    assert rf"\newcommand{{\repotag}}{{{tag}}}" in tex
    assert receipt["main_slides"] == 16
    assert receipt["appendix_slides"] == 17
    assert receipt["main_talk_seconds"] == 720
    assert sum(item["seconds"] for item in receipt["slides"][:16]) == 720
