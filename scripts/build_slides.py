"""Stage the editable version 1.0 deck with canonical result figures."""
from __future__ import annotations
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIGURES = (
    "Fig_T1-01_clone_leakage_by_family", "Fig_T1-02_pr_auc_by_method",
    "Fig_T2-01_ablation_delta", "Fig_T2-02_shap_top10_gsem",
    "Fig_T5-01_gas_per_record", "Fig_T5-02_latency_ecdf",
    "Fig_T7-01_extraction_runtime", "Fig_T1-02_multi_baseline_delta",
)


def main() -> None:
    source = ROOT / "doc/paper/slides_source.pptx"
    destination = ROOT / "build/release/1.0/X-SPIDE-G-1.0_Slides.pptx"
    destination.parent.mkdir(parents=True, exist_ok=True)
    replacements = {
        f"ppt/media/image{i}.png": (ROOT / "results/figures" / f"{name}.png").read_bytes()
        for i, name in enumerate(FIGURES, 1)
    }
    with zipfile.ZipFile(source) as incoming, zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as outgoing:
        for entry in incoming.infolist():
            outgoing.writestr(entry, replacements.get(entry.filename, incoming.read(entry.filename)))
    with zipfile.ZipFile(destination) as package:
        assert package.testzip() is None, "Invalid slide package"
    print(f"Staged version 1.0 slides: {destination}")


if __name__ == "__main__":
    main()
