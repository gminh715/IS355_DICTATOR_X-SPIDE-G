"""Keep editable slide copy aligned with canonical Week 5 evidence."""
from __future__ import annotations

import copy
import csv
import re
from pathlib import Path
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main", "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}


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
        changed = changed.replace("15,474.7 (Sepolia)", "15,474.7")
        changed = changed.replace("Sep EIP-8037", "Sepolia")
        changed = changed.replace("Sepolia EIP-8037", "Sepolia")
        changed = changed.replace("T11 fuzz (25)", "T11 fuzz (250)")
        changed = re.sub(r"S2 CBOR & S4 \|Delta\| <= 0\.003(?!\d)", "S2 CBOR & S4 |Delta| <= 0.0032", changed)
        changed = changed.replace("p >= 0.54", "p >= 0.536")
        if changed != value:
            set_text(paragraph, changed)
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
