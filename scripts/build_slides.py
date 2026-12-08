"""Stage the editable version 1.0 deck with canonical result figures."""
from __future__ import annotations
import zipfile
from io import BytesIO
from pathlib import Path
from defusedxml import minidom

try:
    from .release_metadata import release_identity
except ImportError:
    from release_metadata import release_identity

ROOT = Path(__file__).resolve().parents[1]
FIGURES = (
    "Fig_T1-01_clone_leakage_by_family", "Fig_T1-02_pr_auc_by_method",
    "Fig_T2-01_ablation_delta", "Fig_T2-02_shap_top10_gsem",
    "Fig_T5-01_gas_per_record", "Fig_T5-02_latency_ecdf",
    "Fig_T7-01_extraction_runtime", "Fig_T1-02_multi_baseline_delta",
)
DRAWING_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def main() -> None:
    tag, commit = release_identity(ROOT)
    source = ROOT / "doc/paper/slides_source.pptx"
    destination = ROOT / "build/release/1.0/X-SPIDE-G-1.0_Slides.pptx"
    destination.parent.mkdir(parents=True, exist_ok=True)
    replacements = {
        f"ppt/media/image{i}.png": (ROOT / "results/figures" / f"{name}.png").read_bytes()
        for i, name in enumerate(FIGURES, 1)
    }
    buffer = BytesIO()
    metadata_count = 0
    with zipfile.ZipFile(source) as incoming, zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as outgoing:
        for entry in incoming.infolist():
            data = replacements.get(entry.filename, incoming.read(entry.filename))
            if entry.filename.startswith("ppt/slides/slide") and entry.filename.endswith(".xml"):
                document = minidom.parseString(data)
                changed = False
                for paragraph in document.getElementsByTagNameNS(DRAWING_NS, "p"):
                    nodes = list(paragraph.getElementsByTagNameNS(DRAWING_NS, "t"))
                    value = "".join(child.data for node in nodes for child in node.childNodes if child.nodeType == child.TEXT_NODE)
                    if value == "• Security: No private credentials in release files":
                        assert len(nodes) == 3, "Preserve the bullet, bold label and normal value runs"
                        for node, replacement in zip(nodes[1:], ("Release: ", f"{tag} · commit {commit[:7]}")):
                            while node.firstChild:
                                node.removeChild(node.firstChild)
                            node.appendChild(document.createTextNode(replacement))
                        metadata_count += 1
                        changed = True
                if changed:
                    data = document.toxml(encoding="utf-8")
            outgoing.writestr(entry, data)
    assert metadata_count == 1, "Expected exactly one reproducibility slide metadata anchor"
    destination.write_bytes(buffer.getvalue())
    with zipfile.ZipFile(destination) as package:
        assert package.testzip() is None, "Invalid slide package"
    print(f"Staged version 1.0 slides: {destination}; {tag}, commit {commit[:7]}")


if __name__ == "__main__":
    main()
