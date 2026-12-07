"""Phase 3 preservation, scratch slide generation and source checks.

No training, transactions, canonical table generation or historical log writes.
"""
from datetime import datetime, timezone, timedelta
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/completion"
PREVIEW = OUT / "phase3_preview"
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    start = json.loads((OUT / "phase3_start.json").read_text(encoding="utf-8"))
    protected = {}
    for name in ["raw_baseline.json", "results_snapshot.json"]:
        baseline = json.loads((OUT / name).read_text(encoding="utf-8"))
        bad = [p for p, h in baseline.items() if not (ROOT / p).is_file() or digest(ROOT / p) != h]
        assert not bad, (name, bad)
        protected[name] = len(baseline)
    history = [p for p in start["file_hashes"] if p.startswith("build/completion/")]
    assert all(digest(ROOT / p) == start["file_hashes"][p] for p in history), "Prior completion record changed"
    inventory = json.loads((OUT / "inventory.json").read_text(encoding="utf-8"))
    for group in ["immutable_inputs", "immutable_observations", "historical"]:
        files = set()
        for name in inventory[group]["roots"]:
            path = ROOT / name
            candidates = [path] if path.is_file() else path.rglob("*") if path.exists() else []
            files.update(p.relative_to(ROOT).as_posix() for p in candidates if p.is_file() and "__pycache__" not in p.parts)
        assert files == set(inventory[group]["files"]), (group, "File set changed")
    before = subprocess.check_output(["git", "show", start["head"] + ":doc/week5/report/main.tex"], cwd=ROOT).decode("utf-8")
    after = (ROOT / "doc/week5/report/main.tex").read_text(encoding="utf-8")
    for pattern in [r"\\(?:cite\w*|ref|Cref|label)\{[^}]*\}", r"\\begin\{equation\}.*?\\end\{equation\}"]:
        assert re.findall(pattern, before, re.S) == re.findall(pattern, after, re.S), pattern
    numbers = lambda s: re.findall(r"(?<![\w])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", s)
    tables = lambda s: re.findall(r"\\begin\{table\}.*?\\end\{table\}", s, re.S)
    assert len(tables(before)) == len(tables(after))
    assert [numbers(t) for t in tables(before)] == [numbers(t) for t in tables(after)], "Table values changed"
    md_before = subprocess.check_output(["git", "show", start["head"] + ":doc/reports/final_report.md"], cwd=ROOT).decode("utf-8")
    md_after = (ROOT / "doc/reports/final_report.md").read_text(encoding="utf-8")
    md_numbers = lambda s: [numbers(line) for line in s.splitlines() if line.startswith("|")]
    assert md_numbers(md_before) == md_numbers(md_after), "Research report table values changed"
    allowed = {"CITATION.cff", "doc/week5/report/main.tex", "doc/reports/final_report.md", "scripts/sync_week5_content.py", "doc/plans/phase3_execution.md", "doc/plans/implementation_plan_existing_results.md"}
    changed = [p for p,h in start["file_hashes"].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    assert not set(changed)-allowed, set(changed)-allowed
    title = "X-SPIDE-G: Clone-Aware Evaluation of Smart Ponzi Detection and On-Chain Risk Attestation"
    for name in ["README.md", "doc/reports/final_report.md", "CITATION.cff", "doc/week5/report/main.tex"]:
        assert title in (ROOT / name).read_text(encoding="utf-8"), name
    return {"protected": protected, "immutable_and_historical_file_sets_unchanged": True, "prior_completion_records_unchanged": len(history), "lncs_numeric_tables_unchanged": len(tables(before)), "report_table_numbers_unchanged": True, "citations_references_labels_equations_unchanged": True, "existing_files_changed": changed, "final_source_sha256": {p: digest(ROOT/p) for p in sorted(allowed)}}


def slides():
    scratch = PREVIEW / "slide_root"
    for name in ["doc/week5/slides_source.pptx", "results/raw/T1-01_runs.csv", "results/RESULTS_MANIFEST.csv"]:
        target = scratch / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    shutil.copytree(ROOT / "results/figures", scratch / "results/figures", dirs_exist_ok=True)
    import update_week5_slides as builder
    import sync_week5_content as sync
    builder.ROOT = sync.ROOT = scratch
    sys.argv = ["update_week5_slides.py", "--commit", subprocess.check_output(["git", "rev-parse", "--short=7", "HEAD"], cwd=ROOT, text=True).strip(), "--fuzz-complete"]
    builder.main()
    paragraphs = []
    with zipfile.ZipFile(scratch / "build/week5/4_DICTATOR_IS355_Week5_Slides.pptx") as z:
        assert z.testzip() is None
        parts = [p for p in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", p)]
        assert len(parts) == 23
        for name in z.namelist():
            if not re.fullmatch(r"ppt/(slides/slide|notesSlides/notesSlide)\d+\.xml", name):
                continue
            for p in E.fromstring(z.read(name)).findall(".//a:p", sync.NS):
                if sync.text(p):
                    paragraphs.append({"part": name, "text": sync.text(p)})
    (PREVIEW / "slide_paragraphs.json").write_text(json.dumps(paragraphs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    forbidden = re.compile(r"clone.leakage.free|leak.free|pure .*leakage|causal decomposition|architecture.invarian|loses guard pairs|false positives|Real-time E2E verified", re.I)
    hits = [p for p in paragraphs if forbidden.search(p["text"])]
    assert not hits, hits
    return {"slides": len(parts), "paragraphs": len(paragraphs), "unsupported_phrase_hits": hits, "preview_only": True, "rendered_or_visually_reviewed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-preview", action="store_true", help="Refresh source/slide checks using existing command logs; no test or compile rerun")
    args = parser.parse_args()
    PREVIEW.mkdir(parents=True, exist_ok=True)
    checks = []
    python = str(ROOT / ".venv/Scripts/python.exe")
    commands = [
        [python, "-B", "scripts/check_documentation.py"],
        [python, "-B", "scripts/reproduce_all.py", "--validate-only"],
        [python, "-B", "-m", "pytest", "tests/stats", "tests/models/test_phase2_outputs.py", "tests/models/test_phase4_outputs.py", "tests/models/test_multi_baseline_outputs.py", "tests/data/test_phase1_outputs.py", "-q", "-p", "no:cacheprovider", "--disable-warnings"],
        [python, "-B", ".agents/skills/latex-paper-en/scripts/analyze_logic.py", "doc/week5/report/main.tex", "--motivation-thread"],
        [python, "-B", ".agents/skills/latex-paper-en/scripts/analyze_experiment.py", "doc/week5/report/main.tex", "--section", "results"],
        [python, "-B", ".agents/skills/latex-paper-en/scripts/compile.py", "doc/week5/report/main.tex", "--recipe", "pdflatex", "--outdir", str(PREVIEW / "latex")],
    ]
    preservation_before = verify()
    preview = slides()
    if args.refresh_preview:
        checks = json.loads((OUT / "phase3_checks.json").read_text(encoding="utf-8"))
        commands = []
    for command in commands:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        checks.append({"command": command, "checked_at": datetime.now(timezone(timedelta(hours=7))).isoformat(), "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
        save("phase3_checks.json", checks)
        print(Path(command[2]).name, result.returncode, flush=True)
    preservation_after = verify()
    assert all(c["exit_code"] == 0 for c in checks[:-1]), "A required source/artifact command failed"
    assert "23 passed" in checks[2]["stdout"]
    result = {"checked_at": datetime.now(timezone(timedelta(hours=7))).isoformat(), "content_gate": "PASS", "pdf_build": "BLOCKED" if checks[-1]["exit_code"] else "COMPILED_NOT_VISUALLY_REVIEWED", "source_checks": preservation_after, "slide_preview": preview, "commands": [{"command": c["command"], "exit_code": c["exit_code"]} for c in checks], "scope": "Source narrative and artifact checks; compile is recorded separately from content gate. No new experiments. Final render/package gate belongs to Phase 8."}
    save("phase3_verification.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
