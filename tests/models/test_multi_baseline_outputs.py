"""Exit-gate verification tests for Phase 2, Phase 3 & Phase 4 multi-baseline outputs."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from src.models.run_multi_baselines import (
    ALL_CONFIGS,
    ALL_FAMILIES_DISPLAY,
    AUDIT_LABEL,
    CONFIG_EXPECTED_FEATURES,
    RUNNABLE_BASELINE_FAMILIES,
    unpaired_nadeau_bengio_ci,
    validate_fold_csv,
)
from src.stats.tests import (
    classify_preregistered_outcome,
    holm_bonferroni,
    load_fold_sizes,
    nadeau_bengio_test,
    wilcoxon_signed_rank,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = REPO_ROOT / "results"
BASELINES_DIR = RESULTS_DIR / "baselines"
SPLITS_DIR = REPO_ROOT / "splits"


def _load_sorted_fold_csv(family_id: str, config_name: str) -> pd.DataFrame:
    if family_id == "lgbm":
        path = RESULTS_DIR / f"{config_name}_folds.csv"
    else:
        path = BASELINES_DIR / f"{family_id}_{config_name}_folds.csv"
    assert path.exists(), f"Missing fold CSV: {path}"
    df = pd.read_csv(path).sort_values(["seed", "fold"]).reset_index(drop=True)
    ok, reason = validate_fold_csv(df, expected_n_features=CONFIG_EXPECTED_FEATURES[config_name])
    assert ok, f"Validation failed for {path}: {reason}"
    return df


def test_all_12_baseline_fold_csvs_valid_and_key_aligned() -> None:
    df_ref = pd.read_csv(RESULTS_DIR / "E1_folds.csv").sort_values(["seed", "fold"]).reset_index(drop=True)
    ref_keys = list(zip(df_ref["seed"].astype(int), df_ref["fold"].astype(int)))

    for fam in RUNNABLE_BASELINE_FAMILIES:
        for cfg in ALL_CONFIGS:
            df = _load_sorted_fold_csv(fam, cfg)
            assert (df["experiment"] == f"{fam}_{cfg}").all()
            keys = list(zip(df["seed"].astype(int), df["fold"].astype(int)))
            assert keys == ref_keys, f"Key mismatch for {fam}_{cfg}"


def test_preregistered_lgbm_outputs_remain_intact() -> None:
    for cfg in ALL_CONFIGS:
        _load_sorted_fold_csv("lgbm", cfg)

    stat_df = pd.read_csv(RESULTS_DIR / "stat_tests.csv")
    prereg = stat_df[stat_df["test_suite"] == "preregistered_holm_8"]
    assert len(prereg) == 8


def test_multi_baseline_rq1_leakage_matches_raw_folds() -> None:
    rq1_path = RESULTS_DIR / "multi_baseline_rq1_leakage.csv"
    assert rq1_path.exists()
    rq1_df = pd.read_csv(rq1_path)
    assert len(rq1_df) == 4
    assert not rq1_df.isna().any().any()
    assert list(rq1_df["model_family"]) == [fam for fam, _ in ALL_FAMILIES_DISPLAY]

    sizes_rand = load_fold_sizes(SPLITS_DIR, split_prefix="S_code_random")
    sizes_near = load_fold_sizes(SPLITS_DIR, split_prefix="S_code_group_near")
    rho_rand = float(np.mean([n_te / n_tr for n_tr, n_te in sizes_rand.values()]))
    rho_near = float(np.mean([n_te / n_tr for n_tr, n_te in sizes_near.values()]))

    for idx, (fam, label) in enumerate(ALL_FAMILIES_DISPLAY):
        row = rq1_df.iloc[idx]
        assert row["model_label"] == label
        assert int(row["n_folds"]) == 25
        assert int(row["n_features"]) == 99
        assert bool(row["paired_same_splits"]) is False

        df_s0 = _load_sorted_fold_csv(fam, "E1_S0_random_5x5")
        df_e1 = _load_sorted_fold_csv(fam, "E1")

        pr_ci = unpaired_nadeau_bengio_ci(
            df_e1["PR-AUC"].to_numpy(dtype=np.float64),
            df_s0["PR-AUC"].to_numpy(dtype=np.float64),
            rho_near,
            rho_rand,
        )
        f1_ci = unpaired_nadeau_bengio_ci(
            df_e1["F1"].to_numpy(dtype=np.float64),
            df_s0["F1"].to_numpy(dtype=np.float64),
            rho_near,
            rho_rand,
        )
        roc_ci = unpaired_nadeau_bengio_ci(
            df_e1["ROC-AUC"].to_numpy(dtype=np.float64),
            df_s0["ROC-AUC"].to_numpy(dtype=np.float64),
            rho_near,
            rho_rand,
        )
        p90_ci = unpaired_nadeau_bengio_ci(
            df_e1["Recall@P>=0.9"].to_numpy(dtype=np.float64),
            df_s0["Recall@P>=0.9"].to_numpy(dtype=np.float64),
            rho_near,
            rho_rand,
        )

        assert np.isclose(row["E1_S0_PR_AUC_mean"], df_s0["PR-AUC"].mean(), atol=1e-12)
        assert np.isclose(row["E1_S0_PR_AUC_std"], df_s0["PR-AUC"].std(ddof=1), atol=1e-12)
        assert np.isclose(row["E1_PR_AUC_mean"], df_e1["PR-AUC"].mean(), atol=1e-12)
        assert np.isclose(row["E1_PR_AUC_std"], df_e1["PR-AUC"].std(ddof=1), atol=1e-12)
        assert np.isclose(row["Delta_PR_AUC_leak"], pr_ci["mean_delta"], atol=1e-12)
        assert np.isclose(row["PR_AUC_leak_inflation"], -pr_ci["mean_delta"], atol=1e-12)
        assert np.isclose(row["Delta_PR_AUC_se"], pr_ci["nb_unpaired_se"], atol=1e-12)
        assert np.isclose(row["Delta_PR_AUC_ci95_low"], pr_ci["ci95_low"], atol=1e-12)
        assert np.isclose(row["Delta_PR_AUC_ci95_high"], pr_ci["ci95_high"], atol=1e-12)

        assert np.isclose(row["Delta_F1_leak"], f1_ci["mean_delta"], atol=1e-12)
        assert np.isclose(row["Delta_F1_ci95_low"], f1_ci["ci95_low"], atol=1e-12)
        assert np.isclose(row["Delta_F1_ci95_high"], f1_ci["ci95_high"], atol=1e-12)
        assert np.isclose(row["Delta_ROC_AUC_leak"], roc_ci["mean_delta"], atol=1e-12)
        assert np.isclose(row["Delta_Recall_at_P90_leak"], p90_ci["mean_delta"], atol=1e-12)
        assert int(row["E1_S0_p90_fallback_folds"]) == int(df_s0["p90_fallback"].sum())
        assert int(row["E1_p90_fallback_folds"]) == int(df_e1["p90_fallback"].sum())


def test_multi_baseline_comparison_matches_raw_folds() -> None:
    comp_path = RESULTS_DIR / "multi_baseline_comparison.csv"
    assert comp_path.exists()
    comp_df = pd.read_csv(comp_path)
    assert len(comp_df) == 16
    assert not comp_df.isna().any().any()

    fold_tables = {
        (fam, cfg): _load_sorted_fold_csv(fam, cfg)
        for fam, _ in ALL_FAMILIES_DISPLAY
        for cfg in ALL_CONFIGS
    }

    expected_order = [(fam, cfg) for fam, _ in ALL_FAMILIES_DISPLAY for cfg in ALL_CONFIGS]
    actual_order = list(zip(comp_df["model_family"], comp_df["config"]))
    assert actual_order == expected_order

    assert np.allclose(comp_df.loc[comp_df["config"] == "E1", "Delta_PR_AUC_vs_family_E1"], 0.0, atol=1e-12)
    assert np.allclose(comp_df.loc[comp_df["config"] == "E1", "Delta_F1_vs_family_E1"], 0.0, atol=1e-12)
    assert np.allclose(
        comp_df.loc[comp_df["model_family"] == "lgbm", "Delta_PR_AUC_vs_lgbm_same_config"],
        0.0,
        atol=1e-12,
    )

    for _, row in comp_df.iterrows():
        fam = str(row["model_family"])
        cfg = str(row["config"])
        df_f = fold_tables[(fam, cfg)]
        df_e1 = fold_tables[(fam, "E1")]
        df_lgbm = fold_tables[("lgbm", cfg)]

        assert int(row["n_folds"]) == 25
        assert int(row["n_features"]) == CONFIG_EXPECTED_FEATURES[cfg]
        assert np.isclose(row["PR_AUC_mean"], df_f["PR-AUC"].mean(), atol=1e-12)
        assert np.isclose(row["PR_AUC_std"], df_f["PR-AUC"].std(ddof=1), atol=1e-12)
        assert np.isclose(
            row["Delta_PR_AUC_vs_family_E1"],
            df_f["PR-AUC"].mean() - df_e1["PR-AUC"].mean(),
            atol=1e-12,
        )
        assert np.isclose(
            row["Delta_PR_AUC_vs_lgbm_same_config"],
            df_f["PR-AUC"].mean() - df_lgbm["PR-AUC"].mean(),
            atol=1e-12,
        )
        assert np.isclose(row["F1_mean"], df_f["F1"].mean(), atol=1e-12)
        assert np.isclose(row["F1_std"], df_f["F1"].std(ddof=1), atol=1e-12)
        assert np.isclose(row["Delta_F1_vs_family_E1"], df_f["F1"].mean() - df_e1["F1"].mean(), atol=1e-12)
        assert np.isclose(row["P_mean"], df_f["P"].mean(), atol=1e-12)
        assert np.isclose(row["R_mean"], df_f["R"].mean(), atol=1e-12)
        assert np.isclose(row["ROC_AUC_mean"], df_f["ROC-AUC"].mean(), atol=1e-12)
        assert np.isclose(row["Recall_at_P90_mean"], df_f["Recall@P>=0.9"].mean(), atol=1e-12)
        assert int(row["p90_fallback_folds"]) == int(df_f["p90_fallback"].sum())
        assert np.isclose(row["Accuracy_mean"], df_f["Accuracy"].mean(), atol=1e-12)
        assert np.isclose(row["threshold_mean"], df_f["threshold"].mean(), atol=1e-12)
        assert np.isclose(row["inner_cv_pr_auc_mean"], df_f["inner_cv_pr_auc"].mean(), atol=1e-12)
        assert np.isclose(row["train_time_mean_s"], df_f["train_time"].mean(), atol=1e-12)
        assert np.isclose(row["train_time_std_s"], df_f["train_time"].std(ddof=1), atol=1e-12)


def test_multi_baseline_stat_tests_recomputed_exact_consistency() -> None:
    stat_path = RESULTS_DIR / "multi_baseline_stat_tests.csv"
    assert stat_path.exists()
    stat_df = pd.read_csv(stat_path)
    assert len(stat_df) == 30
    assert (stat_df["audit_label"] == AUDIT_LABEL).all()
    assert (stat_df["paired_same_splits"] == True).all()  # noqa: E712
    assert (stat_df["n_folds"] == 25).all()

    suite_counts = stat_df["test_suite"].value_counts().to_dict()
    assert suite_counts == {
        "within_family_rq2_pr_auc": 9,
        "cross_family_vs_lgbm_pr_auc": 6,
        "within_family_rq2_f1_unadjusted": 9,
        "cross_family_vs_lgbm_f1_unadjusted": 6,
    }

    fold_sizes_near = load_fold_sizes(SPLITS_DIR, split_prefix="S_code_group_near")
    near_tables = {
        (fam, cfg): _load_sorted_fold_csv(fam, cfg)
        for fam, _ in ALL_FAMILIES_DISPLAY
        for cfg in ("E1", "E4b", "E4c")
    }

    # Verify raw NB/Wilcoxon/operational values on all 30 rows
    for _, row in stat_df.iterrows():
        df_a = near_tables[(str(row["model_family_a"]), str(row["config_a"]))]
        df_b = near_tables[(str(row["model_family_b"]), str(row["config_b"]))]
        keys = list(zip(df_a["seed"].astype(int), df_a["fold"].astype(int)))
        n_tr = [fold_sizes_near[k][0] for k in keys]
        n_te = [fold_sizes_near[k][1] for k in keys]

        metric = str(row["metric"])
        scores_a = df_a[metric].to_numpy(dtype=np.float64)
        scores_b = df_b[metric].to_numpy(dtype=np.float64)
        nb = nadeau_bengio_test(scores_a, scores_b, n_tr, n_te, alpha=0.05)
        w_stat, p_wilc = wilcoxon_signed_rank(scores_a, scores_b)

        assert np.isclose(row["mean_a"], np.mean(scores_a), atol=1e-12)
        assert np.isclose(row["mean_b"], np.mean(scores_b), atol=1e-12)
        assert np.isclose(row["mean_delta"], nb.mean_delta, atol=1e-12)
        assert np.isclose(row["sd_delta"], nb.sd_delta, atol=1e-12)
        assert np.isclose(row["nb_se"], nb.nb_se, atol=1e-12)
        assert np.isclose(row["rho"], nb.rho, atol=1e-12)
        assert np.isclose(row["ci95_low"], nb.ci_low, atol=1e-12)
        assert np.isclose(row["ci95_high"], nb.ci_high, atol=1e-12)
        assert np.isclose(row["nb_t_stat"], nb.t_stat, atol=1e-12)
        assert np.isclose(row["nb_p_value"], nb.p_value, atol=1e-12)
        assert np.isclose(row["wilcoxon_stat"], w_stat, atol=1e-12)
        assert np.isclose(row["wilcoxon_p_value"], p_wilc, atol=1e-12)

        t_a = float(df_a["train_time"].mean())
        t_b = float(df_b["train_time"].mean())
        p90_a = float(df_a["Recall@P>=0.9"].mean())
        p90_b = float(df_b["Recall@P>=0.9"].mean())
        assert np.isclose(row["train_time_a_mean_s"], t_a, atol=1e-12)
        assert np.isclose(row["train_time_b_mean_s"], t_b, atol=1e-12)
        assert np.isclose(row["train_time_ratio_a_over_b"], t_a / t_b, atol=1e-12)
        assert np.isclose(row["recall_at_p90_a_mean"], p90_a, atol=1e-12)
        assert np.isclose(row["recall_at_p90_b_mean"], p90_b, atol=1e-12)
        assert np.isclose(row["delta_recall_at_p90"], p90_a - p90_b, atol=1e-12)

    # Verify Suite 1 Holm (m=3 within-family and m=9 global) + verdicts
    s1 = stat_df[stat_df["test_suite"] == "within_family_rq2_pr_auc"].reset_index(drop=True)
    assert (s1["holm_m_within_family"] == 3).all()
    assert (s1["holm_m_global"] == 9).all()
    assert np.allclose(s1["nb_p_holm_global"], holm_bonferroni(s1["nb_p_value"]), atol=1e-12)
    assert np.allclose(s1["wilcoxon_p_holm_global"], holm_bonferroni(s1["wilcoxon_p_value"]), atol=1e-12)

    for fam in RUNNABLE_BASELINE_FAMILIES:
        sub = s1[s1["model_family_a"] == fam]
        assert len(sub) == 3
        assert np.allclose(sub["nb_p_holm_within_family"], holm_bonferroni(sub["nb_p_value"]), atol=1e-12)
        assert np.allclose(
            sub["wilcoxon_p_holm_within_family"],
            holm_bonferroni(sub["wilcoxon_p_value"]),
            atol=1e-12,
        )

    for _, row in s1.iterrows():
        v_w, _ = classify_preregistered_outcome(
            float(row["mean_delta"]),
            float(row["ci95_low"]),
            float(row["ci95_high"]),
            float(row["nb_p_holm_within_family"]),
            mde=0.02,
            alpha=0.05,
        )
        v_g, _ = classify_preregistered_outcome(
            float(row["mean_delta"]),
            float(row["ci95_low"]),
            float(row["ci95_high"]),
            float(row["nb_p_holm_global"]),
            mde=0.02,
            alpha=0.05,
        )
        assert row["conclusion_within_family"] == v_w
        assert row["conclusion_global"] == v_g
        assert row["conclusion"] == v_w

    # Verify Suite 2 Holm (m=6 global) + verdicts
    s2 = stat_df[stat_df["test_suite"] == "cross_family_vs_lgbm_pr_auc"].reset_index(drop=True)
    assert (s2["holm_m_global"] == 6).all()
    assert s2["nb_p_holm_within_family"].isna().all()
    assert np.allclose(s2["nb_p_holm_global"], holm_bonferroni(s2["nb_p_value"]), atol=1e-12)
    assert np.allclose(s2["wilcoxon_p_holm_global"], holm_bonferroni(s2["wilcoxon_p_value"]), atol=1e-12)
    for _, row in s2.iterrows():
        v_g, _ = classify_preregistered_outcome(
            float(row["mean_delta"]),
            float(row["ci95_low"]),
            float(row["ci95_high"]),
            float(row["nb_p_holm_global"]),
            mde=0.02,
            alpha=0.05,
        )
        assert row["conclusion_global"] == v_g
        assert row["conclusion"] == v_g

    # Verify Suites 3 & 4 descriptive F1 suites
    for suite_name in ("within_family_rq2_f1_unadjusted", "cross_family_vs_lgbm_f1_unadjusted"):
        sub = stat_df[stat_df["test_suite"] == suite_name]
        assert (sub["conclusion"] == "Descriptive Only").all()
        assert sub["nb_p_holm"].isna().all()


def test_phase4_multi_baseline_figure_files_exist_and_300dpi() -> None:
    png_main = REPO_ROOT / "figures" / "multi_baseline_rq1_rq2.png"
    png_paper = REPO_ROOT / "paper" / "figures" / "multi_baseline_rq1_rq2.png"
    pdf_paper = REPO_ROOT / "paper" / "figures" / "multi_baseline_rq1_rq2.pdf"

    for png_path in (png_main, png_paper):
        assert png_path.exists(), f"Missing PNG figure: {png_path}"
        assert png_path.stat().st_size > 10_000
        with Image.open(png_path) as img:
            assert img.format == "PNG"
            width, height = img.size
            assert width > 1500 and height > 600
            dpi = img.info.get("dpi")
            if dpi is not None:
                assert dpi[0] >= 295 and dpi[1] >= 295

    assert pdf_paper.exists(), f"Missing vector PDF figure: {pdf_paper}"
    pdf_bytes = pdf_paper.read_bytes()
    assert len(pdf_bytes) > 5_000
    assert pdf_bytes.startswith(b"%PDF-")


def test_phase4_multi_baseline_shap_agreement_valid_and_consistent() -> None:
    shap_path = RESULTS_DIR / "multi_baseline_shap_agreement.json"
    assert shap_path.exists(), f"Missing SHAP agreement JSON: {shap_path}"

    def _reject_nonfinite(token: str) -> None:
        raise ValueError(f"Invalid non-finite JSON token: {token}")

    payload = json.loads(shap_path.read_text(encoding="utf-8"), parse_constant=_reject_nonfinite)
    assert payload["seed"] == 42
    assert payload["fold"] == 0
    assert payload["tree_families"] == ["lgbm", "xgb", "rf"]

    expected_dim = {"E4b": 299, "E4c": 114}
    for cfg in ("E4b", "E4c"):
        assert cfg in payload["configs"]
        cfg_block = payload["configs"][cfg]
        assert cfg_block["n_features"] == expected_dim[cfg]

        for fam in ("lgbm", "xgb", "rf"):
            m = cfg_block["models"][fam]
            assert m["n_features"] == expected_dim[cfg]
            assert m["pr_auc_abs_diff"] <= 1e-4
            assert len(m["top10_overall"]) == 10
            assert len(m["top10_structural"]) == 10
            vals_overall = [e["mean_abs_shap"] for e in m["top10_overall"]]
            assert vals_overall == sorted(vals_overall, reverse=True)

        for pair_key in ("xgb_vs_lgbm", "rf_vs_lgbm", "xgb_vs_rf"):
            pair = cfg_block["pairwise_agreement"][pair_key]
            for scope_key in ("overall", "structural_subset"):
                blk = pair[scope_key]
                assert math.isfinite(blk["spearman_rho"])
                assert -1.0 <= blk["spearman_rho"] <= 1.0
                assert 0.0 <= blk["top10_overlap_ratio"] <= 1.0
                assert blk["top10_overlap_ratio"] == blk["top10_overlap_count"] / 10.0

    audit = payload["anchor_features_audit"]
    for feat in ("call_block_ratio", "n_loops_with_call", "DUP|REVERT", "JUMPI|INVALID"):
        assert feat in audit
        assert audit[feat]["present_in_vocab"] is True
        for fam in ("lgbm", "xgb", "rf"):
            assert fam in audit[feat]["models"]
            assert math.isfinite(audit[feat]["models"][fam]["mean_abs_shap"])


def test_phase5_multi_baseline_traceability_entries_present() -> None:
    trace_csv = RESULTS_DIR / "traceability_matrix.csv"
    trace_md = REPO_ROOT / "reports" / "traceability_matrix.md"
    assert trace_csv.exists() and trace_md.exists()

    df = pd.read_csv(trace_csv)
    ids = set(df["metric_id"].astype(str))
    for req_id in ("MBL-01", "MBL-02", "MBL-03", "MBL-04"):
        assert req_id in ids, f"Missing multi-baseline traceability ID: {req_id}"
        row = df[df["metric_id"] == req_id].iloc[0]
        for rel in str(row["source_file"]).split(";"):
            assert (REPO_ROOT / rel.strip()).exists(), f"Missing source file: {rel.strip()}"
