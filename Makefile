ifneq ($(wildcard .venv/Scripts/python.exe),)
PYTHON ?= .venv/Scripts/python.exe
else ifneq ($(wildcard .venv/bin/python),)
PYTHON ?= .venv/bin/python
else
PYTHON ?= python
endif

.PHONY: help install results tables figures validate-results export-raw phase1 phase2 phase3 phase4 phase4-xai phase5-test phase6-demo phase7-e5-offline phase8-trace verify clean-clone-e1 test dapp

help:
	@echo "X-SPIDE-G Reproducibility Targets:"
	@echo "  make install           Install pinned dependencies from requirements.txt"
	@echo "  make results           Regenerate all Week 5 paper/slide tables & figures from results/raw/"
	@echo "  make validate-results  Validate all 31 RESULTS_MANIFEST.csv entries"
	@echo "  make verify            Research checks: E1 refit, fresh local E5 gas, contract/evidence tests; may bootstrap data"
	@echo "  make clean-clone-e1    Bootstrap raw data (if absent), rebuild Phase 1, verify E1 + contract tests"
	@echo "  make test              Run full pytest suite"
	@echo "  make phase1            Download manifest data & run Phase 1 audit/splits"
	@echo "  make phase2            Run Phase 2 E0/E1/E2 5x5 grouped CV & baseline_v1 card"
	@echo "  make phase3            Extract F-BIGRAM, F-GSTAT, F-GSEM features & timings"
	@echo "  make phase4            Run Phase 4 E3-E4d, sensitivity S1-S4, E6 & stats"
	@echo "  make phase4-xai        Generate SHAP, CFG, and error analysis outputs"
	@echo "  make phase5-test       Run smart contract execution suite (T1-T13) with coverage"
	@echo "  make phase6-demo       Run CLI Anvil E2E evidence + tamper verification demo"
	@echo "  make phase7-e5-offline Run offline Anvil E5 benchmark (overwrites local CSV/JSON)"
	@echo "  make phase8-trace      Regenerate traceability_matrix.{csv,md}"
	@echo "  make dapp              Launch X-SPIDE-G DeFi Firewall web demo + Anvil RPC"

install:
	$(PYTHON) -m pip install -r requirements.txt
	$(PYTHON) -m pip install -e . --no-deps

results: tables figures
	$(PYTHON) scripts/reproduce_all.py --validate-only

tables:
	$(PYTHON) scripts/aggregate.py t1-repro
	$(PYTHON) scripts/aggregate.py runs results/raw/T1-02_runs.csv --baseline E1 --nb-ratio 0.25 --only-family lgbm
	$(PYTHON) scripts/aggregate.py t1-holm8
	$(PYTHON) scripts/aggregate.py t2-ablation
	$(PYTHON) scripts/aggregate.py t3-t4
	$(PYTHON) scripts/aggregate.py gas results/raw/T5-01_gas.csv --gas-price-gwei 0.971057 --alt-gas-price-gwei 20 --eth-usd 1704.05
	$(PYTHON) scripts/aggregate.py latency results/raw/T5-02_latency.csv
	$(PYTHON) scripts/aggregate.py t6-e2e
	$(PYTHON) scripts/aggregate.py t7-robustness
	$(PYTHON) scripts/aggregate.py claim-evidence

figures:
	$(PYTHON) scripts/make_figures.py all

validate-results:
	$(PYTHON) scripts/reproduce_all.py --validate-only

export-raw:
	$(PYTHON) scripts/export_from_repo.py

phase1:
	$(PYTHON) -m src.data.download
	$(PYTHON) -m src.data.pipeline --skip-rpc

phase2:
	$(PYTHON) -m src.models.run_phase2

phase3:
	$(PYTHON) -m src.features.pipeline

phase4:
	$(PYTHON) -m src.models.run_phase4_experiments

phase4-xai:
	$(PYTHON) -m src.models.phase4_xai

phase5-test:
	$(PYTHON) -m pytest tests/contracts --cov=src/contracts --cov-report=term-missing -v

phase6-demo:
	$(PYTHON) -m scripts.run_phase6_e2e_demo

phase7-e5-offline:
	$(PYTHON) -m scripts.run_phase7_e5 --skip-live

phase8-trace:
	$(PYTHON) -m scripts.build_phase8_traceability

verify:
	$(PYTHON) -m scripts.run_all --mode verify

clean-clone-e1:
	$(PYTHON) -m scripts.run_all --mode clean-clone

test:
	$(PYTHON) -m pytest -v

dapp:
	$(PYTHON) -m scripts.run_firewall_demo --with-anvil-rpc --seed-demo-state --open-browser
