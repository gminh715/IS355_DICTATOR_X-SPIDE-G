"""Build the LNCS PDF and the single Week 5 hand-in archive from frozen sources."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

try:
    from .prepare_week5_release import stage_paper
except ImportError:
    from prepare_week5_release import stage_paper

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "build/week5"
PAPER = FINAL / "report"
STEM = "4_DICTATOR_IS355_Week5"


def package(commit: str) -> Path:
    report = FINAL / f"{STEM}_Report.pdf"
    shutil.copy2(PAPER / "main.pdf", report)
    source = FINAL / f"{STEM}_Report_LaTeX.zip"
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(PAPER.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix in {".tex", ".bib", ".cls", ".bst"} or path.name == "README.md" or path.parent.name == "figures" and path.suffix == ".pdf":
                z.write(path, path.relative_to(PAPER).as_posix())
    shutil.copy2(ROOT / "doc/archive/4_DICTATOR_IS355_Week4.docx", FINAL / "4_DICTATOR_IS355_Week4.docx")
    members = [report, source, FINAL / f"{STEM}_Slides.pptx", FINAL / "4_DICTATOR_IS355_Week4.docx"]
    slide_pdf = FINAL / f"{STEM}_Slides.pdf"
    if slide_pdf.exists(): members.append(slide_pdf)
    archive = FINAL / f"{STEM}.zip"
    receipt = {
        "source_commit": commit,
        "release_tag": re.search(r"\\newcommand\{\\repotag\}\{([^}]+)\}", (PAPER / "main.tex").read_text(encoding="utf-8")).group(1),
        "report_page_limit": 15,
        "repository": "https://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G",
        "compilation": "local pdfLaTeX (Overleaf waived by the user)",
        "evidence_boundaries": "See report Discussion and doc/research/DEVIATIONS.md: manual UI 1/5; S3 not run; local timing diagnostics separate from live latency.",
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
    args = parser.parse_args()
    commit = args.commit or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if not args.package_only:
        stage_paper()
        (PAPER / "release-info.tex").write_text("\\newcommand{\\repocommit}{" + commit[:7] + "}\n", encoding="utf-8")
        for name in ("llncs.cls", "splncs04.bst"):
            if not (PAPER / name).exists():
                location = subprocess.check_output(["kpsewhich", name], text=True).strip()
                if location: shutil.copy2(location, PAPER / name)
        logs = ROOT / "build/week5"; logs.mkdir(parents=True, exist_ok=True)
        for i, command in enumerate((["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"], ["bibtex", "main"], ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"], ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"])):
            proc = subprocess.run(command, cwd=PAPER, capture_output=True, text=True, errors="replace")
            (logs / f"compile-{i}.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
            if proc.returncode: raise RuntimeError(f"Compilation failed: {' '.join(command)}; see build/week5/compile-{i}.txt")
        info = subprocess.check_output(["pdfinfo", str(PAPER / "main.pdf")], text=True)
        pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
        assert pages <= 15, f"LNCS report is {pages} pages, exceeding 15"
        log = (PAPER / "main.log").read_text(encoding="utf-8", errors="replace")
        assert "There were undefined references" not in log and "Citation" not in "\n".join(l for l in log.splitlines() if "undefined" in l)
        print(f"LNCS report: {pages} pages, no unresolved references")
    package(commit)


if __name__ == "__main__": main()
