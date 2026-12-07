"""Phase 5 receipt: frozen artifacts, E5 values and slide text preview.

Writes only new phase5 receipts/preview. Runs read-only artifact tests, not
contracts, training, demos, RPCs, deployments or research benchmarks.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as E
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/completion"
PREVIEW = OUT / "phase5_preview"
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")


def now():
    return datetime.now(timezone(timedelta(hours=7))).isoformat()


def read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preserve():
    baseline = read("raw_baseline.json")
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in baseline.items()), "Original observations changed"
    start = read("phase5_start.json")
    protected = {p: h for p, h in start["file_hashes"].items() if p.startswith(("results/", "configs/", "contracts/", "src/", "web/", "build/completion/")) or p in {"doc/week5/slides_source.pptx", "doc/week5/report/references.bib"}}
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in protected.items()), "Protected source/result/history changed"
    # Phase 0 snapshot also covers one ignored historical log. Three prose-only
    # derived outputs were changed by Phase 4 and are protected by start hashes.
    snapshot = read("results_snapshot.json")
    derived = {"results/tables/Tab_Claim_Evidence.csv", "results/tables/Tab_Claim_Evidence.tex", "results/traceability_matrix.csv"}
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in snapshot.items() if p not in derived), "Original non-derived results/configs changed"
    # Preserve file sets as well as hashes, including ignored frozen datasets.
    inventory = read("inventory.json")
    for group in ["immutable_inputs", "immutable_observations", "historical"]:
        files = set()
        for name in inventory[group]["roots"]:
            path = ROOT / name
            candidates = [path] if path.is_file() else path.rglob("*") if path.exists() else []
            files.update(p.relative_to(ROOT).as_posix() for p in candidates if p.is_file() and "__pycache__" not in p.parts)
        assert files == set(inventory[group]["files"]), (group, "File set changed")
    tex = "doc/week5/report/main.tex"
    old = subprocess.check_output(["git", "show", start["head"] + ":" + tex], cwd=ROOT).decode("utf-8")
    new = (ROOT/tex).read_text(encoding="utf-8")
    anchors = r"\\(?:cite|label|ref|Cref|cref|eqref)\{[^}]*\}"
    old_anchors, new_anchors = Counter(re.findall(anchors, old)), Counter(re.findall(anchors, new))
    assert not (old_anchors - new_anchors), "Existing LaTeX anchors removed/changed"
    assert new_anchors - old_anchors == Counter({r"\Cref{tab:gas}": 1, r"\Cref{tab:latency}": 1}), "Unexpected new references"
    return {"original_baseline_files_unchanged": len(baseline), "all_tracked_results_configs_unchanged": sum(p.startswith(("results/", "configs/")) for p in protected), "original_results_configs_snapshot_files_accounted_for": len(snapshot), "phase4_derived_prose_outputs_unchanged_since_phase5_start": sorted(derived), "prior_completion_files_unchanged": sum(p.startswith("build/completion/") for p in protected), "contracts_api_web_template_bibliography_unchanged": True, "immutable_historical_file_sets_unchanged": True, "latex_citations_labels_references_preserved": True}


def e5_values():
    gas = pd.read_csv(ROOT / "results/E5_gas.csv")
    selected = gas[gas.operation.isin(["finalized_case_total", "batch_finalized_total", "verify_inclusion_est", "verify_case_inclusion_est"])][["network", "variant", "operation", "storage_mode", "batch_size", "gas_used", "gas_per_case"]]
    expected = {("anvil_pyevm", "D1", 1): 484818, ("arbitrum-sepolia", "D1", 1): 484830, ("sepolia", "D1", 1): 1881226, ("anvil_pyevm", "D2", 1): 352063, ("sepolia", "D2", 1): 1220763, ("anvil_pyevm", "D3", 100): 4148.10, ("arbitrum-sepolia", "D3", 100): 4148.10, ("sepolia", "D3", 100): 15474.70}
    for (net, variant, n), value in expected.items():
        row = selected[(selected.network == net) & (selected.variant == variant) & (selected.batch_size == n) & selected.operation.isin(["finalized_case_total", "batch_finalized_total"])]
        assert len(row) == 1 and abs(float(row.iloc[0].gas_per_case) - value) < .005
    for operation, values in {"verify_inclusion_est": [36993, 39040, 40551, 42110], "verify_case_inclusion_est": [38004, 40051, 41563, 43134]}.items():
        rows = selected[selected.operation == operation].sort_values("batch_size")
        assert list(rows.network) == ["anvil_pyevm"] * 4
        assert list(rows.storage_mode) == ["view_estimate"] * 4
        assert list(rows.gas_used) == values
    lat = pd.read_csv(ROOT / "results/E5_latency.csv")
    summary = {net: {"transactions": len(rows), "median_seconds": float(rows.latency_seconds.median())} for net, rows in lat.groupby("network")}
    assert all(v["transactions"] == 30 for v in summary.values())
    save("phase5_e5_locators.json", {"source": "Existing frozen CSVs only; no new benchmark", "gas_rows": selected.to_dict(orient="records"), "D1_attest_receipt_latency": summary, "unmeasured": ["D2 separate receipt/workflow latency", "D3 accumulation waiting time", "D3 separate receipt/full-pipeline latency", "current React/Starlette interactive walkthrough"]})
    return {"gas_rows_cross_checked": len(selected), "receipt_transactions": len(lat), "new_measurements": 0}


def slide_preview():
    import update_week5_slides as slides
    import sync_week5_content as sync
    scratch = PREVIEW / "slide_root"
    for name in ["doc/week5/slides_source.pptx", "results/raw/T1-01_runs.csv", "results/RESULTS_MANIFEST.csv"]:
        target = scratch / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/name, target)
    shutil.copytree(ROOT / "results/figures", scratch / "results/figures", dirs_exist_ok=True)
    old_root, old_sync_root, argv = slides.ROOT, sync.ROOT, sys.argv
    try:
        slides.ROOT = sync.ROOT = scratch
        sys.argv = ["update_week5_slides.py", "--commit", read("phase5_start.json")["head"][:7], "--fuzz-complete"]
        slides.main()
    finally:
        slides.ROOT, sync.ROOT, sys.argv = old_root, old_sync_root, argv
    paragraphs = []
    with zipfile.ZipFile(scratch / "build/week5/4_DICTATOR_IS355_Week5_Slides.pptx") as z:
        assert z.testzip() is None
        count = len([p for p in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", p)])
        assert count == 23
        for part in z.namelist():
            if re.fullmatch(r"ppt/(slides/slide|notesSlides/notesSlide)\d+\.xml", part):
                for p in E.fromstring(z.read(part)).findall(".//a:p", sync.NS):
                    if sync.text(p):
                        paragraphs.append({"part": part, "text": sync.text(p)})
    (PREVIEW / "slide_paragraphs.json").write_text(json.dumps(paragraphs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return {"slides": count, "paragraphs": len(paragraphs), "review_scope": "source text and notes; no render/layout/PDF verification"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="Refresh preservation/preview receipts without rerunning tests")
    args = parser.parse_args()
    PREVIEW.mkdir(parents=True, exist_ok=True)
    preservation = preserve()
    if not args.verify_only:
        py = str(ROOT / ".venv/Scripts/python.exe")
        commands = [[py, "-B", "scripts/check_documentation.py"], [py, "-B", "scripts/reproduce_all.py", "--validate-only"], [py, "-B", "-m", "pytest", "tests/contracts/test_phase7_outputs.py", "tests/test_phase8_deliverables.py::test_phase8_traceability_matrix_complete", "-q", "-p", "no:cacheprovider", "--disable-warnings"]]
        checks = []
        for command in commands:
            started = now()
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            checks.append({"started_at": started, "completed_at": now(), "command": command, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr, "scope": "Read-only documentation/manifest/E5 artifact checks; no live RPC or EVM suite"})
            save("phase5_checks.json", checks)
            print(" ".join(command[2:]), "exit", result.returncode, flush=True)
            assert result.returncode == 0, checks[-1]
    values = e5_values()
    preview = slide_preview()
    preservation = preserve()
    checks = read("phase5_checks.json")
    assert all(c["exit_code"] == 0 for c in checks)
    changed = subprocess.check_output(["git", "diff", "--name-only", read("phase5_start.json")["head"]], cwd=ROOT, text=True).splitlines()
    paths = sorted({p for p in changed if not p.startswith("build/completion/")} | {"doc/plans/phase5_execution.md", "build/completion/check_phase5.py"})
    save("phase5_verification.json", {"checked_at": now(), "status": "PASS", "preservation": preservation, "E5_cross_check": values, "slide_preview": preview, "source_sha256": {p: digest(ROOT/p) for p in paths if (ROOT/p).is_file()}, "scope": "Completion Phase 5 documentation and generator source only; no final render/package or interactive validation", "checks": [{"command": c["command"], "exit_code": c["exit_code"]} for c in checks]})
    print(json.dumps({"preservation": preservation, "E5": values, "preview": preview}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
