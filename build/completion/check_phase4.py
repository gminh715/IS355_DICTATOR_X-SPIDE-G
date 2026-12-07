"""Verify Phase 4 preservation, narrow regeneration and artifact checks.

Writes only current Phase 4 receipts, previews, and the four derived outputs
explicitly owned by claim/traceability generators. No research runner is used.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as E

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/completion"
PREVIEW = OUT / "phase4_preview"
DERIVED = {
    "results/tables/Tab_Claim_Evidence.csv",
    "results/tables/Tab_Claim_Evidence.tex",
    "results/traceability_matrix.csv",
}
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")


def now():
    return datetime.now(timezone(timedelta(hours=7))).isoformat()


def read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def save(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numbers(value):
    return re.findall(r"(?<![\w])[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", str(value))


def old_bytes(relative):
    return subprocess.check_output(["git", "show", read("phase4_start.json")["head"] + ":" + relative], cwd=ROOT)


def preserve():
    start = read("phase4_start.json")
    baseline = read("raw_baseline.json")
    assert all((ROOT / p).is_file() and digest(ROOT / p) == h for p, h in baseline.items()), "Original baseline changed"
    snapshot = read("results_snapshot.json")
    fixed = {p: h for p, h in snapshot.items() if p not in DERIVED}
    assert all((ROOT / p).is_file() and digest(ROOT / p) == h for p, h in fixed.items()), "Non-allowlisted result/config changed"
    history = [p for p in start["file_hashes"] if p.startswith("build/completion/")]
    assert all(digest(ROOT/p) == start["file_hashes"][p] for p in history), "Prior completion receipt changed"
    for name in ["doc/week5/report/main.tex", "doc/week5/report/references.bib", "doc/week5/slides_source.pptx", "results/RESULTS_MANIFEST.csv", "configs/T5-01.yaml"]:
        assert digest(ROOT/name) == start["file_hashes"][name], name
    inventory = read("inventory.json")
    for group in ["immutable_inputs", "immutable_observations", "historical"]:
        files = set()
        for name in inventory[group]["roots"]:
            path = ROOT / name
            candidates = [path] if path.is_file() else path.rglob("*") if path.exists() else []
            files.update(p.relative_to(ROOT).as_posix() for p in candidates if p.is_file() and "__pycache__" not in p.parts)
        assert files == set(inventory[group]["files"]), (group, "file set changed")
    return {"original_baseline_files_unchanged": len(baseline), "other_results_and_configs_unchanged": len(fixed), "derived_exceptions": sorted(DERIVED), "prior_completion_records_unchanged": len(history), "immutable_and_historical_file_sets_unchanged": True}


def compare_derived():
    trace = "results/traceability_matrix.csv"
    before = pd.read_csv(io.BytesIO(old_bytes(trace))).fillna("")
    after = pd.read_csv(ROOT / trace).fillna("")
    assert list(before.columns) == list(after.columns)
    assert before.metric_id.tolist() == after.metric_id.tolist()
    for field in before.columns:
        if field in {"metric_name", "reported_value"}:
            assert [numbers(v) for v in before[field]] == [numbers(v) for v in after[field]], field
        else:
            assert before[field].tolist() == after[field].tolist(), field
    claim = "results/tables/Tab_Claim_Evidence.csv"
    old = pd.read_csv(io.BytesIO(old_bytes(claim))).fillna("")
    new = pd.read_csv(ROOT / claim).fillna("")
    for field in ["claim_id", "evidence_result_ids"]:
        assert old[field].tolist() == new[field].tolist(), field
    assert [numbers(c) for c in old.claim] == [numbers(c) for c in new.claim], "Primary claim numbers changed"
    import aggregate
    import build_phase8_traceability as trace_builder
    generated = {}
    original_write = aggregate.write
    try:
        aggregate.write = lambda df, stem, caption: generated.update(df=df, caption=caption)
        aggregate.cmd_claim_evidence(argparse.Namespace())
    finally:
        aggregate.write = original_write
    pd.testing.assert_frame_equal(new, generated["df"], check_exact=True)
    # Recreate TeX in scratch using the actual serializer; compare complete bytes.
    original_table_dir = aggregate.TABLE_DIR
    try:
        aggregate.TABLE_DIR = PREVIEW / "claims"
        aggregate.write(generated["df"], "Tab_Claim_Evidence", generated["caption"])
    finally:
        aggregate.TABLE_DIR = original_table_dir
    assert (ROOT / "results/tables/Tab_Claim_Evidence.tex").read_bytes() == (PREVIEW / "claims/Tab_Claim_Evidence.tex").read_bytes()
    expected_rows = trace_builder.build_traceability_rows(ROOT)
    pd.testing.assert_frame_equal(after, pd.DataFrame(expected_rows).fillna(""), check_exact=True)
    assert (ROOT / "doc/reports/traceability_matrix.md").read_text(encoding="utf-8") == trace_builder.render_traceability_md(expected_rows)
    # Report tables keep their explicitly quoted measurement values. Labels and
    # interpretation prose can change; raw CSV preservation is checked separately.
    reports = ["data_audit.md", "rq1_reproduction.md", "rq2_results.md", "rq3_onchain.md", "final_report.md", "contract_coverage.md"]
    def table_measurements(source):
        rows = "\n".join(line for line in source.splitlines() if line.startswith("|"))
        return Counter(v for v in re.findall(r"`([^`]+)`", rows) if re.fullmatch(r"[-+]?\d[\d., /+−±eE<>=;:%*()\[\]-]*", v))
    for name in reports:
        relative = "doc/reports/" + name
        assert table_measurements(old_bytes(relative).decode("utf-8")) == table_measurements((ROOT/relative).read_text(encoding="utf-8")), relative
    return {"traceability_rows": len(after), "traceability_numeric_values_ids_sources_configs_and_commits_preserved": True, "claim_rows": len(new), "claim_primary_numbers_and_evidence_ids_preserved": True, "report_tables_with_unchanged_quoted_measurement_literals": reports, "missing_evidence_prose": "Manually reviewed against evidence_status.md and C1-C5; additions describe existing evidence/limits, not new measurements.", "canonical_csv_tex_markdown_match_generators": True}


def slide_preview():
    import update_week5_slides as slides
    import sync_week5_content as sync
    scratch = PREVIEW / "slide_root"
    for name in ["doc/week5/slides_source.pptx", "results/raw/T1-01_runs.csv", "results/RESULTS_MANIFEST.csv"]:
        target = scratch / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    shutil.copytree(ROOT / "results/figures", scratch / "results/figures", dirs_exist_ok=True)
    previous_root, previous_sync_root, argv = slides.ROOT, sync.ROOT, sys.argv
    try:
        slides.ROOT = sync.ROOT = scratch
        sys.argv = ["update_week5_slides.py", "--commit", read("phase4_start.json")["head"][:7], "--fuzz-complete"]
        slides.main()
    finally:
        slides.ROOT, sync.ROOT, sys.argv = previous_root, previous_sync_root, argv
    paragraphs = []
    with zipfile.ZipFile(scratch / "build/week5/4_DICTATOR_IS355_Week5_Slides.pptx") as z:
        assert z.testzip() is None
        count = len([p for p in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", p)])
        assert count == 23
        for part in z.namelist():
            if not re.fullmatch(r"ppt/(slides/slide|notesSlides/notesSlide)\d+\.xml", part):
                continue
            for p in E.fromstring(z.read(part)).findall(".//a:p", sync.NS):
                if sync.text(p):
                    paragraphs.append({"part": part, "text": sync.text(p)})
    (PREVIEW / "slide_paragraphs.json").write_text(json.dumps(paragraphs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    forbidden = re.compile(r"EIP-8037|No separate lecturer feedback|by 11 Dec|by 13 Dec|4 Dec before 18|current JUnit|current 250-trace|clone.leakage.free", re.I)
    bad = [p for p in paragraphs if forbidden.search(p["text"])]
    assert not bad, bad
    return {"slides": count, "paragraphs": len(paragraphs), "forbidden_active_status_hits": 0, "visual_review": "not run; source/notes preview only"}


def scan():
    paths = [ROOT / "README.md", ROOT / "CITATION.cff", ROOT / "doc/week5/report/main.tex"]
    paths += sorted(p for area in ["reports", "design", "research"] for p in (ROOT / "doc" / area).rglob("*") if p.suffix in {".md", ".txt"})
    pattern = re.compile(r"8037|Glamsterdam|S3|timestamp|fuzz|1/5|5/5|follow.up|feedback|lecturer|scheduled|before 18|by 11 Dec|by 13 Dec", re.I)
    hits = [{"path": p.relative_to(ROOT).as_posix(), "line": n, "text": line} for p in paths for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if pattern.search(line)]
    save("phase4_scan.json", {"reviewed_files": [p.relative_to(ROOT).as_posix() for p in paths], "hits_for_context_review": hits, "interpretation": "Context reviewed in phase4_execution.md. Frozen preregistration/WDAC text, dated historical targets, negations and source locators are retained, not treated as active claims."})


def record():
    preservation = preserve()
    comparison = compare_derived()
    preview = slide_preview()
    scan()
    changed = subprocess.check_output(["git", "diff", "--name-only", read("phase4_start.json")["head"]], cwd=ROOT, text=True).splitlines()
    changed = [p for p in changed if not p.startswith("build/completion/")]
    added_docs = ["doc/research/evidence_status.md", "doc/plans/phase4_execution.md"]
    source_paths = sorted(set(changed + [p for p in added_docs if (ROOT/p).exists()]))
    checks = read("phase4_checks.json")
    assert all(c["exit_code"] == 0 for c in checks), "Failed command in Phase 4 checks"
    result = {"checked_at": now(), "status": "PASS", "preservation": preservation, "derived_comparison": comparison, "slide_preview": preview, "source_and_output_sha256": {p: digest(ROOT/p) for p in source_paths}, "checks": [{"command": c["command"], "exit_code": c["exit_code"]} for c in checks], "scope": "Phase 4 source/provenance and artifact verification only; no training, experiments, transactions or final package/render checks."}
    save("phase4_verification.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="Do not regenerate canonical outputs or rerun tests; refresh verification/preview receipts")
    args = parser.parse_args()
    PREVIEW.mkdir(parents=True, exist_ok=True)
    preserve()
    if not args.verify_only:
        for name in DERIVED:
            target = PREVIEW / "original" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(old_bytes(name))
        py = str(ROOT / ".venv/Scripts/python.exe")
        commands = [
            [py, "-B", "scripts/aggregate.py", "claim-evidence"],
            [py, "-B", "scripts/build_phase8_traceability.py"],
            [py, "-B", "scripts/check_documentation.py"],
            [py, "-B", "scripts/reproduce_all.py", "--validate-only"],
            [py, "-B", "-m", "pytest", "tests/stats", "tests/models/test_phase2_outputs.py", "tests/models/test_phase4_outputs.py", "tests/models/test_multi_baseline_outputs.py", "tests/data/test_phase1_outputs.py", "tests/contracts/test_phase7_outputs.py", "tests/test_phase8_deliverables.py::test_phase8_traceability_matrix_complete", "-q", "-p", "no:cacheprovider", "--disable-warnings"],
        ]
        checks = []
        for command in commands:
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            checks.append({"checked_at": now(), "command": command, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
            save("phase4_checks.json", checks)
            print(" ".join(command[2:]), "exit", result.returncode, flush=True)
            assert result.returncode == 0, checks[-1]
    record()


if __name__ == "__main__":
    main()
