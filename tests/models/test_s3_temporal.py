"""Verification tests for Phase 2 S3 temporal holdout split and predictions."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.models.metrics import evaluate_predictions

REPO_ROOT = Path(__file__).resolve().parents[2]
SPLITS_DIR = REPO_ROOT / "splits"
RESULTS_DIR = REPO_ROOT / "results"


def test_s3_temporal_holdout_split_strictly_ordered() -> None:
    sp = SPLITS_DIR / "S_code_temporal_holdout.json"
    assert sp.exists(), f"Missing {sp}"
    payload = json.loads(sp.read_text(encoding="utf-8"))

    assert payload["train_block_max"] < payload["cutoff_block"] <= payload["test_block_min"]
    tr_ids = set(payload["train_sample_ids"])
    te_ids = set(payload["test_sample_ids"])
    assert tr_ids.isdisjoint(te_ids)
    assert len(tr_ids) == payload["n_train"]
    assert len(te_ids) == payload["n_test"]
    assert payload["test_pos"] > 0
    assert payload["coverage_rows"] >= 0.95 * payload["total_rows"]


def test_s3_temporal_holdout_results_and_predictions_consistent() -> None:
    res_p = RESULTS_DIR / "S3_temporal_holdout.csv"
    pred_p = RESULTS_DIR / "S3_predictions.csv"
    assert res_p.exists(), f"Missing {res_p}"
    assert pred_p.exists(), f"Missing {pred_p}"

    res_df = pd.read_csv(res_p)
    pred_df = pd.read_csv(pred_p)

    full_rows = res_df[res_df["evaluation_subset"] == "temporal_full"].copy()
    assert set(full_rows["experiment"]) == {"E1_S3_temporal", "E4c_S3_temporal", "E4b_S3_temporal"}

    required_cols = {
        "PR-AUC",
        "PR_AUC_ci95_low",
        "PR_AUC_ci95_high",
        "F1",
        "F1_ci95_low",
        "F1_ci95_high",
        "R",
        "ROC-AUC",
        "Recall@P>=0.9",
        "n_train",
        "n_test",
        "test_pos_rate",
        "best_params_json",
    }
    assert required_cols.issubset(res_df.columns)

    for _, row in res_df.iterrows():
        for pt_col, lo_col, hi_col in (
            ("PR-AUC", "PR_AUC_ci95_low", "PR_AUC_ci95_high"),
            ("F1", "F1_ci95_low", "F1_ci95_high"),
            ("P", "P_ci95_low", "P_ci95_high"),
            ("R", "R_ci95_low", "R_ci95_high"),
            ("ROC-AUC", "ROC_AUC_ci95_low", "ROC_AUC_ci95_high"),
            ("Recall@P>=0.9", "Recall_P90_ci95_low", "Recall_P90_ci95_high"),
            ("Accuracy", "Accuracy_ci95_low", "Accuracy_ci95_high"),
        ):
            assert row[lo_col] <= row[pt_col] + 1e-12
            assert row[pt_col] <= row[hi_col] + 1e-12

    y_true = pred_df["label"].to_numpy(dtype=int)
    for _, row in full_rows.iterrows():
        assert len(pred_df) == int(row["n_test"])
        cfg = str(row["base_config"])
        y_proba = pred_df[f"{cfg}_y_proba"].to_numpy(dtype=float)
        tau = float(row["threshold"])
        pt = evaluate_predictions(y_true, y_proba, tau)
        assert abs(pt["pr_auc"] - float(row["PR-AUC"])) < 1e-9
        assert abs(pt["f1"] - float(row["F1"])) < 1e-9
        assert abs(pt["roc_auc"] - float(row["ROC-AUC"])) < 1e-9
