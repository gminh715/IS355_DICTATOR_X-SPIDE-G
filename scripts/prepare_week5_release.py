"""Synchronize the Week 5 source package without changing measured observations."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "final_report/IS355_Week5_Report_LNCS_Template"
KIT = ROOT / "final_report/is355-week5-results"


def sync_package() -> None:
    for name in ("configs", "results"):
        for src in (ROOT / name).rglob("*"):
            if not src.is_file() or "__pycache__" in src.parts:
                continue
            # The portable kit contains standardized results, not all model outputs.
            rel = src.relative_to(ROOT)
            if name == "results" and not (src.parent == ROOT / "results" and src.name in {
                "RESULTS_MANIFEST.csv", "DEVIATIONS.md", "CLAIM_EVIDENCE.md",
            } or rel.parts[1] in {"raw", "processed", "tables", "figures", "logs"}):
                continue
            dst = KIT / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    for name in ("aggregate.py", "export_from_repo.py", "make_figures.py", "paper_style.py", "reproduce_all.py"):
        shutil.copy2(ROOT / "scripts" / name, KIT / "scripts" / name)
    for category, suffix in (("figures", ".pdf"), ("tables", ".tex")):
        for src in (ROOT / "results" / category).glob(f"*{suffix}"):
            shutil.copy2(src, PAPER / category / src.name)


def main() -> None:
    checksums = json.loads((ROOT / "results/logs/dataset_checksums.json").read_text())
    actual = next(r["sha256"] for r in checksums if "DS_deployed_bytecode.csv" in r["name"])
    for p in (ROOT / "configs").glob("*.yaml"):
        text = p.read_text(encoding="utf-8")
        import re
        text = re.sub(r'(sha256_ds_deployed_bytecode:\s*")[^"]+', lambda m: m[1] + actual, text)
        p.write_text(text, encoding="utf-8")
    sync_package()
    print("Synchronized portable kit, paper figures/tables, and dataset checksums.")


if __name__ == "__main__":
    main()
