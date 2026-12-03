"""Cross-platform one-command reproduction and manifest validation for results/."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

KIT_ROOT = Path(__file__).resolve().parents[1]


def run_all(py: str) -> None:
    cmds = [
        [py, "scripts/aggregate.py", "t1-repro"],
        [py, "scripts/aggregate.py", "runs", "results/raw/T1-02_runs.csv", "--baseline", "E1", "--nb-ratio", "0.25", "--only-family", "lgbm"],
        [py, "scripts/aggregate.py", "t1-holm8"],
        [py, "scripts/aggregate.py", "t2-ablation"],
        [py, "scripts/aggregate.py", "t3-t4"],
        [py, "scripts/aggregate.py", "gas", "results/raw/T5-01_gas.csv", "--gas-price-gwei", "0.971057", "--alt-gas-price-gwei", "20", "--eth-usd", "1704.05"],
        [py, "scripts/aggregate.py", "latency", "results/raw/T5-02_latency.csv"],
        [py, "scripts/aggregate.py", "t6-e2e"],
        [py, "scripts/aggregate.py", "t7-robustness"],
        [py, "scripts/aggregate.py", "claim-evidence"],
        [py, "scripts/make_figures.py", "all"],
    ]
    for cmd in cmds:
        print("RUN:", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=KIT_ROOT, check=True)


def validate_manifest() -> None:
    manifest = pd.read_csv(KIT_ROOT / "results" / "RESULTS_MANIFEST.csv")
    missing = []
    for _, r in manifest.iterrows():
        fpath = KIT_ROOT / str(r["file"])
        if not fpath.exists() or fpath.stat().st_size == 0:
            missing.append(str(r["file"]))
        if r["type"] == "table":
            tex_p = fpath.with_suffix(".tex")
            if not tex_p.exists() or tex_p.stat().st_size == 0:
                missing.append(str(tex_p.relative_to(KIT_ROOT)))
        if r["type"] == "figure":
            png_p = fpath.with_suffix(".png")
            if not png_p.exists() or png_p.stat().st_size == 0:
                missing.append(str(png_p.relative_to(KIT_ROOT)))

    examples = [
        p
        for sub in ("results", "configs")
        for p in (KIT_ROOT / sub).rglob("*")
        if "EXAMPLE" in p.name.upper() or ".example" in p.name.lower()
    ]
    assert not missing, f"Missing or empty manifest outputs: {missing}"
    assert not examples, f"Found leftover example files: {examples}"
    print(f"Validated {len(manifest)} manifest entries (0 missing, 0 example files).")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--validate-only", action="store_true")
    a = p.parse_args()
    if not a.validate_only:
        run_all(sys.executable)
    validate_manifest()


if __name__ == "__main__":
    main()
