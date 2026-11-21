"""Unit tests for Stage 4/4a/4b: 5 encodings, exact parameter-shift gradients, ablations & QSVC."""

from pathlib import Path
import numpy as np
import pytest

from hybrid_qnn.quantum import (
    SUPPORTED_ENCODINGS,
    QuantumKernelClassifier,
    VariationalQuantumClassifier,
    compute_fidelity_kernel_matrix,
)


@pytest.mark.parametrize("encoding", SUPPORTED_ENCODINGS)
def test_all_five_encodings_train_and_output_valid_probabilities(encoding: str) -> None:
    rng = np.random.default_rng(42)
    X = rng.uniform(0.0, np.pi, size=(12, 4))
    if encoding == "amplitude":
        X = X / np.linalg.norm(X, axis=1, keepdims=True)
    y = np.array([1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0], dtype=np.int64)

    vqc = VariationalQuantumClassifier(
        encoding=encoding,
        n_layers=2,
        entanglement="linear",
        max_epochs=3,
        batch_size=6,
        seed=42,
    )
    vqc.fit(X, y)
    probs = vqc.predict_proba(X)

    assert probs.shape == (12, 2)
    np.testing.assert_allclose(np.sum(probs, axis=1), np.ones(12), atol=1e-12)
    assert np.all((probs >= 0.0) & (probs <= 1.0))


def test_parameter_shift_gradients_match_central_finite_differences_to_1e8() -> None:
    """Mathematical verification that our analytical pi/2 parameter-shift rule is exact."""
    rng = np.random.default_rng(7)
    x = rng.uniform(0.1, 2.9, size=(4,))

    vqc = VariationalQuantumClassifier(encoding="iqp", n_layers=2, entanglement="linear", seed=7)
    vqc._init_parameters(feature_dim=4)
    # Test at non-trivial angles to exercise full non-linear trigonometric couplings
    weights = rng.uniform(-1.2, 1.2, size=(2, 4, 2))

    _, analytic_grad = vqc.parameter_shift_gradients(x, weights)

    eps = 1e-6
    numeric_grad = np.zeros_like(weights)
    w_probe = weights.copy()
    flat_w = w_probe.ravel()
    flat_num = numeric_grad.ravel()
    for k in range(flat_w.size):
        orig = flat_w[k]
        flat_w[k] = orig + eps
        f_plus = vqc.expectation_z0(x, w_probe)
        flat_w[k] = orig - eps
        f_minus = vqc.expectation_z0(x, w_probe)
        flat_w[k] = orig
        flat_num[k] = (f_plus - f_minus) / (2.0 * eps)

    np.testing.assert_allclose(analytic_grad, numeric_grad, atol=1e-8)


def test_entanglement_ablation_isolates_cnot_gates_with_identical_param_count(tmp_path: Path) -> None:
    x = np.array([0.4, 1.1, 2.0, 2.7])
    vqc_on = VariationalQuantumClassifier(encoding="angle", n_layers=2, entanglement="linear", seed=42)
    vqc_off = VariationalQuantumClassifier(encoding="angle", n_layers=2, entanglement="none", seed=42)
    vqc_on._init_parameters(4)
    vqc_off._init_parameters(4)

    meta_on = vqc_on.circuit_metadata(x)
    meta_off = vqc_off.circuit_metadata(x)

    assert meta_on["n_parameters"] == meta_off["n_parameters"] == (2 * 4 * 2 + 2)
    assert meta_on["two_qubit_cnot_gates"] == 6  # 2 layers * (4 - 1) linear CNOTs
    assert meta_off["two_qubit_cnot_gates"] == 0  # Entanglement-OFF has 0 CNOTs!

    ckpt = tmp_path / "frozen_vqc_egfr.json"
    vqc_on.save_frozen_checkpoint(ckpt)
    reloaded = VariationalQuantumClassifier.from_frozen_checkpoint(ckpt)
    X_eval = np.vstack([x, x * 0.5])
    np.testing.assert_allclose(vqc_on.predict_proba(X_eval), reloaded.predict_proba(X_eval), atol=1e-12)


def test_qsvc_fidelity_kernel_is_symmetric_psd_and_trains() -> None:
    rng = np.random.default_rng(42)
    X = rng.uniform(0.0, np.pi, size=(14, 4))
    y = np.array([1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0], dtype=np.int64)

    K = compute_fidelity_kernel_matrix(X, X, encoding="iqp")
    assert K.shape == (14, 14)
    np.testing.assert_allclose(K, K.T, atol=1e-12)
    np.testing.assert_allclose(np.diag(K), np.ones(14), atol=1e-12)
    eigvals = np.linalg.eigvalsh(K)
    assert np.min(eigvals) >= -1e-10  # Positive semi-definite

    qsvc = QuantumKernelClassifier(encoding="iqp", seed=42)
    qsvc.fit(X[:10], y[:10], X[10:], y[10:])
    probs = qsvc.predict_proba(X[10:])
    assert probs.shape == (4, 2)
