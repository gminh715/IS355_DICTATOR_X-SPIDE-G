"""Unit tests for Phase 1 multi-family baselines (XGBoost, Random Forest, Tabular MLP)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.pipeline import Pipeline

from src.models.baselines import (
    SUPPORTED_MODEL_FAMILIES,
    ClippedYeoJohnsonScaler,
    ImbalanceAwareMLPClassifier,
    merge_pre_steps,
    normalize_model_family,
)
from src.models.phase4_features import TabularBigramAssembler
from src.models.run_multi_baselines import (
    AUDIT_LABEL,
    CONFIG_EXPECTED_FEATURES,
    build_multi_baseline_comparison,
    build_multi_baseline_stat_tests,
    build_rq1_leakage_summary,
    run_or_load_baseline_config,
    unpaired_nadeau_bengio_ci,
    validate_fold_csv,
)
from src.models.tuning import run_nested_cv_fold
from src.stats.tests import classify_preregistered_outcome, holm_bonferroni

REPO_ROOT = Path(__file__).resolve().parents[2]
E1_FOLDS_PATH = REPO_ROOT / "results" / "E1_folds.csv"


def _expected_e1_columns() -> list[str]:
    return list(pd.read_csv(E1_FOLDS_PATH, nrows=0).columns)


def test_model_family_registry_and_pre_steps() -> None:
    assert SUPPORTED_MODEL_FAMILIES == ("lgbm", "xgb", "rf", "mlp")
    assert normalize_model_family("XGB") == "xgb"
    with pytest.raises(ValueError, match="Unsupported model_family"):
        normalize_model_family("catboost")

    assert merge_pre_steps("lgbm", None) is None
    assert merge_pre_steps("xgb", None) is None
    assert merge_pre_steps("rf", None) is None

    mlp_pre = merge_pre_steps("mlp", None)
    assert mlp_pre is not None
    assert len(mlp_pre) == 1
    assert mlp_pre[0][0] == "scale_yj"
    assert isinstance(mlp_pre[0][1], ClippedYeoJohnsonScaler)

    # Guard against duplicating ClippedYeoJohnsonScaler when already provided.
    mlp_pre_dedup = merge_pre_steps("mlp", mlp_pre)
    assert mlp_pre_dedup is not None
    assert len(mlp_pre_dedup) == 1


def test_clipped_yeo_johnson_scaler_zero_leakage_and_clipping() -> None:
    rng = np.random.default_rng(123)
    X_tr = rng.lognormal(mean=2.0, sigma=2.5, size=(120, 6))
    X_tr[:, 5] = 0.0  # Constant column inside a training fold.

    X_te_base = rng.lognormal(mean=2.0, sigma=2.5, size=(20, 6))
    X_te_extreme = X_te_base.copy()
    X_te_extreme[-1, 0] = 1e18
    X_te_extreme[-1, 1] = -1e18
    X_te_extreme[-1, 2] = np.nan
    X_te_extreme[-1, 3] = np.inf

    scaler = ClippedYeoJohnsonScaler(clip_value=10.0, standardize=True)
    Xt_tr = scaler.fit_transform(X_tr)
    Xt_te_base = scaler.transform(X_te_base)
    Xt_te_extreme = scaler.transform(X_te_extreme)

    assert Xt_tr.shape == X_tr.shape
    assert np.isfinite(Xt_tr).all()
    assert np.isfinite(Xt_te_base).all()
    assert np.isfinite(Xt_te_extreme).all()
    assert np.max(np.abs(Xt_tr)) <= 10.0
    assert np.max(np.abs(Xt_te_extreme)) <= 10.0

    # Zero leakage: modifying the last test row cannot alter statistics or other test rows.
    np.testing.assert_allclose(Xt_te_base[:-1], Xt_te_extreme[:-1], rtol=0.0, atol=0.0)


def test_tabular_bigram_plus_yeo_johnson_pipeline_zero_leakage() -> None:
    X_tr = pd.DataFrame(
        {
            "balance": [10.0, 5000.0, 1e8, 25.0, 400.0, 1e6],
            "tx_in": [1.0, 5.0, 200.0, 2.0, 15.0, 50.0],
            "bigram_freq_payload": [
                {"PUSH|JUMPI": 0.6, "DUP|SWAP": 0.4},
                {"PUSH|JUMPI": 0.8, "ADD|STOP": 0.2},
                {"DUP|SWAP": 0.7, "CALL|ISZERO": 0.3},
                {"PUSH|JUMPI": 0.5, "DUP|SWAP": 0.5},
                {"PUSH|JUMPI": 0.9, "ADD|STOP": 0.1},
                {"DUP|SWAP": 0.6, "PUSH|JUMPI": 0.4},
            ],
        }
    )
    X_te_a = pd.DataFrame(
        {
            "balance": [150.0, 2000.0],
            "tx_in": [4.0, 12.0],
            "bigram_freq_payload": [
                {"TEST_ONLY|LEAK": 0.9, "PUSH|JUMPI": 0.1},
                {"TEST_ONLY|LEAK": 1.0},
            ],
        }
    )
    X_te_b = pd.DataFrame(
        {
            "balance": [150.0, 1e20],
            "tx_in": [4.0, 12.0],
            "bigram_freq_payload": [
                {"TEST_ONLY|LEAK": 0.9, "PUSH|JUMPI": 0.1},
                {"ANOTHER_TEST_ONLY|OP": 1.0},
            ],
        }
    )

    pipe = Pipeline(
        [
            (
                "assemble",
                TabularBigramAssembler(
                    tabular_cols=("balance", "tx_in"),
                    bigram_column="bigram_freq_payload",
                    top_k=2,
                ),
            ),
            ("scale_yj", ClippedYeoJohnsonScaler(clip_value=10.0, standardize=True)),
        ]
    )

    Xt_tr = pipe.fit_transform(X_tr)
    Xt_te_a = pipe.transform(X_te_a)
    Xt_te_b = pipe.transform(X_te_b)

    asm_cols = list(pipe.named_steps["assemble"].get_feature_names_out())
    assert len(asm_cols) == 4
    assert all("TEST_ONLY" not in col for col in asm_cols)
    assert Xt_tr.shape == (6, 4)
    assert Xt_te_a.shape == (2, 4)
    assert np.isfinite(Xt_te_b).all()
    assert np.max(np.abs(Xt_te_b)) <= 10.0
    # First test row must remain strictly identical regardless of second test row's extreme outlier.
    np.testing.assert_allclose(Xt_te_a[0], Xt_te_b[0], rtol=0.0, atol=0.0)


@pytest.mark.parametrize("imbalance_mode", ["none", "balanced", "pos_weight"])
def test_imbalance_aware_mlp_modes_and_probabilities(imbalance_mode: str) -> None:
    rng = np.random.default_rng(99)
    X = rng.normal(size=(100, 12))
    y = ((X[:, 0] + 0.7 * X[:, 1]) > 0.9).astype(int)

    clf = ImbalanceAwareMLPClassifier(
        hidden_layer_sizes=(32, 16),
        activation="relu",
        alpha=1e-3,
        learning_rate_init=5e-3,
        batch_size=32,
        imbalance_mode=imbalance_mode,
        pos_weight=4.0,
        max_iter=60,
        random_state=42,
    )
    clf.fit(X[:80], y[:80])
    proba = clf.predict_proba(X[80:])

    assert proba.shape == (20, 2)
    assert np.isfinite(proba).all()
    assert float(proba.min()) >= 0.0
    assert float(proba.max()) <= 1.0
    np.testing.assert_allclose(proba.sum(axis=1), 1.0, atol=1e-6)
    assert clf.n_features_in_ == 12


@pytest.mark.parametrize("model_family", ["xgb", "rf", "mlp"])
def test_nested_cv_fold_multi_baselines_schema_and_proba(model_family: str) -> None:
    rng = np.random.default_rng(7)
    n = 120
    X_arr = rng.normal(size=(n, 25))
    # Inject heavy-tailed column resembling Ethereum account balances.
    X_arr[:, 0] = np.exp(np.clip(X_arr[:, 0] * 3.0, -5.0, 15.0))
    X = pd.DataFrame(X_arr, columns=[f"f{i}" for i in range(25)])
    y = ((np.log1p(X_arr[:, 0]) * 0.4 + X_arr[:, 1] - 0.6 * X_arr[:, 2]) > 1.0).astype(int)
    groups = np.repeat(np.arange(20), 6)
    tr_idx = np.arange(96)
    te_idx = np.arange(96, n)

    row, final_pipe = run_nested_cv_fold(
        X,
        y,
        groups,
        tr_idx,
        te_idx,
        seed=42,
        fold=0,
        experiment_id=f"{model_family}_E1_smoke",
        n_trials=2,
        n_inner_splits=2,
        n_jobs=2,
        use_rfe=False,
        model_family=model_family,
    )

    expected_cols = _expected_e1_columns()
    assert len(expected_cols) == 20
    assert list(row.keys()) == expected_cols
    assert row["n_features"] == 25
    assert 0.0 <= row["PR-AUC"] <= 1.0
    assert 0.0 <= row["ROC-AUC"] <= 1.0
    assert 0.0 <= row["F1"] <= 1.0
    assert 0.0 <= row["threshold"] <= 1.0
    parsed_params = json.loads(row["best_params_json"])
    assert isinstance(parsed_params, dict) and len(parsed_params) > 0

    proba = final_pipe.predict_proba(X.iloc[te_idx])[:, 1]
    assert proba.shape == (len(te_idx),)
    assert np.isfinite(proba).all()
    assert float(proba.min()) >= 0.0
    assert float(proba.max()) <= 1.0

    if model_family == "mlp":
        assert "scale_yj" in final_pipe.named_steps


@pytest.mark.parametrize("model_family", ["xgb", "rf", "mlp"])
def test_nested_cv_fold_multi_baselines_with_bigram_pre_steps(model_family: str) -> None:
    rng = np.random.default_rng(17)
    n = 120
    tab_cols = tuple(f"f{i}" for i in range(10))
    X = pd.DataFrame(rng.normal(size=(n, 10)), columns=list(tab_cols))
    y = ((X["f0"] + 0.9 * X["f1"]) > 0.7).astype(int).to_numpy()
    vocab = ["PUSH|JUMPI", "DUP|SWAP", "ADD|STOP", "CALL|ISZERO", "SLOAD|SSTORE", "MSTORE|RETURN"]
    X["bigram_freq_payload"] = [
        {vocab[k]: float(rng.uniform(0.05, 0.5)) for k in rng.choice(len(vocab), size=3, replace=False)}
        for _ in range(n)
    ]
    groups = np.repeat(np.arange(20), 6)
    tr_idx = np.arange(96)
    te_idx = np.arange(96, n)

    pre_steps = (
        (
            "assemble",
            TabularBigramAssembler(
                tabular_cols=tab_cols,
                bigram_column="bigram_freq_payload",
                top_k=5,
            ),
        ),
    )

    row, final_pipe = run_nested_cv_fold(
        X,
        y,
        groups,
        tr_idx,
        te_idx,
        seed=42,
        fold=0,
        experiment_id=f"{model_family}_E4b_smoke",
        n_trials=2,
        n_inner_splits=2,
        n_jobs=2,
        use_rfe=False,
        pipeline_pre_steps=pre_steps,
        model_family=model_family,
    )

    assert list(row.keys()) == _expected_e1_columns()
    assert row["n_features"] == 15
    assert "assemble" in final_pipe.named_steps
    if model_family == "mlp":
        assert list(final_pipe.named_steps.keys()) == ["assemble", "scale_yj", "clf"]
    else:
        assert list(final_pipe.named_steps.keys()) == ["assemble", "clf"]

    proba = final_pipe.predict_proba(X.iloc[te_idx])[:, 1]
    assert np.isfinite(proba).all()
    assert float(proba.min()) >= 0.0
    assert float(proba.max()) <= 1.0


def test_validate_fold_csv_accepts_e1_and_rejects_corrupt_data() -> None:
    df_valid = pd.read_csv(E1_FOLDS_PATH)
    ok, reason = validate_fold_csv(df_valid, expected_n_features=99)
    assert ok, reason

    # Missing rows
    ok_short, msg_short = validate_fold_csv(df_valid.iloc[:-1].copy())
    assert not ok_short
    assert "25 rows" in msg_short

    # NaN injection
    df_nan = df_valid.copy()
    df_nan.loc[0, "PR-AUC"] = np.nan
    ok_nan, msg_nan = validate_fold_csv(df_nan)
    assert not ok_nan
    assert "NaN" in msg_nan

    # Wrong (seed, fold) key
    df_bad_key = df_valid.copy()
    df_bad_key.loc[0, "fold"] = 4
    ok_key, msg_key = validate_fold_csv(df_bad_key)
    assert not ok_key
    assert "(seed, fold)" in msg_key


def test_run_or_load_baseline_config_refuses_lgbm(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Refusing to run 'lgbm'"):
        run_or_load_baseline_config(
            REPO_ROOT,
            tmp_path,
            model_family="lgbm",
            config_name="E1",
        )


def test_unpaired_nadeau_bengio_ci_analytical() -> None:
    rng = np.random.default_rng(1234)
    scores_ref = rng.normal(loc=0.92, scale=0.015, size=25)
    scores_target = rng.normal(loc=0.87, scale=0.025, size=25)
    rho = 0.25

    res = unpaired_nadeau_bengio_ci(scores_target, scores_ref, rho_target=rho, rho_ref=rho)
    expected_delta = float(np.mean(scores_target) - np.mean(scores_ref))
    v_t = (1.0 / 25.0 + rho) * float(np.var(scores_target, ddof=1))
    v_r = (1.0 / 25.0 + rho) * float(np.var(scores_ref, ddof=1))
    expected_se = float(np.sqrt(v_t + v_r))
    naive_se = float(np.sqrt(np.var(scores_target, ddof=1) / 25.0 + np.var(scores_ref, ddof=1) / 25.0))

    assert res["mean_delta"] == pytest.approx(expected_delta, rel=1e-12)
    assert res["nb_unpaired_se"] == pytest.approx(expected_se, rel=1e-12)
    assert res["nb_unpaired_se"] > naive_se * np.sqrt(1.0 + 25.0 * rho) * 0.99
    assert res["ci95_low"] < res["mean_delta"] < res["ci95_high"]


def test_build_rq1_leakage_summary_synthetic(tmp_path: Path) -> None:
    df_lgbm_s0 = pd.read_csv(REPO_ROOT / "results" / "E1_S0_random_5x5_folds.csv")
    df_lgbm_e1 = pd.read_csv(E1_FOLDS_PATH)

    res_dir = tmp_path / "results"
    base_dir = res_dir / "baselines"
    base_dir.mkdir(parents=True, exist_ok=True)
    df_lgbm_s0.to_csv(res_dir / "E1_S0_random_5x5_folds.csv", index=False)
    df_lgbm_e1.to_csv(res_dir / "E1_folds.csv", index=False)

    offsets = {"xgb": (-0.01, -0.02), "rf": (-0.02, -0.03), "mlp": (-0.04, -0.05)}
    for fam, (d_s0, d_e1) in offsets.items():
        s0_df = df_lgbm_s0.copy()
        e1_df = df_lgbm_e1.copy()
        s0_df["experiment"] = f"{fam}_E1_S0_random_5x5"
        e1_df["experiment"] = f"{fam}_E1"
        s0_df["PR-AUC"] = np.clip(s0_df["PR-AUC"] + d_s0, 0.0, 1.0)
        e1_df["PR-AUC"] = np.clip(e1_df["PR-AUC"] + d_e1, 0.0, 1.0)
        s0_df.to_csv(base_dir / f"{fam}_E1_S0_random_5x5_folds.csv", index=False)
        e1_df.to_csv(base_dir / f"{fam}_E1_folds.csv", index=False)

    summary = build_rq1_leakage_summary(REPO_ROOT, results_dir=res_dir)
    assert (res_dir / "multi_baseline_rq1_leakage.csv").exists()
    assert list(summary["model_family"]) == ["lgbm", "xgb", "rf", "mlp"]
    assert not summary.isna().any().any()
    assert (summary["paired_same_splits"] == False).all()  # noqa: E712

    np.testing.assert_allclose(
        summary["Delta_PR_AUC_leak"],
        summary["E1_PR_AUC_mean"] - summary["E1_S0_PR_AUC_mean"],
        atol=1e-12,
    )
    np.testing.assert_allclose(
        summary["Delta_PR_AUC_leak"],
        -summary["PR_AUC_leak_inflation"],
        atol=1e-12,
    )


def test_build_multi_baseline_comparison_and_stat_tests_synthetic(tmp_path: Path) -> None:
    res_dir = tmp_path / "results"
    base_dir = res_dir / "baselines"
    base_dir.mkdir(parents=True, exist_ok=True)

    lgbm_cfgs = ("E1_S0_random_5x5", "E1", "E4b", "E4c")
    lgbm_tables: dict[str, pd.DataFrame] = {}
    for cfg in lgbm_cfgs:
        df_l = pd.read_csv(REPO_ROOT / "results" / f"{cfg}_folds.csv")
        df_l.to_csv(res_dir / f"{cfg}_folds.csv", index=False)
        lgbm_tables[cfg] = df_l

    # Deterministic synthetic perturbations so xgb E4b vs E1 achieves Confirmed Improvement,
    # while rf/mlp variants cover small deltas and degradations.
    pr_offsets = {
        ("xgb", "E1_S0_random_5x5"): -0.005,
        ("xgb", "E1"): -0.015,
        ("xgb", "E4b"): 0.015,  # +0.030 over xgb_E1 -> Confirmed Improvement
        ("xgb", "E4c"): -0.010,  # +0.005 over xgb_E1
        ("rf", "E1_S0_random_5x5"): -0.010,
        ("rf", "E1"): -0.025,
        ("rf", "E4b"): -0.002,
        ("rf", "E4c"): -0.020,
        ("mlp", "E1_S0_random_5x5"): -0.035,
        ("mlp", "E1"): -0.050,
        ("mlp", "E4b"): -0.030,
        ("mlp", "E4c"): -0.048,
    }
    time_mult = {"xgb": 0.9, "rf": 3.0, "mlp": 2.0}

    for (fam, cfg), d_pr in pr_offsets.items():
        df_syn = lgbm_tables[cfg].copy()
        df_syn["experiment"] = f"{fam}_{cfg}"
        df_syn["PR-AUC"] = np.clip(df_syn["PR-AUC"] + d_pr, 0.0, 1.0)
        df_syn["F1"] = np.clip(df_syn["F1"] + d_pr * 0.8, 0.0, 1.0)
        df_syn["Recall@P>=0.9"] = np.clip(df_syn["Recall@P>=0.9"] + d_pr * 0.5, 0.0, 1.0)
        df_syn["train_time"] = df_syn["train_time"] * time_mult[fam]
        df_syn["n_features"] = CONFIG_EXPECTED_FEATURES[cfg]
        df_syn.to_csv(base_dir / f"{fam}_{cfg}_folds.csv", index=False)

    comp_df = build_multi_baseline_comparison(REPO_ROOT, results_dir=res_dir)
    assert (res_dir / "multi_baseline_comparison.csv").exists()
    assert len(comp_df) == 16
    assert not comp_df.isna().any().any()
    assert set(comp_df["n_features"].unique()) == {99, 114, 299}
    assert np.allclose(
        comp_df.loc[comp_df["config"] == "E1", "Delta_PR_AUC_vs_family_E1"],
        0.0,
        atol=1e-12,
    )
    assert np.allclose(
        comp_df.loc[comp_df["model_family"] == "lgbm", "Delta_PR_AUC_vs_lgbm_same_config"],
        0.0,
        atol=1e-12,
    )

    stat_df = build_multi_baseline_stat_tests(REPO_ROOT, results_dir=res_dir)
    assert (res_dir / "multi_baseline_stat_tests.csv").exists()
    assert len(stat_df) == 30
    assert (stat_df["audit_label"] == AUDIT_LABEL).all()
    assert (stat_df["paired_same_splits"] == True).all()  # noqa: E712

    s1 = stat_df[stat_df["test_suite"] == "within_family_rq2_pr_auc"].reset_index(drop=True)
    s2 = stat_df[stat_df["test_suite"] == "cross_family_vs_lgbm_pr_auc"].reset_index(drop=True)
    s3 = stat_df[stat_df["test_suite"] == "within_family_rq2_f1_unadjusted"].reset_index(drop=True)
    s4 = stat_df[stat_df["test_suite"] == "cross_family_vs_lgbm_f1_unadjusted"].reset_index(drop=True)
    assert len(s1) == 9
    assert len(s2) == 6
    assert len(s3) == 9
    assert len(s4) == 6

    # Check within-family m=3 vs global m=9 Holm consistency on Suite 1
    assert (s1["holm_m_within_family"] == 3).all()
    assert (s1["holm_m_global"] == 9).all()
    assert np.all(s1["nb_p_holm_global"] >= s1["nb_p_holm_within_family"] - 1e-12)
    assert np.all(s1["nb_p_holm_within_family"] >= s1["nb_p_value"] - 1e-12)
    assert np.allclose(s1["nb_p_holm_global"], holm_bonferroni(s1["nb_p_value"]), atol=1e-12)

    xgb_e4b_row = s1.loc[s1["comparison"] == "xgb_E4b vs xgb_E1"].iloc[0]
    assert xgb_e4b_row["conclusion_within_family"] == "Confirmed Improvement"

    for _, r in s1.iterrows():
        v_w, _ = classify_preregistered_outcome(
            float(r["mean_delta"]),
            float(r["ci95_low"]),
            float(r["ci95_high"]),
            float(r["nb_p_holm_within_family"]),
            mde=0.02,
            alpha=0.05,
        )
        v_g, _ = classify_preregistered_outcome(
            float(r["mean_delta"]),
            float(r["ci95_low"]),
            float(r["ci95_high"]),
            float(r["nb_p_holm_global"]),
            mde=0.02,
            alpha=0.05,
        )
        assert r["conclusion_within_family"] == v_w
        assert r["conclusion_global"] == v_g

    # Check Suite 2 cross-family m=6 Holm & operational parity fields
    assert (s2["holm_m_global"] == 6).all()
    assert s2["nb_p_holm_within_family"].isna().all()
    assert np.allclose(s2["nb_p_holm_global"], holm_bonferroni(s2["nb_p_value"]), atol=1e-12)
    assert np.allclose(
        s2["train_time_ratio_a_over_b"],
        s2["train_time_a_mean_s"] / s2["train_time_b_mean_s"],
        atol=1e-12,
    )
    assert np.allclose(
        s2["delta_recall_at_p90"],
        s2["recall_at_p90_a_mean"] - s2["recall_at_p90_b_mean"],
        atol=1e-12,
    )
    assert (s3["conclusion"] == "Descriptive Only").all()
    assert (s4["conclusion"] == "Descriptive Only").all()

