"""Phase 6 artifact/build receipts; never invoke the research execution runner."""
from __future__ import annotations

import argparse
import ast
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

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/completion"
PREVIEW = OUT / "phase6_preview"
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")


def now():
    return datetime.now(timezone(timedelta(hours=7))).isoformat()


def read(name):
    return json.loads((OUT/name).read_text(encoding="utf-8"))


def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preserve():
    start = read("phase6_start.json")
    baseline = read("raw_baseline.json")
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in baseline.items()), "Original baseline changed"
    protected = {p: h for p, h in start["file_hashes"].items() if p.startswith(("results/", "configs/", "contracts/", "src/", "tests/", "build/completion/", "web/src/")) or p in {"deployments.json", "web/package.json", "web/package-lock.json", "web/vite.config.ts", "doc/week5/report/main.tex", "doc/week5/report/references.bib", "doc/week5/slides_source.pptx"}}
    assert all((ROOT/p).is_file() and digest(ROOT/p) == h for p, h in protected.items()), "Protected artifact/source/history changed"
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
        assert files == set(inventory[group]["files"]), (group, "file set changed")
    # The runner changes help/docstrings only, not pipeline behavior.
    class StripDescriptions(ast.NodeTransformer):
        def generic_visit(self, node):
            node = super().generic_visit(node)
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
                node.body.pop(0)
            if isinstance(node, ast.Call):
                node.keywords = [k for k in node.keywords if k.arg != "help"]
            return node
    path = "scripts/run_all.py"
    old = subprocess.check_output(["git", "show", start["head"] + ":" + path], cwd=ROOT).decode("utf-8")
    assert ast.dump(StripDescriptions().visit(ast.parse(old))) == ast.dump(StripDescriptions().visit(ast.parse((ROOT/path).read_text(encoding="utf-8"))))
    dist = {p.relative_to(ROOT).as_posix(): digest(p) for p in (ROOT/"web/dist").rglob("*") if p.is_file()}
    return {"original_baseline_files_unchanged": len(baseline), "results_configs_snapshot_files_accounted_for": len(snapshot), "tracked_results_configs_unchanged": sum(p.startswith(("results/", "configs/")) for p in protected), "prior_completion_files_unchanged": sum(p.startswith("build/completion/") for p in protected), "immutable_historical_file_sets_unchanged": True, "contracts_tests_api_web_sources_dependencies_manuscript_template_unchanged": True, "run_all_execution_ast_unchanged_excluding_docstrings_and_help": True, "web_dist_sha256": dist, "web_dist_matches_prebuild_bytes": dist == start["web_dist_before"]}


def source_preview():
    import check_phase5 as previous
    import verify_week5_consistency as verifier
    old_preview, old_read = previous.PREVIEW, previous.read
    try:
        previous.PREVIEW = PREVIEW
        previous.read = lambda name: read("phase6_start.json" if name == "phase5_start.json" else name)
        preview = previous.slide_preview()
    finally:
        previous.PREVIEW, previous.read = old_preview, old_read
    deck = PREVIEW / "slide_root/build/week5/4_DICTATOR_IS355_Week5_Slides.pptx"
    checks = []
    def check(ok, description):
        assert ok, description
        checks.append(description)
    tex = (ROOT/"doc/week5/report/main.tex").read_text(encoding="utf-8")
    with zipfile.ZipFile(deck) as z:
        slides = [E.fromstring(z.read(f"ppt/slides/slide{i}.xml")) for i in range(1, 24)]
        texts = [verifier.text(s) for s in slides]
        check("T11 fuzz (250)" in texts[10] and "T11 fuzz (25)" not in texts[10], "C01 recorded confirmation count")
        deviation = next(r for r in verifier.table_rows(slides[17]) if r[0] == "6")
        check("11-21" in deviation[1] and "12-03" in deviation[1] and "25 traces (21 Nov); 250 (3 Dec)" in deviation[4], "C01 historical versus confirmation dates")
        check(not any("EIP-8037" in t for t in texts), "C02 no active fork attribution in slide text")
        check("fork attribution is unverified" in tex and "fork attribution unverified" in texts[9], "C02 attribution boundary retained in paper and slide 10")
        runtime = {r["stage"]: r for r in verifier.rows(ROOT/"results/raw/T7-01_runtime.csv")}
        full, cfg = f"{float(runtime['end_to_end']['median_ms']):.2f}", f"{float(runtime['gsem']['median_ms']):.2f}"
        conclusion = tex.split(r"\section{Conclusion", 1)[1].split(r"\begin{credits}", 1)[0]
        check(full == "13.88" and cfg == "5.59" and full in conclusion and cfg in conclusion and "full feature pipeline" in conclusion and full in texts[11] and cfg in texts[11], "C03 runtime units/rounding and separate stages")
        runs = verifier.rows(ROOT/"results/raw/T1-01_runs.csv")
        keys = ("scenario_id", "method", "config_id", "seed", "fold", "dataset", "split", "model_family")
        unique = {tuple(r[k] for k in keys) for r in runs}
        progress = next(r for r in verifier.table_rows(slides[5]) if r[0] == "T1-01")
        check(len(unique) == 214 and "214 records" in progress[1] and "14 E0 + 200 CV records" in progress[3] and "folds share data" in texts[5], "C04 record inventory and non-independent folds")
        manifest = {r["result_id"]: r for r in verifier.rows(ROOT/"results/RESULTS_MANIFEST.csv")}
        slide_rows = [r for r in verifier.table_rows(slides[19]) if re.fullmatch(r"R\d+", r[0])]
        check(len(slide_rows) == 31 and {r[0] for r in slide_rows} == set(manifest), "C07 all 31 Result IDs in slide inventory")
        check(all(r[4] == "S" + manifest[r[0]]["slide_no"].replace(";", ",") for r in slide_rows), "Manifest slide positions match generated deck")
        labels = [re.search(r"\\label\{([^}]+)", s).group(1) for s in re.findall(r"\\begin\{table\}.*?\\end\{table\}", tex, re.S)]
        numbers = {label: i for i, label in enumerate(labels, 1)}
        for result, label in {"R1": "tab:rq1", "R3": "tab:rq2", "R6": "tab:multibaseline", "R7": "tab:sensitivity", "R10": "tab:security", "R11": "tab:security", "R12": "tab:gas", "R13": "tab:latency"}.items():
            check(f"Table {numbers[label]} " in manifest[result]["paper_use"], f"C05 {result} actual manuscript table number")
        check(not any("[1]" in t for t in texts) and "X-SPIDE (2025)" in texts[22], "C08 unambiguous slide references")
        check("<= 0.0032" in texts[13] and "<= 0.003" not in texts[13].replace("<= 0.0032", ""), "C09 sensitivity bound")
        figures = ["Fig_T1-01_clone_leakage_by_family", "Fig_T1-02_pr_auc_by_method", "Fig_T2-01_ablation_delta", "Fig_T2-02_shap_top10_gsem", "Fig_T5-01_gas_per_record", "Fig_T5-02_latency_ecdf", "Fig_T7-01_extraction_runtime", "Fig_T1-02_multi_baseline_delta"]
        check(all(z.read(f"ppt/media/image{i}.png") == (ROOT/"results/figures"/f"{name}.png").read_bytes() for i, name in enumerate(figures, 1)), "Eight canonical figures retained in preview")
    # Inspect the generated README literal without running/resetting staging.
    tree = ast.parse((ROOT/"scripts/prepare_week5_release.py").read_text(encoding="utf-8"))
    readmes = [n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "write_text" and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str) and n.args[0].value.startswith("# X-SPIDE-G portable")]
    assert len(readmes) == 1
    (PREVIEW/"portable_README.md").write_text(readmes[0], encoding="utf-8", newline="\n")
    check("16 CSV" not in readmes[0] and "R1..R30" not in readmes[0], "C06 generated README inventory reviewed")
    save("phase6_source_checks.json", {"checked_at": now(), "preview": preview, "checks": checks, "scope": "Source/OOXML subset of existing final consistency rules, not full final verifier, PDF render or package validation"})
    return {"preview": preview, "source_consistency_checks": len(checks)}


def run_checks():
    py = str(ROOT/".venv/Scripts/python.exe")
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    assert npm, "npm executable unavailable"
    commands = [
        ([py, "-B", "scripts/check_documentation.py"], "Documentation links and LaTeX assets"),
        ([py, "-B", "scripts/reproduce_all.py", "--validate-only"], "Manifest-only; no generators"),
        ([py, "-B", "-m", "pytest", "tests/stats", "tests/models/test_phase2_outputs.py", "tests/models/test_phase4_outputs.py", "tests/models/test_multi_baseline_outputs.py", "tests/data/test_phase1_outputs.py", "-q", "-p", "no:cacheprovider", "--disable-warnings"], "Statistical routines and saved model/data outputs; no refit"),
        ([py, "-B", "-m", "pytest", "tests/contracts/test_phase7_outputs.py", "-q", "-p", "no:cacheprovider", "--disable-warnings"], "Read E5 artifacts; no EVM fixture/live RPC"),
        ([npm, "--prefix", "web", "run", "build"], "TypeScript check and Vite build; generated web/dist only"),
        ([py, "-B", "-m", "pytest", "tests/test_phase8_deliverables.py", "-q", "-p", "no:cacheprovider", "--disable-warnings"], "Six source/deliverable checks after frontend build, not package/render validation"),
    ]
    checks = []
    for command, scope in commands:
        started = now()
        r = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        checks.append({"started_at": started, "completed_at": now(), "command": command, "exit_code": r.returncode, "stdout": r.stdout, "stderr": r.stderr, "scope": scope})
        save("phase6_checks.json", checks)
        print(scope, "exit", r.returncode, flush=True)
        assert r.returncode == 0, checks[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="Refresh preservation/source preview receipts; do not rerun tests/build")
    args = parser.parse_args()
    PREVIEW.mkdir(parents=True, exist_ok=True)
    preserve()
    if not args.verify_only:
        run_checks()
    preview = source_preview()
    preservation = preserve()
    checks = read("phase6_checks.json")
    assert all(c["exit_code"] == 0 for c in checks)
    changed = subprocess.check_output(["git", "diff", "--name-only", read("phase6_start.json")["head"]], cwd=ROOT, text=True).splitlines()
    paths = sorted({p for p in changed if not p.startswith("build/completion/") and (ROOT/p).is_file()} | {"doc/plans/phase6_execution.md", "build/completion/check_phase6.py"})
    result = {"checked_at": now(), "status": "PASS", "preservation": preservation, "source_preview": preview, "source_sha256": {p: digest(ROOT/p) for p in paths if (ROOT/p).is_file()}, "scope": "Completion Phase 6 artifact verification, frontend build, source review; no research execution or final rendering/package", "checks": [{"command": c["command"], "exit_code": c["exit_code"]} for c in checks]}
    save("phase6_verification.json", result)
    print(json.dumps({"preservation": preservation, "source_preview": preview}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
