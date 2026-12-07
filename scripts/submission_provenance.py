"""Hash actual source bytes and reject stale compilation or slide exports."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import re
import zipfile


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_digest(files: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(files, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def source_files(root: Path) -> dict[str, str]:
    names = subprocess.check_output(["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"], cwd=root).decode("utf-8").split("\0")
    # Build receipts are outputs, not inputs to their own package. Agent skills
    # are tool dependencies; the compilation driver is hashed in BUILD_RECEIPT.
    return {name: sha256(root/name) for name in sorted(set(names)) if name and not name.startswith(("build/", ".agents/")) and (root/name).is_file()}


def capture_source(root: Path, commit: str) -> dict:
    files = source_files(root)
    status = subprocess.check_output(["git", "status", "--porcelain=v1", "--untracked-files=normal"], cwd=root, text=True)
    return {"base_commit": commit, "commit_role": "Base revision label; actual input bytes are identified by the snapshot, including dirty changes", "dirty": bool(status), "status_porcelain": status, "files": files, "sha256": snapshot_digest(files)}


def validate_source(root: Path, snapshot: dict) -> None:
    assert snapshot_digest(snapshot["files"]) == snapshot["sha256"], "Invalid source snapshot digest"
    assert source_files(root) == snapshot["files"], "Current sources differ from packaged snapshot"
    proc = subprocess.run(["git", "merge-base", "--is-ancestor", snapshot["base_commit"], "HEAD"], cwd=root, capture_output=True)
    assert proc.returncode == 0, "Source base is not an ancestor of HEAD"


def paper_inputs(paper: Path) -> dict[str, str]:
    return {p.relative_to(paper).as_posix(): sha256(p) for p in sorted(paper.rglob("*")) if p.is_file() and (p.suffix in {".tex", ".bib", ".cls", ".bst"} or p.parent.name == "figures" and p.suffix == ".pdf")}


def validate_paper(paper: Path, receipt: dict) -> None:
    assert paper_inputs(paper) == receipt["inputs"], "Compiled report inputs changed; recompile"
    assert sha256(paper/"main.pdf") == receipt["pdf_sha256"], "Compiled PDF changed"
    assert 1 <= receipt["pages"] <= 15 and receipt["references_resolved"], "Report gate not satisfied"


def validate_slide_export(pptx: Path, pdf: Path, receipt: dict) -> None:
    assert receipt["pptx_sha256"] == sha256(pptx), "Slide PDF is from a different PPTX; re-export"
    assert receipt["pdf_sha256"] == sha256(pdf), "Slide PDF differs from export receipt"
    assert len(receipt["images"]) == slide_count(pptx), "Expected a rendered image for every slide"


def slide_count(pptx: Path) -> int:
    with zipfile.ZipFile(pptx) as package:
        return sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", name)) for name in package.namelist())


def validate_visual_review(report: Path, pptx: Path, slide_pdf: Path, review: dict) -> None:
    assert review["report_sha256"] == sha256(report), "Report changed since visual review"
    assert review["pptx_sha256"] == sha256(pptx), "PPTX changed since visual review"
    assert review["slides_pdf_sha256"] == sha256(slide_pdf), "Slides PDF changed since review"
    assert 1 <= review["report_pages"] <= 15, "Invalid report review page count"
    assert review["report_pages_reviewed"] == list(range(1, review["report_pages"] + 1)), "Report review incomplete"
    assert review["slides_reviewed"] == list(range(1, slide_count(pptx) + 1)), "Slide review incomplete"
    assert review["status"] == "PASS", "Visual review is not complete"
