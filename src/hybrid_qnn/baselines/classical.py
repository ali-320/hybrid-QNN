"""Tuned Classical Control Suite & Dual-View Benchmark Runner (Stage 5).

Implements Section 5 of `docs/PREREGISTRATION_AND_PROTOCOL.md`:
  - `logistic_regression`: L2-tuned linear sanity control (Bowles 2024; Sheoran 2025)
  - `random_forest`: Validation-tuned ensemble decision forest
  - `xgboost`: Validation-tuned gradient boosted trees (falls back cleanly to
    `HistGradientBoostingClassifier` only when `xgboost` is absent)
  - Evaluated on BOTH `reduced_quantum_matched` (`d` features) AND
    `full_ecfp4_descriptors` (`2048 + descriptors`) to isolate classical
    dimensionality-compression loss from quantum classifier performance.
"""

from __future__ import annotations

from typing import Any
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from hybrid_qnn.evaluation import (
    compute_metrics_with_bootstrap_ci,
    decompose_compression_and_quantum_effects,
    stratified_train_fraction_indices,
)


def _safe_val_auroc(y_val: np.ndarray, prob_val: np.ndarray) -> float:
    if len(np.unique(y_val)) < 2:
        return 0.5
    return float(roc_auc_score(y_val, prob_val))


def train_and_tune_classical_model(
    model_name: str,
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    seed: int = 42,
    class_weights: dict[int, float] | None = None,
) -> tuple[Any, dict[str, Any]]:
    """Train and select hyperparameters strictly on `(X_train, y_train)` -> `(X_val, y_val)`."""
    best_model = None
    best_val = -1.0
    best_meta: dict[str, Any] = {}

    if model_name == "logistic_regression":
        for c_val in (0.01, 0.1, 1.0, 10.0):
            clf = LogisticRegression(
                C=c_val,
                max_iter=1000,
                class_weight=class_weights,
                random_state=seed,
            )
            clf.fit(X_train, y_train)
            prob_val = clf.predict_proba(X_val)[:, 1]
            score = _safe_val_auroc(y_val, prob_val)
            if score > best_val:
                best_val = score
                best_model = clf
                n_params = int(clf.coef_.size + clf.intercept_.size)
                best_meta = {
                    "model_name": "logistic_regression",
                    "backend": "scikit-learn",
                    "best_params": {"C": c_val},
                    "n_parameters": n_params,
                    "val_auroc": round(score, 4),
                }

    elif model_name == "random_forest":
        for max_depth in (4, 8, None):
            clf = RandomForestClassifier(
                n_estimators=200,
                max_depth=max_depth,
                class_weight=class_weights,
                random_state=seed,
            )
            clf.fit(X_train, y_train)
            prob_val = clf.predict_proba(X_val)[:, 1]
            score = _safe_val_auroc(y_val, prob_val)
            if score > best_val:
                best_val = score
                best_model = clf
                total_nodes = int(sum(est.tree_.node_count for est in clf.estimators_))
                best_meta = {
                    "model_name": "random_forest",
                    "backend": "scikit-learn",
                    "best_params": {"n_estimators": 200, "max_depth": max_depth},
                    "n_parameters": total_nodes,
                    "val_auroc": round(score, 4),
                }

    elif model_name == "xgboost":
        pos_weight = 1.0
        if class_weights is not None and 0 in class_weights and 1 in class_weights:
            pos_weight = float(class_weights[1] / max(class_weights[0], 1e-12))

        try:
            from xgboost import XGBClassifier

            for depth, lr in ((3, 0.05), (5, 0.1)):
                clf = XGBClassifier(
                    n_estimators=150,
                    max_depth=depth,
                    learning_rate=lr,
                    subsample=0.9,
                    colsample_bytree=0.9,
                    scale_pos_weight=pos_weight,
                    random_state=seed,
                    eval_metric="logloss",
                    verbosity=0,
                )
                clf.fit(X_train, y_train)
                prob_val = clf.predict_proba(X_val)[:, 1]
                score = _safe_val_auroc(y_val, prob_val)
                if score > best_val:
                    best_val = score
                    best_model = clf
                    best_meta = {
                        "model_name": "xgboost",
                        "backend": "xgboost",
                        "best_params": {"n_estimators": 150, "max_depth": depth, "learning_rate": lr},
                        "n_parameters": int(150 * (2**depth)),
                        "val_auroc": round(score, 4),
                    }
        except ImportError:
            sample_w = None
            if class_weights is not None:
                sample_w = np.array([class_weights[int(lbl)] for lbl in y_train], dtype=np.float64)
            for depth, lr in ((3, 0.05), (5, 0.1)):
                clf = GradientBoostingClassifier(
                    n_estimators=100,
                    max_depth=depth,
                    learning_rate=lr,
                    subsample=0.9,
                    random_state=seed,
                )
                clf.fit(X_train, y_train, sample_weight=sample_w)
                prob_val = clf.predict_proba(X_val)[:, 1]
                score = _safe_val_auroc(y_val, prob_val)
                if score > best_val:
                    best_val = score
                    best_model = clf
                    best_meta = {
                        "model_name": "xgboost",
                        "backend": "sklearn_gbdt_fallback",
                        "best_params": {"n_estimators": 100, "max_depth": depth, "learning_rate": lr},
                        "n_parameters": int(100 * (2**depth)),
                        "val_auroc": round(score, 4),
                    }
    else:
        raise ValueError(f"Unsupported classical model '{model_name}'.")

    assert best_model is not None
    return best_model, best_meta


def run_classical_control_suite(
    feature_views: dict[str, Any],
    models: tuple[str, ...] = ("logistic_regression", "random_forest", "xgboost"),
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> dict[str, Any]:
    """Run all classical baselines on BOTH full and `d`-dim quantum-matched views."""
    y_train = feature_views["y_train"]
    y_val = feature_views["y_val"]
    y_test = feature_views["y_test"]
    cw = feature_views.get("class_weights")
    n_qubits = int(feature_views["selector_metadata"]["n_qubits"])

    view_specs = {
        "full_ecfp4_descriptors": (
            feature_views["X_train_full"],
            feature_views["X_val_full"],
            feature_views["X_test_full"],
        ),
        f"reduced_d{n_qubits}": (
            feature_views["X_train"],
            feature_views["X_val"],
            feature_views["X_test"],
        ),
    }

    results_by_model: dict[str, dict[str, Any]] = {}
    compression_audit: dict[str, Any] = {}

    for m_name in models:
        results_by_model[m_name] = {}
        for view_key, (X_tr, X_va, X_te) in view_specs.items():
            clf, meta = train_and_tune_classical_model(
                m_name, X_tr, y_train, X_va, y_val, seed=seed, class_weights=cw
            )
            prob_test = clf.predict_proba(X_te)[:, 1]
            pred_test = (prob_test >= 0.5).astype(np.int64)
            ci_metrics = compute_metrics_with_bootstrap_ci(
                y_test, prob_test, n_resamples=n_bootstrap, seed=seed
            )
            results_by_model[m_name][view_key] = {
                **meta,
                "feature_view": view_key,
                "n_features": int(X_tr.shape[1]),
                "test_metrics": ci_metrics,
                "y_prob_test": prob_test.tolist(),
                "y_pred_test": pred_test.tolist(),
            }

        full_auc = results_by_model[m_name]["full_ecfp4_descriptors"]["test_metrics"]["auroc"]["value"]
        red_auc = results_by_model[m_name][f"reduced_d{n_qubits}"]["test_metrics"]["auroc"]["value"]
        compression_audit[m_name] = decompose_compression_and_quantum_effects(full_auc, red_auc)

    return {
        "n_qubits_matched": n_qubits,
        "seed": seed,
        "models": results_by_model,
        "compression_loss_audit": compression_audit,
    }


def run_classical_train_fraction_curves(
    feature_views: dict[str, Any],
    fractions: tuple[float, ...] = (0.10, 0.25, 0.50, 1.00),
    models: tuple[str, ...] = ("logistic_regression", "xgboost"),
    seed: int = 42,
) -> dict[str, list[dict[str, Any]]]:
    """Evaluate sample-efficiency curves (Objective O3) on the quantum-matched `d` features."""
    X_train = feature_views["X_train"]
    y_train = feature_views["y_train"]
    X_val = feature_views["X_val"]
    y_val = feature_views["y_val"]
    X_test = feature_views["X_test"]
    y_test = feature_views["y_test"]

    curves: dict[str, list[dict[str, Any]]] = {m: [] for m in models}
    for frac in fractions:
        sub_idx = stratified_train_fraction_indices(y_train, frac, seed=seed)
        if len(np.unique(y_train[sub_idx])) < 2:
            continue
        for m_name in models:
            clf, _ = train_and_tune_classical_model(
                m_name, X_train[sub_idx], y_train[sub_idx], X_val, y_val, seed=seed
            )
            prob_test = clf.predict_proba(X_test)[:, 1]
            ci = compute_metrics_with_bootstrap_ci(y_test, prob_test, n_resamples=200, seed=seed)
            curves[m_name].append(
                {
                    "train_fraction": float(frac),
                    "n_train_samples": int(len(sub_idx)),
                    "auroc": ci["auroc"]["value"],
                    "auroc_ci_low": ci["auroc"]["ci_low"],
                    "auroc_ci_high": ci["auroc"]["ci_high"],
                    "f1": ci["f1"]["value"],
                }
            )
    return curves
