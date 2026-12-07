"""Remove implementation locators from the audience-facing report deck.

Raw provenance remains in the repository and submission manifest. This module
only edits displayed wording, retaining scientific results and native objects.
"""
from __future__ import annotations
import re
import xml.etree.ElementTree as E

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main", "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}
HASH = re.compile(r"\b(?=[0-9a-f]{7}\b)(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7}\b", re.I)


def get_text(node):
    return "".join(t.text or "" for t in node.findall(".//a:t", NS))


def set_text(node, value):
    ts = node.findall(".//a:t", NS)
    if ts:
        ts[0].text = value
        for t in ts[1:]:
            t.text = ""


def remove_column(table, index):
    grid = table.find("a:tblGrid", NS)
    cols = list(grid)
    removed = int(cols[index].get("w"))
    grid.remove(cols[index])
    recipients = [c for i, c in enumerate(cols) if i != index]
    # Keep the table width and give the vacated width to its descriptive column.
    recipient = recipients[min(2, len(recipients) - 1)]
    recipient.set("w", str(int(recipient.get("w")) + removed))
    for row in table.findall("a:tr", NS):
        row.remove(row.findall("a:tc", NS)[index])


def clean_display_annotations(node, part):
    match = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", part)
    if not match:
        # Notes retain speaking cues, without source hashes or file locators.
        for p in node.findall(".//a:p", NS):
            value = get_text(p)
            if "Every metric in these slides is regenerated" in value:
                value = value[:value.index("Every metric in these slides is regenerated")] + "All metrics come from the archived experimental measurements."
            value = re.sub(r"beyond v1\.0-report", "beyond this report", value)
            value = HASH.sub("", value)
            value = re.sub(r"(?:at |source )?commit\s*", "", value, flags=re.I)
            if re.search(r"design_v2\.md", value, re.I):
                value = re.sub(r"\S*design_v2\.md", "", value, flags=re.I)
            set_text(p, value)
        return

    slide = int(match.group(1))
    shapes = {}
    for shape in node.findall(".//p:sp", NS) + node.findall(".//p:graphicFrame", NS):
        ident = shape.find(".//p:cNvPr", NS)
        if ident is not None:
            shapes[ident.get("id")] = shape

    # Source footers keep only result IDs; filenames and hashes live in the repo.
    footers = {2: "37", 4: "61", 5: "20", 6: "17", 7: "18", 8: "16", 9: "19", 10: "19", 11: "26", 12: "23", 13: "12", 14: "21", 15: "34", 16: "16", 17: "12", 18: "9", 19: "16", 20: "10", 21: "14", 22: "11", 23: "14"}
    sid = footers.get(slide)
    if sid in shapes:
        old = get_text(shapes[sid])
        ids = re.match(r"\[R[^\]]+\]", old)
        set_text(shapes[sid], ids.group(0) + " Group 4 experimental results" if ids else "")

    replacements = {
        (1, "27"): "github.com/gminh715/IS355_DICTATOR_X-SPIDE-G",
        (3, "30"): "Week 4 registered test plan",
        (5, "3"): "REPRODUCIBLE EXPERIMENTAL SETUP",
        (18, "2"): "APPENDIX A2 · DEVIATIONS FROM THE WEEK 4 PLAN",
        (19, "2"): "APPENDIX A3 · REPRODUCIBILITY AND DATA SOURCES",
        (19, "4"): "Environment, regeneration and dataset provenance",
        (19, "12"): "LOCAL RUNTIME VALIDATION",
    }
    for (n, key), value in replacements.items():
        if n == slide and key in shapes:
            set_text(shapes[key], value)

    if slide in {5, 19}:
        key = "18" if slide == 5 else "10"
        for p in list(shapes[key].findall(".//a:p", NS)):
            value = get_text(p)
            if re.search(r"\b(?:Commit|Tag):", value):
                shapes[key].find("p:txBody", NS).remove(p)
            elif "reproduce_all.py" in value:
                for t in p.findall(".//a:t", NS):
                    t.text = (t.text or "").replace("  (or reproduce_all.py)", "")

    if slide == 6:
        table = shapes["7"].find(".//a:tbl", NS)
        labels = ["Evidence", "Baseline and clone comparisons", "Feature comparison runs", "Ablation and sensitivity", "SHAP and error analysis", "Functional test outcomes", "Security test outcomes", "Security test outcomes", "Security test outcomes", "Security test outcomes", "Fuzz and invariant tests", "Boundary analysis", "Gas measurements", "Receipt latency", "End-to-end checks", "Merkle inclusion checks", "Runtime and external tests"]
        for row, label in zip(table.findall("a:tr", NS), labels):
            set_text(row.findall("a:tc", NS)[3], label)

    if slide == 17:
        audit = shapes["9"].find(".//a:tbl", NS)
        rows = audit.findall("a:tr", NS)
        set_text(rows[0].findall("a:tc", NS)[3], "Evidence (slide)")
        for row in rows[1:]:
            cell = row.findall("a:tc", NS)[3]
            set_text(cell, get_text(cell).split(" · ")[0])
        for row in rows:
            for cell in row.findall("a:tc", NS):
                value = get_text(cell).replace("gsem.py", "CFG complexity").replace("Part 4c CSV backed by 5120e68 logs (no bypass)", "Historical logs retained; current suite re-run").replace("7. Win WDAC blocks _scrypt.pyd", "7. Historical local runtime restriction")
                set_text(cell, value)
        remove_column(shapes["10"].find(".//a:tbl", NS), 5)

    if slide == 19:
        table = shapes["14"].find(".//a:tbl", NS)
        remove_column(table, 3)
        datasets = ["Dataset", "Deployed bytecode (7,446)", "Full bytecode (7,446)", "Opcode archive (7,962)", "Unavailable bytecode (209)", "Ponzi addresses (184)", "Ponzi contracts (421 KB)", "Non-Ponzi contracts (4.46 MB)"]
        for row, label in zip(table.findall("a:tr", NS), datasets):
            cells = row.findall("a:tc", NS)
            set_text(cells[0], label)
            set_text(cells[1], re.sub(r"\s+dcf6027", "", get_text(cells[1])))

    if slide == 20:
        labels = {
            "R1": "Published vs reproduced", "R2": "Protocol differences", "R3": "Feature performance", "R4": "Paired baseline differences", "R5": "Hypothesis tests", "R6": "Model-family comparison", "R7": "Ablation and sensitivity", "R8": "SHAP rankings", "R9": "Error breakdown", "R10": "Functional tests", "R11": "Security tests", "R12": "Gas cost", "R13": "Receipt latency", "R14": "End-to-end checks", "R15": "External sanity check", "R16": "Claim–evidence map", "R17": "Protocol comparison by family", "R18": "PR-AUC by method", "R19": "Cross-family differences", "R20": "Ablation differences", "R21": "SHAP feature importance", "R22": "Gas per record", "R23": "Latency distribution", "R24": "Feature extraction runtime", "R25": "Random/near difference", "R26": "Bigram improvement", "R27": "CFG improvement", "R28": "SHAP stability", "R29": "Batch gas saving", "R30": "Testnet latency",
        }
        for key in ["7", "8"]:
            table = shapes[key].find(".//a:tbl", NS)
            remove_column(table, 4)
            for i, row in enumerate(table.findall("a:tr", NS)):
                cells = row.findall("a:tc", NS)
                set_text(cells[2], "Result" if i == 0 else labels[get_text(cells[0])])

    # Remove remaining hash annotations from ordinary text and native table cells.
    for p in node.findall(".//a:p", NS):
        value = get_text(p)
        if "4_DICTATOR_IS355_Week4.docx" in value:
            set_text(p, "Week 4 registered test plan")
            continue
        if HASH.search(value):
            value = re.sub(r"\s*\(" + HASH.pattern + r"\)", "", value, flags=re.I)
            value = HASH.sub("", value)
            value = re.sub(r"\s*[·/]\s*$", "", value)
            set_text(p, value)
        for t in p.findall(".//a:t", NS):
            t.text = (t.text or "").replace("v1.0-report + LNCS", "Report and slides")
