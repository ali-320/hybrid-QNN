"""Stage 3: Train-Only Feature Selection & Quantum-Input Scaling.

Strict Invariant: `.fit()` scalers, PCA, L2 normalizers, and XGBoost selectors ONLY on `train`.
"""

from hybrid_qnn.selection.reducer import (
    build_split_feature_views,
    compute_class_weights,
    l2_normalize_rows,
)

__all__ = ["build_split_feature_views", "compute_class_weights", "l2_normalize_rows"]
