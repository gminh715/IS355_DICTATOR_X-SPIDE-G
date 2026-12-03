"""Multi-family baseline model registry and leakage-free preprocessing for X-SPIDE-G.

Supports four distinct tabular model families under identical 30-trial Optuna TPE
tuning budgets inside nested cross-validation:
- ``lgbm``: Leaf-wise GBDT (LightGBM, primary pre-registered model)
- ``xgb``: Depth-wise regularized GBDT (XGBoost ``tree_method="hist"``)
- ``rf``: Parallel bagging ensemble (scikit-learn ``RandomForestClassifier``)
- ``mlp``: Smooth non-tree neural baseline (``ClippedYeoJohnsonScaler`` +
  ``ImbalanceAwareMLPClassifier``)
"""

from __future__ import annotations

import warnings
from typing import Any, Sequence

import lightgbm as lgb
import numpy as np
import optuna
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PowerTransformer
from sklearn.utils.class_weight import compute_sample_weight

SUPPORTED_MODEL_FAMILIES: tuple[str, ...] = ("lgbm", "xgb", "rf", "mlp")

MLP_ARCHITECTURES: dict[str, tuple[int, ...]] = {
    "128_64": (128, 64),
    "256_128": (256, 128),
    "128_64_32": (128, 64, 32),
    "64_32": (64, 32),
}


def normalize_model_family(model_family: str) -> str:
    """Validate and normalize a model family identifier."""
    norm = str(model_family).strip().lower()
    if norm not in SUPPORTED_MODEL_FAMILIES:
        raise ValueError(
            f"Unsupported model_family={model_family!r}. "
            f"Expected one of {SUPPORTED_MODEL_FAMILIES}."
        )
    return norm


def is_xgboost_available() -> bool:
    """Return True iff the native xgboost runtime can be imported without error."""
    try:
        import xgboost  # noqa: F401
    except Exception:
        return False
    return True


def _import_xgboost() -> Any:
    """Import xgboost lazily with a clear diagnostic if DLL loading is blocked."""
    try:
        import xgboost as xgb
    except Exception as exc:
        raise RuntimeError(
            "Failed to import xgboost. Ensure xgboost is installed and allowed by "
            "the host OS Application Control policy."
        ) from exc
    return xgb


class ClippedYeoJohnsonScaler(BaseEstimator, TransformerMixin):
    """Leakage-free Yeo-Johnson power transform + standardization with output clipping.

    Designed for heavy-tailed Ethereum account features (e.g., ``balance``, ``tx_in``,
    ``tx_out``, ``lifetime``). Fits strictly on each training slice and clips
    transformed values to ``[-clip_value, clip_value]`` to prevent exploding gradients
    or numerical overflow on unseen validation/test outliers.
    """

    def __init__(self, clip_value: float = 10.0, standardize: bool = True) -> None:
        self.clip_value = clip_value
        self.standardize = standardize

    def fit(self, X: Any, y: Any = None) -> ClippedYeoJohnsonScaler:
        """Fit ``PowerTransformer(method='yeo-johnson')`` strictly on ``X``."""
        if isinstance(X, pd.DataFrame):
            self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim != 2:
            raise ValueError(f"Expected 2D input array, got shape {X_arr.shape}.")
        X_clean = np.nan_to_num(X_arr, nan=0.0, posinf=0.0, neginf=0.0)
        self.n_features_in_ = int(X_clean.shape[1])

        self.transformer_ = PowerTransformer(
            method="yeo-johnson",
            standardize=bool(self.standardize),
            copy=True,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.transformer_.fit(X_clean)
        return self

    def transform(self, X: Any) -> np.ndarray:
        """Transform and clip ``X`` using statistics learned strictly in ``fit``."""
        if not hasattr(self, "transformer_"):
            raise RuntimeError("ClippedYeoJohnsonScaler must be fitted before transform.")
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim != 2:
            raise ValueError(f"Expected 2D input array, got shape {X_arr.shape}.")
        X_clean = np.nan_to_num(X_arr, nan=0.0, posinf=0.0, neginf=0.0)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            Xt = self.transformer_.transform(X_clean)

        bound = float(self.clip_value)
        Xt = np.nan_to_num(Xt, nan=0.0, posinf=bound, neginf=-bound)
        return np.clip(Xt, -bound, bound).astype(np.float64, copy=False)

    def get_feature_names_out(self, input_features: Any = None) -> np.ndarray:
        """Return output feature names for scikit-learn pipeline introspection."""
        if input_features is not None:
            return np.asarray(input_features, dtype=object)
        if hasattr(self, "feature_names_in_"):
            return self.feature_names_in_.copy()
        if hasattr(self, "n_features_in_"):
            return np.asarray([f"x{i}" for i in range(self.n_features_in_)], dtype=object)
        raise RuntimeError("ClippedYeoJohnsonScaler must be fitted first.")


class ImbalanceAwareMLPClassifier(BaseEstimator, ClassifierMixin):
    """Regularized tabular MLP supporting class-imbalance reweighting via ``sample_weight``."""

    def __init__(
        self,
        hidden_layer_sizes: tuple[int, ...] = (128, 64),
        activation: str = "relu",
        alpha: float = 1e-4,
        learning_rate_init: float = 1e-3,
        batch_size: int = 128,
        imbalance_mode: str = "none",
        pos_weight: float = 1.0,
        early_stopping: bool = True,
        validation_fraction: float = 0.12,
        n_iter_no_change: int = 12,
        max_iter: int = 200,
        random_state: int | None = None,
    ) -> None:
        self.hidden_layer_sizes = hidden_layer_sizes
        self.activation = activation
        self.alpha = alpha
        self.learning_rate_init = learning_rate_init
        self.batch_size = batch_size
        self.imbalance_mode = imbalance_mode
        self.pos_weight = pos_weight
        self.early_stopping = early_stopping
        self.validation_fraction = validation_fraction
        self.n_iter_no_change = n_iter_no_change
        self.max_iter = max_iter
        self.random_state = random_state

    def _compute_sample_weight(self, y_arr: np.ndarray) -> np.ndarray | None:
        mode = str(self.imbalance_mode)
        if mode == "none":
            return None
        if mode == "balanced":
            return np.asarray(
                compute_sample_weight(class_weight="balanced", y=y_arr),
                dtype=np.float64,
            )
        if mode == "pos_weight":
            return np.where(y_arr == 1, float(self.pos_weight), 1.0).astype(np.float64)
        raise ValueError(
            f"Unsupported imbalance_mode={self.imbalance_mode!r}. "
            "Expected one of ('none', 'balanced', 'pos_weight')."
        )

    def fit(self, X: Any, y: Any) -> ImbalanceAwareMLPClassifier:
        """Fit the underlying ``MLPClassifier`` with optional imbalance weighting."""
        X_arr = np.asarray(X, dtype=np.float64)
        y_arr = np.asarray(y, dtype=int).ravel()
        sample_weight = self._compute_sample_weight(y_arr)

        # Guard early_stopping stratified validation split on tiny synthetic slices.
        use_early_stopping = bool(self.early_stopping)
        if use_early_stopping:
            _, counts = np.unique(y_arr, return_counts=True)
            val_n = int(len(y_arr) * float(self.validation_fraction))
            if val_n < 2 or len(counts) < 2 or int(counts.min()) < 3:
                use_early_stopping = False

        eff_batch_size = min(int(self.batch_size), max(1, len(y_arr)))
        self.estimator_ = MLPClassifier(
            hidden_layer_sizes=tuple(int(h) for h in self.hidden_layer_sizes),
            activation=str(self.activation),
            solver="adam",
            alpha=float(self.alpha),
            batch_size=eff_batch_size,
            learning_rate_init=float(self.learning_rate_init),
            max_iter=int(self.max_iter),
            early_stopping=use_early_stopping,
            validation_fraction=float(self.validation_fraction),
            n_iter_no_change=int(self.n_iter_no_change),
            random_state=self.random_state,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if sample_weight is not None:
                self.estimator_.fit(X_arr, y_arr, sample_weight=sample_weight)
            else:
                self.estimator_.fit(X_arr, y_arr)

        self.classes_ = self.estimator_.classes_.copy()
        self.n_features_in_ = int(self.estimator_.n_features_in_)
        self.n_iter_ = int(self.estimator_.n_iter_)
        return self

    def predict_proba(self, X: Any) -> np.ndarray:
        """Predict class probabilities for ``X``."""
        if not hasattr(self, "estimator_"):
            raise RuntimeError("ImbalanceAwareMLPClassifier must be fitted before predict_proba.")
        return self.estimator_.predict_proba(np.asarray(X, dtype=np.float64))

    def predict(self, X: Any) -> np.ndarray:
        """Predict class labels for ``X``."""
        if not hasattr(self, "estimator_"):
            raise RuntimeError("ImbalanceAwareMLPClassifier must be fitted before predict.")
        return self.estimator_.predict(np.asarray(X, dtype=np.float64))


def suggest_lgbm_params(trial: optuna.Trial) -> dict[str, Any]:
    """Sample LightGBM hyperparameters inside the pre-registered Phase 2/4 space."""
    imbalance_mode = trial.suggest_categorical(
        "imbalance_mode", ["none", "is_unbalance", "scale_pos_weight"]
    )
    params: dict[str, Any] = {
        "num_leaves": trial.suggest_int("num_leaves", 15, 127),
        "max_depth": trial.suggest_int("max_depth", 4, 20),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
        "n_estimators": trial.suggest_int("n_estimators", 80, 350, step=10),
        "min_child_samples": trial.suggest_int("min_child_samples", 10, 80),
        "subsample": trial.suggest_float("subsample", 0.6, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.4, 1.0),
        "reg_alpha": trial.suggest_float("reg_alpha", 1e-4, 5.0, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-4, 10.0, log=True),
        "imbalance_mode": imbalance_mode,
    }
    if imbalance_mode == "scale_pos_weight":
        params["scale_pos_weight"] = trial.suggest_float("scale_pos_weight", 1.5, 9.0)
    return params


def build_lgbm_classifier(
    params: dict[str, Any],
    *,
    random_state: int,
    n_jobs: int = 3,
) -> lgb.LGBMClassifier:
    """Instantiate LGBMClassifier from sampled hyperparameter dict."""
    subsample = float(params["subsample"])
    imbalance_mode = params.get("imbalance_mode", "none")

    kwargs: dict[str, Any] = {
        "boosting_type": "gbdt",
        "objective": "binary",
        "num_leaves": int(params["num_leaves"]),
        "max_depth": int(params["max_depth"]),
        "learning_rate": float(params["learning_rate"]),
        "n_estimators": int(params["n_estimators"]),
        "min_child_samples": int(params["min_child_samples"]),
        "subsample": subsample,
        "subsample_freq": 1 if subsample < 1.0 else 0,
        "colsample_bytree": float(params["colsample_bytree"]),
        "reg_alpha": float(params["reg_alpha"]),
        "reg_lambda": float(params["reg_lambda"]),
        "random_state": int(random_state),
        "n_jobs": int(n_jobs),
        "importance_type": "split",
        "verbose": -1,
    }
    if imbalance_mode == "is_unbalance":
        kwargs["is_unbalance"] = True
    elif imbalance_mode == "scale_pos_weight":
        kwargs["scale_pos_weight"] = float(params["scale_pos_weight"])
    return lgb.LGBMClassifier(**kwargs)


def suggest_xgb_params(trial: optuna.Trial) -> dict[str, Any]:
    """Sample depth-wise XGBoost hyperparameters with 30-trial Optuna parity."""
    imbalance_mode = trial.suggest_categorical("imbalance_mode", ["none", "scale_pos_weight"])
    params: dict[str, Any] = {
        "max_depth": trial.suggest_int("max_depth", 3, 12),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
        "n_estimators": trial.suggest_int("n_estimators", 80, 350, step=10),
        "min_child_weight": trial.suggest_float("min_child_weight", 1.0, 20.0, log=True),
        "subsample": trial.suggest_float("subsample", 0.6, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.4, 1.0),
        "gamma": trial.suggest_float("gamma", 1e-4, 5.0, log=True),
        "reg_alpha": trial.suggest_float("reg_alpha", 1e-4, 5.0, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-4, 10.0, log=True),
        "imbalance_mode": imbalance_mode,
    }
    if imbalance_mode == "scale_pos_weight":
        params["scale_pos_weight"] = trial.suggest_float("scale_pos_weight", 1.5, 9.0)
    return params


def build_xgb_classifier(
    params: dict[str, Any],
    *,
    random_state: int,
    n_jobs: int = 3,
) -> Any:
    """Instantiate depth-wise ``XGBClassifier(tree_method='hist')`` from sampled params."""
    xgb = _import_xgboost()
    imbalance_mode = params.get("imbalance_mode", "none")

    kwargs: dict[str, Any] = {
        "tree_method": "hist",
        "grow_policy": "depthwise",
        "objective": "binary:logistic",
        "eval_metric": "logloss",
        "max_depth": int(params["max_depth"]),
        "learning_rate": float(params["learning_rate"]),
        "n_estimators": int(params["n_estimators"]),
        "min_child_weight": float(params["min_child_weight"]),
        "subsample": float(params["subsample"]),
        "colsample_bytree": float(params["colsample_bytree"]),
        "gamma": float(params["gamma"]),
        "reg_alpha": float(params["reg_alpha"]),
        "reg_lambda": float(params["reg_lambda"]),
        "random_state": int(random_state),
        "n_jobs": int(n_jobs),
        "verbosity": 0,
    }
    if imbalance_mode == "scale_pos_weight":
        kwargs["scale_pos_weight"] = float(params["scale_pos_weight"])
    return xgb.XGBClassifier(**kwargs)


def suggest_rf_params(trial: optuna.Trial) -> dict[str, Any]:
    """Sample Random Forest hyperparameters with 30-trial Optuna parity."""
    imbalance_mode = trial.suggest_categorical(
        "imbalance_mode", ["none", "balanced", "balanced_subsample"]
    )
    use_max_depth = trial.suggest_categorical("use_max_depth", [True, False])
    max_features_mode = trial.suggest_categorical(
        "max_features_mode", ["sqrt", "log2", "fraction"]
    )

    params: dict[str, Any] = {
        "n_estimators": trial.suggest_int("n_estimators", 100, 500, step=25),
        "use_max_depth": use_max_depth,
        "min_samples_split": trial.suggest_int("min_samples_split", 2, 30),
        "min_samples_leaf": trial.suggest_int("min_samples_leaf", 1, 20),
        "max_features_mode": max_features_mode,
        "max_samples": trial.suggest_float("max_samples", 0.6, 1.0),
        "criterion": trial.suggest_categorical("criterion", ["gini", "log_loss"]),
        "imbalance_mode": imbalance_mode,
    }
    if use_max_depth:
        params["max_depth"] = trial.suggest_int("max_depth", 6, 32)
    if max_features_mode == "fraction":
        params["max_features_fraction"] = trial.suggest_float("max_features_fraction", 0.15, 0.55)
    return params


def build_rf_classifier(
    params: dict[str, Any],
    *,
    random_state: int,
    n_jobs: int = 3,
) -> RandomForestClassifier:
    """Instantiate ``RandomForestClassifier`` from sampled hyperparameter dict."""
    use_max_depth = bool(params.get("use_max_depth", params.get("max_depth") is not None))
    max_depth = int(params["max_depth"]) if use_max_depth and params.get("max_depth") is not None else None

    if "max_features_mode" in params:
        mf_mode = str(params["max_features_mode"])
        max_features: str | float = (
            float(params["max_features_fraction"]) if mf_mode == "fraction" else mf_mode
        )
    else:
        max_features = params.get("max_features", "sqrt")

    imbalance_mode = str(params.get("imbalance_mode", "none"))
    if imbalance_mode == "none":
        class_weight: str | None = None
    elif imbalance_mode in ("balanced", "balanced_subsample"):
        class_weight = imbalance_mode
    else:
        raise ValueError(f"Unsupported RF imbalance_mode={imbalance_mode!r}.")

    return RandomForestClassifier(
        n_estimators=int(params["n_estimators"]),
        max_depth=max_depth,
        min_samples_split=int(params["min_samples_split"]),
        min_samples_leaf=int(params["min_samples_leaf"]),
        max_features=max_features,
        bootstrap=True,
        max_samples=float(params["max_samples"]),
        criterion=str(params["criterion"]),
        class_weight=class_weight,
        random_state=int(random_state),
        n_jobs=int(n_jobs),
    )


def suggest_mlp_params(trial: optuna.Trial) -> dict[str, Any]:
    """Sample regularized tabular MLP hyperparameters with 30-trial Optuna parity."""
    imbalance_mode = trial.suggest_categorical("imbalance_mode", ["none", "balanced", "pos_weight"])
    params: dict[str, Any] = {
        "arch": trial.suggest_categorical("arch", list(MLP_ARCHITECTURES.keys())),
        "activation": trial.suggest_categorical("activation", ["relu", "tanh"]),
        "alpha": trial.suggest_float("alpha", 1e-5, 1e-1, log=True),
        "learning_rate_init": trial.suggest_float("learning_rate_init", 3e-4, 1e-2, log=True),
        "batch_size": trial.suggest_categorical("batch_size", [64, 128, 256]),
        "imbalance_mode": imbalance_mode,
    }
    if imbalance_mode == "pos_weight":
        params["pos_weight"] = trial.suggest_float("pos_weight", 1.5, 9.0)
    return params


def build_mlp_classifier(
    params: dict[str, Any],
    *,
    random_state: int,
    n_jobs: int = 3,
) -> ImbalanceAwareMLPClassifier:
    """Instantiate ``ImbalanceAwareMLPClassifier`` from sampled hyperparameter dict."""
    del n_jobs  # MLPClassifier uses underlying BLAS threading.
    arch_val = params["arch"]
    if isinstance(arch_val, str):
        if arch_val not in MLP_ARCHITECTURES:
            raise ValueError(f"Unknown MLP architecture key: {arch_val!r}")
        hidden_layer_sizes = MLP_ARCHITECTURES[arch_val]
    else:
        hidden_layer_sizes = tuple(int(h) for h in arch_val)

    imbalance_mode = str(params.get("imbalance_mode", "none"))
    pos_weight = float(params["pos_weight"]) if imbalance_mode == "pos_weight" else 1.0

    return ImbalanceAwareMLPClassifier(
        hidden_layer_sizes=hidden_layer_sizes,
        activation=str(params["activation"]),
        alpha=float(params["alpha"]),
        learning_rate_init=float(params["learning_rate_init"]),
        batch_size=int(params["batch_size"]),
        imbalance_mode=imbalance_mode,
        pos_weight=pos_weight,
        early_stopping=True,
        validation_fraction=0.12,
        n_iter_no_change=12,
        max_iter=200,
        random_state=int(random_state),
    )


def suggest_params_for_family(model_family: str, trial: optuna.Trial) -> dict[str, Any]:
    """Dispatch Optuna hyperparameter sampling for ``model_family``."""
    family = normalize_model_family(model_family)
    if family == "lgbm":
        return suggest_lgbm_params(trial)
    if family == "xgb":
        return suggest_xgb_params(trial)
    if family == "rf":
        return suggest_rf_params(trial)
    if family == "mlp":
        return suggest_mlp_params(trial)
    raise AssertionError(f"Unhandled model family: {family}")


def build_classifier_for_family(
    model_family: str,
    params: dict[str, Any],
    *,
    random_state: int,
    n_jobs: int = 3,
) -> BaseEstimator:
    """Instantiate a classifier for ``model_family`` from sampled hyperparameters."""
    family = normalize_model_family(model_family)
    if family == "lgbm":
        return build_lgbm_classifier(params, random_state=random_state, n_jobs=n_jobs)
    if family == "xgb":
        return build_xgb_classifier(params, random_state=random_state, n_jobs=n_jobs)
    if family == "rf":
        return build_rf_classifier(params, random_state=random_state, n_jobs=n_jobs)
    if family == "mlp":
        return build_mlp_classifier(params, random_state=random_state, n_jobs=n_jobs)
    raise AssertionError(f"Unhandled model family: {family}")


def get_default_pre_steps(model_family: str) -> tuple[tuple[str, Any], ...]:
    """Return mandatory leakage-free preprocessing steps required by ``model_family``."""
    family = normalize_model_family(model_family)
    if family == "mlp":
        return (("scale_yj", ClippedYeoJohnsonScaler(clip_value=10.0, standardize=True)),)
    return ()


def merge_pre_steps(
    model_family: str,
    pipeline_pre_steps: Sequence[tuple[str, Any]] | None,
) -> tuple[tuple[str, Any], ...] | None:
    """Combine caller-supplied ``pipeline_pre_steps`` with model-specific pre-steps.

    For ``mlp``, appends ``ClippedYeoJohnsonScaler`` after any feature assembly step
    (such as ``TabularBigramAssembler``) unless already present, enabling
    ``tuning.py``'s ``inner_transformed`` cache to fit Yeo-Johnson strictly once per
    inner fold (3 times per outer fold instead of 90).
    """
    steps: list[tuple[str, Any]] = list(pipeline_pre_steps) if pipeline_pre_steps else []
    existing_names = {name for name, _ in steps}
    has_yj = any(isinstance(est, ClippedYeoJohnsonScaler) for _, est in steps)

    for step_name, est in get_default_pre_steps(model_family):
        if step_name in existing_names or (isinstance(est, ClippedYeoJohnsonScaler) and has_yj):
            continue
        steps.append((step_name, est))
        existing_names.add(step_name)

    return tuple(steps) if steps else None


def get_pipeline_selected_feature_count(pipe: Pipeline, *, use_rfe: bool = False) -> int:
    """Read the effective input feature dimension entering the final classifier."""
    if use_rfe and "rfe" in pipe.named_steps:
        return int(pipe.named_steps["rfe"].support_.sum())

    clf = pipe.named_steps["clf"]
    if hasattr(clf, "n_features_in_"):
        return int(clf.n_features_in_)

    # Fallback: inspect upstream preprocessing step if clf did not expose n_features_in_.
    for _, step in reversed(pipe.steps[:-1]):
        if hasattr(step, "feature_names_out_"):
            return int(len(step.feature_names_out_))
        if hasattr(step, "n_features_in_"):
            return int(step.n_features_in_)
    raise AttributeError(f"Could not determine selected feature count from pipeline: {pipe}")
