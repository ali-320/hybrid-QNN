"""Tests for Stage 6: <= 1e-6 PennyLane<->Qiskit parity, unitary ZNE folding, and Kraus noise recovery."""

import numpy as np
import pytest

from hybrid_qnn.hardware import (
    HERON_CALIBRATION,
    NOISY_EAGLE_CALIBRATION,
    ParityVerificationError,
    fold_tape_for_zne,
    run_three_tier_fidelity_rehearsal,
    simulate_qiskit_little_endian_expectation_z0,
    verify_pennylane_qiskit_parity,
)
from hybrid_qnn.quantum import (
    SUPPORTED_ENCODINGS,
    VariationalQuantumClassifier,
    build_vqc_tape,
    evaluate_tape_expectation_z0,
)


@pytest.mark.parametrize("encoding", SUPPORTED_ENCODINGS)
def test_pennylane_big_endian_and_qiskit_little_endian_match_to_1e12(encoding: str) -> None:
    """Proves exact gate-by-gate & endianness equivalence across ALL 5 encodings."""
    rng = np.random.default_rng(123)
    X = rng.uniform(0.05, 3.05, size=(8, 4))
    if encoding == "amplitude":
        X = X / np.linalg.norm(X, axis=1, keepdims=True)

    vqc = VariationalQuantumClassifier(encoding=encoding, n_layers=2, entanglement="ring", seed=123)
    vqc._init_parameters(feature_dim=4)
    # Populate arbitrary non-symmetric angles so any wire-reversal bug would catastrophically fail
    vqc.weights_ = rng.uniform(-1.7, 1.7, size=vqc.weights_.shape)  # type: ignore[union-attr]

    report = verify_pennylane_qiskit_parity(vqc, X, atol=1.0e-6)
    assert report["passed"] is True
    assert report["max_abs_diff"] <= 1.0e-12


def test_parity_gate_raises_when_tolerance_violated() -> None:
    vqc = VariationalQuantumClassifier(encoding="angle", n_layers=1, seed=42)
    vqc._init_parameters(4)
    X = np.ones((2, 4)) * 0.8
    # Passing an impossible negative tolerance verifies the blocker exception path
    with pytest.raises(ParityVerificationError):
        verify_pennylane_qiskit_parity(vqc, X, atol=-1.0)


def test_unitary_gate_folding_preserves_ideal_expectation_for_all_odd_scales() -> None:
    """Proves mathematically that `G -> G (G^† G)^k` leaves ideal `<Z_0>` invariant to 1e-12."""
    rng = np.random.default_rng(99)
    x = rng.uniform(0.2, 2.8, size=(4,))
    weights = rng.uniform(-1.5, 1.5, size=(2, 4, 2))
    base_tape = build_vqc_tape("iqp", x, weights, n_qubits=4, n_layers=2, entanglement="linear")

    ideal_base = evaluate_tape_expectation_z0(base_tape, n_qubits=4, prefer_pennylane=False)
    for scale in (1, 3, 5):
        folded = fold_tape_for_zne(base_tape, scale_factor=scale)
        ideal_folded_be = evaluate_tape_expectation_z0(folded, n_qubits=4, prefer_pennylane=False)
        ideal_folded_le = simulate_qiskit_little_endian_expectation_z0(folded, n_qubits=4)
        assert abs(ideal_base - ideal_folded_be) <= 1.0e-12
        assert abs(ideal_base - ideal_folded_le) <= 1.0e-12


def test_zne_mitigation_reduces_expectation_error_under_eagle_and_heron_noise() -> None:
    """Verifies ZNE + readout inversion measurably reduces NISQ expectation MAE vs. unmitigated."""
    rng = np.random.default_rng(42)
    X = rng.uniform(0.2, 2.9, size=(12, 4))
    y = np.array([1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0], dtype=np.int64)

    vqc = VariationalQuantumClassifier(encoding="iqp", n_layers=2, entanglement="linear", seed=42)
    vqc._init_parameters(4)
    vqc.weights_ = rng.uniform(-1.1, 1.1, size=(2, 4, 2))

    # Deterministic infinite-shot (`shots=None`) check isolates pure Kraus + readout recovery
    for profile in (HERON_CALIBRATION, NOISY_EAGLE_CALIBRATION):
        res = run_three_tier_fidelity_rehearsal(
            vqc,
            X,
            y,
            profile=profile,
            shots=None,
            zne_scales=(1, 3, 5),
            zne_method="richardson",
            n_bootstrap=100,
            seed=42,
        )
        assert res["parity_check"]["passed"] is True
        assert res["fidelity_gap"]["expectation_mae_zne_mitigated"] < res["fidelity_gap"]["expectation_mae_unmitigated"]
