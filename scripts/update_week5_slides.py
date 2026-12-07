"""Focused Open XML edits preserving the original editable PowerPoint package.

The final deck is rendered and reviewed with Artifact Tool. Native tables,
speaker notes, theme resources, and all original image placements are retained.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import subprocess
import zipfile
from pathlib import Path
import xml.etree.ElementTree as E
from clean_week5_annotations import clean_display_annotations
from sync_week5_content import synchronize_content

ROOT = Path(__file__).resolve().parents[1]
NS = {"a":"http://schemas.openxmlformats.org/drawingml/2006/main", "p":"http://schemas.openxmlformats.org/presentationml/2006/main"}
for prefix, uri in NS.items(): E.register_namespace(prefix, uri)

def text(node): return "".join(t.text or "" for t in node.findall(".//a:t", NS))

def set_text(node, value):
    ts = node.findall(".//a:t",NS)
    if ts:
        ts[0].text=value
        for t in ts[1:]: t.text=""

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--commit"); parser.add_argument("--fuzz-complete",action="store_true"); args=parser.parse_args()
    commit=args.commit or subprocess.check_output(["git","rev-parse","--short=7","HEAD"],cwd=ROOT,text=True).strip()
    src=ROOT/"doc/week5/slides_source.pptx"; dst=ROOT/"build/week5/4_DICTATOR_IS355_Week5_Slides.pptx"
    dst.parent.mkdir(parents=True, exist_ok=True)
    replacements={
        "3 METRICS · 7 VERDICTS":"3 METRICS · 5 REGISTERED HYPOTHESES",
        "4 SUPPORTED · 3 REJECTED":"2 SUPPORTED · 2 INCONCLUSIVE · 1 REJECTED" if args.fuzz_complete else "1 SUPPORTED · 3 INCONCLUSIVE · 1 REJECTED",
        "4 hypotheses Supported · 3 Rejected under locked Week 4 gates":"Five Week 4 hypotheses: two supported, two inconclusive, one rejected",
        "H1 · Supported":"RQ1 · Inconclusive", "H2a · Supported":"RQ2a · Supported",
        "H2b · Rejected":"CFG gain below MDE", "H3 · Rejected":"RQ2b · Inconclusive",
        "H4 · Supported":"RQ3a · Supported" if args.fuzz_complete else "RQ3a · Inconclusive",
        "H5a · Rejected":"D1 gas above estimate", "H5b · Supported*":"RQ3b · Rejected",
        "*H5b Supported on Cancun & Arb Sepolia; Sepolia EIP-8037 needs N >= 155":"RQ3b: Cancun/L2 gas passes, Sepolia N=100 fails; registered manual UI repetition is 1/5",
        "175 / 400 (4 fam)":"175 / 425 configs-folds", "175 / 200 folds":"175 / 275 incl. refs",
        "250 / 25 traces":"250 / 250 traces" if args.fuzz_complete else "250 / 25 traces",
        "Partial (fuzz)":"Complete" if args.fuzz_complete else "Partial (fuzz)",
        "12/16 scenarios complete · 4 partial scopes logged transparently":"13/16 scenarios complete, 3 partial scopes retained" if args.fuzz_complete else "12/16 scenarios complete, 4 partial scopes retained",
        "T4-05 / WDAC:":"T4-05 history:", "25 traces · Part 4c CSV.":"250-trace confirmation, 3 Dec JUnit." if args.fuzz_complete else "25 historical traces, preliminary.",
        "Zero CBOR/opcode shortcuts; CFG loop-call tops F-GSEM SHAP":"Small CBOR/opcode effects and stable CFG SHAP across five seeds",
        "SANITY PASS · H3 REJECTED":"RQ2b INCONCLUSIVE", "CLEAN SANITY · H3 REJECTED":"TOP-5 ACCEPTANCE NOT MET",
        "H3 Rejected (global rank 5–8, mean 6.2; S3 0% timestamps) · Stable XAI.":"RQ2b inconclusive: top-5 gate fails, top-10 rejection condition does not hold. S3 unavailable.",
        "H5a REJECT · H5b COND.":"RQ3b REJECTED ON SEPOLIA",
        "D1 <= 250k · D3 <= 10k · <= 2 blks (21k tx floor, 12 s slot).":"Registered D3 N=100 <=10k gas/case, Sepolia <=2 blocks and 5/5 manual E2E cases.",
        "H5a Rejected · H5b Supported (Cancun/L2) · Route L2 or N >= 155 L1.":"RQ3b rejected at Sepolia N=100. L2 or larger N is a follow-up design, not a revised acceptance gate.",
        "5/5 T6-01:":"5 heterogeneous checks:", "PyEVM, Sepolia, Arb, UI (00439)":"PyEVM, Sepolia, Arb; manual UI is 1/5 (00439)",
        "4/4 T6-02:":"4 heterogeneous batches:",
        "Real-time E2E verified · Honest R6 flag prevents overclaim.":"Manual E2E remains preliminary. R31 adds 5 local cases with stage timing; E6 remains sanity-only.",
        "Locked Week 4 criteria · Zero post-hoc edits · CI crossing 0 != equal.":"Original RQ IDs retained. RQ2a component findings are not extra registered hypotheses. CI crossing 0 does not prove equality.",
        "Strong / H3 Neg.":"Strong stability / RQ2b inconclusive",
        "1. Archival S3:":"1. Manual E2E:", "Link creation block_number via RPC":"Additional interactive cases and independent batches",
        "2. Safe Multisig:":"2. Archival S3:", "Migrate EOA owner to 2-of-3 timelock":"Recover timestamps before temporal evaluation",
        "3. Symbolic CFG:":"3. Governance / CFG:", "Lift 7.06% indirect jump dispatchers":"Evaluate multisig governance and symbolic CFG recovery",
        "Zero keys, mnemonics, or .env committed":"No private credentials in release files",
        "16 tables + 8 figures":"17 tables + 8 figures",
        "R1–R30":"R1–R31",
        "30 traceable artifacts linking slide numbers to raw CSVs and commits":"31 manifest entries; R31 adds five-case local stage timing (see repository)",
        "30 MANIFEST ENTRIES":"31 MANIFEST ENTRIES",
        "No inline comments in returned 4_DICTATOR_IS355_Week4.docx; 7 pre-M2/M3 internal audit upgrades tracked below.":"7 Dec update: three feedback PDFs are archived. The seven items below are earlier internal audits; formal response remains pending.",
        "7 internal audit upgrades resolved pre-M2/M3 · Milestones M1–M4":"Internal audit actions and milestone evidence",
        "25 Hypothesis traces":"250 Hypothesis traces" if args.fuzz_complete else "25 Hypothesis traces",
        "250 / 25 traces":"250 / 250 traces" if args.fuzz_complete else "250 / 25 traces",
        "25 traces":"250 traces" if args.fuzz_complete else "25 traces",
        "25 fuzz":"250 fuzz" if args.fuzz_complete else "25 fuzz",
        "Not Sig.":"Not significant",
        "H1 Supported":"RQ1 Inconclusive",
        "H2a Supported":"RQ2a Supported",
        "H2b Rejected":"CFG increment below MDE",
        "No shortcuts:":"Sensitivity:",
        "T11 fuzz (25 x)":"T11 fuzz (250 x)" if args.fuzz_complete else "T11 fuzz (25 x)",
        "T11 fuzz (25x)":"T11 fuzz (250x)" if args.fuzz_complete else "T11 fuzz (25x)",
        "E0 1009_47feats_unbal":"E0 holdout, unbalanced (47)",
        "E0 1009_47feats_default":"E0 holdout, default (47)",
        "E0 random5fold_47feats_unbal":"E0 CV, unbalanced (47)",
        "E0 random5fold_99feats":"E0 CV (99)",
        "LNCS Report Table 11":"LNCS Report Table 9",
        "4 Supported, 3 Rejected honestly (Slide 13)":"2 Supported, 2 Inconclusive, 1 Rejected (Slide 13)" if args.fuzz_complete else "1 Supported, 3 Inconclusive, 1 Rejected (Slide 13)",
        "Impact: H1 Supported":"Impact: RQ1 inconclusive overall",
        "✓ No shortcuts:":"✓ Sensitivity:",
        "Win App Control blocks _scrypt.pyd (WinError 4551). T3/T4 CSVs follow Part 4c schema from 5120e68 PyEVM (61/61) & Sepolia logs.":"2 Dec WDAC restriction retained. Separate 3 Dec JUnit records the 250-trace confirmation; no completion-phase contract re-run." if args.fuzz_complete else "Historical WDAC restriction and original T3/T4 records; confirmation not selected for this preview.",
        "Two structural gaps → Three RQs & Seven Week 4 criteria":"Two structural gaps lead to five registered hypotheses",
        "RQ1\nReproduction / leakage":"RQ1",
        "RQ2a / RQ2b\nDetection / explanation":"RQ2a / RQ2b",
        "RQ3a / RQ3b\nInvariants / cost / E2E":"RQ3a / RQ3b",
        "D1 <= 250k · D3 <= 10k, <= 2 blk":"D3 <=10k at N=100, <=2 blocks and 5/5 E2E",
        "RQ1\n(H1)":"RQ1",
        "RQ2\n(H2a/b, H3)":"RQ2a / RQ2b",
        "RQ3\n(H4, H5a/b)":"RQ3a / RQ3b",
        "Impact: H1 Supported · Locks honest E1 baseline (0.8767 ± 0.0254).":"Impact: RQ1 inconclusive overall. Clone leakage is supported; E0 reproduction depends on configuration.",
        "H2a Supported · H2b Rejected · Adopt +F-BIGRAM.":"RQ2a supported by E4b. CFG addition does not meet the registered improvement gate.",
        "(H4: 100% tests/asserts, 0 fuzz)":"(RQ3a: all tests/asserts, zero counterexamples)",
        "H4 Supported · Residual T4-06 → Safe multisig + Git mirror.":"RQ3a supported by the 250-trace re-run. Residual T4-06 risks require operational controls." if args.fuzz_complete else "RQ3a preliminary at 25/250 traces. Residual T4-06 risks require operational controls.",
        "v1.1 T13 + 25 traces · WDAC CSV":"v1.1 T13 + 250 traces, 3 Dec JUnit" if args.fuzz_complete else "v1.1 T13 + 25 traces, historical CSV",
    }
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst,"w",zipfile.ZIP_DEFLATED) as zout:
        appendix_source = zin.read("ppt/slides/slide21.xml")
        appendix_rels = zin.read("ppt/slides/_rels/slide21.xml.rels")
        for entry in zin.infolist():
            data=zin.read(entry.filename)
            if entry.filename.startswith(("ppt/slides/slide","ppt/notesSlides/notesSlide")) and entry.filename.endswith(".xml"):
                node=E.fromstring(data)
                for t in node.findall(".//a:t",NS):
                    value=t.text or ""
                    for old,new in replacements.items(): value=value.replace(old,new)
                    value=value.replace("f0fb247",commit)
                    t.text=value
                if entry.filename=="ppt/slides/slide2.xml":
                    tree=node.find(".//p:spTree",NS)
                    for shape in list(tree):
                        if text(shape).strip() in {"CFG gain below MDE","D1 gas above estimate"}: tree.remove(shape)
                    chips=[shape for shape in tree if text(shape).strip().startswith(("RQ1 · Inconclusive","RQ2a · Supported","RQ2b · Inconclusive","RQ3a · ","RQ3b · Rejected"))]
                    for k,shape in enumerate(chips):
                        shape.find(".//a:xfrm/a:off",NS).set("x",str(int((.72+2.4*k)*914400)))
                        shape.find(".//a:xfrm/a:ext",NS).set("cx",str(int(2.3*914400)))
                if entry.filename=="ppt/slides/slide13.xml":
                    table=node.find(".//a:tbl",NS); trs=table.findall("a:tr",NS); template=copy.deepcopy(trs[1]); grid=table.find("a:tblGrid",NS)
                    for child in list(grid): grid.remove(child)
                    for width in [0.85,3.15,4.25,1.4,2.58]: E.SubElement(grid,"{%s}gridCol"%NS['a'],{"w":str(int(width*914400))})
                    data_rows=[
                        ["Week 4 ID","Registered criterion","Observed (actual n)","Verdict","Interpretation"],
                        ["RQ1","E0 F1/ROC within .02, leakage >=.015","E0 F1 .834 vs .867 fails; alternatives pass. Leakage -.0484 (n=25)","Inconclusive","Reproduction is configuration-dependent"],
                        ["RQ2a","Any variant: delta>=.020, NB CI>0, Holm p<.05","E4b +.0227 [.0096,.0358], p=.0093, 25/25 wins","Supported","Bigrams pass; CFG increment fails gate"],
                        ["RQ2b",">=2 CFG features in global top-5; sensitivity gates","Best global rank 5–8, mean 6.2. Parse failures 0. S3 absent, E6 10 Ponzi","Inconclusive","Top-5 gate fails, rejection condition not met"],
                        ["RQ3a","All invariants and tests, 250 fuzz traces","61/61 tests, 58/58 asserts, 250 traces, 0 counterexamples" if args.fuzz_complete else "61/61 historical tests, 58/58 asserts, 25/250 traces","Supported" if args.fuzz_complete else "Inconclusive","3 Dec historical JUnit" if args.fuzz_complete else "Historical evidence, incomplete repetition"],
                        ["RQ3b","D3 N=100 <=10k, Sepolia <=2 blocks, 5/5 UI","4,148 Cancun/L2; 15,475 Sepolia fails. 1 block (n=30); UI 1/5","Rejected","L2 success does not change original gate"],
                    ]
                    for row in trs: table.remove(row)
                    for ri,values in enumerate(data_rows):
                        row=copy.deepcopy(template); cells=row.findall("a:tc",NS)
                        for c in cells: row.remove(c)
                        row.set("h",str(int((.42 if ri==0 else .80)*914400)))
                        for value in values:
                            cell=copy.deepcopy(cells[0]); set_text(cell,value)
                            for pr in cell.findall(".//a:rPr",NS): pr.set("sz","1000"); pr.set("b","1" if ri==0 else "0")
                            row.append(cell)
                        table.append(row)
                if entry.filename=="ppt/slides/slide21.xml":
                    tree=node.find(".//p:spTree",NS)
                    for shape in list(tree):
                        ident=shape.find(".//p:cNvPr",NS)
                        if ident is not None and ident.get("id") in {"9","11"}: tree.remove(shape)
                        elif ident is not None and ident.get("id")=="10": set_text(shape,"Published/reproduced details: Appendix A7")
                # Course minimum sizes. Footers/citations remain at their source size.
                for table in node.findall(".//a:tbl",NS):
                    for pr in table.findall(".//a:rPr",NS):
                        size=int(pr.get("sz","1000")); pr.set("sz",str(max(1000,round(size/50)*50)))
                for shape in node.findall(".//p:sp",NS):
                    offset=shape.find(".//a:xfrm/a:off",NS)
                    if offset is not None and 1.25*914400 < int(offset.get("y","0")) < 6.55*914400:
                        for pr in shape.findall(".//a:rPr",NS):
                            size=int(pr.get("sz","1200"))
                            if size<1200: pr.set("sz","1200")
                clean_display_annotations(node, entry.filename)
                synchronize_content(node, entry.filename)
                data=E.tostring(node,encoding="utf-8",xml_declaration=True)
            elif entry.filename=="[Content_Types].xml":
                data=data.replace(b"</Types>",b'<Override PartName="/ppt/slides/slide23.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/></Types>')
            elif entry.filename=="ppt/presentation.xml":
                node=E.fromstring(data); ids=node.find("p:sldIdLst",NS)
                E.SubElement(ids,"{%s}sldId"%NS['p'],{"id":"999","{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id":"rIdWeek5A7"})
                data=E.tostring(node,encoding="utf-8",xml_declaration=True)
            elif entry.filename=="ppt/_rels/presentation.xml.rels":
                node=E.fromstring(data)
                E.SubElement(node,"{http://schemas.openxmlformats.org/package/2006/relationships}Relationship",{"Id":"rIdWeek5A7","Type":"http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide","Target":"slides/slide23.xml"})
                data=E.tostring(node,encoding="utf-8",xml_declaration=True)
            elif entry.filename=="docProps/app.xml":
                data=data.replace(b"<Slides>22</Slides>",b"<Slides>23</Slides>")
            # Figures come from the canonical result package, including label fixes.
            figure_names = ["Fig_T1-01_clone_leakage_by_family", "Fig_T1-02_pr_auc_by_method", "Fig_T2-01_ablation_delta", "Fig_T2-02_shap_top10_gsem", "Fig_T5-01_gas_per_record", "Fig_T5-02_latency_ecdf", "Fig_T7-01_extraction_runtime", "Fig_T1-02_multi_baseline_delta"]
            for index, figure in enumerate(figure_names, 1):
                if entry.filename == f"ppt/media/image{index}.png":
                    data = (ROOT / "results/figures" / f"{figure}.png").read_bytes()
            zout.writestr(entry,data)
        # A separate appendix slide gives the full reproduction table readable rows.
        node=E.fromstring(appendix_source); tree=node.find(".//p:spTree",NS)
        for shape in list(tree):
            ident=shape.find(".//p:cNvPr",NS); sid=ident.get("id") if ident is not None else ""
            if sid not in {"1","2","3","4","5","6","10","11","13","14","15"} and shape.tag.split('}')[-1] not in {'nvGrpSpPr','grpSpPr'}: tree.remove(shape); continue
            if sid=="2": set_text(shape,"APPENDIX A7 · PUBLISHED VS REPRODUCED")
            if sid=="3": set_text(shape,"R1 · REPRODUCTION TOLERANCE")
            if sid=="4": set_text(shape,"Baseline reproduction depends on the chosen E0 configuration")
            if sid=="10":
                set_text(shape,"E0: n=1 holdout or n=5 CV folds. Mean ± SD for CV. Registered tolerance ±0.02.")
                shape.find(".//a:xfrm/a:off",NS).set("y",str(int(1.3*914400)))
                shape.find(".//a:xfrm/a:ext",NS).set("cx",str(int(12.0*914400)))
            if sid=="11":
                xf=shape.find("p:xfrm",NS); off=xf.find("a:off",NS); ext=xf.find("a:ext",NS)
                old_w=int(ext.get("cx")); ext.set("cx",str(int(12.23*914400))); ext.set("cy",str(int(4.7*914400))); off.set("y",str(int(1.85*914400)))
                for col in shape.findall(".//a:gridCol",NS): col.set("w",str(int(int(col.get("w"))*12.23*914400/old_w)))
                for row in shape.findall(".//a:tr",NS): row.set("h",str(int(.65*914400)))
            if sid=="14": set_text(shape,"[R1] Tab_T1-01_published_vs_reproduced.csv · source commit "+commit)
            if sid=="15": set_text(shape,"DICTATOR · IS355 W5 | App. A7")
            for t in shape.findall(".//a:t",NS):
                value=t.text or ""
                for old,new in replacements.items(): value=value.replace(old,new)
                t.text=value.replace("f0fb247",commit)
            for pr in shape.findall(".//a:rPr",NS):
                if sid=="11": pr.set("sz","1600")
                elif sid=="10": pr.set("sz","1400")
        clean_display_annotations(node, "ppt/slides/slide23.xml")
        synchronize_content(node, "ppt/slides/slide23.xml")
        zout.writestr("ppt/slides/slide23.xml",E.tostring(node,encoding="utf-8",xml_declaration=True))
        zout.writestr("ppt/slides/_rels/slide23.xml.rels",appendix_rels)
    print(f"Updated {dst} for source commit {commit}")

if __name__=="__main__": main()
