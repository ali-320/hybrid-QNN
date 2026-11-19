"""Pre-registered evaluation metrics, 95% stratified bootstrap CIs & sample-efficiency helpers.

Implements Section 7 of `docs/PREREGISTRATION_AND_PROTOCOL.md`:
  - Primary metric: AUROC
  - Secondary metrics: F1-Score, Matthews Correlation Coefficient (MCC)
  - Uncertainty: 95% stratified bootstrap confidence intervals (B = 1,000 resamples)
  - Sample efficiency (Objective O3): Stratified subsets of `train` at [10%, 25%, 50%, 100%]
"""

from __future__ import annotations

import math
from typing import Any
import numpy as np
from sklearn.metrics import roc_auc_score


def compute_binary_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, float]:
    """Compute exact AUROC, F1, and MCC for binary bioactivity predictions."""
    yt = np.asarray(y_true, dtype=np.int64)
    yp = np.asarray(y_prob, dtype=np.float64)
    yp_bin = yp >= threshold
    yt_bin = yt == 1

    tp = int(np.sum(yp_bin & yt_bin))
    fp = int(np.sum(yp_bin & ~yt_bin))
    tn = int(np.sum(~yp_bin & ~yt_bin))
    fn = int(np.sum(~yp_bin & yt_bin))

    denom_f1 = 2 * tp + fp + fn
    f1 = (2.0 * tp / denom_f1) if denom_f1 > 0 else 0.0

    denom_mcc_sq = float(tp + fp) * float(tp + fn) * float(tn + fp) * float(tn + fn)
    mcc = ((tp * tn - fp * fn) / math.sqrt(denom_mcc_sq)) if denom_mcc_sq > 0.0 else 0.0

    if (tp + fn) == 0 or (tn + fp) == 0:
        auroc = float("nan")
    else:
        auroc = float(roc_auc_score(yt, yp))

    return {"auroc": auroc, "f1": f1, "mcc": mcc}


def compute_metrics_with_bootstrap_ci(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
    n_resamples: int = 1000,
    confidence_level: float = 0.95,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute point estimates and stratified bootstrap confidence intervals.

    Stratified resampling draws positives and negatives separately at their exact
    empirical counts so small test splits never produce degenerate single-class draws.
    """
    yt = np.asarray(y_true, dtype=np.int64)
    yp = np.asarray(y_prob, dtype=np.float64)
    point = compute_binary_metrics(yt, yp, threshold=threshold)

    pos_idx = np.flatnonzero(yt == 1)
    neg_idx = np.flatnonzero(yt == 0)
    if len(pos_idx) == 0 or len(neg_idx) == 0 or n_resamples <= 0:
        return {
            m: {"value": point[m], "ci_low": point[m], "ci_high": point[m]}
            for m in ("auroc", "f1", "mcc")
        }

    rng = np.random.default_rng(seed)
    samples: dict[str, list[float]] = {"auroc": [], "f1": [], "mcc": []}

    for _ in range(n_resamples):
        draw_pos = rng.choice(pos_idx, size=len(pos_idx), replace=True)
        draw_neg = rng.choice(neg_idx, size=len(neg_idx), replace=True)
        boot_idx = np.concatenate([draw_pos, draw_neg])
        m_draw = compute_binary_metrics(yt[boot_idx], yp[boot_idx], threshold=threshold)
        for key in ("auroc", "f1", "mcc"):
            samples[key].append(m_draw[key])

    alpha = 1.0 - confidence_level
    low_pct = 100.0 * (alpha / 2.0)
    high_pct = 100.0 * (1.0 - alpha / 2.0)

    out: dict[str, Any] = {}
    for key in ("auroc", "f1", "mcc"):
        arr = np.asarray(samples[key], dtype=np.float64)
        out[key] = {
            "value": round(point[key], 4),
            "ci_low": round(float(np.nanpercentile(arr, low_pct)), 4),
            "ci_high": round(float(np.nanpercentile(arr, high_pct)), 4),
        }
    return out


def stratified_train_fraction_indices(
    y_train: np.ndarray,
    fraction: float,
    seed: int = 42,
) -> np.ndarray:
    """Return stratified subset indices of `y_train` for Objective O3 learning curves."""
    if not (0.0 < fraction <= 1.0):
        raise ValueError(f"fraction must lie in (0, 1], got {fraction}")
    yt = np.asarray(y_train, dtype=np.int64)
    if np.isclose(fraction, 1.0):
        return np.arange(len(yt), dtype=np.int64)

    rng = np.random.default_rng(seed)
    pos_idx = np.flatnonzero(yt == 1)
    neg_idx = np.flatnonzero(yt == 0)

    k_pos = max(1, int(round(len(pos_idx) * fraction))) if len(pos_idx) > 0 else 0
    k_neg = max(1, int(round(len(neg_idx) * fraction))) if len(neg_idx) > 0 else 0

    chosen_pos = rng.choice(pos_idx, size=k_pos, replace=False) if k_pos > 0 else np.empty(0, dtype=np.int64)
    chosen_neg = rng.choice(neg_idx, size=k_neg, replace=False) if k_neg > 0 else np.empty(0, dtype=np.int64)

    subset = np.concatenate([chosen_pos, chosen_neg])
    rng.shuffle(subset)
    return subset


def decompose_compression_and_quantum_effects(
    auroc_classical_full: float,
    auroc_classical_reduced: float,
    auroc_vqc_reduced: float | None = None,
) -> dict[str, float | None]:
    """Separate dimensionality-compression loss from quantum model contribution.

    Directly addresses the Dorsey et al. (2024) confounder:
      - `compression_loss = AUROC(classical, 2048+desc) - AUROC(classical, d)`
      - `quantum_delta_matched = AUROC(VQC, d) - AUROC(classical, d)`
      - `end_to_end_delta = AUROC(VQC, d) - AUROC(classical, 2048+desc)`
    """
    comp_loss = round(float(auroc_classical_full - auroc_classical_reduced), 4)
    if auroc_vqc_reduced is None:
        return {
            "compression_loss_auroc": comp_loss,
            "quantum_delta_matched_auroc": None,
            "end_to_end_delta_auroc": None,
        }
    return {
        "compression_loss_auroc": comp_loss,
        "quantum_delta_matched_auroc": round(float(auroc_vqc_reduced - auroc_classical_reduced), 4),
        "end_to_end_delta_auroc": round(float(auroc_vqc_reduced - auroc_classical_full), 4),
    }
