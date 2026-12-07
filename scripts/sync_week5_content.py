"""Keep editable slide copy aligned with canonical Week 5 evidence."""
from __future__ import annotations

import copy
import csv
import re
from pathlib import Path
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main", "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}

# Apply to joined paragraphs, so phrases split across editable runs are covered.
# Historical input strings are match keys, not claims endorsed for the output.
CLAIM_REPLACEMENTS = (
    ("Clone-Leakage-Free", "Clone-Aware"),
    ("clone-leakage-free", "clone-aware"),
    ("Clone-isolated", "Clone-aware"),
    ("clone-isolated", "clone-aware"),
    ("strict near-clone isolation", "the recorded near-grouped protocol"),
    ("strict clone quarantine", "the recorded clone-aware protocol"),
    ("Isolate pure clone leakage", "Compare clone-aware protocols"),
    ("Pure clone leakage isolated", "Observed random/near difference"),
    ("pure clone leakage", "observed random/near difference"),
    ("proving random splits inflate benchmarks", "recording a protocol difference on the same corpus with different folds/training contexts"),
    ("Clone leakage inflates PR-AUC by +0.0484 across all 4 families", "Random PR-AUC exceeds near by +0.0484 (LightGBM)"),
    ("Clone leakage -0.0484", "Random-to-near -0.0484"),
    ("RQ1 · CLONE LEAKAGE", "RQ1 · PROTOCOL DIFFERENCE"),
    ("Clone leakage +0.044..+0.056 (4 families)", "Random-over-near +0.044..+0.056 (4 tested families)"),
    ("Tighter bound · -0.0484 leak", "Recorded threshold · -0.0484 difference"),
    ("Exact -0.0201 · Near -0.0283", "Rand/exact -0.0201 · Exact/near -0.0283"),
    ("✓ No leakage:", "✓ Fold-fitted preprocessing:"),
    ("zero leakage", "fold-fitted preprocessing"),
    ("80 non-overlapping splits", "80 split files"),
    ("three research questions and seven falsifiable Week 4 hypotheses", "three research areas and five registered Week 4 hypotheses"),
    ("so naive Wilcoxon ranks never cause false positives", "with inference based on the registered corrected tests"),
    ("removing near-clones drops PR-AUC", "moving from random to near-grouped evaluation changes PR-AUC"),
    ("ruling out compiler metadata shortcuts", "showing small observed sensitivity effects in these configurations"),
    ("zero CBOR/mnemonic shortcuts", "small observed CBOR/mnemonic sensitivity effects"),
    ("H3 is honestly Rejected", "RQ2b remains inconclusive because its registered rejection condition is not met"),
    ("whereas 15-d CFG features alone (E4c)", "whereas the 15-d CFG addition (E4c)"),
    (", with 10.56 s median (1.0 block) Sepolia confirmation", ". Separately, D1.attest receipt inclusion is 10.56 s median (1.0 block) on Sepolia"),
    ("D3 N=100 -99.1% gas; Sepolia 10.56 s", "D3 N=100 -99.1% gas; D1.attest Sepolia 10.56 s"),
    ("Sepolia: 15,474.7 · 10.56s", "Sepolia gas: 15,474.7 · D1.attest: 10.56s"),
    ("Latency (n=30):", "D1.attest receipt (n=30/network):"),
    ("Sepolia confirms in 1 blk", "D1.attest Sepolia receipt: 1 blk"),
    ("100% E2E parity", "recorded evidence parity"),
    ("4 hypotheses are Supported and 3 are honestly Rejected", "RQ2a/RQ3a are supported, RQ1/RQ2b inconclusive, and RQ3b rejected"),
    ("E6 (n_pos=10) as Conditional", "E6 (n_pos=10) as sanity-only evidence"),
    ("& E6 transparently Conditional", "; E6 remains sanity-only"),
    ("4 · Mixed Clones (13 FP, 38 FN): <=10% code drift / dormant", "4 · Mixed-label groups (13 FP, 38 FN): audit needed"),
    ("E2E STRONG · E6 CONDITIONAL", "RECORDED E2E · E6 SANITY ONLY"),
    ("STRONG E2E · COND. E6", "RECORDED E2E · E6 SANITY"),
    ("H1 is Supported", "RQ1 is inconclusive overall; the protocol difference is supported descriptively"),
    ("Thus H2a is Supported and H2b is Rejected.", "RQ2a is supported through E4b; the CFG addition is non-significant in this configuration."),
)


def text(node):
    return "".join(t.text or "" for t in node.findall(".//a:t", NS))


def set_text(node, value):
    ts = node.findall(".//a:t", NS)
    if ts:
        ts[0].text = value
        for t in ts[1:]:
            t.text = ""


def synchronize_content(node, part):
    match = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", part)
    slide = int(match.group(1)) if match else None
    # Keep wording changes local to each existing paragraph and preserve its style.
    for paragraph in node.findall(".//a:p", NS):
        value = text(paragraph)
        changed = value.replace("13.89", "13.88")
        changed = changed.replace("Published X-SPIDE [1]", "Published X-SPIDE (2025)")
        changed = changed.replace("X-SPIDE [1]", "X-SPIDE (Pennella et al., 2025)")
        changed = changed.replace("E0 vs [1]", "E0 vs X-SPIDE (2025)")
        changed = changed.replace("Paper [1]", "X-SPIDE (2025)")
        changed = changed.replace("vs [1]", "vs X-SPIDE (2025)")
        changed = changed.replace("EIP-8037", "Sepolia")
        changed = changed.replace("Sepolia's Sepolia state-creation multiplier", "Measured Sepolia gas")
        changed = changed.replace("under Sepolia", "on measured Sepolia")
        changed = changed.replace("Sepolia Sepolia", "Sepolia")
        changed = changed.replace("with Sepolia active", "fork attribution unverified")
        changed = changed.replace("due to Sepolia state-creation pricing", "with fork attribution unverified")
        changed = changed.replace("On Sepolia L1 with Sepolia", "On measured Sepolia L1")
        changed = changed.replace("15,474.7 (Sepolia)", "15,474.7")
        changed = changed.replace("Sep EIP-8037", "Sepolia")
        changed = changed.replace("Sepolia EIP-8037", "Sepolia")
        changed = changed.replace("T11 fuzz (25)", "T11 fuzz (250)")
        changed = re.sub(r"S2 CBOR & S4 \|Delta\| <= 0\.003(?!\d)", "S2 CBOR & S4 |Delta| <= 0.0032", changed)
        changed = changed.replace("p >= 0.54", "p >= 0.536")
        for old, replacement in CLAIM_REPLACEMENTS:
            changed = changed.replace(old, replacement)
        if changed != value:
            set_text(paragraph, changed)
    if part == "ppt/notesSlides/notesSlide13.xml":
        for paragraph in node.findall(".//a:p", NS):
            if text(paragraph).startswith("Speaker (Nhan,"):
                set_text(paragraph, "Speaker (Nhan, 8:55-9:50): The five registered verdicts are RQ1 inconclusive, RQ2a supported, RQ2b inconclusive, RQ3a supported, and RQ3b rejected. E4b meets the registered improvement gate; the CFG addition does not. The CFG top-5 acceptance condition fails but its rejection condition is not met. The historical 3 December tests support the specified invariants. Sepolia D3 N=100 exceeds the gas bound; Cancun/L2 success and D1.attest receipt latency are separate conditional findings, and manual UI remains 1/5.")
    if slide is None:
        return

    shapes = {}
    for shape in node.findall(".//p:sp", NS) + node.findall(".//p:graphicFrame", NS):
        ident = shape.find(".//p:cNvPr", NS)
        if ident is not None:
            shapes[ident.get("id")] = shape

    if slide == 6:
        rows = list(csv.DictReader((ROOT / "results/raw/T1-01_runs.csv").open(encoding="utf-8-sig")))
        keys = ("scenario_id", "method", "config_id", "seed", "fold", "dataset", "split", "model_family")
        unique = {tuple(r[k] for k in keys) for r in rows}
        e0 = sum(r[1].startswith("E0_") for r in unique)
        table = shapes["7"].find(".//a:tbl", NS)
        for row in table.findall("a:tr", NS)[1:]:
            cells = row.findall("a:tc", NS)
            if text(cells[0]) == "T1-01":
                set_text(cells[1], f"35 / {len(unique)} records")
                set_text(cells[3], f"{e0} E0 + {len(unique)-e0} CV records")
        set_text(shapes["17"], "Counts are method/config/seed/fold records; CV folds share data.")
        for p in shapes["11"].findall(".//a:p", NS):
            if "~3.8x Sepolia state gas" in text(p):
                set_text(p, "Measured Sepolia: higher gas; fork cause unverified.")

    if slide == 10:
        set_text(shapes["19"], "[R12, R13, R22, R23, R29, R30] Measured testnet results; fork attribution unverified")

    if slide == 11:
        table = shapes["19"].find(".//a:tbl", NS)
        for row in table.findall("a:tr", NS):
            cells = row.findall("a:tc", NS)
            if text(cells[0]) == "T4-05":
                set_text(cells[1], "T11 fuzz (250) & T13 Sybil / tie")

    if slide == 12:
        for p in shapes["21"].findall(".//a:p", NS):
            if "13.88 ms med" in text(p):
                set_text(p, "Why: Full extraction 13.88 ms median / 50.84 ms p95 (n=7,446, 0 errors). F-GSEM alone: 5.59 ms median. E6 has 10 unseen Ponzis (Risk R6).")

    if slide == 17:
        table = shapes["9"].find(".//a:tbl", NS)
        for row in table.findall("a:tr", NS)[1:]:
            cells = row.findall("a:tc", NS)
            if text(cells[0]).startswith("5."):
                set_text(cells[0], "5. Measured Sepolia gas difference")
            elif text(cells[0]).startswith("7."):
                set_text(cells[2], "Historical logs retained; 250-trace confirmation on 3 Dec")

    if slide == 18:
        table = shapes["7"].find(".//a:tbl", NS)
        for row in table.findall("a:tr", NS)[1:]:
            cells = row.findall("a:tc", NS)
            if text(cells[0]) == "6":
                set_text(cells[1], "11-21; 12-03")
                set_text(cells[4], "25 traces (21 Nov); 250 (3 Dec), v1.1 T13")
            elif text(cells[0]) == "7":
                set_text(cells[4], "Cancun + measured Sepolia + Arb")

    if slide == 20:
        set_text(shapes["4"], "All 31 result IDs link the paper and slides to measured evidence")
        table = shapes["8"].find(".//a:tbl", NS)
        rows = table.findall("a:tr", NS)
        total_height = sum(int(r.get("h")) for r in rows)
        row = copy.deepcopy(rows[-1])
        for cell, value in zip(row.findall("a:tc", NS), ["R31", "tab", "Local stage timing (5 cases)", "T6-01", "S12"]):
            set_text(cell, value)
        table.append(row)
        for r in table.findall("a:tr", NS):
            r.set("h", str(total_height // (len(rows)+1)))
        manifest = {r["result_id"]: r for r in csv.DictReader((ROOT / "results/RESULTS_MANIFEST.csv").open(encoding="utf-8-sig"))}
        for table in node.findall(".//a:tbl", NS):
            for row in table.findall("a:tr", NS)[1:]:
                cells = row.findall("a:tc", NS)
                record = manifest[text(cells[0])]
                set_text(cells[4], "S" + record["slide_no"].replace(";", ","))
