"""Elementary gate-tape & exact big-endian statevector engine (Stages 4 & 4a).

Representing quantum feature maps and variational ansatzes as an explicit tuple of
elementary hardware-native gates (`H`, `X`, `RX`, `RY`, `RZ`, `CNOT`, `STATE_PREP`)
guarantees zero convention drift across:
  1. Our fast NumPy tensor-contraction statevector simulator (big-endian, matching PennyLane),
  2. PennyLane `qml.QNode` circuits (when `pennylane` is installed), and
  3. Reconstructed Qiskit `QuantumCircuit` objects in Stage 6 (`hardware/`).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence
import numpy as np

SUPPORTED_ENCODINGS: tuple[str, ...] = ("basis", "angle", "amplitude", "iqp", "reuploading")
SUPPORTED_ENTANGLEMENTS: tuple[str, ...] = ("linear", "ring", "none")


@dataclass(frozen=True)
class GateOp:
    """Single elementary quantum operation on wire indices `[0 .. n_qubits - 1]`."""

    name: str
    wires: tuple[int, ...]
    param: float | tuple[float, ...] | None = None


def infer_circuit_qubits(encoding: str, feature_dim: int) -> int:
    """Return qubit count `n_qubits` required to encode `feature_dim` inputs."""
    if encoding not in SUPPORTED_ENCODINGS:
        raise ValueError(f"Unsupported encoding '{encoding}'. Expected one of {SUPPORTED_ENCODINGS}.")
    if feature_dim < 2:
        raise ValueError(f"feature_dim must be >= 2, got {feature_dim}")
    if encoding == "amplitude":
        return max(1, int(math.ceil(math.log2(feature_dim))))
    return int(feature_dim)


def build_encoding_ops(encoding: str, x: np.ndarray, n_qubits: int) -> list[GateOp]:
    """Emit elementary gate operations for one of the 5 standard encoding families."""
    vec = np.asarray(x, dtype=np.float64).ravel()
    ops: list[GateOp] = []

    if encoding == "basis":
        for j in range(n_qubits):
            if vec[j] >= (math.pi / 2.0):
                ops.append(GateOp("X", (j,)))

    elif encoding == "angle":
        for j in range(n_qubits):
            ops.append(GateOp("H", (j,)))
            ops.append(GateOp("RY", (j,), float(vec[j])))

    elif encoding == "amplitude":
        dim = 1 << n_qubits
        padded = np.zeros((dim,), dtype=np.float64)
        take = min(len(vec), dim)
        padded[:take] = vec[:take]
        norm = float(np.linalg.norm(padded))
        if norm < 1e-12:
            padded[:] = 1.0 / math.sqrt(dim)
        else:
            padded /= norm
        ops.append(GateOp("STATE_PREP", tuple(range(n_qubits)), tuple(padded.tolist())))

    elif encoding == "iqp":
        # H layer + diagonal RZ(x_j) + pairwise ZZ phase exp(-i * (x_j * x_k)/2 * Z_j Z_k)
        for j in range(n_qubits):
            ops.append(GateOp("H", (j,)))
            ops.append(GateOp("RZ", (j,), float(vec[j])))
        for j in range(n_qubits - 1):
            phi = float(vec[j] * vec[j + 1])
            ops.append(GateOp("CNOT", (j, j + 1)))
            ops.append(GateOp("RZ", (j + 1,), phi))
            ops.append(GateOp("CNOT", (j, j + 1)))

    elif encoding == "reuploading":
        # Single re-upload block (called once per variational layer in `build_vqc_tape`)
        for j in range(n_qubits):
            ops.append(GateOp("RY", (j,), float(vec[j])))
    else:
        raise ValueError(f"Unsupported encoding '{encoding}'.")

    return ops


def build_entanglement_ops(n_qubits: int, entanglement: str) -> list[GateOp]:
    """Emit two-qubit CNOT entangling layer (`entanglement='none'` emits 0 gates for Stage 4a)."""
    if entanglement not in SUPPORTED_ENTANGLEMENTS:
        raise ValueError(f"Unsupported entanglement '{entanglement}'. Expected {SUPPORTED_ENTANGLEMENTS}.")
    if entanglement == "none" or n_qubits < 2:
        return []
    ops = [GateOp("CNOT", (j, j + 1)) for j in range(n_qubits - 1)]
    if entanglement == "ring" and n_qubits > 2:
        ops.append(GateOp("CNOT", (n_qubits - 1, 0)))
    return ops


def build_vqc_tape(
    encoding: str,
    x: np.ndarray,
    weights: np.ndarray,
    n_qubits: int,
    n_layers: int,
    entanglement: str = "linear",
) -> list[GateOp]:
    """Construct full VQC gate tape (`weights` shape `(n_layers, n_qubits, 2)`)."""
    w = np.asarray(weights, dtype=np.float64).reshape(n_layers, n_qubits, 2)
    tape: list[GateOp] = []

    if encoding != "reuploading":
        tape.extend(build_encoding_ops(encoding, x, n_qubits))
    else:
        for j in range(n_qubits):
            tape.append(GateOp("H", (j,)))

    for layer in range(n_layers):
        if encoding == "reuploading":
            tape.extend(build_encoding_ops("reuploading", x, n_qubits))
        for j in range(n_qubits):
            tape.append(GateOp("RY", (j,), float(w[layer, j, 0])))
            tape.append(GateOp("RZ", (j,), float(w[layer, j, 1])))
        tape.extend(build_entanglement_ops(n_qubits, entanglement))

    return tape


def count_two_qubit_gates(tape: Sequence[GateOp]) -> int:
    """Return exact count of two-qubit entangling gates (`CNOT`) in `tape`."""
    return sum(1 for op in tape if op.name == "CNOT")


# --- Exact Big-Endian Tensor-Contraction Statevector Simulator (Matches PennyLane) ---

_INV_SQRT2 = 1.0 / math.sqrt(2.0)
_GATE_H = np.array([[_INV_SQRT2, _INV_SQRT2], [_INV_SQRT2, -_INV_SQRT2]], dtype=np.complex128)
_GATE_X = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)


def _gate_rx(theta: float) -> np.ndarray:
    c = math.cos(theta / 2.0)
    s = math.sin(theta / 2.0)
    return np.array([[c, -1j * s], [-1j * s, c]], dtype=np.complex128)


def _gate_ry(theta: float) -> np.ndarray:
    c = math.cos(theta / 2.0)
    s = math.sin(theta / 2.0)
    return np.array([[c, -s], [s, c]], dtype=np.complex128)


def _gate_rz(theta: float) -> np.ndarray:
    e_neg = np.exp(-0.5j * theta)
    e_pos = np.exp(0.5j * theta)
    return np.array([[e_neg, 0.0], [0.0, e_pos]], dtype=np.complex128)


def _apply_single_qubit_gate(state: np.ndarray, mat: np.ndarray, wire: int, n_qubits: int) -> np.ndarray:
    tensor = state.reshape((2,) * n_qubits)
    updated = np.tensordot(mat, tensor, axes=([1], [wire]))
    updated = np.moveaxis(updated, 0, wire)
    return updated.reshape(-1)


def _apply_cnot(state: np.ndarray, control: int, target: int, n_qubits: int) -> np.ndarray:
    tensor = state.reshape((2,) * n_qubits).copy()
    idx_ctrl1_t0 = [slice(None)] * n_qubits
    idx_ctrl1_t1 = [slice(None)] * n_qubits
    idx_ctrl1_t0[control] = 1
    idx_ctrl1_t0[target] = 0
    idx_ctrl1_t1[control] = 1
    idx_ctrl1_t1[target] = 1

    tmp = tensor[tuple(idx_ctrl1_t0)].copy()
    tensor[tuple(idx_ctrl1_t0)] = tensor[tuple(idx_ctrl1_t1)]
    tensor[tuple(idx_ctrl1_t1)] = tmp
    return tensor.reshape(-1)


def simulate_statevector(tape: Sequence[GateOp], n_qubits: int) -> np.ndarray:
    """Execute `tape` in exact big-endian wire order (`|q_0 q_1 ... q_{n-1}>`)."""
    state = np.zeros((1 << n_qubits,), dtype=np.complex128)
    state[0] = 1.0

    for op in tape:
        if op.name == "STATE_PREP":
            assert isinstance(op.param, tuple)
            state = np.asarray(op.param, dtype=np.complex128).copy()
        elif op.name == "H":
            state = _apply_single_qubit_gate(state, _GATE_H, op.wires[0], n_qubits)
        elif op.name == "X":
            state = _apply_single_qubit_gate(state, _GATE_X, op.wires[0], n_qubits)
        elif op.name == "RX":
            assert isinstance(op.param, (int, float))
            state = _apply_single_qubit_gate(state, _gate_rx(float(op.param)), op.wires[0], n_qubits)
        elif op.name == "RY":
            assert isinstance(op.param, (int, float))
            state = _apply_single_qubit_gate(state, _gate_ry(float(op.param)), op.wires[0], n_qubits)
        elif op.name == "RZ":
            assert isinstance(op.param, (int, float))
            state = _apply_single_qubit_gate(state, _gate_rz(float(op.param)), op.wires[0], n_qubits)
        elif op.name == "CNOT":
            state = _apply_cnot(state, op.wires[0], op.wires[1], n_qubits)
        else:
            raise ValueError(f"Unsupported GateOp '{op.name}'.")

    return state


def expectation_pauli_z(state: np.ndarray, wire: int, n_qubits: int) -> float:
    """Compute `<psi | Z_{wire} | psi>` in big-endian statevector ordering."""
    probs = (np.abs(state) ** 2).reshape((2,) * n_qubits)
    axes_other = tuple(i for i in range(n_qubits) if i != wire)
    marginal = np.sum(probs, axis=axes_other)  # [P(q_wire = 0), P(q_wire = 1)]
    return float(marginal[0] - marginal[1])


def evaluate_tape_expectation_z0(
    tape: Sequence[GateOp],
    n_qubits: int,
    prefer_pennylane: bool = True,
) -> float:
    """Evaluate `<Z_0>` via PennyLane `default.qubit` if available, else exact NumPy tensor engine."""
    if prefer_pennylane:
        try:
            import pennylane as qml

            dev = qml.device("default.qubit", wires=n_qubits)

            @qml.qnode(dev)
            def _qnode() -> float:
                for op in tape:
                    if op.name == "STATE_PREP":
                        qml.StatePrep(np.asarray(op.param, dtype=np.float64), wires=list(op.wires))
                    elif op.name == "H":
                        qml.Hadamard(wires=op.wires[0])
                    elif op.name == "X":
                        qml.PauliX(wires=op.wires[0])
                    elif op.name == "RX":
                        qml.RX(float(op.param), wires=op.wires[0])  # type: ignore[arg-type]
                    elif op.name == "RY":
                        qml.RY(float(op.param), wires=op.wires[0])  # type: ignore[arg-type]
                    elif op.name == "RZ":
                        qml.RZ(float(op.param), wires=op.wires[0])  # type: ignore[arg-type]
                    elif op.name == "CNOT":
                        qml.CNOT(wires=list(op.wires))
                return qml.expval(qml.PauliZ(0))

            return float(_qnode())
        except ImportError:
            pass

    sv = simulate_statevector(tape, n_qubits)
    return expectation_pauli_z(sv, wire=0, n_qubits=n_qubits)
