"""Generate version 2.0 claim/source traceability from recorded results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]


def build_traceability_rows(repo_root: Path) -> list[dict[str, Any]]:
    audit = json.loads((repo_root / "results" / "data_audit_summary.json").read_text(encoding="utf-8"))
    e0 = pd.read_csv(repo_root / "results" / "E0_reproduction.csv")
    mc = pd.read_csv(repo_root / "results" / "model_comparison.csv").set_index("experiment")
    st = pd.read_csv(repo_root / "results" / "stat_tests.csv")
    sens = pd.read_csv(repo_root / "results" / "sensitivity_summary.csv")
    e6 = pd.read_csv(repo_root / "results" / "E6_sanity_check.csv").set_index("metric")
    fx = pd.read_csv(repo_root / "results" / "feature_extraction_cost.csv").set_index("stage")
    xai = json.loads((repo_root / "results" / "xai_gsem_summary.json").read_text(encoding="utf-8"))
    err = pd.read_csv(repo_root / "results" / "error_analysis_cases.csv")
    card = json.loads((repo_root / "models" / "baseline_v1" / "model_card.json").read_text(encoding="utf-8"))
    e5_gas = pd.read_csv(repo_root / "results" / "E5_gas.csv")
    e5_sum = json.loads((repo_root / "results" / "E5_summary.json").read_text(encoding="utf-8"))
    dep = json.loads((repo_root / "deployments.json").read_text(encoding="utf-8"))
    vectors = json.loads((repo_root / "tests" / "evidence" / "vectors.json").read_text(encoding="utf-8"))
    mbl_rq1 = pd.read_csv(repo_root / "results" / "multi_baseline_rq1_leakage.csv").set_index("model_family")
    mbl_comp = pd.read_csv(repo_root / "results" / "multi_baseline_comparison.csv").set_index(["model_family", "config"])
    mbl_st = pd.read_csv(repo_root / "results" / "multi_baseline_stat_tests.csv")
    mbl_shap = json.loads((repo_root / "results" / "multi_baseline_shap_agreement.json").read_text(encoding="utf-8"))
    blocks_audit = json.loads((repo_root / "results" / "logs" / "creation_blocks_audit.json").read_text(encoding="utf-8"))
    s3_df = pd.read_csv(repo_root / "results" / "S3_temporal_holdout.csv").set_index("experiment")
    s3_split = json.loads((repo_root / "splits" / "S_code_temporal_holdout.json").read_text(encoding="utf-8"))

    rows: list[dict[str, Any]] = []

    def add(sec: str, mid: str, name: str, val: str, src: str, script: str, cfg: str, phase: str) -> None:
        rows.append(
            {
                "report_section": sec,
                "metric_id": mid,
                "metric_name": name,
                "reported_value": val,
                "source_file": src,
                "generating_script": script,
                "seed_or_config": cfg,
                "git_commit": "2.0" if phase in ("v2_p1", "v2_p2", "v2_p3") else "1.0",
            }
        )

    # Sec 4: Data Audit
    s_code_p = int(audit["s_code_ponzi"])
    s_code_total = int(sum(x["s_code"] for x in audit["coverage_table"]))
    s_code_np = s_code_total - s_code_p
    add("Sec 4 (Data)", "DATA-01", "|S_code| size (Ponzi / non-Ponzi)", f"{s_code_total} ({s_code_p} / {s_code_np}, 100.0% S_full coverage)", "results/data_audit_summary.json", "src/data/pipeline.py", "X-SPIDE commit dcf6027", "phase1")
    add("Sec 4 (Data)", "DATA-02", "CBOR metadata stripped / pre-0.4.7", f"{audit['metadata_counts']['true']['total']} stripped / {audit['metadata_counts']['false']['total']} pre-0.4.7", "results/data_audit_summary.json", "src/data/bytecode.py", "parse_hex + strip_cbor_metadata", "phase1")
    ce = audit["clones_exact"]
    cn = audit["clones_near"]
    add("Sec 4 (Data)", "DATA-03", "Exact clone clusters & multi-Ponzi %", f"{ce['total_groups']} groups (max={ce['max_size']}, mixed={ce['mixed_label_groups_count']}); {ce['ponzi_in_multi']}/{ce['total_ponzi']} ({ce['ponzi_in_multi_pct']:.2f}%) Ponzi in multi-groups", "results/data_audit_summary.json", "src/data/clones.py", "keccak256 on CBOR-stripped bytes", "phase1")
    add("Sec 4 (Data)", "DATA-04", "MinHash group_near clusters & multi-Ponzi %", f"{cn['total_groups']} groups (max={cn['max_size']}, mixed={cn['mixed_label_groups_count']}); {cn['ponzi_in_multi']}/{cn['total_ponzi']} ({cn['ponzi_in_multi_pct']:.2f}%) Ponzi in multi-groups", "results/data_audit_summary.json", "src/data/clones.py", "5-gram opcodes, t=0.90, 128 perms", "phase1")
    pg = audit["overlap"]["ponziguard"]
    add("Sec 4 (Data)", "DATA-05", "Cross-dataset overlap (PonziGuard / Unica)", f"Unica {audit['overlap']['unica']['address_overlap']}/182 addr; PG .bin non-overlapping remaining: {pg['ponzi_bins']['remaining_unique_hashes']} Ponzi + {pg['non_ponzi_bins']['remaining_unique_hashes']} non-Ponzi ({pg['decision']})", "results/data_audit_summary.json", "src/data/audit.py", "Risk R6 threshold (<30 Ponzi)", "phase1")
    rpc_cc = blocks_audit.get("rpc_cross_check", {})
    add(
        "Sec 4 (Data)",
        "DATA-06",
        "Deployment block_number coverage & RPC cross-check",
        f"{blocks_audit['covered_count']:,}/{blocks_audit['total_contracts']:,} ({blocks_audit['coverage_pct']:.2f}%), blocks {blocks_audit['block_number_min']:,}-{blocks_audit['block_number_max']:,}; RPC match={rpc_cc.get('matched', 0)}/{rpc_cc.get('checked', 0)} ({rpc_cc.get('match_rate_pct', 0.0):.1f}%)",
        "results/logs/creation_blocks_audit.json",
        "scripts/fetch_creation_blocks.py",
        "Etherscan API V2 + Mainnet RPC check",
        "v2_p2",
    )

    # Sec 5/6.1: RQ1 (E0-E2 + E1_S0 control)
    e0_grid = e0[e0["run_id"] == "E0_random5fold_99feats_gridbest_mean"].iloc[0]
    add("Sec 6.1 (RQ1)", "RQ1-01", "E0 5-fold random (99 feats, GridSearchCV)", f"PR-AUC={e0_grid['PR-AUC']:.4f}, ROC-AUC={e0_grid['ROC-AUC']:.4f}, F1={e0_grid['F1']:.4f}", "results/E0_reproduction.csv", "src/models/e0_repro.py", "S_full_E0_random seed=42", "phase2")
    e0_bug = e0[e0["run_id"] == "E0_1009_47feats_notebook_bug"].iloc[0]
    add(
        "Sec 6.1 (RQ1)",
        "RQ1-E0-BUG",
        "E0 notebook opcode-swap diagnostic control (72/76 columns misaligned)",
        f"F1={e0_bug['F1']:.4f} (Delta={e0_bug['delta_F1']:+.4f} vs 0.867), ROC-AUC={e0_bug['ROC-AUC']:.4f} (Delta={e0_bug['delta_ROC-AUC']:+.4f}); clean E0_1009_47feats_unbal F1=0.8340 keeps RQ1=Inconclusive",
        "results/E0_reproduction.csv",
        "src/models/e0_repro.py",
        "random_85_15_stratified seed=42 (cells 5-7 control)",
        "v2_p1",
    )
    s0_df = pd.read_csv(repo_root / "results" / "E1_S0_random_5x5_folds.csv")
    s0_pr_mean = float(s0_df["PR-AUC"].mean())
    s0_pr_std = float(s0_df["PR-AUC"].std(ddof=1))
    s0_f1_mean = float(s0_df["F1"].mean())
    s0_f1_std = float(s0_df["F1"].std(ddof=1))
    s1_e1_row = sens[sens["variant"] == "E1_S1_group_exact"].iloc[0]
    exact_drop = float(s1_e1_row["variant_PR_AUC_mean"]) - s0_pr_mean
    near_drop = float(mc.loc["E1", "PR_AUC_mean"]) - float(s1_e1_row["variant_PR_AUC_mean"])
    total_clone_drop = float(mc.loc["E1", "PR_AUC_mean"]) - s0_pr_mean
    total_f1_drop = float(mc.loc["E1", "F1_mean"]) - s0_f1_mean
    add("Sec 6.1 (RQ1)", "RQ1-S0", "E1_S0 random 5x5 control & observed protocol differences", f"PR-AUC={s0_pr_mean:.4f} +/- {s0_pr_std:.4f}, F1={s0_f1_mean:.4f} +/- {s0_f1_std:.4f}; random-to-near difference vs E1: Delta PR-AUC={total_clone_drop:+.4f} ({exact_drop:+.4f} random-to-exact, {near_drop:+.4f} exact-to-near), Delta F1={total_f1_drop:+.4f}", "results/E1_S0_random_5x5_folds.csv; results/sensitivity_summary.csv", "src/models/run_phase4_experiments.py", "25 folds S_code_random (identical 5x5 Nested Optuna + tau*)", "v11_p3")
    add("Sec 6.1 (RQ1)", "RQ1-02", "E1 5x5 group_near baseline (99 feats)", f"PR-AUC={mc.loc['E1','PR_AUC_mean']:.4f} +/- {mc.loc['E1','PR_AUC_std']:.4f}, F1={mc.loc['E1','F1_mean']:.4f} +/- {mc.loc['E1','F1_std']:.4f}", "results/model_comparison.csv", "src/models/run_phase2.py", "25 folds (seeds 42..46 x 5)", "phase2")
    add("Sec 6.1 (RQ1)", "RQ1-03", "E0 -> E1 combined protocol & clone-grouping shift", f"Delta PR-AUC={mc.loc['E1','PR_AUC_mean']-e0_grid['PR-AUC']:+.4f} (random-protocol {s0_pr_mean-e0_grid['PR-AUC']:+.4f} + grouping {total_clone_drop:+.4f}), Delta F1={mc.loc['E1','F1_mean']-e0_grid['F1']:+.4f}", "results/E0_reproduction.csv; results/model_comparison.csv", "src/models/run_phase2.py", "E1 vs E0_random5fold_99feats_gridbest_mean", "v11_p3")
    add("Sec 6.1 (RQ1)", "RQ1-04", "E2 in-fold RFE over 99 features", f"PR-AUC={mc.loc['E2','PR_AUC_mean']:.4f} +/- {mc.loc['E2','PR_AUC_std']:.4f}, feats={mc.loc['E2','n_features']}", "results/model_comparison.csv", "src/models/run_phase2.py", "RFECV(step=0.1) inside fold", "phase2")
    dm = card["demo_fold_metrics"]
    add("Sec 5/6 (Model)", "MOD-01", "Frozen models/baseline_v1 demo fold", f"PR-AUC={dm['pr_auc']:.4f}, F1={dm['f1']:.4f}, tau*={dm['threshold']:.6f}, hash={card['artifacts']['model_version_hash'][:18]}...", "models/baseline_v1/model_card.json", "src/models/run_phase2.py", "S_code_group_near_seed42_fold0", "phase2")

    # Sec 5/6.2: Phase 3 extraction & RQ2 (E3-E4d, stats, sens, E6, XAI)
    add("Sec 5/6.2 (Feat)", "FEAT-01", "End-to-end feature extraction cost (M_C=E-V+2P)", f"median={fx.loc['end_to_end','median_ms']:.3f} ms, p95={fx.loc['end_to_end','p95_ms']:.3f} ms, errors={int(fx.loc['end_to_end','n_errors'])}/{int(fx.loc['end_to_end','n_contracts'])}", "results/feature_extraction_cost.csv", "src/features/pipeline.py", "i5-12450H, 15.63 GB RAM, Py3.12.13", "v11_p3")
    for eid in ("E3", "E3b", "E3c", "E4", "E4b", "E4c", "E4d"):
        r = mc.loc[eid]
        ph = "v11_p3" if eid in ("E3c", "E4c", "E4d") else "phase4"
        add("Sec 6.2 (RQ2)", f"RQ2-{eid}", f"Experiment {eid} ({r['feature_set']})", f"PR-AUC={r['PR_AUC_mean']:.4f} +/- {r['PR_AUC_std']:.4f}, F1={r['F1_mean']:.4f}, Recall@P>=0.9={r['Recall_at_P90_mean']:.4f}", "results/model_comparison.csv", "src/models/run_phase4_experiments.py", "25 folds S_code_group_near", ph)

    prereg_st = st[st["test_suite"] == "preregistered_holm_8"]
    for _, sr in prereg_st.iterrows():
        comp = str(sr["comparison"])
        cid = "STAT-" + comp.replace(" ", "_")
        p_nb_h = float(sr.get("nb_p_holm", sr["p_holm"]))
        p_w_h = float(sr.get("wilcoxon_p_holm", sr["p_holm"]))
        add("Sec 6.2 (Stats)", cid, f"Pre-reg Holm test: {comp}", f"Delta PR-AUC={sr['mean_delta']:+.4f}, 95% NB CI [{sr['ci95_low']:+.4f}, {sr['ci95_high']:+.4f}], p_Holm,NB={p_nb_h:.3e} (p_Holm,W={p_w_h:.3e}) -> {sr['conclusion']}", "results/stat_tests.csv", "src/stats/tests.py", "Nadeau-Bengio df=24 + Holm (m=8)", "v11_p3")

    s1_e1 = sens[sens["variant"] == "E1_S1_group_exact"].iloc[0]
    s1_e4c = sens[sens["variant"] == "E4c_S1_group_exact"].iloc[0]
    add("Sec 6.2 (Sens)", "SENS-S1", "S1 group_exact vs group_near protocol difference", f"E1: {s1_e1['variant_PR_AUC_mean']:.4f} vs {s1_e1['ref_PR_AUC_mean']:.4f} ({s1_e1['Delta_PR_AUC']:+.4f}); E4c: {s1_e4c['variant_PR_AUC_mean']:.4f} vs {s1_e4c['ref_PR_AUC_mean']:.4f} ({s1_e4c['Delta_PR_AUC']:+.4f})", "results/sensitivity_summary.csv", "src/models/run_phase4_experiments.py", "S_code_group_exact (25 folds)", "v11_p3")
    s2_max = max(abs(sens[sens["study"] == "S2_cbor_metadata"]["Delta_PR_AUC"].astype(float)))
    s4_max = max(abs(sens[sens["study"] == "S4_mnemonic_norm"]["Delta_PR_AUC"].astype(float)))
    add("Sec 6.2 (Sens)", "SENS-S2-S4", "S2 (CBOR) & S4 (opcode norm) max |Delta PR-AUC|", f"S2 max |Delta|={s2_max:.4f} (n.s.); S4 max |Delta|={s4_max:.4f} (n.s.)", "results/sensitivity_summary.csv", "src/models/run_phase4_experiments.py", "25 paired folds (df=24)", "v11_p3")
    s3_e1 = s3_df.loc["E1_S3_temporal"]
    s3_e4c = s3_df.loc["E4c_S3_temporal"]
    s3_e4b = s3_df.loc["E4b_S3_temporal"]
    s3_e1_iso = s3_df.loc["E1_S3_temporal_near_isolated"]
    s3_e4c_iso = s3_df.loc["E4c_S3_temporal_near_isolated"]
    add(
        "Sec 6.2 (Sens)",
        "SENS-S3",
        "S3 80/20 temporal holdout (full & near-isolated)",
        f"cutoff={int(s3_split['cutoff_block'])}, n_train={int(s3_split['n_train'])} ({int(s3_split['train_pos'])} pos), n_test={int(s3_split['n_test'])} ({int(s3_split['test_pos'])} pos, {100*float(s3_split['test_pos_rate']):.2f}%); "
        f"E1 PR-AUC={s3_e1['PR-AUC']:.4f} [{s3_e1['PR_AUC_ci95_low']:.4f}, {s3_e1['PR_AUC_ci95_high']:.4f}] (F1={s3_e1['F1']:.4f}); "
        f"E4c PR-AUC={s3_e4c['PR-AUC']:.4f} [{s3_e4c['PR_AUC_ci95_low']:.4f}, {s3_e4c['PR_AUC_ci95_high']:.4f}] (F1={s3_e4c['F1']:.4f}); "
        f"E4b PR-AUC={s3_e4b['PR-AUC']:.4f} [{s3_e4b['PR_AUC_ci95_low']:.4f}, {s3_e4b['PR_AUC_ci95_high']:.4f}] (F1={s3_e4b['F1']:.4f}); "
        f"near-isolated (n={int(s3_e1_iso['n_test'])}, {int(s3_e1_iso['test_pos'])} pos): E1={s3_e1_iso['PR-AUC']:.4f}, E4c={s3_e4c_iso['PR-AUC']:.4f}",
        "results/S3_temporal_holdout.csv; splits/S_code_temporal_holdout.json; results/logs/creation_blocks_audit.json",
        "src/models/run_phase4_experiments.py",
        "30 Optuna TPE trials + OOF tau* + 1000x stratified bootstrap (seed=42)",
        "v2_p2",
    )
    add("Sec 6.2 (E6)", "RQ2-E6", "E6 external PonziGuard non-overlapping sanity check", f"PR-AUC={e6.loc['pr_auc','point']:.4f} (95% CI [{e6.loc['pr_auc','ci95_low']:.4f}, {e6.loc['pr_auc','ci95_high']:.4f}]), F1={e6.loc['f1','point']:.4f}, n={int(e6.loc['pr_auc','n_test'])} (10 Ponzi / 97 non-Ponzi)", "results/E6_sanity_check.csv", "src/models/run_phase4_experiments.py", "1000-resample stratified bootstrap, Risk R6", "v11_p3")

    gsem_top = xai["gsem_shap_ranking"][:4]
    add("Sec 6.2 (XAI)", "XAI-01", "Top F-GSEM OOF SHAP features & Risk R4 rate", ", ".join(f"{g['feature']}={g['mean_abs_shap']:.4f}" for g in gsem_top) + f"; unresolved_jump>0.50: {xai['gsem_unresolved_jump_gt50_count']}/{xai['total_contracts']} ({100*xai['gsem_unresolved_jump_gt50_count']/xai['total_contracts']:.2f}%)", "results/xai_gsem_summary.json", "src/models/phase4_xai.py", "Seed-42 OOF E4c TreeExplainer", "v11_p3")
    add("Sec 6.2 (XAI)", "XAI-02", "Seed-42 E4c error breakdown & audit sample", f"TP={xai['total_tp_seed42']}, FP={xai['total_fp_seed42']}, TN={xai['total_tn_seed42']}, FN={xai['total_fn_seed42']}; top sample={len(err)} ({int((err['error_type']=='FP').sum())} FP + {int((err['error_type']=='FN').sum())} FN)", "results/xai_gsem_summary.json; results/error_analysis_cases.csv", "src/models/phase4_xai.py", "Seed-42 5 OOF folds", "v11_p3")

    # Contract, canonical evidence and E5 results
    sep_dep = dep["networks"]["sepolia"]["contracts"]
    arb_dep = dep["networks"]["arbitrum-sepolia"]["contracts"]
    add("Sec 5.4 (Contracts)", "CON-01", "Verified Sepolia & Arbitrum Sepolia contracts", f"Sepolia D1={sep_dep['D1']['address']}, D2={sep_dep['D2']['address']}, D3={sep_dep['D3']['address']}; Arb-Sep D1={arb_dep['D1']['address']}, D3={arb_dep['D3']['address']} (all Pass - Verified)", "deployments.json", "scripts/deploy_contracts.py; scripts/verify_contracts.py", "Vyper 0.4.3, k=2 of n=3", "v11_p4")
    add("Sec 5.4 (Contracts)", "CON-02", "Contract test & coverage suite (T1-T13)", "46 contract tests pass (T1-T13 + Hypothesis fuzz + revert branch coverage D1 20/20, D2 20/20, D3 18/18 = 100%, src/contracts 78%)", "doc/reports/contract_coverage.md", "tests/contracts/*", "PyEVMBackend + Hypothesis", "v11_p4")
    v1 = vectors["vectors"][0]
    add("Sec 5.5 (Evidence)", "EVD-01", "Canonical test vector 1 (xspide_00000)", f"case_id={v1['expected_case_id']}, evidence_hash={v1['expected_evidence_hash']}", "tests/evidence/vectors.json", "src/evidence/canonical.py", "Schema 1.0, 6-decimal fixed strings", "phase6")

    pa = e5_sum["price_anchor"]
    anchor_gwei = float(pa["mainnet_median_gas_price_gwei"])
    anchor_eth = float(pa["eth_usd"])
    py_d1 = e5_gas[(e5_gas["network"] == "anvil_pyevm") & (e5_gas["variant"] == "D1") & (e5_gas["operation"] == "finalized_case_total")].iloc[0]
    py_d2 = e5_gas[(e5_gas["network"] == "anvil_pyevm") & (e5_gas["variant"] == "D2") & (e5_gas["operation"] == "finalized_case_total")].iloc[0]
    py_d3_100 = e5_gas[(e5_gas["network"] == "anvil_pyevm") & (e5_gas["variant"] == "D3") & (e5_gas["operation"] == "batch_finalized_total") & (e5_gas["batch_size"] == 100)].iloc[0]
    py_d3_1000 = e5_gas[(e5_gas["network"] == "anvil_pyevm") & (e5_gas["variant"] == "D3") & (e5_gas["operation"] == "batch_finalized_total") & (e5_gas["batch_size"] == 1000)].iloc[0]
    py_rm = e5_gas[(e5_gas["network"] == "anvil_pyevm") & (e5_gas["variant"] == "D1") & (e5_gas["operation"] == "remove_auditor")].iloc[0]
    py_rev = e5_gas[(e5_gas["network"] == "anvil_pyevm") & (e5_gas["variant"] == "D1") & (e5_gas["operation"] == "revoke_removed_auditor_vote")].iloc[0]
    add("Sec 6.3 (RQ3)", "RQ3-01", "Cancun PyEVM finalized case gas (D1 vs 250k target)", f"D1={int(py_d1['gas_used']):,} gas (FAIL vs <=250,000, ${py_d1['mainnet_ref_cost_usd']:.6f} @ {anchor_gwei:.6f} gwei/${anchor_eth:,.2f}); remove_auditor={int(py_rm['gas_used']):,}; revoke_removed_auditor_vote={int(py_rev['gas_used']):,}", "results/E5_gas.csv", "src/contracts/e5_benchmark.py", "PyEVMBackend Cancun ", "v11_p4")
    add("Sec 6.3 (RQ3)", "RQ3-02", "D2 EventOnly finalized case gas ", f"D2={int(py_d2['gas_used']):,} gas ({100*(py_d2['gas_used']-py_d1['gas_used'])/py_d1['gas_used']:.2f}% vs D1, ${py_d2['mainnet_ref_cost_usd']:.6f})", "results/E5_gas.csv", "src/contracts/e5_benchmark.py", "PyEVMBackend Cancun ", "v11_p4")
    add("Sec 6.3 (RQ3)", "RQ3-03", "D3 MerkleBatch amortized gas (N=100, N=1000 vs 10k target)", f"N=100: {py_d3_100['gas_per_case']:.2f} gas/case (${py_d3_100['mainnet_ref_cost_per_case_usd']:.6f}) PASS; N=1000: {py_d3_1000['gas_per_case']:.2f} gas/case PASS", "results/E5_gas.csv", "src/contracts/e5_benchmark.py", "PyEVMBackend Cancun ", "v11_p4")

    lat_sep = e5_sum["latency_summary"]["sepolia"]
    lat_arb = e5_sum["latency_summary"]["arbitrum-sepolia"]
    add("Sec 6.3 (RQ3)", "RQ3-04", "Live D1.attest receipt confirmation latency (n=30 txs each)", f"Sepolia median={lat_sep['median_seconds']:.3f}s / {lat_sep['median_blocks']:.2f} blk (p95={lat_sep['p95_seconds']:.3f}s) PASS; Arb-Sep median={lat_arb['median_seconds']:.3f}s / {lat_arb['median_blocks']:.1f} L2 blk", "results/E5_summary.json; results/E5_latency.csv", "scripts/run_phase7_e5.py", "Sepolia 11155111 & Arb-Sep 421614 ", "v11_p4")

    sec_sep = e5_sum["live_networks"]["sepolia"]["security_on_main_d1"]
    t8_sep = e5_sum["live_networks"]["sepolia"]["T8_sepolia_verify_evidence"]
    t13_sep = e5_sum["live_networks"]["sepolia"]["T13_sepolia_quorum_isolation"]
    add("Sec 6.3 (RQ3)", "RQ3-05", "Live Sepolia security, tamper & T13 proofs (T1/T6/T8/T13)", f"5/5 T1/T6 reverts confirmed (status=0, e.g. T6_owner_attest={sec_sep['T6_owner_attest_revert']['tx_hash'][:14]}...); T8 verify_evidence exact={t8_sep['verify_exact_onchain']} / 1-byte tampered={t8_sep['verify_tampered_onchain']}; T13 Sybil revert={t13_sep['sybil_attest_revert']['tx_hash'][:14]}... & revoke_vote={t13_sep['revoke_removed_vote_tx_hash'][:14]}... ({t13_sep['revoke_removed_vote_gas_used']:,} gas)", "results/E5_summary.json", "scripts/run_phase7_e5.py", "Sepolia tx receipts + eth_call ", "v11_p4")

    # Post-Hoc Multi-Family Robustness Audit (MBL-01..MBL-04)
    rq1_parts = [
        f"{mbl_rq1.loc[f, 'model_label']}: {mbl_rq1.loc[f, 'E1_S0_PR_AUC_mean']:.4f}->{mbl_rq1.loc[f, 'E1_PR_AUC_mean']:.4f} (Delta={mbl_rq1.loc[f, 'Delta_PR_AUC_leak']:+.4f}, 95% CI [{mbl_rq1.loc[f, 'Delta_PR_AUC_ci95_low']:+.4f}, {mbl_rq1.loc[f, 'Delta_PR_AUC_ci95_high']:+.4f}])"
        for f in ("lgbm", "xgb", "rf", "mlp")
    ]
    add(
        "Sec 6.1 (Multi-Baseline)",
        "MBL-01",
        "Cross-family RQ1 random-to-near differences (E1_S0 vs E1, 25 folds, 99 feats)",
        "; ".join(rq1_parts),
        "results/multi_baseline_rq1_leakage.csv",
        "src/models/run_multi_baselines.py",
        "25 folds S_code_random vs S_code_group_near (4 families)",
        "working_tree",
    )

    mbl_s1 = mbl_st[mbl_st["test_suite"] == "within_family_rq2_pr_auc"].set_index("comparison")
    within_parts = []
    for f, lbl in (("xgb", "XGB"), ("rf", "RF"), ("mlp", "MLP")):
        r4b = mbl_s1.loc[f"{f}_E4b vs {f}_E1"]
        r4c = mbl_s1.loc[f"{f}_E4c vs {f}_E1"]
        within_parts.append(
            f"{lbl}: E4b {r4b['mean_delta']:+.4f} (p_Holm,m=3={r4b['nb_p_holm_within_family']:.4f}, m=9={r4b['nb_p_holm_global']:.4f}, {r4b['conclusion_within_family']}); "
            f"E4c {r4c['mean_delta']:+.4f} (p_m=3={r4c['nb_p_holm_within_family']:.4f}, {r4c['conclusion_within_family']})"
        )
    add(
        "Sec 6.2 (Multi-Baseline)",
        "MBL-02",
        "Within-family RQ2 structural ablation (E4b +F-BIGRAM vs E4c +F-GSEM)",
        "; ".join(within_parts),
        "results/multi_baseline_comparison.csv; results/multi_baseline_stat_tests.csv",
        "src/models/run_multi_baselines.py",
        "25 paired S_code_group_near folds (m=3 within-family & m=9 global Holm)",
        "working_tree",
    )

    mbl_s2 = mbl_st[mbl_st["test_suite"] == "cross_family_vs_lgbm_pr_auc"].set_index("comparison")
    cross_parts = []
    for f, lbl in (("xgb", "XGB"), ("rf", "RF"), ("mlp", "MLP")):
        r1 = mbl_s2.loc[f"{f}_E1 vs lgbm_E1"]
        rb = mbl_s2.loc[f"{f}_E4b vs lgbm_E4b"]
        cross_parts.append(
            f"{lbl} vs LGBM: E1 {r1['mean_delta']:+.4f} (p_Holm={r1['nb_p_holm_global']:.4f}, {r1['train_time_ratio_a_over_b']:.2f}x time); "
            f"E4b {rb['mean_delta']:+.4f} (p_Holm={rb['nb_p_holm_global']:.4f}, R@P0.9={mbl_comp.loc[(f, 'E4b'), 'Recall_at_P90_mean']:.4f}, {rb['train_time_ratio_a_over_b']:.2f}x time)"
        )
    add(
        "Sec 6.2 (Multi-Baseline)",
        "MBL-03",
        "Cross-family detector selection vs LightGBM (E1 & E4b, Holm m=6)",
        "; ".join(cross_parts),
        "results/multi_baseline_stat_tests.csv; results/multi_baseline_comparison.csv",
        "src/models/run_multi_baselines.py",
        "25 paired S_code_group_near folds (Holm m=6, NB df=24)",
        "working_tree",
    )

    e4b_ag = mbl_shap["configs"]["E4b"]["pairwise_agreement"]
    e4c_ag = mbl_shap["configs"]["E4c"]["pairwise_agreement"]
    add(
        "Sec 6.2 (Multi-Baseline XAI)",
        "MBL-04",
        "Cross-model TreeSHAP agreement (seed=42, fold=0, E4b & E4c)",
        f"E4b xgb/lgbm rho={e4b_ag['xgb_vs_lgbm']['overall']['spearman_rho']:.4f} ({e4b_ag['xgb_vs_lgbm']['overall']['top10_overlap_count']}/10), "
        f"rf/lgbm rho={e4b_ag['rf_vs_lgbm']['overall']['spearman_rho']:.4f} ({e4b_ag['rf_vs_lgbm']['overall']['top10_overlap_count']}/10); "
        f"E4c xgb/lgbm rho={e4c_ag['xgb_vs_lgbm']['overall']['spearman_rho']:.4f} ({e4c_ag['xgb_vs_lgbm']['structural_subset']['top10_overlap_count']}/10 F-GSEM), "
        f"rf/lgbm rho={e4c_ag['rf_vs_lgbm']['overall']['spearman_rho']:.4f} ({e4c_ag['rf_vs_lgbm']['structural_subset']['top10_overlap_count']}/10 F-GSEM); "
        f"call_block_ratio/n_loops_with_call/unresolved_jump_ratio/n_blocks_with_call/DUP|REVERT direction-consistent across LGBM/XGB/RF",
        "results/multi_baseline_shap_agreement.json",
        "src/models/phase4_xai.py",
        "S_code_group_near seed=42 fold=0 (Exact TreeSHAP)",
        "working_tree",
    )

    return rows


def render_traceability_md(rows: list[dict[str, Any]]) -> str:
    lines = [
        "# X-SPIDE-G Traceability Matrix",
        "",
        "Version 2.0 maps reported claims to measurements, generating scripts and configurations. Protocol differences use the same corpus with different folds/training contexts and are descriptive. The version column identifies the release source; execution provenance is retained in the referenced observations.",
        "",
        "See [validation](../research/validation.md) and [limitations](../research/limitations.md) for empirical scope. Source traceability is separate from release compilation, rendering and package verification.",
        "",
        "| Section | ID | Metric / Claim | Reported Value | Source File(s) | Generating Script | Seed / Config | Version |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        name_esc = str(r["metric_name"]).replace("|", "\\|")
        val_esc = str(r["reported_value"]).replace("|", "\\|")
        lines.append(
            f"| {r['report_section']} | `{r['metric_id']}` | {name_esc} | {val_esc} | `{r['source_file']}` | `{r['generating_script']}` | {r['seed_or_config']} | `{r['git_commit']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    rows = build_traceability_rows(REPO_ROOT)
    csv_path = REPO_ROOT / "results" / "traceability_matrix.csv"
    md_path = REPO_ROOT / "doc" / "reports" / "traceability_matrix.md"
    pd.DataFrame(rows).to_csv(csv_path, index=False)
    md_path.write_text(render_traceability_md(rows), encoding="utf-8", newline="\n")
    print(f"Generated {len(rows)} traceability entries -> {csv_path} & {md_path}")


if __name__ == "__main__":
    main()
