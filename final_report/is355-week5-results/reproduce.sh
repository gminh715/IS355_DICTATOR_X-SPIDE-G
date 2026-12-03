#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PY="${PY:-python}"
if [ -x "../../.venv/Scripts/python.exe" ]; then
  PY="../../.venv/Scripts/python.exe"
elif [ -x "../../.venv/bin/python" ]; then
  PY="../../.venv/bin/python"
fi

"$PY" scripts/aggregate.py t1-repro
"$PY" scripts/aggregate.py runs results/raw/T1-02_runs.csv --baseline E1 --nb-ratio 0.25 --only-family lgbm
"$PY" scripts/aggregate.py t1-holm8
"$PY" scripts/aggregate.py t2-ablation
"$PY" scripts/aggregate.py t3-t4
"$PY" scripts/aggregate.py gas results/raw/T5-01_gas.csv --gas-price-gwei 0.971057 --alt-gas-price-gwei 20 --eth-usd 1704.05
"$PY" scripts/aggregate.py latency results/raw/T5-02_latency.csv
"$PY" scripts/aggregate.py t6-e2e
"$PY" scripts/aggregate.py t7-robustness
"$PY" scripts/aggregate.py claim-evidence
"$PY" scripts/make_figures.py all
