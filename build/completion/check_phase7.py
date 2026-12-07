"""Phase 7 response/locator, inventory and preservation receipts; no research runs."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/completion"
ALLOWED_EXISTING = {
    "doc/README.md", "doc/plans/implementation_plan_existing_results.md",
    "doc/research/evidence_status.md", "doc/research/DEVIATIONS.md",
}
STATUSES = {"Đã xử lý", "Đã có một phần/đã làm rõ", "Ngoài phạm vi phiên bản", "Chưa xác minh"}
sys.stdout.reconfigure(encoding="utf-8")


def now():
    return datetime.now(timezone(timedelta(hours=7))).isoformat()


def read(name):
    return json.loads((OUT/name).read_text(encoding="utf-8"))


def save(name, obj):
    (OUT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preserve():
    start = read("phase7_start.json")
    baseline = read("raw_baseline.json")
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in baseline.items()), "Original baseline changed"
    protected = {p: h for p, h in start["file_hashes"].items() if p not in ALLOWED_EXISTING}
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in protected.items()), "Non-allowlisted tracked source/artifact/history changed"
    snapshot = read("results_snapshot.json")
    derived = {"results/tables/Tab_Claim_Evidence.csv", "results/tables/Tab_Claim_Evidence.tex", "results/traceability_matrix.csv"}
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in snapshot.items() if p not in derived)
    inventory = read("inventory.json")
    for group in ["immutable_inputs", "immutable_observations", "historical"]:
        files = set()
        for name in inventory[group]["roots"]:
            path = ROOT/name
            candidates = [path] if path.is_file() else path.rglob("*") if path.exists() else []
            files.update(p.relative_to(ROOT).as_posix() for p in candidates if p.is_file() and "__pycache__" not in p.parts)
        assert files == set(inventory[group]["files"]), (group, "File set changed")
    pdfs = read("phase7_pdf_sources.json")
    assert all(digest(ROOT/p["file"]) == p["sha256"] == start["file_hashes"][p["file"]] for p in pdfs)
    return {"original_baseline_files_unchanged": len(baseline), "results_configs_snapshot_files_accounted_for": len(snapshot), "tracked_results_configs_unchanged": sum(p.startswith(("results/", "configs/")) for p in protected), "prior_completion_files_unchanged": sum(p.startswith("build/completion/") for p in protected), "all_non_allowlisted_tracked_files_unchanged": len(protected), "immutable_historical_file_sets_unchanged": True, "three_feedback_pdfs_unchanged": True, "algorithms_models_contracts_tests_generators_web_and_existing_results_unchanged": True}


def inventory_missing():
    # Limit to maintained checkout sources; generated/dependency/backup/raw trees
    # are not treated as supplied collection scripts or a new survey handoff.
    cmd = ["rg", "--files", "--hidden", "--no-ignore", "-g", "!.git/**", "-g", "!.venv/**", "-g", "!web/node_modules/**", "-g", "!backup/**", "-g", "!.agents/**", "-g", "!build/**", "-g", "!data/raw/**", "-g", "!data/processed/**"]
    paths = subprocess.check_output(cmd, cwd=ROOT, text=True).splitlines()
    paths = [p.replace("\\", "/") for p in paths]
    names = ["lay_thoi_diem_trien_khai.py", "lay_thoi_diem_bigquery.sql", "doi_chieu_hai_nguon.py", "creation.csv", "anomalies.csv", "time_hist.pdf", "external.csv", "mixed_label_clusters.csv", "g1_checklist.md", "lit_search.csv"]
    matches = {name: [p for p in paths if Path(p).name == name] for name in names}
    assert not any(matches.values()), matches
    assert not (ROOT/"e0").exists()
    save("phase7_scope_inventory.json", {"checked_at": now(), "command": cmd, "scope": "Maintained checkout, excluding Git, dependencies, backup, build and raw/processed data directories; no claim about external attachments or remote services", "expected_basenames_and_matches": matches, "e0_directory_present": False, "related_existing_sources": ["src/data/recovery.py", "src/data/audit.py", "src/models/phase4_features.py", "results/data_audit_summary.json"], "interpretation": "Missing proposed collector/survey handoff is documented, not implemented or replaced by old audit outputs."})


def matrix_check():
    path = ROOT/"doc/reports/feedback_response.md"
    text = path.read_text(encoding="utf-8")
    pdfs = {Path(p["file"]).name: p for p in read("phase7_pdf_sources.json")}
    rows = []
    for line in text.splitlines():
        if not line.startswith("| FB-"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        assert len(cells) == 6, cells
        ident, feedback, current, treatment, evidence, status = cells
        assert status in STATUSES
        assert current and treatment and evidence
        refs = []
        for target in re.findall(r"\]\(([^)]+)\)", feedback):
            url = urlsplit(target)
            if not url.path.endswith(".pdf"):
                continue
            source = pdfs[Path(url.path).name]
            assert re.fullmatch(r"page=\d+", url.fragment), (ident, target)
            page = int(url.fragment.split("=")[1])
            assert 1 <= page <= source["pages"], (ident, target)
            refs.append({"pdf": source["file"], "page": page})
        assert refs, (ident, "No PDF page locator")
        assert re.search(r"\]\([^)]+\)", evidence), (ident, "No evidence link")
        rows.append({"id": ident, "feedback_and_locator": feedback, "current_evidence": current, "treatment": treatment, "evidence": evidence, "status": status, "pdf_page_locators": refs})
    assert [r["id"] for r in rows] == [f"FB-{i:02d}" for i in range(1, 25)]
    # These map the plan's required topics to reviewed response rows; semantic
    # judgment is documented in the matrix, not inferred from text matching.
    topics = {"clone terminology": ["FB-01"], "threshold and residual similarity": ["FB-02", "FB-03"], "common test and causal interpretation": ["FB-04"], "P2 model coverage": ["FB-05"], "S3 timestamp and P4/PA2": ["FB-06", "FB-07"], "external and dedup": ["FB-08", "FB-09"], "label auditing": ["FB-10"], "bigram novelty": ["FB-11"], "negative CFG and statistical scope": ["FB-12"], "F1 reproduction": ["FB-13"], "D1 D2 D3 guarantees": ["FB-14", "FB-17"], "latency": ["FB-15"], "gas and EIP attribution": ["FB-16"], "structure abstract": ["FB-18"], "literature verification": ["FB-19"], "roadmap": ["FB-20"], "missing scripts and survey products": ["FB-21", "FB-22"], "reproducibility and final handoff": ["FB-23", "FB-24"]}
    statuses = dict(Counter(r["status"] for r in rows))
    save("phase7_coverage.json", {"checked_at": now(), "rows": rows, "status_counts": statuses, "required_topic_mapping": topics, "source_review": "All 22 pages extracted/read; rendered page contact sheets inspected; row claims cross-checked with local code/docs/artifacts after Phase 6", "pending": "P7.6b: final output links/hashes and FB-24 update after Phase 8. Not a completed package/render gate."})
    return {"feedback_rows": len(rows), "status_counts": statuses, "pdf_sources": len(pdfs), "source_pdf_pages": sum(p["pages"] for p in pdfs.values()), "required_topic_groups": len(topics), "final_handoff_links_pending_phase8": True}


def main():
    preserve()
    inventory_missing()
    coverage = matrix_check()
    py = str(ROOT/".venv/Scripts/python.exe")
    commands = [([py, "-B", "scripts/check_documentation.py"], "Canonical links and LaTeX asset existence"), ([py, "-B", "scripts/reproduce_all.py", "--validate-only"], "Manifest-only; no regeneration"), ([py, "-B", "-m", "pytest", "tests/test_phase8_deliverables.py::test_phase8_traceability_matrix_complete", "-q", "-p", "no:cacheprovider", "--disable-warnings"], "Read-only traceability locator test; not full Phase 8 or research execution"), (["git", "diff", "--check"], "Whitespace check for changed canonical sources")]
    checks = []
    for command, scope in commands:
        started = now()
        r = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        checks.append({"started_at": started, "completed_at": now(), "command": command, "exit_code": r.returncode, "stdout": r.stdout, "stderr": r.stderr, "scope": scope})
        save("phase7_checks.json", checks)
        print(scope, "exit", r.returncode, flush=True)
        assert r.returncode == 0, checks[-1]
    preservation = preserve()
    files = sorted(ALLOWED_EXISTING | {"doc/reports/feedback_response.md", "doc/plans/phase7_execution.md", "build/completion/check_phase7.py", "build/completion/read_phase7_feedback.py"})
    result = {"checked_at": now(), "status": "PASS for response/source scope; P7.6b pending Phase 8", "preservation": preservation, "coverage": coverage, "source_sha256": {p: digest(ROOT/p) for p in files}, "checks": [{"command": c["command"], "exit_code": c["exit_code"]} for c in checks], "scope": "Phase 7 documentation response only; no new research, experiment, web build, PDF compilation or final package validation"}
    save("phase7_verification.json", result)
    print(json.dumps({"preservation": preservation, "coverage": coverage}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
