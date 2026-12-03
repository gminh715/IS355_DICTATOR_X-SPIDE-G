"""Measure five local E2E diagnostic cases; these do not replace manual Sepolia runs."""
from __future__ import annotations

import csv
import datetime as dt
import json
import platform
import subprocess
import time
from pathlib import Path

from eth_tester import EthereumTester, PyEVMBackend
from eth_utils import keccak
from web3 import Web3
from web3.providers.eth_tester import EthereumTesterProvider

from src.contracts.compiler import compile_contract
from src.evidence.canonical import build_evidence_bundle, case_id_hex, evidence_hash_hex
from src.evidence.inference import analyze_dataset_sample, load_baseline_model, load_s_code_catalog


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    model = load_baseline_model()
    catalog = load_s_code_catalog()
    compiled = compile_contract("D1", use_cache=True)
    w3 = Web3(EthereumTesterProvider(EthereumTester(PyEVMBackend())))
    accounts = w3.eth.accounts
    factory = w3.eth.contract(abi=compiled.abi, bytecode=compiled.bytecode)
    receipt = w3.eth.wait_for_transaction_receipt(factory.constructor(accounts[0]).transact({"from": accounts[0]}))
    contract = w3.eth.contract(address=receipt.contractAddress, abi=compiled.abi)
    for auditor in accounts[1:4]:
        w3.eth.wait_for_transaction_receipt(contract.functions.add_auditor(auditor).transact({"from": accounts[0]}))
    w3.eth.wait_for_transaction_receipt(contract.functions.set_threshold(2).transact({"from": accounts[0]}))
    commit = subprocess.check_output(["git", "rev-parse", "--short=7", "HEAD"], cwd=root, text=True).strip()
    date = dt.datetime.now(dt.timezone.utc).isoformat()
    rows = []
    for i, sample_id in enumerate(catalog.iloc[:5]["sample_id"].astype(str)):
        current = {"scenario_id": "T6-01", "run_id": f"LOCAL-DIAGNOSTIC-{i+1}", "sample_id": sample_id,
                   "network": "local_pyevm", "scope": "additional diagnostic, not registered manual Sepolia repetition",
                   "git_commit": commit, "run_date": date, "machine": platform.node()}
        def measure(stage, operation):
            start = time.perf_counter()
            try:
                result = operation()
            except Exception as error:
                rows.append({**current, "stage": stage, "duration_s": time.perf_counter()-start, "status": "FAIL", "detail": type(error).__name__})
                raise
            rows.append({**current, "stage": stage, "duration_s": time.perf_counter()-start, "status": "PASS", "detail": ""})
            return result
        analysis = measure("inference_shap_cfg", lambda: analyze_dataset_sample(catalog, model, sample_id))
        def canonical():
            ev = build_evidence_bundle(source_chain_id=analysis.source_chain_id, subject_address=analysis.subject_address,
                code_hash=analysis.code_hash, dataset_id=analysis.dataset_id, sample_id=analysis.sample_id,
                feature_schema_hash=analysis.feature_schema_hash, model_version_hash=analysis.model_version_hash,
                score=analysis.score, threshold=analysis.threshold, predicted_label=analysis.predicted_label,
                shap_top_k=analysis.shap_top_k, run_id="0x"+keccak(text=f"week5-stage-{i}").hex())
            return ev, case_id_hex(ev["source_chain_id"],ev["subject_address"],ev["model_version_hash"],ev["run_id"]), evidence_hash_hex(ev)
        ev, cid, evhash = measure("canonicalization_hash", canonical)
        def transact(fn, sender):
            rec = w3.eth.wait_for_transaction_receipt(fn.transact({"from":sender}))
            assert rec.status == 1
            return rec
        measure("register_case",lambda:transact(contract.functions.register_case(cid,Web3.to_checksum_address(ev["subject_address"]),ev["source_chain_id"],evhash,ev["model_version_hash"],"ipfs://local-diagnostic"),accounts[1]))
        for j in [1,2]:
            measure(f"attest_{j}",lambda j=j:transact(contract.functions.attest(cid,1,b"\x00"*32),accounts[j]))
        def verify():
            assert contract.functions.verify_evidence(cid,evhash).call()
            assert not contract.functions.verify_evidence(cid,"0x"+"00"*32).call()
        measure("verify_exact_and_tamper",verify)
    out = root / "results/raw/T6-01_stage_timings.csv"
    with out.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print(f"Recorded {len(rows)} local stage observations across 5 diagnostic cases: {out}")


if __name__ == "__main__":
    main()
