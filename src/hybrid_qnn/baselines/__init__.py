"""Stage 5: Classical Control Suite (LR, Random Forest, XGBoost, ChemProp).

Invariant: Train & evaluate on identical splits and seeds across both full and reduced features.
"""

from hybrid_qnn.baselines.classical import (
    run_classical_control_suite,
    run_classical_train_fraction_curves,
    train_and_tune_classical_model,
)

__all__ = [
    "run_classical_control_suite",
    "run_classical_train_fraction_curves",
    "train_and_tune_classical_model",
]
