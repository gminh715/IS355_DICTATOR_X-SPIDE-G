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
    ("CLONE LEAKAGE", "CLONE-AWARE COMPARISON"),
    ("Clone inflation vs X-SPIDE (2025)?", "Random/grouped comparison?"),
    ("Clone inflation vs [1]?", "Random/grouped comparison?"),
    ("MinHash quarantine + opcode bigrams", "MinHash grouping + opcode bigrams"),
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
    ("E4c +0.0075 (p_H8=0.6036, n.s.) loses guard pairs.", "E4c +0.0075 (p_H8=0.6036, n.s.). Cause of the gap is undetermined."),
    ("15 scalars lose guards", "CFG addition below MDE"),
    ("Mechanism: Bigrams keep", "Model attributions: Bigrams weight"),
    ("Pull Ponzis & indirect jumps drive errors; 4 threats mitigated", "Recorded error patterns and four validity boundaries"),
    ("Wilcoxon E4c false positive (p=0.0025)", "Wilcoxon/NB disagree on E4c (p=0.0025)"),
    ("RQ1 leakage", "RQ1 protocol difference"),
    ("RQ1 clone leakage", "RQ1 protocol difference"),
    ("Clone leakage is supported; E0 reproduction depends on configuration.", "The protocol difference is observed; E0 reproduction depends on configuration."),
    ("Strong stability / RQ2b inconclusive", "Stable attribution / RQ2b inconclusive"),
    ("Post-v1.0 roadmap & open questions", "Evidence limits and possible extensions"),
    ("POST-WEEK 5 ROADMAP", "POSSIBLE EXTENSIONS OUTSIDE THIS VERSION"),
    ("4 remaining UI cases + independent batches, 4 Dec before 18:00 ICT", "Additional interactive cases and independent batches"),
    ("Conditional on timestamps and archival access, by 11 Dec", "Recover timestamps before temporal evaluation"),
    ("Safe multisig and indirect jumps, by 13 Dec", "Evaluate multisig governance and symbolic CFG recovery"),
    ("For future extensions beyond this report, we plan", "Possible extensions outside this version include"),
    ("Core results rate Strong; Sepolia ; E6 remains sanity-only", "Protocol and bigram findings are scoped; E6 is sanity-only"),
    ("D3 Sepolia (N>=155) · E6 (n_pos=10)", "D3 gas varies by network; E6 (n_pos=10) is sanity-only"),
    ("E4b +0.0227 (4 families); E4c < MDE", "LightGBM E4b +0.0227; 4-family gains; E4c < MDE"),
    ("Vyper v1.1 k-of-n & tamper guard (61/61)", "Recorded Vyper quorum & tamper checks (61/61)"),
    ("D3 Merkle cuts gas 99.1% (4,148/case); D1.attest Sepolia receipt: 1 blk", "D3 gas: -99.1% Cancun; D1.attest receipt: 1 Sepolia block"),
    ("locks finalized records", "guards removed-vote cleanup; eligible auditors can revise votes"),
    ("MetaMask signer, Streamlit UI, T6 E2E (00439), 24-case error audit", "Historical MetaMask/Streamlit T6 (00439); current React UI unverified"),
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
    if part == "ppt/notesSlides/notesSlide5.xml":
        for paragraph in node.findall(".//a:p", NS):
            if text(paragraph).startswith("Speaker (Minh,"):
                set_text(paragraph, text(paragraph) + " Feature comparisons within a protocol share folds. Random/exact/near comparisons have different partitions and training contexts on the same corpus. Exact-grouped baseline results exist for LightGBM only. The post-hoc audit uses within-family Holm m=3 and cross-family Holm m=6, separately from the primary Holm-8 family.")
    if part == "ppt/notesSlides/notesSlide4.xml":
        for paragraph in node.findall(".//a:p", NS):
            if text(paragraph).startswith("Speaker (Vinh,"):
                set_text(paragraph, text(paragraph) + " LSH retrieves approximate candidates and verifies their Jaccard similarity. Group-ID separation does not measure missed clone pairs. Commitments verify evidence integrity and authorized auditor agreement within the threat model, while prediction accuracy and ground truth require off-chain validation.")
    if part == "ppt/notesSlides/notesSlide9.xml":
        for paragraph in node.findall(".//a:p", NS):
            if text(paragraph).startswith("Speaker (Nhan,"):
                set_text(paragraph, text(paragraph) + " Stable SHAP rankings describe the fitted models and do not establish causal behavior or an incremental predictive improvement from CFG features.")
    if part == "ppt/notesSlides/notesSlide16.xml":
        for paragraph in node.findall(".//a:p", NS):
            if text(paragraph).startswith("Speaker (Minh,"):
                set_text(paragraph, "Speaker (Minh, 11:15-12:00): C1 records random/near protocol differences on the same corpus with different training contexts. C2 supports bigram gains in the tested configurations, while the CFG addition remains non-significant. C3 records stable model attributions. C4 supports specified commitment and quorum checks within the threat model, without certifying ML accuracy or ground truth. C5 separates D3 gas from D1.attest receipt inclusion, n=30 per network. Sepolia D3 N=100 exceeds the gas bound, manual UI remains 1/5, and full D3 latency is unmeasured. The five registered verdicts are two supported, two inconclusive, and one rejected. Possible extensions require additional evidence outside this completion version. Thank you!")
    notes = {
        "ppt/notesSlides/notesSlide10.xml": "Speaker (Son, 6:25-7:20): The final report registry comparison is the maintained D1/D2/D3 summary. D1 attests one case with full state, evidence/model hashes and votes; verification needs canonical JSON/model data, state and revision events. D2 attests one case with compact hash/counters; its subject/model/URI metadata needs event decoding or an indexer as well as JSON. D3 attests a verdict-homogeneous batch under a root; verify leaf tuples, canonical JSON/model commitments, sorted-pair proofs and batch status separately. Inclusion is not approval. At k=2, Cancun/Sepolia gas per case is D1 484,818/1,881,226; D2 352,063/1,220,763; D3 N=100 4,148.10/15,474.70. Arbitrum Sepolia records D1 484,830 and D3 N=100 4,148.10; D2 is unmeasured there. Only Cancun records N=1000 at 414.82/case; Sepolia N>=155 is derived. Local Cancun verify_inclusion estimates are 36,993-42,110 gas per call (proof depths 0/4/7/10); N=100 uses 40,551, or 41,563 with leaf hashing. eth_call pays no transaction fee but uses EVM/RPC resources. D1.attest receipt medians are Sepolia 10.560 s and Arbitrum Sepolia 1.212 s, n=30/network, not full workflows. D2 latency, time to accumulate N and full D3 latency are unmeasured. Finalized gas IDs mean quorum reached; eligible active auditors can revise votes after quorum, while removed-vote cleanup rejects Approved/Rejected. No contract or experiment was rerun.",
        "ppt/notesSlides/notesSlide6.xml": "Speaker (Minh, 3:20-3:50): The historical scenario record includes the 3 December confirmation of 250 fuzz traces. Thirteen scenarios are complete within their recorded scopes. Three remain partial: S3 has no creation-block coverage, manual UI covers one of five registered flows, and the four Merkle batch records span heterogeneous environments rather than independent Sepolia repetitions. The completion work adds no new measurements.",
        "ppt/notesSlides/notesSlide7.xml": "Speaker (Vinh, 3:50-4:40): The primary 47-feature E0 holdout matches published ROC-AUC within +0.0002 but differs in F1 by -0.033. Alternative reproductions pass tolerance, so registered RQ1 is inconclusive. With matched nested tuning budgets, LightGBM random PR-AUC is 0.9251, exact 0.9051, and near 0.8767. The random-to-near difference is -0.0484 across 25 folds per protocol, with -0.044 to -0.056 differences in the four tested families. Different folds and training contexts prevent isolating a causal leakage effect. Exact-grouped baselines exist for LightGBM only.",
        "ppt/notesSlides/notesSlide11.xml": "Speaker (Son, 7:20-8:10): The historical 3 December confirmation records 61 of 61 automated tests, 58 of 58 explicit assert guards (D1 20, D2 20, D3 18), 27 of 27 quorum states, and zero counterexamples in 250 fuzz traces. These are enumerated checks, not all-path coverage or an absolute system-safety guarantee. RQ3a remains supported within that scope. Live Sepolia records five privilege-call reverts, the T13 Sybil guard at 25,371 gas and JSON tamper rejection. Residual risks are at least k compromised/colluding auditors, EOA governance of future cases, removal-driven participation disruption on existing cases, RPC trust/availability and loss of IPFS/Git JSON or Merkle data. This completion phase has not rerun contract experiments.",
        "ppt/notesSlides/notesSlide12.xml": "Speaker (Quan, 8:10-8:55): Historical T6 includes heterogeneous backend/network checks and one four-page Streamlit/MetaMask manual walkthrough for xspide_00439; manual UI remains 1/5. Those records do not validate the current React/Starlette interface, whose walkthrough is unverified in this completion phase. R31 five-case local timings do not measure D3 accumulation or full-pipeline latency. Current package output computes a CID; remote pinning requires a persistence receipt and retrieval, and defaults to pin_remote=false. Verify offchain_verified, onchain_verified, rpc_connected and rpc_error separately; offline matching is not an on-chain check. Extraction timing and E6 are separate benchmarks: full extraction median 13.88 ms/p95 50.84 ms over 7,446 contracts; E6 has 10 Ponzi and 97 non-Ponzi and remains sanity-only.",
        "ppt/notesSlides/notesSlide14.xml": "Speaker (Nhan, 9:50-10:45): E4b meets the registered improvement gate in the tested settings. The observed protocol differences and recorded T13 checks support their scoped claims. D3 gas savings are conditional on environment: Sepolia N=100 fails the target, and N>=155 is a derived crossover. E6 remains a sanity check with ten Ponzi contracts. Stable CFG attributions coexist with a non-significant CFG addition. Fold-fitted preprocessing and small S2/S4 effects support the recorded evaluation procedure without establishing exhaustive clone removal or the absence of all shortcuts.",
        "ppt/notesSlides/notesSlide15.xml": "Speaker (Quan, 10:45-11:15): The 24-case seed-42 audit records benign payout loops, pull Ponzis without recovered loops, fragmented dispatchers, and mixed-label groups. These are observed error patterns. The aggregate bigram/CFG performance gap has no isolated causal explanation. Mixed-label clusters require independent auditing, and SHAP describes model attribution. Approximate clone retrieval, missing S3, small E6, and EOA governance remain limits. The registered inference rule uses Nadeau-Bengio with Holm correction when it disagrees with Wilcoxon.",
    }
    if part in notes:
        for paragraph in node.findall(".//a:p", NS):
            if text(paragraph).startswith("Speaker ("):
                set_text(paragraph, notes[part])
    if slide is None:
        return

    shapes = {}
    for shape in node.findall(".//p:sp", NS) + node.findall(".//p:graphicFrame", NS):
        ident = shape.find(".//p:cNvPr", NS)
        if ident is not None:
            shapes[ident.get("id")] = shape

    if slide == 1:
        set_text(shapes["7"], text(shapes["7"]).replace("04 Dec 2026", "07 Dec 2026"))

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

    if slide == 9:
        set_text(shapes["14"], "TOP-5 GATE NOT MET")

    if slide == 10:
        set_text(shapes["3"], "RQ3b REJECTED (Sepolia)")
        set_text(shapes["14"], "RQ3b REJECTED")
        set_text(shapes["16"], "D1 full case: 484,818 / 1,881,226 gas. D2 compact case + events: 352,063 / 1,220,763. D3 root + proofs (N=100): 4,148.10 / 15,474.70 gas/case. Order: Cancun / Sepolia; see notes for dependencies and verification.")
        set_text(shapes["17"], "D1.attest receipt: 10.560s Sepolia / 1.212s Arb (n=30/network). D3 wait-to-N and full latency unmeasured; UI 1/5. RQ3b rejected.")
        set_text(shapes["19"], "[R12,R13,R22,R23,R29,R30] Merkle view: 36,993-42,110 est. gas/call (Cancun); fork attribution unverified")

    if slide == 11:
        set_text(shapes["15"], "States (k=2/3)")
        set_text(shapes["18"], "Fuzz violations")
        table = shapes["19"].find(".//a:tbl", NS)
        for row in table.findall("a:tr", NS):
            cells = row.findall("a:tc", NS)
            if text(cells[0]) == "T4-05":
                set_text(cells[1], "T11 fuzz (250) & T13 Sybil / tie")

    if slide == 12:
        for p in shapes["12"].findall(".//a:p", NS):
            if "manual UI" in text(p):
                set_text(p, "Historical Streamlit UI: 1/5 (00439); React/Starlette unverified")
        for p in shapes["21"].findall(".//a:p", NS):
            if "13.88 ms med" in text(p):
                set_text(p, "Why: Full extraction 13.88 ms median / 50.84 ms p95 (n=7,446, 0 errors). F-GSEM alone: 5.59 ms median. E6 has 10 unseen Ponzis (Risk R6).")

    if slide == 13:
        set_text(shapes["3"], "FIVE REGISTERED VERDICTS")

    if slide == 16:
        set_text(shapes["4"], "Five claims: evidence strengths, limits and possible extensions")
        set_text(shapes["13"], "MEASUREMENT BOUNDARIES")
        for paragraph in shapes["14"].findall(".//a:p", NS):
            value = text(paragraph)
            if "Q1" in value:
                set_text(paragraph, "D3: Sepolia N=100 fails; N>=155 is a derived crossover")
            elif "Q2" in value:
                set_text(paragraph, "E4c: non-significant incremental gain; retain the negative result")
        for table in node.findall(".//a:tbl", NS):
            for row in table.findall("a:tr", NS):
                cells = row.findall("a:tc", NS)
                if not cells:
                    continue
                if text(cells[0]) == "C1":
                    set_text(cells[4], "Common test / residual similarity; S3 not run")
                elif text(cells[0]) == "C4":
                    set_text(cells[4], "Governance, key and data availability risks")
                elif text(cells[0]) == "C5":
                    set_text(cells[4], "D3 full latency unmeasured; N>=155 derived")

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
