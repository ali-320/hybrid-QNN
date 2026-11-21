"""Stage 6: PennyLane<->Qiskit Parity Bridge, Kraus/Aer Noise Rehearsal, ZNE & QPU Runtime.

Blocker Gate: Statevector expectation parity <= 1e-6 required before any QPU submission.
"""

from hybrid_qnn.hardware.parity_and_noise import (
    HERON_CALIBRATION,
    NOISY_EAGLE_CALIBRATION,
    NoiseCalibrationProfile,
    ParityVerificationError,
    build_qiskit_circuit_from_tape,
    fold_tape_for_zne,
    richardson_extrapolate_zero_noise,
    run_three_tier_fidelity_rehearsal,
    simulate_noisy_expectation_z0,
    simulate_qiskit_little_endian_expectation_z0,
    verify_pennylane_qiskit_parity,
)
from hybrid_qnn.hardware.qpu_runtime import submit_frozen_circuit_to_ibm_qpu

__all__ = [
    "HERON_CALIBRATION",
    "NOISY_EAGLE_CALIBRATION",
    "NoiseCalibrationProfile",
    "ParityVerificationError",
    "build_qiskit_circuit_from_tape",
    "fold_tape_for_zne",
    "richardson_extrapolate_zero_noise",
    "run_three_tier_fidelity_rehearsal",
    "simulate_noisy_expectation_z0",
    "simulate_qiskit_little_endian_expectation_z0",
    "submit_frozen_circuit_to_ibm_qpu",
    "verify_pennylane_qiskit_parity",
]
