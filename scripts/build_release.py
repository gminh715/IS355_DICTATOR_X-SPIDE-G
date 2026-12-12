"""Build the LNCS PDF and the single version 2.0 hand-in archive from current sources."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

try:
    from .prepare_release import stage_paper
    from .release_metadata import release_identity
    from .submission_provenance import capture_source, paper_inputs, sha256, validate_paper, validate_slide_export, validate_visual_review
except ImportError:
    from prepare_release import stage_paper
    from release_metadata import release_identity
    from submission_provenance import capture_source, paper_inputs, sha256, validate_paper, validate_slide_export, validate_visual_review

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "build/release/2.0"
PAPER = FINAL / "report"
STEM = "X-SPIDE-G-2.0"


def package(commit: str, slides_receipt: Path, visual_review: Path) -> Path:
    build = json.loads((FINAL / "BUILD_RECEIPT.json").read_text(encoding="utf-8"))
    validate_paper(PAPER, build)
    assert (PAPER / "main.tex").read_text(encoding="utf-8") == (ROOT / "final_report/paper/main.tex").read_text(encoding="utf-8").replace("../../results/figures/", "figures/"), "Stage current manuscript before packaging"
    for asset in (ROOT / "final_report/paper").iterdir():
        if asset.suffix in {".bib", ".cls", ".bst"}:
            assert sha256(asset) == sha256(PAPER / asset.name), f"Stale paper asset: {asset.name}"
    shutil.copy2(ROOT / "final_report/paper/README.md", PAPER / "README.md")
    slides = FINAL / f"{STEM}_Slides.pptx"
    slide_pdf = FINAL / f"{STEM}_Slides.pdf"
    release_v2 = FINAL / "slides_v2"
    v2_dir = release_v2 if (release_v2 / "X-SPIDE-G_Slides_v2.pptx").is_file() and (release_v2 / "X-SPIDE-G_Slides_v2.pdf").is_file() else ROOT / "final_report/slides_v2"
    v2_pptx = v2_dir / "X-SPIDE-G_Slides_v2.pptx"
    v2_pdf = v2_dir / "X-SPIDE-G_Slides_v2.pdf"
    if v2_pptx.is_file() and v2_pdf.is_file():
        shutil.copy2(v2_pptx, slides)
        shutil.copy2(v2_pdf, slide_pdf)
    rendered = json.loads(slides_receipt.read_text(encoding="utf-8"))
    validate_slide_export(slides, slide_pdf, rendered)
    review = json.loads(visual_review.read_text(encoding="utf-8"))
    assert review["report_pages"] == build["pages"], "Review and compiled page counts differ"
    validate_visual_review(PAPER / "main.pdf", slides, slide_pdf, review)
    report = FINAL / f"{STEM}_Report.pdf"
    shutil.copy2(PAPER / "main.pdf", report)
    source = FINAL / f"{STEM}_Report_LaTeX.zip"
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(PAPER.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix in {".tex", ".bib", ".cls", ".bst"} or path.name == "README.md" or path.parent.name == "figures" and path.suffix == ".pdf":
                z.write(path, path.relative_to(PAPER).as_posix())
    kit = FINAL / f"{STEM}_Results_Kit.zip"
    kit_root = FINAL / "results-kit"
    assert (kit_root / "results/RESULTS_MANIFEST.csv").is_file(), "Stage the portable kit first"
    with zipfile.ZipFile(kit, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(kit_root.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                z.write(path, path.relative_to(kit_root).as_posix())
    provenance = FINAL / "SOURCE_PROVENANCE.json"
    snapshot = capture_source(ROOT, commit)
    provenance.write_text(json.dumps({"source_snapshot": snapshot, "report_build": build, "slide_export": rendered, "visual_review": review}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    members = [report, source, slides, slide_pdf, kit, provenance]
    archive = FINAL / f"{STEM}.zip"
    receipt = {
        "source_commit": commit,
        "source_commit_role": "Base revision label, not a claim that HEAD alone represents dirty source bytes",
        "source_snapshot_sha256": snapshot["sha256"],
        "source_tree_dirty": snapshot["dirty"],
        "release_kind": "X-SPIDE-G 2.0",
        "release_tag": re.search(r"\\newcommand\{\\repotag\}\{([^}]+)\}", (PAPER / "main.tex").read_text(encoding="utf-8")).group(1),
        "release_tag_role": "Immutable final course project submission tag",
        "report_page_limit": 15,
        "repository": "https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G",
        "compilation": "Local pdfLaTeX/BibTeX via repository compile skill driver, shell escape disabled",
        "evidence_boundaries": "See report Discussion, results/DEVIATIONS.md, and doc/research/limitations.md: S3 single 80/20 deployment-block holdout (not rolling-origin); manual UI 1/5; E6 sanity-only (10 unseen Ponzi); D3 batch latency unmeasured.",
        "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in members},
    }
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for member in members: z.write(member, member.name)
        z.writestr("SUBMISSION_MANIFEST.json", json.dumps(receipt, indent=2))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
    print(f"Created {archive} ({archive.stat().st_size:,} bytes)")
    return archive


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit")
    parser.add_argument("--package-only", action="store_true")
    parser.add_argument("--compile-only", action="store_true")
    parser.add_argument("--slides-receipt", type=Path, default=ROOT / "build/release/2.0/render/slides/export_receipt.json")
    parser.add_argument("--visual-review", type=Path, default=ROOT / "build/release/2.0/visual_review.json")
    args = parser.parse_args()
    assert not (args.package_only and args.compile_only), "Choose compile-only or package-only"
    tag, commit = release_identity(ROOT, args.commit)
    if not args.package_only:
        stage_paper()
        (PAPER / "release-info.tex").write_text("\\newcommand{\\repocommit}{" + commit[:7] + "}\n", encoding="utf-8")
        for name in ("llncs.cls", "splncs04.bst"):
            if not (PAPER / name).exists():
                location = subprocess.check_output(["kpsewhich", name], text=True).strip()
                if location: shutil.copy2(location, PAPER / name)
        logs = ROOT / "build/release/2.0"; logs.mkdir(parents=True, exist_ok=True)
        driver = ROOT / ".agents/skills/latex-paper-en/scripts/compile.py"
        command = [sys.executable, "-B", str(driver), str(PAPER / "main.tex"), "--recipe", "pdflatex-bibtex"]
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        (logs / "compile-current.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
        if proc.returncode:
            raise RuntimeError("Compilation failed; see build/release/2.0/compile-current.txt")
        info = subprocess.check_output(["pdfinfo", str(PAPER / "main.pdf")], text=True)
        pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
        assert pages <= 15, f"LNCS report is {pages} pages, exceeding 15"
        log = (PAPER / "main.log").read_text(encoding="utf-8", errors="replace")
        assert "There were undefined references" not in log and "Citation" not in "\n".join(l for l in log.splitlines() if "undefined" in l)
        (FINAL / "BUILD_RECEIPT.json").write_text(json.dumps({"inputs": paper_inputs(PAPER), "pdf_sha256": sha256(PAPER / "main.pdf"), "pages": pages, "references_resolved": True, "driver": driver.relative_to(ROOT).as_posix(), "driver_sha256": sha256(driver), "command": command, "exit_code": proc.returncode, "shell_escape": False}, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"LNCS report: {pages} pages, no unresolved references; {tag}, commit {commit[:7]}")
    if not args.compile_only:
        package(commit, args.slides_receipt, args.visual_review)


if __name__ == "__main__": main()
