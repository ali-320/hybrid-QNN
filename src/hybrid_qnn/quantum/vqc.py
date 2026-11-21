"""Variational Quantum Classifier with exact parameter-shift gradients & checkpointing (Stages 4 & 4a)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any
import numpy as np

from hybrid_qnn.quantum.circuits import (
    SUPPORTED_ENCODINGS,
    SUPPORTED_ENTANGLEMENTS,
    _GATE_H,
    _apply_cnot,
    _apply_single_qubit_gate,
    _gate_ry,
    _gate_rz,
    build_encoding_ops,
    build_vqc_tape,
    count_two_qubit_gates,
    expectation_pauli_z,
    infer_circuit_qubits,
    simulate_statevector,
)


def _sigmoid(z: np.ndarray | float) -> np.ndarray | float:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))


class VariationalQuantumClassifier:
    """Barren-plateau-aware VQC supporting all 5 encodings and entanglement ablations.

    Architecture:
      - Near-identity variational initialization `theta ~ N(0, init_std^2)` (`init_std = 0.01`)
        so deep/multi-qubit circuits begin near the identity unitary and avoid exponentially
        vanishing initial gradients (McClean et al., 2018).
      - Exact analytical Parameter-Shift Rule gradients (`shift = pi / 2`) for every rotation
        gate `RY` and `RZ`:
          `d<Z_0>/d(theta_k) = 0.5 * (<Z_0>(theta_k + pi/2) - <Z_0>(theta_k - pi/2))`
      - Calibrated affine readout head `p(y=1 | x) = sigmoid(scale * <Z_0>(x, theta) + bias)`
        so bounded quantum expectation values `[-1, 1]` map cleanly to calibrated probabilities.
    """

    def __init__(
        self,
        encoding: str = "angle",
        n_layers: int = 2,
        entanglement: str = "linear",
        learning_rate: float = 0.04,
        max_epochs: int = 35,
        batch_size: int = 16,
        init_std: float = 0.01,
        seed: int = 42,
    ) -> None:
        if encoding not in SUPPORTED_ENCODINGS:
            raise ValueError(f"Unsupported encoding '{encoding}'.")
        if entanglement not in SUPPORTED_ENTANGLEMENTS:
            raise ValueError(f"Unsupported entanglement '{entanglement}'.")

        self.encoding = encoding
        self.n_layers = int(n_layers)
        self.entanglement = entanglement
        self.learning_rate = float(learning_rate)
        self.max_epochs = int(max_epochs)
        self.batch_size = int(batch_size)
        self.init_std = float(init_std)
        self.seed = int(seed)

        self.feature_dim_: int | None = None
        self.n_qubits_: int | None = None
        self.weights_: np.ndarray | None = None  # shape (n_layers, n_qubits, 2)
        self.scale_: float = 2.5
        self.bias_: float = 0.0
        self.loss_history_: list[float] = []

    @property
    def n_parameters(self) -> int:
        if self.weights_ is None:
            return 0
        return int(self.weights_.size + 2)  # circuit weights + (scale, bias)

    def _init_parameters(self, feature_dim: int) -> None:
        rng = np.random.default_rng(self.seed)
        self.feature_dim_ = int(feature_dim)
        self.n_qubits_ = infer_circuit_qubits(self.encoding, feature_dim)
        self.weights_ = rng.normal(loc=0.0, scale=self.init_std, size=(self.n_layers, self.n_qubits_, 2))
        self.scale_ = 2.5
        self.bias_ = 0.0

    def expectation_z0(self, x: np.ndarray, weights: np.ndarray | None = None) -> float:
        """Compute exact `<Z_0>` for a single feature vector `x`."""
        assert self.n_qubits_ is not None
        w = self.weights_ if weights is None else weights
        assert w is not None
        tape = build_vqc_tape(self.encoding, x, w, self.n_qubits_, self.n_layers, self.entanglement)
        sv = simulate_statevector(tape, self.n_qubits_)
        return expectation_pauli_z(sv, wire=0, n_qubits=self.n_qubits_)

    def _ansatz_batch_expectation_z0(self, psi_batch: np.ndarray, weights: np.ndarray) -> np.ndarray:
        """Vectorized batch ansatz forward pass over `(B, 2**n_qubits)` encoded states."""
        assert self.n_qubits_ is not None
        n_q = self.n_qubits_
        bsz = psi_batch.shape[0]
        tens = psi_batch.reshape((bsz,) + (2,) * n_q).copy()

        for layer in range(self.n_layers):
            for j in range(n_q):
                ry = _gate_ry(float(weights[layer, j, 0]))
                rz = _gate_rz(float(weights[layer, j, 1]))
                comb = rz @ ry  # Fuse RY -> RZ on same wire into one 2x2 unitary!
                tens = np.moveaxis(np.tensordot(comb, tens, axes=([1], [j + 1])), 0, j + 1)

            if self.entanglement != "none" and n_q >= 2:
                pairs = [(j, j + 1) for j in range(n_q - 1)]
                if self.entanglement == "ring" and n_q > 2:
                    pairs.append((n_q - 1, 0))
                for c, t in pairs:
                    idx0 = [slice(None)] * (n_q + 1)
                    idx1 = [slice(None)] * (n_q + 1)
                    idx0[c + 1], idx0[t + 1] = 1, 0
                    idx1[c + 1], idx1[t + 1] = 1, 1
                    tmp = tens[tuple(idx0)].copy()
                    tens[tuple(idx0)] = tens[tuple(idx1)]
                    tens[tuple(idx1)] = tmp

        probs = (np.abs(tens) ** 2).reshape(bsz, 2, -1)
        p0 = np.sum(probs[:, 0, :], axis=1)
        p1 = np.sum(probs[:, 1, :], axis=1)
        return p0 - p1

    def parameter_shift_gradients(
        self,
        x: np.ndarray,
        weights: np.ndarray | None = None,
        cached_encoded_state: np.ndarray | None = None,
    ) -> tuple[float, np.ndarray]:
        """Return `(<Z_0>, d<Z_0>/d_weights)` using the exact `pi/2` Parameter-Shift Rule."""
        assert self.n_qubits_ is not None
        w = (self.weights_ if weights is None else weights).copy()  # type: ignore[union-attr]
        grads = np.zeros_like(w)
        shift = math.pi / 2.0

        if self.encoding != "reuploading":
            psi_enc = (
                cached_encoded_state
                if cached_encoded_state is not None
                else simulate_statevector(build_encoding_ops(self.encoding, x, self.n_qubits_), self.n_qubits_)
            )
            psi_b = psi_enc[np.newaxis, :]
            exp_val = float(self._ansatz_batch_expectation_z0(psi_b, w)[0])
            flat_w = w.ravel()
            flat_g = grads.ravel()
            for idx in range(flat_w.size):
                orig = flat_w[idx]
                flat_w[idx] = orig + shift
                plus = float(self._ansatz_batch_expectation_z0(psi_b, w)[0])
                flat_w[idx] = orig - shift
                minus = float(self._ansatz_batch_expectation_z0(psi_b, w)[0])
                flat_w[idx] = orig
                flat_g[idx] = 0.5 * (plus - minus)
            return exp_val, grads

        exp_val = self.expectation_z0(x, w)
        flat_w = w.ravel()
        flat_g = grads.ravel()
        for idx in range(flat_w.size):
            orig = flat_w[idx]
            flat_w[idx] = orig + shift
            plus = self.expectation_z0(x, w)
            flat_w[idx] = orig - shift
            minus = self.expectation_z0(x, w)
            flat_w[idx] = orig
            flat_g[idx] = 0.5 * (plus - minus)

        return exp_val, grads

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        class_weights: dict[int, float] | None = None,
    ) -> "VariationalQuantumClassifier":
        """Train VQC parameters via Adam over mini-batch parameter-shift gradients."""
        X = np.asarray(X_train, dtype=np.float64)
        y = np.asarray(y_train, dtype=np.float64)
        self._init_parameters(X.shape[1])
        assert self.weights_ is not None

        rng = np.random.default_rng(self.seed)
        # Adam optimizer state over [flat_weights, scale, bias]
        theta_vec = np.concatenate([self.weights_.ravel(), np.array([self.scale_, self.bias_])])
        m = np.zeros_like(theta_vec)
        v = np.zeros_like(theta_vec)
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        step = 0

        self.loss_history_ = []
        n_samples = len(X)
        w_size = self.weights_.size

        # Pre-cache input statevectors `|phi(x_i)>` once across all epochs when encoding is static!
        cached_states: np.ndarray | None = None
        if self.encoding != "reuploading":
            assert self.n_qubits_ is not None
            cached_states = np.zeros((n_samples, 1 << self.n_qubits_), dtype=np.complex128)
            for idx_s in range(n_samples):
                cached_states[idx_s] = simulate_statevector(
                    build_encoding_ops(self.encoding, X[idx_s], self.n_qubits_),
                    self.n_qubits_,
                )

        for _epoch in range(self.max_epochs):
            perm = rng.permutation(n_samples)
            epoch_loss = 0.0

            for start in range(0, n_samples, self.batch_size):
                batch_idx = perm[start : start + self.batch_size]
                w_curr = theta_vec[:w_size].reshape(self.weights_.shape)
                s_curr = float(theta_vec[w_size])
                b_curr = float(theta_vec[w_size + 1])

                if cached_states is not None:
                    psi_sub = cached_states[batch_idx]
                    yb = y[batch_idx]
                    sw = (
                        np.array([float(class_weights.get(int(v), 1.0)) for v in yb])
                        if class_weights is not None
                        else np.ones(len(yb), dtype=np.float64)
                    )
                    exp_z_b = self._ansatz_batch_expectation_z0(psi_sub, w_curr)
                    logits_b = s_curr * exp_z_b + b_curr
                    probs_b = np.asarray(_sigmoid(logits_b), dtype=np.float64)
                    p_clip = np.clip(probs_b, 1e-7, 1.0 - 1e-7)
                    epoch_loss += float(np.sum(-sw * (yb * np.log(p_clip) + (1.0 - yb) * np.log(1.0 - p_clip))))

                    d_logits = (probs_b - yb) * sw  # shape (B,)
                    shift = math.pi / 2.0
                    flat_w = w_curr.ravel()
                    grad_w_vec = np.zeros(w_size, dtype=np.float64)
                    for k_idx in range(w_size):
                        orig = flat_w[k_idx]
                        flat_w[k_idx] = orig + shift
                        e_plus = self._ansatz_batch_expectation_z0(psi_sub, w_curr)
                        flat_w[k_idx] = orig - shift
                        e_minus = self._ansatz_batch_expectation_z0(psi_sub, w_curr)
                        flat_w[k_idx] = orig
                        d_exp_dk = 0.5 * (e_plus - e_minus)
                        grad_w_vec[k_idx] = float(np.mean(d_logits * s_curr * d_exp_dk))

                    grad_accum = np.zeros_like(theta_vec)
                    grad_accum[:w_size] = grad_w_vec
                    grad_accum[w_size] = float(np.mean(d_logits * exp_z_b))
                    grad_accum[w_size + 1] = float(np.mean(d_logits))
                else:
                    grad_accum = np.zeros_like(theta_vec)
                    for i in batch_idx:
                        yi = float(y[i])
                        sample_weight = float(class_weights.get(int(yi), 1.0)) if class_weights is not None else 1.0
                        exp_z, d_exp_dw = self.parameter_shift_gradients(X[i], w_curr)
                        logit = s_curr * exp_z + b_curr
                        prob = float(_sigmoid(logit))
                        prob_clipped = min(max(prob, 1e-7), 1.0 - 1e-7)
                        epoch_loss += -sample_weight * (
                            yi * math.log(prob_clipped) + (1.0 - yi) * math.log(1.0 - prob_clipped)
                        )
                        d_logit = (prob - yi) * sample_weight
                        grad_accum[:w_size] += d_logit * s_curr * d_exp_dw.ravel()
                        grad_accum[w_size] += d_logit * exp_z
                        grad_accum[w_size + 1] += d_logit
                    grad_accum /= float(len(batch_idx))
                step += 1
                m = beta1 * m + (1.0 - beta1) * grad_accum
                v = beta2 * v + (1.0 - beta2) * (grad_accum**2)
                m_hat = m / (1.0 - beta1**step)
                v_hat = v / (1.0 - beta2**step)
                theta_vec -= self.learning_rate * m_hat / (np.sqrt(v_hat) + eps)

            self.loss_history_.append(round(epoch_loss / float(n_samples), 6))

        self.weights_ = theta_vec[:w_size].reshape(self.weights_.shape)
        # Exact convex 2-parameter logistic calibration of `(scale_, bias_)` strictly on `X_train`
        if len(np.unique(y)) >= 2:
            from sklearn.linear_model import LogisticRegression

            if cached_states is not None:
                exp_train = self._ansatz_batch_expectation_z0(cached_states, self.weights_)
            else:
                exp_train = np.array([self.expectation_z0(row, self.weights_) for row in X], dtype=np.float64)
            head = LogisticRegression(C=10.0, class_weight=class_weights, random_state=self.seed)
            head.fit(exp_train.reshape(-1, 1), y.astype(np.int64))
            self.scale_ = float(head.coef_[0, 0])
            self.bias_ = float(head.intercept_[0])
        else:
            self.scale_ = float(theta_vec[w_size])
            self.bias_ = float(theta_vec[w_size + 1])
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Return `(N, 2)` active/inactive probability matrix matching scikit-learn convention."""
        arr = np.asarray(X, dtype=np.float64)
        exp_vals = np.array([self.expectation_z0(row) for row in arr], dtype=np.float64)
        p1 = np.asarray(_sigmoid(self.scale_ * exp_vals + self.bias_), dtype=np.float64)
        return np.column_stack([1.0 - p1, p1])

    def predict(self, X: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= threshold).astype(np.int64)

    def circuit_metadata(self, sample_x: np.ndarray) -> dict[str, Any]:
        """Return circuit complexity metrics (qubit count, gate count, 2Q CNOT count)."""
        assert self.n_qubits_ is not None and self.weights_ is not None
        tape = build_vqc_tape(
            self.encoding, sample_x, self.weights_, self.n_qubits_, self.n_layers, self.entanglement
        )
        return {
            "encoding": self.encoding,
            "n_qubits": self.n_qubits_,
            "n_layers": self.n_layers,
            "entanglement": self.entanglement,
            "n_parameters": self.n_parameters,
            "total_gates": len(tape),
            "two_qubit_cnot_gates": count_two_qubit_gates(tape),
        }

    def to_frozen_dict(self) -> dict[str, Any]:
        """Serialize frozen circuit weights and architecture for Stage 6 Qiskit execution."""
        if self.weights_ is None or self.n_qubits_ is None or self.feature_dim_ is None:
            raise RuntimeError("Cannot export unfitted VariationalQuantumClassifier.")
        return {
            "model_type": "VariationalQuantumClassifier",
            "encoding": self.encoding,
            "feature_dim": self.feature_dim_,
            "n_qubits": self.n_qubits_,
            "n_layers": self.n_layers,
            "entanglement": self.entanglement,
            "observable": "PauliZ(0)",
            "weights": self.weights_.tolist(),
            "scale": self.scale_,
            "bias": self.bias_,
            "decision_threshold": 0.5,
            "seed": self.seed,
            "loss_history": self.loss_history_,
        }

    def save_frozen_checkpoint(self, path: Path | str) -> Path:
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8") as handle:
            json.dump(self.to_frozen_dict(), handle, indent=2)
        return dest

    @classmethod
    def from_frozen_checkpoint(cls, path: Path | str) -> "VariationalQuantumClassifier":
        with Path(path).open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        model = cls(
            encoding=data["encoding"],
            n_layers=int(data["n_layers"]),
            entanglement=data["entanglement"],
            seed=int(data["seed"]),
        )
        model.feature_dim_ = int(data["feature_dim"])
        model.n_qubits_ = int(data["n_qubits"])
        model.weights_ = np.asarray(data["weights"], dtype=np.float64)
        model.scale_ = float(data["scale"])
        model.bias_ = float(data["bias"])
        model.loss_history_ = list(data.get("loss_history", []))
        return model
