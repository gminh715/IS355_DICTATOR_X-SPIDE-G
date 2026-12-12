"""Verify version 2.0 cross-artifact consistency without running new experiments.

Requires built submission assets. Uses only the Python standard library
plus verify_slides_v2 for official slides_v2 checks.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import posixpath
import json
import re
import zipfile
from pathlib import Path
import xml.etree.ElementTree as E

try:
    from .submission_provenance import validate_source, validate_paper, validate_slide_export, validate_visual_review
    from .release_metadata import release_identity
    from .verify_slides_v2 import audit as audit_slides_v2
except ImportError:
    from submission_provenance import validate_source, validate_paper, validate_slide_export, validate_visual_review
    from release_metadata import release_identity
    from verify_slides_v2 import audit as audit_slides_v2

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "build/release/2.0/report"
FINAL = ROOT / "build/release/2.0"
STEM = "X-SPIDE-G-2.0"
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main", "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def text(node):
    return "".join(t.text or "" for t in node.findall(".//a:t", NS))


def table_rows(node):
    return [[text(c) for c in r.findall("a:tc", NS)] for r in node.findall(".//a:tr", NS)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-baseline", type=Path, help="Optional path->SHA256 baseline for immutable raw observations.")
    args = parser.parse_args()
    checks = []

    def check(condition, name):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    submission_tag, submission_commit = release_identity(ROOT)
    release_info = (PAPER / "release-info.tex").read_text(encoding="utf-8")
    check("{" + submission_commit[:7] + "}" in release_info, "Report metadata identifies the submitted source commit")
    release_v2 = FINAL / "slides_v2"
    slides_v2_dir = release_v2 if (release_v2 / "X-SPIDE-G_Slides_v2.pptx").is_file() else ROOT / "final_report/slides_v2"
    slides_v2_pptx = slides_v2_dir / "X-SPIDE-G_Slides_v2.pptx"
    slides_v2_pdf = slides_v2_dir / "X-SPIDE-G_Slides_v2.pdf"
    check((FINAL / f"{STEM}_Slides.pptx").read_bytes() == slides_v2_pptx.read_bytes(), "Packaged PPTX matches official slides_v2")
    check((FINAL / f"{STEM}_Slides.pdf").read_bytes() == slides_v2_pdf.read_bytes(), "Packaged slide PDF matches official slides_v2")
    v2_report = audit_slides_v2(slides_v2_dir)
    check(v2_report["checks_passed"] == v2_report["checks_total"], "Official slides_v2 audit passes 100%")
    with zipfile.ZipFile(FINAL / f"{STEM}_Slides.pptx") as z:
        relationships = {r.get("Id"): r.get("Target") for r in E.fromstring(z.read("ppt/_rels/presentation.xml.rels"))}
        order = E.fromstring(z.read("ppt/presentation.xml")).find("p:sldIdLst", NS)
        rel_key = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        slide_paths = [posixpath.normpath(posixpath.join("ppt", relationships[item.get(rel_key)])) for item in order]
        slides = [E.fromstring(z.read(name)) for name in slide_paths]
        slide_text = [text(s) for s in slides]
        check(len(slides) == 33, "Official slides_v2 contains 33 slides (16 main + 17 appendix)")
        check(f"{submission_tag} · commit {submission_commit[:7]}" in slide_text[16], "Paper and reproducibility slide identify the same submission")
        check("250" in slide_text[10] and "25 traces" not in slide_text[10], "C01: current slide fuzz count is 250")
        fuzz = rows(ROOT / "results/raw/T4-05_fuzz_rerun.csv")[0]
        check(fuzz["n_traces"] == "250" and fuzz["run_date"] == "2026-12-03", "C01: slide confirmation agrees with raw repetition metadata")
        check(not any("EIP-8037" in t for t in slide_text), "C02: slides do not assert an EIP-8037 gas cause")
        check("fork attribution is unverified" in tex and "fork attribution unverified" in slide_text[8], "C02: paper and slides retain the same attribution boundary")
        runtime = {r["stage"]: r for r in rows(ROOT / "results/raw/T7-01_runtime.csv")}
        full = f"{float(runtime['end_to_end']['median_ms']):.2f}"
        cfg = f"{float(runtime['gsem']['median_ms']):.2f}"
        conclusion = tex.split(r"\section{Conclusion", 1)[1].split(r"\begin{credits}", 1)[0]
        check(full == "13.88" and cfg == "5.59" and full in conclusion and cfg in conclusion and ("GSEM/full extraction" in conclusion or "full feature pipeline" in conclusion), "C03: conclusion distinguishes GSEM and full extraction runtime")
        check(full in slide_text[11] and cfg in slide_text[11], "C03: slide runtime matches raw values and rounding")
        runs = rows(ROOT / "results/raw/T1-01_runs.csv")
        keys = ("scenario_id", "method", "config_id", "seed", "fold", "dataset", "split", "model_family")
        unique = {tuple(r[k] for k in keys) for r in runs}
        progress = next(r for r in table_rows(slides[5]) if r[0] == "T1-01")
        check(len(unique) == 215 and f"{len(unique)} records" in progress[1], "C04: T1-01 progress agrees with 215 distinct raw records")
        check("folds share data" in slide_text[5], "C04: CV record counts are not presented as independent repetitions")
        manifest_rows = table_rows(slides[20])[1:] + table_rows(slides[21])[1:]
        ids = [r[0] for r in manifest_rows if re.fullmatch(r"R\d+", r[0])]
        check(len(ids) == 32 and set(ids) == {f"R{i}" for i in range(1, 33)}, "C07: slide manifest lists all 32 IDs")
        check(not any("[1]" in t for t in slide_text) and "X-SPIDE (2025)" in slide_text[6], "C08: slide X-SPIDE references use unambiguous author/year naming")
        check("0.0032" in slide_text[7] and "0.0032" in slide_text[13], "C09: sensitivity bound is consistently 0.0032")
        figure_names = ["Fig_T1-01_clone_leakage_by_family", "Fig_T1-02_pr_auc_by_method", "Fig_T2-01_ablation_delta", "Fig_T2-02_shap_top10_gsem", "Fig_T5-01_gas_per_record", "Fig_T5-02_latency_ecdf", "Fig_T7-01_extraction_runtime", "Fig_T1-02_multi_baseline_delta"]
        media_hashes = {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith("ppt/media/")}
        check(all(hashlib.sha256((ROOT / "results/figures" / f"{name}.png").read_bytes()).hexdigest() in media_hashes for name in figure_names), "All eight embedded slide figures match canonical PNGs")
    manifest = {r["result_id"]: r for r in rows(ROOT / "results/RESULTS_MANIFEST.csv")}
    check(all(r[3] == manifest[r[0]]["slide_no"].replace(";", ", ") for r in manifest_rows if re.fullmatch(r"R\d+", r[0])), "Slide manifest positions agree with canonical manifest")
    labels = [re.search(r"\\label\{([^}]+)", s).group(1) for s in re.findall(r"\\begin\{table\}.*?\\end\{table\}", tex, re.S)]
    table_numbers = {label: i for i, label in enumerate(labels, 1)}
    for result, label in {"R1": "tab:rq1", "R3": "tab:rq2", "R6": "tab:multibaseline", "R7": "tab:sensitivity", "R10": "tab:security", "R11": "tab:security", "R12": "tab:gas", "R13": "tab:latency", "R32": "tab:sensitivity"}.items():
        check(f"Table {table_numbers[label]} " in manifest[result]["paper_use"], f"C05: {result} points to its actual LNCS table")
    check(len(manifest) == 32 and all((ROOT / r["file"]).exists() for r in manifest.values()), "Manifest has 32 existing outputs")
    check((ROOT / "results/DEVIATIONS.md").is_file() and (ROOT / "results/DEVIATIONS.md").read_bytes() == (FINAL / "results-kit/results/DEVIATIONS.md").read_bytes(), "results/DEVIATIONS.md matches portable kit byte-for-byte")
    for path in [ROOT / "README.md", FINAL / "results-kit/README.md"]:
        value = path.read_text(encoding="utf-8")
        check("16 CSV" not in value and "R1..R30" not in value and "`R1`–`R30`" not in value, f"C06: {path.relative_to(ROOT)} has no stale inventory")
    check(all(p.read_bytes() == (ROOT / "results/figures" / p.name).read_bytes() for p in (PAPER / "figures").glob("*.pdf")), "Packaged paper figures match canonical PDFs")
    canonical_tex = (ROOT / "final_report/paper/main.tex").read_text(encoding="utf-8")
    check(tex == canonical_tex.replace("../../results/figures/", "figures/"), "Staged manuscript matches canonical source")
    for sub in ["configs", "results/raw", "results/processed", "results/tables", "results/figures", "results/logs"]:
        check(all(p.read_bytes() == (FINAL / "results-kit" / p.relative_to(ROOT)).read_bytes() for p in (ROOT / sub).rglob("*") if p.is_file() and p.name != ".gitkeep"), f"Portable mirror matches {sub}")
    with zipfile.ZipFile(FINAL / f"{STEM}.zip") as z:
        receipt = json.loads(z.read("SUBMISSION_MANIFEST.json"))
        check(z.testzip() is None, "Submission ZIP integrity")
        for name, digest in receipt["files"].items():
            value = z.read(name)
            check(hashlib.sha256(value).hexdigest() == digest and value == (FINAL / name).read_bytes(), f"ZIP/local/manifest agree: {name}")
        with zipfile.ZipFile(io.BytesIO(z.read(f"{STEM}_Report_LaTeX.zip"))) as source:
            check(all(source.read(n) == (PAPER / n).read_bytes() for n in source.namelist()), "Packaged LaTeX sources match current paper")
        tag = re.search(r"\\newcommand\{\\repotag\}\{([^}]+)\}", tex).group(1)
        check(receipt["release_tag"] == tag, "Submission tag agrees with paper source metadata")
        provenance = json.loads(z.read("SOURCE_PROVENANCE.json"))
        snapshot = provenance["source_snapshot"]
        validate_source(ROOT, snapshot)
        check(receipt["source_commit"] == snapshot["base_commit"] and receipt["source_snapshot_sha256"] == snapshot["sha256"], "Commit base and actual source snapshot are explicit and consistent")
        check(receipt["source_tree_dirty"] == snapshot["dirty"], "Build-time dirty state retained, independent of later commit status")
        validate_paper(PAPER, provenance["report_build"])
        check(provenance["visual_review"]["report_pages"] == provenance["report_build"]["pages"], "Visual review covers the compiled report page count")
        validate_slide_export(FINAL / f"{STEM}_Slides.pptx", FINAL / f"{STEM}_Slides.pdf", provenance["slide_export"])
        validate_visual_review(PAPER / "main.pdf", FINAL / f"{STEM}_Slides.pptx", FINAL / f"{STEM}_Slides.pdf", provenance["visual_review"])
        check(True, "Compiled report, current PPTX/PDF export and full visual review match packaged bytes")
        with zipfile.ZipFile(io.BytesIO(z.read(f"{STEM}_Results_Kit.zip"))) as kit:
            kit_root = FINAL / "results-kit"
            expected = {p.relative_to(kit_root).as_posix() for p in kit_root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
            check(kit.testzip() is None and set(kit.namelist()) == expected and all(kit.read(n) == (kit_root / n).read_bytes() for n in kit.namelist()), "Portable kit ZIP matches complete current staged kit")
            check(all(p.read_bytes() == (kit_root / p.relative_to(ROOT)).read_bytes() for sub in ("doc/design", "doc/research", "doc/reports", "doc/guides") for p in (ROOT / sub).rglob("*") if p.is_file()), "Portable kit documentation matches canonical sources")
    if args.raw_baseline:
        check(all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == digest for p, digest in json.loads(args.raw_baseline.read_text()).items()), "All original raw observations remain byte-for-byte unchanged")
    print(f"PASS: {len(checks)} cross-artifact consistency checks; C01-C09 resolved.")


if __name__ == "__main__":
    main()
