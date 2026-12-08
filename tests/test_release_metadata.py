"""Submission builds must identify the actual checkout and preserve existing tags."""
from types import SimpleNamespace
import zipfile

import pytest

from scripts import build_slides
from scripts import release_metadata as metadata


def configure_git(monkeypatch, tmp_path, *, tagged=None, dirty=False):
    head = "a" * 40
    paper = tmp_path / "doc/paper"
    paper.mkdir(parents=True)
    (paper / "main.tex").write_text(r"\newcommand{\repotag}{v1.0-report}", encoding="utf-8")

    def output(command, **kwargs):
        if command[-1] == "refs/tags/v1.0-report^{commit}":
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
    assert metadata.release_identity(tmp_path) == ("v1.0-report", head)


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


def test_slide_build_adds_commit_without_rewriting_other_slides(monkeypatch, tmp_path):
    source = tmp_path / "doc/paper/slides_source.pptx"
    source.parent.mkdir(parents=True)
    anchor = ('<p:sld xmlns:p="p" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
              '<a:p><a:r><a:t>• </a:t></a:r><a:r><a:t>Security: </a:t></a:r>'
              '<a:r><a:t>No private credentials in release files</a:t></a:r></a:p></p:sld>')
    unchanged = b'<p:sld xmlns:p="p"><!-- preserve this slide --></p:sld>'
    with zipfile.ZipFile(source, "w") as deck:
        deck.writestr("ppt/slides/slide17.xml", anchor)
        deck.writestr("ppt/slides/slide1.xml", unchanged)
    monkeypatch.setattr(build_slides, "ROOT", tmp_path)
    monkeypatch.setattr(build_slides, "FIGURES", ())
    monkeypatch.setattr(build_slides, "release_identity", lambda root: ("v1.0-report", "c" * 40))
    build_slides.main()
    with zipfile.ZipFile(tmp_path / "build/release/1.0/X-SPIDE-G-1.0_Slides.pptx") as deck:
        assert b"v1.0-report" in deck.read("ppt/slides/slide17.xml")
        assert b"commit ccccccc" in deck.read("ppt/slides/slide17.xml")
        assert deck.read("ppt/slides/slide1.xml") == unchanged
