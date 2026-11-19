"""Evaluation Metrics, Bootstrap 95% CIs & Sample-Efficiency Learning Curves.

Metrics: AUROC, F1, MCC, train-fraction curves, and |AUROC_sim - AUROC_hw| fidelity gap.
"""

from hybrid_qnn.evaluation.metrics import (
    compute_binary_metrics,
    compute_metrics_with_bootstrap_ci,
    decompose_compression_and_quantum_effects,
    stratified_train_fraction_indices,
)

__all__ = [
    "compute_binary_metrics",
    "compute_metrics_with_bootstrap_ci",
    "decompose_compression_and_quantum_effects",
    "stratified_train_fraction_indices",
]
