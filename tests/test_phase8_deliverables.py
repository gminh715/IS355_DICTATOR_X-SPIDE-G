"""Automated exit-gate tests for Phase 8 deliverables, web demo artifacts, and secret hygiene."""

from __future__ import annotations

import csv
from pathlib import Path
import re
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_phase8_reproducibility_files_exist() -> None:
    for rel in (
        "requirements.txt",
        "pyproject.toml",
        "Makefile",
        "scripts/run_all.py",
        "scripts/build_traceability.py",
        "scripts/run_firewall_demo.py",
        "README.md",
    ):
        path = REPO_ROOT / rel
        assert path.exists() and path.stat().st_size > 0, f"Missing or empty reproducibility file: {rel}"

    req_text = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
    for pkg in ("lightgbm==", "py-evm==", "web3==", "eth-tester==", "python-docx==", "python-pptx==", "shap=="):
        assert pkg in req_text, f"Pinned package missing from requirements.txt: {pkg}"
    assert 'sys_platform == "win32"' in req_text

    mk = (REPO_ROOT / "Makefile").read_text(encoding="utf-8")
    for target in ("verify:", "clean-clone-e1:", "test:", "phase8-trace:"):
        assert target in mk


def test_phase8_traceability_matrix_complete() -> None:
    csv_path = REPO_ROOT / "results" / "traceability_matrix.csv"
    md_path = REPO_ROOT / "doc" / "reports" / "traceability_matrix.md"
    assert csv_path.exists() and md_path.exists()

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 35, f"Expected >= 35 traceability entries, found {len(rows)}"
    ids = {r["metric_id"] for r in rows}
    for required_id in ("DATA-01", "DATA-04", "RQ1-02", "RQ1-03", "RQ2-E4b", "STAT-E4b_vs_E1", "RQ3-01", "RQ3-03", "RQ3-04", "RQ3-05"):
        assert required_id in ids, f"Missing required metric ID: {required_id}"

    # Every listed source artifact must exist cleanly in repo
    for row in rows:
        for rel in row["source_file"].split(";"):
            rel_clean = rel.strip()
            assert (REPO_ROOT / rel_clean).exists(), f"Traceability source missing: {rel_clean}"


def test_phase8_final_report_outputs() -> None:
    md = REPO_ROOT / "doc" / "reports" / "final_report.md"
    lncs_source = REPO_ROOT / "final_report" / "paper" / "main.tex"
    for p in (md, lncs_source):
        assert p.exists() and p.stat().st_size > 10_000, f"Final report artifact incomplete: {p}"

    md_text = md.read_text(encoding="utf-8")
    for required_section in (
        "1. Introduction",
        "2. Literature Review",
        "3. Threat Model",
        "4. Data Audit",
        "5. Methodology",
        "6. Experimental Results",
        "7. Discussion: Negative Results",
        "8. Limitations & Future Work",
        "9. Unified References",
    ):
        assert required_section in md_text, f"Missing section in final_report.md: {required_section}"
    assert "[13]" in md_text

    # The LNCS PDF is generated under build/; committed sources must be complete.
    tex = lncs_source.read_text(encoding="utf-8")
    assert re.search(r"\\documentclass(?:\[[^\]]*\])?\{llncs\}", tex)
    assert r"\bibliography{references}" in tex
    assert (lncs_source.parent / "references.bib").stat().st_size > 1_000
    assert (lncs_source.parent / "llncs.cls").is_file()


def test_phase8_demo_web_and_guide() -> None:
    guide_md = REPO_ROOT / "doc" / "guides" / "defi_firewall_demo_guide.md"
    launcher = REPO_ROOT / "scripts" / "run_firewall_demo.py"
    dist_index = REPO_ROOT / "web" / "dist" / "index.html"
    assert guide_md.exists() and guide_md.stat().st_size > 1_000
    assert launcher.exists() and launcher.stat().st_size > 1_000
    assert dist_index.exists() and dist_index.stat().st_size > 100


def test_phase8_defense_qa_covers_all_appendix_d_questions() -> None:
    qa = (REPO_ROOT / "doc" / "reports" / "defense_qa.md").read_text(encoding="utf-8")
    for q_header in ("### Q1.", "### Q2.", "### Q3.", "### Q4.", "### Q5.", "### Q6.", "### Q7.", "### Q8."):
        assert q_header in qa, f"Missing Appendix D defense question {q_header}"
    for metric_ref in ("STAT-E4b_vs_E1", "RQ1-03", "DATA-01", "RQ3-05", "EVD-01"):
        assert metric_ref in qa, f"Missing traceability citation {metric_ref} in defense_qa.md"


def test_no_secrets_committed_or_staged_in_text_files() -> None:
    env_file = REPO_ROOT / ".env"
    env_example = REPO_ROOT / ".env.example"
    assert env_example.exists()
    secret_patterns = [
        re.compile(r"ETHERSCAN_API_KEY\s*=\s*[A-Za-z0-9]{12,}"),
        re.compile(r"ALCHEMY_API_KEY\s*=\s*[A-Za-z0-9_-]{12,}"),
        re.compile(r"PRIVATE_KEY\s*=\s*0x[0-9a-fA-F]{64}"),
    ]
    # Hardcoded public Anvil test accounts in test/demo scripts are allowed only in known Anvil fixtures;
    # ensure no live env secrets appear in source/report/script files.
    scan_roots = [REPO_ROOT / "scripts", REPO_ROOT / "src", REPO_ROOT / "web" / "src", REPO_ROOT / "doc", REPO_ROOT / "final_report"]
    for root in scan_roots:
        for p in root.rglob("*"):
            if p.is_file() and p.suffix in {".py", ".md", ".json", ".yaml", ".yml", ".toml", ".html", ".csv"}:
                content = p.read_text(encoding="utf-8", errors="ignore")
                for pat in secret_patterns:
                    assert not pat.search(content), f"Potential secret pattern matched in {p}: {pat.pattern}"
    if env_file.exists():
        # Confirm .env itself is gitignored
        chk = subprocess.run(["git", "check-ignore", ".env"], cwd=REPO_ROOT, capture_output=True, text=True)
        assert chk.returncode == 0, ".env must remain gitignored"
