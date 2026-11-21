"""Stages 4, 4a & 4b: Quantum Feature Maps, VQC Ansatz, Entanglement Ablation & QSVC.

Contract: Supports all 5 standard encodings (`basis`, `angle`, `amplitude`, `iqp`,
`reuploading`), `entanglement="none"` ablation, and `QuantumKernelClassifier` (`QSVC`).
"""

from hybrid_qnn.quantum.circuits import (
    SUPPORTED_ENCODINGS,
    SUPPORTED_ENTANGLEMENTS,
    GateOp,
    build_encoding_ops,
    build_entanglement_ops,
    build_vqc_tape,
    count_two_qubit_gates,
    evaluate_tape_expectation_z0,
    expectation_pauli_z,
    infer_circuit_qubits,
    simulate_statevector,
)
from hybrid_qnn.quantum.qsvc import (
    KERNEL_ENCODINGS,
    QuantumKernelClassifier,
    compute_fidelity_kernel_matrix,
)
from hybrid_qnn.quantum.vqc import VariationalQuantumClassifier

__all__ = [
    "GateOp",
    "KERNEL_ENCODINGS",
    "QuantumKernelClassifier",
    "SUPPORTED_ENCODINGS",
    "SUPPORTED_ENTANGLEMENTS",
    "VariationalQuantumClassifier",
    "build_encoding_ops",
    "build_entanglement_ops",
    "build_vqc_tape",
    "compute_fidelity_kernel_matrix",
    "count_two_qubit_gates",
    "evaluate_tape_expectation_z0",
    "expectation_pauli_z",
    "infer_circuit_qubits",
    "simulate_statevector",
]
