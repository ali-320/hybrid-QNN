"""Quantum Kernel Support Vector Classifier (`QSVC` — Stage 4b).

Computes exact fidelity quantum kernels `K(x_i, x_j) = |<phi(x_i) | phi(x_j)>|^2`
from the identical Stage 4 feature maps (`basis`, `angle`, `amplitude`, `iqp`)
so variational (`VQC`) and kernel (`QSVC`) QML paradigms are compared side-by-side.
"""

from __future__ import annotations

from typing import Any
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.svm import SVC

from hybrid_qnn.quantum.circuits import (
    build_encoding_ops,
    infer_circuit_qubits,
    simulate_statevector,
)

KERNEL_ENCODINGS: tuple[str, ...] = ("basis", "angle", "amplitude", "iqp")


def compute_encoded_statevectors(X: np.ndarray, encoding: str) -> np.ndarray:
    """Return matrix `(N, 2**n_qubits)` of encoded quantum states `|phi(x_i)>`."""
    if encoding not in KERNEL_ENCODINGS:
        raise ValueError(f"QSVC supports state-encoding maps {KERNEL_ENCODINGS}, got '{encoding}'.")
    arr = np.asarray(X, dtype=np.float64)
    n_qubits = infer_circuit_qubits(encoding, arr.shape[1])
    states = np.zeros((len(arr), 1 << n_qubits), dtype=np.complex128)
    for idx, row in enumerate(arr):
        ops = build_encoding_ops(encoding, row, n_qubits)
        states[idx] = simulate_statevector(ops, n_qubits)
    return states


def compute_fidelity_kernel_matrix(X_left: np.ndarray, X_right: np.ndarray, encoding: str = "iqp") -> np.ndarray:
    """Compute exact fidelity kernel matrix `K_ij = |<phi(x_i) | phi(z_j)>|^2`."""
    psi_left = compute_encoded_statevectors(X_left, encoding)
    if X_left is X_right:
        psi_right = psi_left
    else:
        psi_right = compute_encoded_statevectors(X_right, encoding)
    overlaps = psi_left @ np.conjugate(psi_right.T)
    gram = np.abs(overlaps) ** 2
    return np.clip(gram.real, 0.0, 1.0)


class QuantumKernelClassifier:
    """Fidelity Quantum Kernel SVM (`QSVC`) tuned on validation AUROC."""

    def __init__(
        self,
        encoding: str = "iqp",
        c_grid: tuple[float, ...] = (0.1, 1.0, 10.0),
        seed: int = 42,
    ) -> None:
        if encoding not in KERNEL_ENCODINGS:
            raise ValueError(f"Unsupported QSVC encoding '{encoding}'. Expected {KERNEL_ENCODINGS}.")
        self.encoding = encoding
        self.c_grid = c_grid
        self.seed = int(seed)

        self.X_train_: np.ndarray | None = None
        self.psi_train_: np.ndarray | None = None
        self.svc_: SVC | None = None
        self.best_c_: float = 1.0
        self.val_auroc_: float = 0.5

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray | None = None,
        y_val: np.ndarray | None = None,
        class_weights: dict[int, float] | None = None,
    ) -> "QuantumKernelClassifier":
        self.X_train_ = np.asarray(X_train, dtype=np.float64).copy()
        y_tr = np.asarray(y_train, dtype=np.int64)
        self.psi_train_ = compute_encoded_statevectors(self.X_train_, self.encoding)
        K_train = np.clip(np.abs(self.psi_train_ @ np.conjugate(self.psi_train_.T)) ** 2, 0.0, 1.0)

        if X_val is not None and y_val is not None and len(np.unique(y_val)) >= 2:
            psi_val = compute_encoded_statevectors(np.asarray(X_val, dtype=np.float64), self.encoding)
            K_val = np.clip(np.abs(psi_val @ np.conjugate(self.psi_train_.T)) ** 2, 0.0, 1.0)
            best_score = -1.0
            best_svc = None
            for c_val in self.c_grid:
                svc = SVC(
                    kernel="precomputed",
                    C=c_val,
                    class_weight=class_weights,
                    random_state=self.seed,
                )
                svc.fit(K_train, y_tr)
                margins_val = svc.decision_function(K_val)
                prob_val = 1.0 / (1.0 + np.exp(-np.clip(margins_val, -30.0, 30.0)))
                score = float(roc_auc_score(y_val, prob_val))
                if score > best_score:
                    best_score = score
                    best_svc = svc
                    self.best_c_ = float(c_val)
                    self.val_auroc_ = round(score, 4)
            assert best_svc is not None
            self.svc_ = best_svc
        else:
            svc = SVC(
                kernel="precomputed",
                C=1.0,
                class_weight=class_weights,
                random_state=self.seed,
            )
            svc.fit(K_train, y_tr)
            self.svc_ = svc

        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if self.svc_ is None or self.psi_train_ is None:
            raise RuntimeError("QuantumKernelClassifier must be fitted before predict_proba.")
        psi_x = compute_encoded_statevectors(np.asarray(X, dtype=np.float64), self.encoding)
        K_eval = np.clip(np.abs(psi_x @ np.conjugate(self.psi_train_.T)) ** 2, 0.0, 1.0)
        margins = self.svc_.decision_function(K_eval)
        p1 = 1.0 / (1.0 + np.exp(-np.clip(margins, -30.0, 30.0)))
        return np.column_stack([1.0 - p1, p1])

    def metadata(self) -> dict[str, Any]:
        n_sv = int(len(self.svc_.support_)) if self.svc_ is not None else 0
        n_qubits = infer_circuit_qubits(self.encoding, self.X_train_.shape[1]) if self.X_train_ is not None else 0
        return {
            "model_name": f"qsvc_{self.encoding}",
            "encoding": self.encoding,
            "n_qubits": n_qubits,
            "best_C": self.best_c_,
            "n_support_vectors": n_sv,
            "val_auroc": self.val_auroc_,
        }
