"""Resumable orchestrator and RQ1 leakage summary builder for multi-family baselines."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import math
import os
from pathlib import Path
import time
from typing import Iterator

import numpy as np
import pandas as pd
from scipy import stats

from src.data.splits import DEFAULT_SEEDS
from src.models.baselines import normalize_model_family
from src.models.phase4_features import load_phase4_dataset
from src.models.tuning import run_25fold_experiment
from src.stats.tests import (
    classify_preregistered_outcome,
    holm_bonferroni,
    load_fold_sizes,
    nadeau_bengio_test,
    wilcoxon_signed_rank,
)

RUNNABLE_BASELINE_FAMILIES: tuple[str, ...] = ("xgb", "rf", "mlp")

ALL_FAMILIES_DISPLAY: tuple[tuple[str, str], ...] = (
    ("lgbm", "LightGBM"),
    ("xgb", "XGBoost"),
    ("rf", "Random Forest"),
    ("mlp", "Tabular MLP"),
)

ALL_CONFIGS: tuple[str, ...] = ("E1_S0_random_5x5", "E1", "E4b", "E4c")

CONFIG_SPECS: dict[str, tuple[str, str | None]] = {
    "E1_S0_random_5x5": ("S_code_random", None),
    "E1": ("S_code_group_near", "group_near"),
    "E4b": ("S_code_group_near", "group_near"),
    "E4c": ("S_code_group_near", "group_near"),
}

CONFIG_EXPECTED_FEATURES: dict[str, int] = {
    "E1_S0_random_5x5": 99,
    "E1": 99,
    "E4b": 299,
    "E4c": 114,
}

CONFIG_DISPLAY_INFO: dict[str, tuple[str, str]] = {
    "E1_S0_random_5x5": ("99 X-SPIDE baseline (S_code random 5x5)", "S_code_random"),
    "E1": ("99 X-SPIDE baseline (S_code group_near 5x5)", "S_code_group_near"),
    "E4b": ("99 X-SPIDE + F-BIGRAM top-200 in-fold (S_code group_near 5x5)", "S_code_group_near"),
    "E4c": ("99 X-SPIDE + F-GSEM multi-component (S_code group_near 5x5)", "S_code_group_near"),
}

AUDIT_LABEL: str = "Post-Hoc Multi-Family Robustness Audit"

EXPECTED_FOLD_COLUMNS: tuple[str, ...] = (
    "experiment",
    "seed",
    "fold",
    "PR-AUC",
    "F1",
    "P",
    "R",
    "ROC-AUC",
    "Recall@P>=0.9",
    "p90_fallback",
    "Accuracy",
    "threshold",
    "train_time",
    "n_features",
    "tp",
    "fp",
    "tn",
    "fn",
    "inner_cv_pr_auc",
    "best_params_json",
)

EXPECTED_SEED_FOLD_KEYS: list[tuple[int, int]] = [
    (int(seed), int(fold)) for seed in DEFAULT_SEEDS for fold in range(5)
]

_BOUNDED_METRIC_COLS: tuple[str, ...] = (
    "PR-AUC",
    "F1",
    "P",
    "R",
    "ROC-AUC",
    "Recall@P>=0.9",
    "Accuracy",
    "threshold",
    "inner_cv_pr_auc",
)

_NUMERIC_FINITE_COLS: tuple[str, ...] = (
    *_BOUNDED_METRIC_COLS,
    "train_time",
    "n_features",
    "tp",
    "fp",
    "tn",
    "fn",
)

_BLAS_THREAD_VARS: tuple[str, ...] = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)


def list_split_paths(splits_dir: Path, prefix: str) -> list[Path]:
    """Resolve all 25 frozen split JSON paths for ``prefix`` in canonical order."""
    paths: list[Path] = []
    for seed in DEFAULT_SEEDS:
        for fold in range(5):
            sp = splits_dir / f"{prefix}_seed{seed}_fold{fold}.json"
            if not sp.exists():
                raise FileNotFoundError(f"Missing frozen split file: {sp}")
            paths.append(sp)
    return paths


def validate_fold_csv(
    df: pd.DataFrame,
    *,
    expected_n_features: int | None = None,
) -> tuple[bool, str]:
    """Validate 25-fold CSV schema, key completeness, finiteness, and metric bounds."""
    if list(df.columns) != list(EXPECTED_FOLD_COLUMNS):
        return False, f"Column mismatch: expected {list(EXPECTED_FOLD_COLUMNS)}, got {list(df.columns)}"

    if len(df) != 25:
        return False, f"Expected 25 rows, got {len(df)}"

    try:
        keys = sorted((int(s), int(f)) for s, f in zip(df["seed"], df["fold"]))
    except Exception as exc:
        return False, f"Invalid (seed, fold) values: {exc}"

    if keys != EXPECTED_SEED_FOLD_KEYS:
        return False, "Sorted (seed, fold) keys do not match the 25 frozen 5x5 splits"

    for col in _NUMERIC_FINITE_COLS:
        vals = pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=np.float64)
        if not np.isfinite(vals).all():
            return False, f"Column {col!r} contains NaN or non-finite values"

    for col in _BOUNDED_METRIC_COLS:
        vals = df[col].to_numpy(dtype=np.float64)
        if np.any(vals < 0.0) or np.any(vals > 1.0):
            return False, f"Column {col!r} has values outside [0.0, 1.0]"

    if np.any(df["train_time"].to_numpy(dtype=np.float64) <= 0.0):
        return False, "Column 'train_time' must be strictly positive"

    if expected_n_features is not None:
        feat_vals = df["n_features"].to_numpy(dtype=int)
        if not np.all(feat_vals == int(expected_n_features)):
            return False, f"Expected n_features=={expected_n_features}, got {np.unique(feat_vals).tolist()}"

    return True, "ok"


@contextmanager
def _single_thread_blas_env() -> Iterator[None]:
    """Pin BLAS/OpenMP thread pools to 1 inside spawned workers to prevent oversubscription."""
    saved = {var: os.environ.get(var) for var in _BLAS_THREAD_VARS}
    try:
        for var in _BLAS_THREAD_VARS:
            os.environ[var] = "1"
        yield
    finally:
        for var, prev in saved.items():
            if prev is None:
                os.environ.pop(var, None)
            else:
                os.environ[var] = prev


def _atomic_write_csv(df: pd.DataFrame, out_path: Path) -> None:
    """Write DataFrame to CSV atomically via a temporary sibling file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".tmp.csv")
    df.to_csv(tmp_path, index=False)
    tmp_path.replace(out_path)


def run_or_load_baseline_config(
    repo_root: Path,
    baselines_dir: Path,
    *,
    model_family: str,
    config_name: str,
    n_trials: int = 30,
    n_inner_splits: int = 3,
    max_workers: int = 4,
    model_jobs: int = 3,
    skip_existing: bool = True,
) -> pd.DataFrame:
    """Run (or resume from valid CSV) one 25-fold experiment for a non-LightGBM baseline."""
    family = normalize_model_family(model_family)
    if family == "lgbm":
        raise ValueError(
            "Refusing to run 'lgbm' through run_multi_baselines to protect pre-registered results/ outputs."
        )
    if config_name not in CONFIG_SPECS:
        raise ValueError(
            f"Unsupported config_name={config_name!r}. Expected one of {tuple(CONFIG_SPECS.keys())}."
        )

    expected_n_features = CONFIG_EXPECTED_FEATURES[config_name]
    out_csv = baselines_dir / f"{family}_{config_name}_folds.csv"
    if skip_existing and out_csv.exists():
        df_existing = pd.read_csv(out_csv)
        ok, reason = validate_fold_csv(df_existing, expected_n_features=expected_n_features)
        if ok:
            print(
                f"[{family}_{config_name}] Using existing validated 25-fold CSV at {out_csv}",
                flush=True,
            )
            return df_existing
        print(
            f"[{family}_{config_name}] Existing CSV failed validation ({reason}); re-running...",
            flush=True,
        )

    split_prefix, group_col = CONFIG_SPECS[config_name]
    df_meta, X, pre_steps = load_phase4_dataset(repo_root, config_name)
    split_paths = list_split_paths(repo_root / "splits", split_prefix)
    experiment_id = f"{family}_{config_name}"

    print(
        f"[{experiment_id}] Running 25-fold CV ({split_prefix}, X.shape={X.shape}, "
        f"n_trials={n_trials}, max_workers={max_workers}, model_jobs={model_jobs})...",
        flush=True,
    )
    t_wall = time.perf_counter()

    if family == "mlp":
        with _single_thread_blas_env():
            res_df = run_25fold_experiment(
                df_meta,
                X,
                split_paths=split_paths,
                group_col=group_col,
                experiment_id=experiment_id,
                n_trials=n_trials,
                n_inner_splits=n_inner_splits,
                use_rfe=False,
                pipeline_pre_steps=pre_steps,
                max_workers=max_workers,
                lgbm_jobs=model_jobs,
                model_family=family,
            )
    else:
        res_df = run_25fold_experiment(
            df_meta,
            X,
            split_paths=split_paths,
            group_col=group_col,
            experiment_id=experiment_id,
            n_trials=n_trials,
            n_inner_splits=n_inner_splits,
            use_rfe=False,
            pipeline_pre_steps=pre_steps,
            max_workers=max_workers,
            lgbm_jobs=model_jobs,
            model_family=family,
        )

    ok, reason = validate_fold_csv(res_df, expected_n_features=expected_n_features)
    if not ok:
        raise RuntimeError(f"Generated DataFrame for {experiment_id} failed validation: {reason}")

    _atomic_write_csv(res_df, out_csv)
    wall_s = time.perf_counter() - t_wall
    print(
        f"[{experiment_id}] Done -> {out_csv.name}: "
        f"PR-AUC={res_df['PR-AUC'].mean():.4f}+/-{res_df['PR-AUC'].std(ddof=1):.4f}, "
        f"F1={res_df['F1'].mean():.4f}+/-{res_df['F1'].std(ddof=1):.4f}, "
        f"ROC-AUC={res_df['ROC-AUC'].mean():.4f}, "
        f"Recall@P>=0.9={res_df['Recall@P>=0.9'].mean():.4f}, "
        f"wall={wall_s:.1f}s",
        flush=True,
    )
    return res_df


def unpaired_nadeau_bengio_ci(
    scores_target: np.ndarray,
    scores_ref: np.ndarray,
    rho_target: float,
    rho_ref: float,
    *,
    alpha: float = 0.05,
) -> dict[str, float]:
    """Compute Welch-t CI with Nadeau-Bengio variance correction for unpaired 5x5 CV partitions."""
    t_arr = np.asarray(scores_target, dtype=np.float64)
    r_arr = np.asarray(scores_ref, dtype=np.float64)
    if t_arr.ndim != 1 or r_arr.ndim != 1 or len(t_arr) < 2 or len(r_arr) < 2:
        raise ValueError("Both score arrays must be 1D with at least 2 folds.")

    j_t = len(t_arr)
    j_r = len(r_arr)
    delta = float(np.mean(t_arr) - np.mean(r_arr))

    var_t = float(np.var(t_arr, ddof=1))
    var_r = float(np.var(r_arr, ddof=1))
    v_t = (1.0 / float(j_t) + float(rho_target)) * var_t
    v_r = (1.0 / float(j_r) + float(rho_ref)) * var_r
    se = float(math.sqrt(max(v_t + v_r, 0.0)))

    if se == 0.0:
        df = float(j_t + j_r - 2)
        return {
            "mean_delta": delta,
            "nb_unpaired_se": 0.0,
            "welch_df": df,
            "ci95_low": delta,
            "ci95_high": delta,
        }

    denom = (v_t**2) / float(j_t - 1) + (v_r**2) / float(j_r - 1)
    df = ((v_t + v_r) ** 2) / denom if denom > 0.0 else float(j_t - 1)
    t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df=df))

    return {
        "mean_delta": delta,
        "nb_unpaired_se": se,
        "welch_df": float(df),
        "ci95_low": delta - t_crit * se,
        "ci95_high": delta + t_crit * se,
    }


def _mean_rho(fold_sizes: dict[tuple[int, int], tuple[int, int]]) -> float:
    return float(np.mean([float(n_te) / float(n_tr) for n_tr, n_te in fold_sizes.values()]))


def _load_family_config_folds(
    results_dir: Path,
    family_id: str,
    config_name: str,
) -> pd.DataFrame:
    """Load and validate one 25-fold CSV for ``(family_id, config_name)``."""
    if config_name not in CONFIG_EXPECTED_FEATURES:
        raise ValueError(
            f"Unsupported config_name={config_name!r}. "
            f"Expected one of {tuple(CONFIG_EXPECTED_FEATURES.keys())}."
        )
    family = normalize_model_family(family_id)
    if family == "lgbm":
        p = results_dir / f"{config_name}_folds.csv"
    else:
        p = results_dir / "baselines" / f"{family}_{config_name}_folds.csv"

    if not p.exists():
        raise FileNotFoundError(f"Missing fold CSV for ({family}, {config_name}): {p}")

    df = pd.read_csv(p).sort_values(["seed", "fold"]).reset_index(drop=True)
    ok, msg = validate_fold_csv(df, expected_n_features=CONFIG_EXPECTED_FEATURES[config_name])
    if not ok:
        raise ValueError(f"Invalid fold CSV {p}: {msg}")
    return df


def _load_rq1_pair(
    results_dir: Path,
    family_id: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    df_s0 = _load_family_config_folds(results_dir, family_id, "E1_S0_random_5x5")
    df_e1 = _load_family_config_folds(results_dir, family_id, "E1")
    return df_s0, df_e1


def build_rq1_leakage_summary(
    repo_root: Path,
    results_dir: Path | None = None,
) -> pd.DataFrame:
    """Build ``results/multi_baseline_rq1_leakage.csv`` comparing E1_S0 vs E1 across 4 model families."""
    res_dir = results_dir if results_dir is not None else (repo_root / "results")
    splits_dir = repo_root / "splits"

    rho_rand = _mean_rho(load_fold_sizes(splits_dir, split_prefix="S_code_random"))
    rho_near = _mean_rho(load_fold_sizes(splits_dir, split_prefix="S_code_group_near"))

    rows: list[dict[str, object]] = []
    for family_id, display_name in ALL_FAMILIES_DISPLAY:
        df_s0, df_e1 = _load_rq1_pair(res_dir, family_id)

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

        rows.append(
            {
                "model_family": family_id,
                "model_label": display_name,
                "n_folds": 25,
                "n_features": int(df_e1["n_features"].iloc[0]),
                "paired_same_splits": False,
                "ci_method": "welch_t_nadeau_bengio_corrected_unpaired",
                "E1_S0_PR_AUC_mean": float(df_s0["PR-AUC"].mean()),
                "E1_S0_PR_AUC_std": float(df_s0["PR-AUC"].std(ddof=1)),
                "E1_PR_AUC_mean": float(df_e1["PR-AUC"].mean()),
                "E1_PR_AUC_std": float(df_e1["PR-AUC"].std(ddof=1)),
                "Delta_PR_AUC_leak": pr_ci["mean_delta"],
                "PR_AUC_leak_inflation": -pr_ci["mean_delta"],
                "Delta_PR_AUC_se": pr_ci["nb_unpaired_se"],
                "Delta_PR_AUC_ci95_low": pr_ci["ci95_low"],
                "Delta_PR_AUC_ci95_high": pr_ci["ci95_high"],
                "E1_S0_F1_mean": float(df_s0["F1"].mean()),
                "E1_S0_F1_std": float(df_s0["F1"].std(ddof=1)),
                "E1_F1_mean": float(df_e1["F1"].mean()),
                "E1_F1_std": float(df_e1["F1"].std(ddof=1)),
                "Delta_F1_leak": f1_ci["mean_delta"],
                "F1_leak_inflation": -f1_ci["mean_delta"],
                "Delta_F1_se": f1_ci["nb_unpaired_se"],
                "Delta_F1_ci95_low": f1_ci["ci95_low"],
                "Delta_F1_ci95_high": f1_ci["ci95_high"],
                "E1_S0_ROC_AUC_mean": float(df_s0["ROC-AUC"].mean()),
                "E1_S0_ROC_AUC_std": float(df_s0["ROC-AUC"].std(ddof=1)),
                "E1_ROC_AUC_mean": float(df_e1["ROC-AUC"].mean()),
                "E1_ROC_AUC_std": float(df_e1["ROC-AUC"].std(ddof=1)),
                "Delta_ROC_AUC_leak": roc_ci["mean_delta"],
                "Delta_ROC_AUC_ci95_low": roc_ci["ci95_low"],
                "Delta_ROC_AUC_ci95_high": roc_ci["ci95_high"],
                "E1_S0_Recall_at_P90_mean": float(df_s0["Recall@P>=0.9"].mean()),
                "E1_S0_Recall_at_P90_std": float(df_s0["Recall@P>=0.9"].std(ddof=1)),
                "E1_Recall_at_P90_mean": float(df_e1["Recall@P>=0.9"].mean()),
                "E1_Recall_at_P90_std": float(df_e1["Recall@P>=0.9"].std(ddof=1)),
                "Delta_Recall_at_P90_leak": p90_ci["mean_delta"],
                "Delta_Recall_at_P90_ci95_low": p90_ci["ci95_low"],
                "Delta_Recall_at_P90_ci95_high": p90_ci["ci95_high"],
                "E1_S0_p90_fallback_folds": int(df_s0["p90_fallback"].sum()),
                "E1_p90_fallback_folds": int(df_e1["p90_fallback"].sum()),
                "E1_S0_train_time_mean_s": float(df_s0["train_time"].mean()),
                "E1_train_time_mean_s": float(df_e1["train_time"].mean()),
            }
        )

    summary_df = pd.DataFrame(rows)
    out_path = res_dir / "multi_baseline_rq1_leakage.csv"
    _atomic_write_csv(summary_df, out_path)
    print(f"Saved RQ1 multi-baseline leakage summary to {out_path}", flush=True)
    return summary_df


def _all_phase2_baseline_csvs_present(baselines_dir: Path) -> bool:
    for family_id in RUNNABLE_BASELINE_FAMILIES:
        for cfg in ("E1_S0_random_5x5", "E1"):
            if not (baselines_dir / f"{family_id}_{cfg}_folds.csv").exists():
                return False
    return True


def _all_phase3_baseline_csvs_present(baselines_dir: Path) -> bool:
    for family_id in RUNNABLE_BASELINE_FAMILIES:
        for cfg in ALL_CONFIGS:
            if not (baselines_dir / f"{family_id}_{cfg}_folds.csv").exists():
                return False
    return True


def build_multi_baseline_comparison(
    repo_root: Path,
    results_dir: Path | None = None,
) -> pd.DataFrame:
    """Build ``results/multi_baseline_comparison.csv`` across 4 model families x 4 configs."""
    res_dir = results_dir if results_dir is not None else (repo_root / "results")
    fold_tables: dict[tuple[str, str], pd.DataFrame] = {}
    for family_id, _ in ALL_FAMILIES_DISPLAY:
        for cfg in ALL_CONFIGS:
            fold_tables[(family_id, cfg)] = _load_family_config_folds(res_dir, family_id, cfg)

    family_e1_pr: dict[str, float] = {
        family_id: float(fold_tables[(family_id, "E1")]["PR-AUC"].mean())
        for family_id, _ in ALL_FAMILIES_DISPLAY
    }
    family_e1_f1: dict[str, float] = {
        family_id: float(fold_tables[(family_id, "E1")]["F1"].mean())
        for family_id, _ in ALL_FAMILIES_DISPLAY
    }
    lgbm_pr_by_cfg: dict[str, float] = {
        cfg: float(fold_tables[("lgbm", cfg)]["PR-AUC"].mean())
        for cfg in ALL_CONFIGS
    }

    rows: list[dict[str, object]] = []
    for family_id, display_name in ALL_FAMILIES_DISPLAY:
        for cfg in ALL_CONFIGS:
            df_f = fold_tables[(family_id, cfg)]
            feature_desc, split_scheme = CONFIG_DISPLAY_INFO[cfg]
            experiment_id = cfg if family_id == "lgbm" else f"{family_id}_{cfg}"
            pr_mean = float(df_f["PR-AUC"].mean())
            f1_mean = float(df_f["F1"].mean())
            rows.append(
                {
                    "model_family": family_id,
                    "model_label": display_name,
                    "config": cfg,
                    "experiment": experiment_id,
                    "split_scheme": split_scheme,
                    "feature_set": feature_desc,
                    "n_folds": len(df_f),
                    "n_features": int(df_f["n_features"].iloc[0]),
                    "PR_AUC_mean": pr_mean,
                    "PR_AUC_std": float(df_f["PR-AUC"].std(ddof=1)),
                    "Delta_PR_AUC_vs_family_E1": pr_mean - family_e1_pr[family_id],
                    "Delta_PR_AUC_vs_lgbm_same_config": pr_mean - lgbm_pr_by_cfg[cfg],
                    "F1_mean": f1_mean,
                    "F1_std": float(df_f["F1"].std(ddof=1)),
                    "Delta_F1_vs_family_E1": f1_mean - family_e1_f1[family_id],
                    "P_mean": float(df_f["P"].mean()),
                    "P_std": float(df_f["P"].std(ddof=1)),
                    "R_mean": float(df_f["R"].mean()),
                    "R_std": float(df_f["R"].std(ddof=1)),
                    "ROC_AUC_mean": float(df_f["ROC-AUC"].mean()),
                    "ROC_AUC_std": float(df_f["ROC-AUC"].std(ddof=1)),
                    "Recall_at_P90_mean": float(df_f["Recall@P>=0.9"].mean()),
                    "Recall_at_P90_std": float(df_f["Recall@P>=0.9"].std(ddof=1)),
                    "p90_fallback_folds": int(df_f["p90_fallback"].sum()),
                    "Accuracy_mean": float(df_f["Accuracy"].mean()),
                    "Accuracy_std": float(df_f["Accuracy"].std(ddof=1)),
                    "threshold_mean": float(df_f["threshold"].mean()),
                    "threshold_std": float(df_f["threshold"].std(ddof=1)),
                    "inner_cv_pr_auc_mean": float(df_f["inner_cv_pr_auc"].mean()),
                    "train_time_mean_s": float(df_f["train_time"].mean()),
                    "train_time_std_s": float(df_f["train_time"].std(ddof=1)),
                }
            )

    comp_df = pd.DataFrame(rows)
    out_path = res_dir / "multi_baseline_comparison.csv"
    _atomic_write_csv(comp_df, out_path)
    print(f"Saved multi-baseline 16-row comparison to {out_path}", flush=True)
    return comp_df


def _evaluate_paired_comparison(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    fold_sizes_near: dict[tuple[int, int], tuple[int, int]],
    metric: str,
) -> dict[str, object]:
    """Compute paired Nadeau-Bengio, Wilcoxon, and operational parity stats on 25 folds."""
    df_a_sorted = df_a.sort_values(["seed", "fold"]).reset_index(drop=True)
    df_b_sorted = df_b.sort_values(["seed", "fold"]).reset_index(drop=True)

    keys_a = [(int(s), int(f)) for s, f in zip(df_a_sorted["seed"], df_a_sorted["fold"])]
    keys_b = [(int(s), int(f)) for s, f in zip(df_b_sorted["seed"], df_b_sorted["fold"])]
    if keys_a != keys_b:
        raise ValueError("Mismatched (seed, fold) keys in paired comparison.")

    n_tr = [fold_sizes_near[k][0] for k in keys_a]
    n_te = [fold_sizes_near[k][1] for k in keys_a]

    scores_a = df_a_sorted[metric].to_numpy(dtype=np.float64)
    scores_b = df_b_sorted[metric].to_numpy(dtype=np.float64)
    nb = nadeau_bengio_test(scores_a, scores_b, n_tr, n_te, alpha=0.05)
    w_stat, p_wilc = wilcoxon_signed_rank(scores_a, scores_b)

    t_a = float(df_a_sorted["train_time"].mean())
    t_b = float(df_b_sorted["train_time"].mean())
    t_ratio = (t_a / t_b) if t_b > 0.0 else float("nan")

    p90_a = float(df_a_sorted["Recall@P>=0.9"].mean())
    p90_b = float(df_b_sorted["Recall@P>=0.9"].mean())

    return {
        "n_folds": nb.n_folds,
        "paired_same_splits": True,
        "mean_a": float(np.mean(scores_a)),
        "mean_b": float(np.mean(scores_b)),
        "mean_delta": nb.mean_delta,
        "sd_delta": nb.sd_delta,
        "nb_se": nb.nb_se,
        "rho": nb.rho,
        "ci95_low": nb.ci_low,
        "ci95_high": nb.ci_high,
        "nb_t_stat": nb.t_stat,
        "nb_p_value": nb.p_value,
        "wilcoxon_stat": w_stat,
        "wilcoxon_p_value": p_wilc,
        "train_time_a_mean_s": t_a,
        "train_time_b_mean_s": t_b,
        "train_time_ratio_a_over_b": t_ratio,
        "recall_at_p90_a_mean": p90_a,
        "recall_at_p90_b_mean": p90_b,
        "delta_recall_at_p90": p90_a - p90_b,
    }


def _build_group_a_specs() -> list[tuple[str, str, str, str, str]]:
    specs: list[tuple[str, str, str, str, str]] = []
    for fam in RUNNABLE_BASELINE_FAMILIES:
        specs.append((f"{fam}_vs_E1", fam, fam, "E4b", "E1"))
        specs.append((f"{fam}_vs_E1", fam, fam, "E4c", "E1"))
        specs.append((f"{fam}_novelty_critical", fam, fam, "E4c", "E4b"))
    return specs


def _build_group_b_specs() -> list[tuple[str, str, str, str, str]]:
    specs: list[tuple[str, str, str, str, str]] = []
    for cfg in ("E1", "E4b"):
        for fam in RUNNABLE_BASELINE_FAMILIES:
            specs.append((f"cross_family_{cfg}", fam, "lgbm", cfg, cfg))
    return specs


def build_multi_baseline_stat_tests(
    repo_root: Path,
    results_dir: Path | None = None,
) -> pd.DataFrame:
    """Build ``results/multi_baseline_stat_tests.csv`` with Group A (within-family) and Group B (vs LightGBM)."""
    res_dir = results_dir if results_dir is not None else (repo_root / "results")
    fold_sizes_near = load_fold_sizes(repo_root / "splits", split_prefix="S_code_group_near")

    near_tables: dict[tuple[str, str], pd.DataFrame] = {}
    for fam, _ in ALL_FAMILIES_DISPLAY:
        for cfg in ("E1", "E4b", "E4c"):
            near_tables[(fam, cfg)] = _load_family_config_folds(res_dir, fam, cfg)

    group_a_specs = _build_group_a_specs()
    group_b_specs = _build_group_b_specs()

    def _init_rows(
        specs: list[tuple[str, str, str, str, str]],
        *,
        test_suite: str,
        test_group: str,
        metric: str,
    ) -> list[dict[str, object]]:
        out: list[dict[str, object]] = []
        for fam_tag, fam_a, fam_b, cfg_a, cfg_b in specs:
            model_a = f"{fam_a}_{cfg_a}"
            model_b = f"{fam_b}_{cfg_b}"
            stats_dict = _evaluate_paired_comparison(
                near_tables[(fam_a, cfg_a)],
                near_tables[(fam_b, cfg_b)],
                fold_sizes_near,
                metric,
            )
            out.append(
                {
                    "audit_label": AUDIT_LABEL,
                    "test_suite": test_suite,
                    "test_group": test_group,
                    "family": fam_tag,
                    "comparison": f"{model_a} vs {model_b}",
                    "model_a": model_a,
                    "model_b": model_b,
                    "model_family_a": fam_a,
                    "model_family_b": fam_b,
                    "config_a": cfg_a,
                    "config_b": cfg_b,
                    "metric": metric,
                    **stats_dict,
                }
            )
        return out

    # Suite 1: Group A within-family RQ2 ablations on PR-AUC (9 rows; m=3 per family & m=9 global)
    suite1_rows = _init_rows(
        group_a_specs,
        test_suite="within_family_rq2_pr_auc",
        test_group="within_family_rq2",
        metric="PR-AUC",
    )
    global_nb_p = [float(r["nb_p_value"]) for r in suite1_rows]
    global_w_p = [float(r["wilcoxon_p_value"]) for r in suite1_rows]
    global_nb_holm = holm_bonferroni(global_nb_p)
    global_w_holm = holm_bonferroni(global_w_p)

    # Compute within-family m=3 Holm adjustments per model family (3 rows each).
    within_nb_holm: list[float] = [float("nan")] * len(suite1_rows)
    within_w_holm: list[float] = [float("nan")] * len(suite1_rows)
    for fam in RUNNABLE_BASELINE_FAMILIES:
        idxs = [i for i, r in enumerate(suite1_rows) if r["model_family_a"] == fam]
        fam_nb = holm_bonferroni([float(suite1_rows[i]["nb_p_value"]) for i in idxs])
        fam_w = holm_bonferroni([float(suite1_rows[i]["wilcoxon_p_value"]) for i in idxs])
        for pos, adj_nb, adj_w in zip(idxs, fam_nb, fam_w):
            within_nb_holm[pos] = adj_nb
            within_w_holm[pos] = adj_w

    for i, row in enumerate(suite1_rows):
        p_w_nb = within_nb_holm[i]
        p_g_nb = global_nb_holm[i]
        verdict_w, note_w = classify_preregistered_outcome(
            float(row["mean_delta"]),
            float(row["ci95_low"]),
            float(row["ci95_high"]),
            p_w_nb,
            mde=0.02,
            alpha=0.05,
        )
        verdict_g, note_g = classify_preregistered_outcome(
            float(row["mean_delta"]),
            float(row["ci95_low"]),
            float(row["ci95_high"]),
            p_g_nb,
            mde=0.02,
            alpha=0.05,
        )
        row.update(
            {
                "holm_m_within_family": 3,
                "nb_p_holm_within_family": p_w_nb,
                "wilcoxon_p_holm_within_family": within_w_holm[i],
                "holm_m_global": 9,
                "nb_p_holm_global": p_g_nb,
                "wilcoxon_p_holm_global": global_w_holm[i],
                "nb_p_holm": p_w_nb,
                "wilcoxon_p_holm": within_w_holm[i],
                "p_holm": p_w_nb,
                "conclusion_within_family": verdict_w,
                "decision_note_within_family": note_w,
                "conclusion_global": verdict_g,
                "decision_note_global": note_g,
                "conclusion": verdict_w,
                "decision_note": note_w,
            }
        )

    # Suite 2: Group B cross-family vs LightGBM on PR-AUC (6 rows; m=6 global)
    suite2_rows = _init_rows(
        group_b_specs,
        test_suite="cross_family_vs_lgbm_pr_auc",
        test_group="cross_family_vs_lgbm",
        metric="PR-AUC",
    )
    b_nb_holm = holm_bonferroni([float(r["nb_p_value"]) for r in suite2_rows])
    b_w_holm = holm_bonferroni([float(r["wilcoxon_p_value"]) for r in suite2_rows])
    for i, row in enumerate(suite2_rows):
        p_g_nb = b_nb_holm[i]
        verdict_g, note_g = classify_preregistered_outcome(
            float(row["mean_delta"]),
            float(row["ci95_low"]),
            float(row["ci95_high"]),
            p_g_nb,
            mde=0.02,
            alpha=0.05,
        )
        row.update(
            {
                "holm_m_within_family": float("nan"),
                "nb_p_holm_within_family": float("nan"),
                "wilcoxon_p_holm_within_family": float("nan"),
                "holm_m_global": 6,
                "nb_p_holm_global": p_g_nb,
                "wilcoxon_p_holm_global": b_w_holm[i],
                "nb_p_holm": p_g_nb,
                "wilcoxon_p_holm": b_w_holm[i],
                "p_holm": p_g_nb,
                "conclusion_within_family": "",
                "decision_note_within_family": "",
                "conclusion_global": verdict_g,
                "decision_note_global": note_g,
                "conclusion": verdict_g,
                "decision_note": note_g,
            }
        )

    # Suites 3 & 4: Secondary unadjusted F1 diagnostics
    f1_note = "Secondary F1 diagnostic (unadjusted; post-hoc multi-family robustness audit)"
    suite3_rows = _init_rows(
        group_a_specs,
        test_suite="within_family_rq2_f1_unadjusted",
        test_group="within_family_rq2",
        metric="F1",
    )
    suite4_rows = _init_rows(
        group_b_specs,
        test_suite="cross_family_vs_lgbm_f1_unadjusted",
        test_group="cross_family_vs_lgbm",
        metric="F1",
    )
    for row in (*suite3_rows, *suite4_rows):
        row.update(
            {
                "holm_m_within_family": float("nan"),
                "nb_p_holm_within_family": float("nan"),
                "wilcoxon_p_holm_within_family": float("nan"),
                "holm_m_global": float("nan"),
                "nb_p_holm_global": float("nan"),
                "wilcoxon_p_holm_global": float("nan"),
                "nb_p_holm": float("nan"),
                "wilcoxon_p_holm": float("nan"),
                "p_holm": float("nan"),
                "conclusion_within_family": "",
                "decision_note_within_family": "",
                "conclusion_global": "",
                "decision_note_global": "",
                "conclusion": "Descriptive Only",
                "decision_note": f1_note,
            }
        )

    ordered_cols = [
        "audit_label",
        "test_suite",
        "test_group",
        "family",
        "comparison",
        "model_a",
        "model_b",
        "model_family_a",
        "model_family_b",
        "config_a",
        "config_b",
        "metric",
        "n_folds",
        "paired_same_splits",
        "mean_a",
        "mean_b",
        "mean_delta",
        "sd_delta",
        "nb_se",
        "rho",
        "ci95_low",
        "ci95_high",
        "nb_t_stat",
        "nb_p_value",
        "wilcoxon_stat",
        "wilcoxon_p_value",
        "holm_m_within_family",
        "nb_p_holm_within_family",
        "wilcoxon_p_holm_within_family",
        "holm_m_global",
        "nb_p_holm_global",
        "wilcoxon_p_holm_global",
        "nb_p_holm",
        "wilcoxon_p_holm",
        "p_holm",
        "conclusion_within_family",
        "decision_note_within_family",
        "conclusion_global",
        "decision_note_global",
        "conclusion",
        "decision_note",
        "train_time_a_mean_s",
        "train_time_b_mean_s",
        "train_time_ratio_a_over_b",
        "recall_at_p90_a_mean",
        "recall_at_p90_b_mean",
        "delta_recall_at_p90",
    ]
    stat_df = pd.DataFrame([*suite1_rows, *suite2_rows, *suite3_rows, *suite4_rows])[ordered_cols]
    out_path = res_dir / "multi_baseline_stat_tests.csv"
    _atomic_write_csv(stat_df, out_path)
    print(f"Saved multi-baseline statistical tests ({len(stat_df)} rows) to {out_path}", flush=True)
    return stat_df


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run multi-family baseline experiments (xgb, rf, mlp) and RQ1/RQ2 summaries."
    )
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--models", nargs="+", default=list(RUNNABLE_BASELINE_FAMILIES))
    parser.add_argument("--configs", nargs="+", default=["E1_S0_random_5x5", "E1"])
    parser.add_argument("--n-trials", type=int, default=30)
    parser.add_argument("--n-inner-splits", type=int, default=3)
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--model-jobs", type=int, default=3)
    parser.add_argument("--skip-existing", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()

    repo_root = args.repo_root.resolve()
    results_dir = repo_root / "results"
    baselines_dir = results_dir / "baselines"
    baselines_dir.mkdir(parents=True, exist_ok=True)

    if not args.summary_only:
        for model_family in args.models:
            for config_name in args.configs:
                run_or_load_baseline_config(
                    repo_root,
                    baselines_dir,
                    model_family=model_family,
                    config_name=config_name,
                    n_trials=args.n_trials,
                    n_inner_splits=args.n_inner_splits,
                    max_workers=args.max_workers,
                    model_jobs=args.model_jobs,
                    skip_existing=bool(args.skip_existing),
                )

    p2_ready = _all_phase2_baseline_csvs_present(baselines_dir)
    p3_ready = _all_phase3_baseline_csvs_present(baselines_dir)

    if args.summary_only and not p2_ready and not p3_ready:
        raise FileNotFoundError(
            f"No complete Phase 2 or Phase 3 baseline fold CSV sets found in {baselines_dir}."
        )

    if p2_ready:
        build_rq1_leakage_summary(repo_root, results_dir)
    if p3_ready:
        build_multi_baseline_comparison(repo_root, results_dir)
        build_multi_baseline_stat_tests(repo_root, results_dir)


if __name__ == "__main__":
    main()
