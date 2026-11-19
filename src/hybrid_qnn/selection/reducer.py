"""Train-only feature selection & quantum-safe input scaling (Stage 3).

Strict Anti-Leakage Invariant:
  `StandardScaler`, `MinMaxScaler([0, pi])`, `PCA`, and importance rankings
  are fit EXCLUSIVELY on `train` split indices and applied to `val` and `test`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any
import numpy as np
from sklearn.decomposition import PCA
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.preprocessing import MinMaxScaler, StandardScaler


def l2_normalize_rows(X: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """Normalize each row vector to unit L2 norm (`||x||_2 = 1`) for AmplitudeEncoding.

    If a sample vector has near-zero norm (`< eps`), maps deterministically to the
    uniform state `[1/sqrt(d), ...]` so quantum state preparation never divides by zero.
    """
    arr = np.asarray(X, dtype=np.float64)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    zero_mask = (norms.squeeze(-1) < eps)
    safe_norms = np.where(norms < eps, 1.0, norms)
    normalized = arr / safe_norms
    if np.any(zero_mask):
        normalized[zero_mask] = 1.0 / math.sqrt(arr.shape[1])
    return normalized


def compute_class_weights(y_train: np.ndarray, minority_threshold: float = 0.10) -> dict[int, float] | None:
    """Compute balanced class weights when minority class < threshold (no SMOTE)."""
    y = np.asarray(y_train, dtype=np.int64)
    pos_rate = float(np.mean(y == 1))
    minority_rate = min(pos_rate, 1.0 - pos_rate)
    if minority_rate >= minority_threshold or minority_rate == 0.0:
        return None
    n = len(y)
    n_pos = int(np.sum(y == 1))
    n_neg = n - n_pos
    return {0: n / (2.0 * n_neg), 1: n / (2.0 * n_pos)}


def build_split_feature_views(
    feature_bundle: dict[str, Any],
    split_manifest: dict[str, Any],
    n_qubits: int = 8,
    method: str = "descriptors_plus_pca",
    seed: int = 42,
    output_npz_path: Path | None = None,
) -> dict[str, Any]:
    """Construct leakage-free full and reduced `d`-dimensional feature sets.

    Supported `method` values:
      - `"pca"`: PCA over standardized [ECFP4 || descriptors].
      - `"descriptors_top_k"`: Top `d` standardized physicochemical descriptors + bits.
      - `"xgboost_importance"`: Tree-based importance ranking fit on `train` only.
      - `"descriptors_plus_pca"`: Combines dense continuous physicochemical descriptors
        with top orthogonal ECFP4 principal components—preserving global binding physics
        and avoiding Dorsey et al. (2024)'s sparse fingerprint compression collapse.
    """
    if not (2 <= n_qubits <= 30):
        raise ValueError(f"n_qubits must lie in [2, 30] (NISQ ceiling), got {n_qubits}")

    mol_ids = [str(m) for m in feature_bundle["molecule_ids"]]
    id_to_idx = {m: i for i, m in enumerate(mol_ids)}

    idx_splits: dict[str, np.ndarray] = {}
    for s_name in ("train", "val", "test"):
        idx_splits[s_name] = np.array([id_to_idx[m] for m in split_manifest["molecule_ids"][s_name]], dtype=np.int64)

    ecfp4 = np.asarray(feature_bundle["ecfp4"], dtype=np.float64)
    descriptors = np.asarray(feature_bundle["descriptors"], dtype=np.float64)
    labels = np.asarray(feature_bundle["labels"], dtype=np.int64)
    X_raw_full = np.hstack([descriptors, ecfp4])

    train_idx = idx_splits["train"]
    y_train = labels[train_idx]

    # 1. Fit StandardScaler strictly on train rows
    full_scaler = StandardScaler()
    X_train_full = full_scaler.fit_transform(X_raw_full[train_idx])
    X_val_full = full_scaler.transform(X_raw_full[idx_splits["val"]])
    X_test_full = full_scaler.transform(X_raw_full[idx_splits["test"]])

    # 2. Fit dimensionality reducer strictly on train rows
    n_train = len(train_idx)
    if method == "pca":
        max_comp = min(n_qubits, n_train, X_train_full.shape[1])
        pca = PCA(n_components=max_comp, random_state=seed)
        Z_train = pca.fit_transform(X_train_full)
        Z_val = pca.transform(X_val_full)
        Z_test = pca.transform(X_test_full)
        if max_comp < n_qubits:
            pad = n_qubits - max_comp
            Z_train = np.pad(Z_train, ((0, 0), (0, pad)))
            Z_val = np.pad(Z_val, ((0, 0), (0, pad)))
            Z_test = np.pad(Z_test, ((0, 0), (0, pad)))
        explained = float(np.sum(pca.explained_variance_ratio_))
    elif method in ("xgboost_importance", "descriptors_top_k"):
        if method == "xgboost_importance":
            try:
                from xgboost import XGBClassifier

                ranker = XGBClassifier(
                    n_estimators=64,
                    max_depth=4,
                    learning_rate=0.1,
                    random_state=seed,
                    eval_metric="logloss",
                    verbosity=0,
                )
                ranker.fit(X_train_full, y_train)
                importances = np.asarray(ranker.feature_importances_, dtype=np.float64)
            except ImportError:
                forest = ExtraTreesClassifier(n_estimators=128, random_state=seed)
                forest.fit(X_train_full, y_train)
                importances = np.asarray(forest.feature_importances_, dtype=np.float64)
        else:
            forest = ExtraTreesClassifier(n_estimators=128, random_state=seed)
            forest.fit(X_train_full, y_train)
            importances = np.asarray(forest.feature_importances_, dtype=np.float64)
            # Prioritize continuous physicochemical descriptors first
            importances[: descriptors.shape[1]] += 1.0

        top_idx = np.argsort(-importances, kind="stable")[:n_qubits]
        Z_train = X_train_full[:, top_idx]
        Z_val = X_val_full[:, top_idx]
        Z_test = X_test_full[:, top_idx]
        explained = float(np.sum(importances[top_idx]) / max(np.sum(importances), 1e-12))
    elif method == "descriptors_plus_pca":
        n_desc = min(descriptors.shape[1], n_qubits // 2)
        n_pca = n_qubits - n_desc
        desc_train = X_train_full[:, : descriptors.shape[1]]
        desc_val = X_val_full[:, : descriptors.shape[1]]
        desc_test = X_test_full[:, : descriptors.shape[1]]

        # Rank descriptors on train only via correlation magnitude with y_train
        corr = np.array(
            [
                abs(np.corrcoef(desc_train[:, j], y_train)[0, 1]) if np.std(desc_train[:, j]) > 1e-12 else 0.0
                for j in range(desc_train.shape[1])
            ]
        )
        desc_idx = np.argsort(-np.nan_to_num(corr), kind="stable")[:n_desc]

        fp_train = X_train_full[:, descriptors.shape[1] :]
        fp_val = X_val_full[:, descriptors.shape[1] :]
        fp_test = X_test_full[:, descriptors.shape[1] :]
        eff_pca = min(n_pca, n_train, fp_train.shape[1])
        pca = PCA(n_components=eff_pca, random_state=seed)
        P_train = pca.fit_transform(fp_train)
        P_val = pca.transform(fp_val)
        P_test = pca.transform(fp_test)
        if eff_pca < n_pca:
            pad = n_pca - eff_pca
            P_train = np.pad(P_train, ((0, 0), (0, pad)))
            P_val = np.pad(P_val, ((0, 0), (0, pad)))
            P_test = np.pad(P_test, ((0, 0), (0, pad)))

        Z_train = np.hstack([desc_train[:, desc_idx], P_train])
        Z_val = np.hstack([desc_val[:, desc_idx], P_val])
        Z_test = np.hstack([desc_test[:, desc_idx], P_test])
        explained = float(np.sum(pca.explained_variance_ratio_))
    else:
        raise ValueError(f"Unknown feature selection method: {method}")

    # 3. Scale reduced features strictly from train min/max into [0, pi] for Angle/IQP gates
    angle_scaler = MinMaxScaler(feature_range=(0.0, math.pi))
    X_train_angle = angle_scaler.fit_transform(Z_train)
    X_val_angle = np.clip(angle_scaler.transform(Z_val), 0.0, math.pi)
    X_test_angle = np.clip(angle_scaler.transform(Z_test), 0.0, math.pi)

    # 4. Unit L2 vectors for AmplitudeEncoding
    X_train_l2 = l2_normalize_rows(Z_train)
    X_val_l2 = l2_normalize_rows(Z_val)
    X_test_l2 = l2_normalize_rows(Z_test)

    selector_metadata = {
        "fit_split": "train",
        "method": method,
        "n_qubits": int(n_qubits),
        "seed": int(seed),
        "metric_summary": round(explained, 4),
    }

    views: dict[str, Any] = {
        # Identical reduced features (fed to both VQC and quantum-matched classical baselines)
        "X_train": X_train_angle,
        "X_val": X_val_angle,
        "X_test": X_test_angle,
        "X_train_l2": X_train_l2,
        "X_val_l2": X_val_l2,
        "X_test_l2": X_test_l2,
        # Full features (fed to classical reference controls to measure compression drop)
        "X_train_full": X_train_full,
        "X_val_full": X_val_full,
        "X_test_full": X_test_full,
        # Labels & IDs
        "y_train": labels[idx_splits["train"]],
        "y_val": labels[idx_splits["val"]],
        "y_test": labels[idx_splits["test"]],
        "ids_train": np.array(split_manifest["molecule_ids"]["train"]),
        "ids_val": np.array(split_manifest["molecule_ids"]["val"]),
        "ids_test": np.array(split_manifest["molecule_ids"]["test"]),
        "class_weights": compute_class_weights(labels[idx_splits["train"]]),
        "selector_metadata": selector_metadata,
    }

    if output_npz_path is not None:
        output_npz_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            output_npz_path,
            X_train=X_train_angle,
            X_val=X_val_angle,
            X_test=X_test_angle,
            X_train_l2=X_train_l2,
            X_val_l2=X_val_l2,
            X_test_l2=X_test_l2,
            y_train=views["y_train"],
            y_val=views["y_val"],
            y_test=views["y_test"],
        )
        with output_npz_path.with_suffix(".selector.json").open("w", encoding="utf-8") as handle:
            json.dump(selector_metadata, handle, indent=2)

    return views
