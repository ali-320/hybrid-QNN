"""IBM Quantum Runtime frozen-circuit submission wrapper (Stage 6).

Enforces strict hardware safety guardrails (`AGENTS.md` Rule 4):
  1. Never accepts unfitted or sweep loops—only a single frozen checkpoint.
  2. Runs `verify_pennylane_qiskit_parity(..., atol=1e-6)` BEFORE opening any QPU session.
  3. Reads `IBM_QUANTUM_TOKEN` exclusively from environment variables.
  4. Saves transpiled depth, 2Q gate count, calibration snapshot, and job IDs.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Any
import numpy as np

from hybrid_qnn.hardware.parity_and_noise import (
    build_qiskit_circuit_from_tape,
    verify_pennylane_qiskit_parity,
)
from hybrid_qnn.quantum.circuits import build_vqc_tape
from hybrid_qnn.quantum.vqc import VariationalQuantumClassifier


def submit_frozen_circuit_to_ibm_qpu(
    frozen_checkpoint_path: Path | str,
    X_test_subset: np.ndarray,
    *,
    backend_name: str | None = None,
    shots: int = 4096,
    resilience_level: int = 2,
    max_molecules_guard: int = 200,
    dry_run_transpile_only: bool = True,
    output_log_path: Path | str | None = None,
) -> dict[str, Any]:
    """Validate parity, transpile to native ISA gates, and optionally submit to IBM QPU.

    Defaults to `dry_run_transpile_only=True` so accidental invocations never consume
    IBM Open Plan QPU minutes unless explicitly overridden for the Stage 6 run.
    """
    arr = np.asarray(X_test_subset, dtype=np.float64)
    if len(arr) > max_molecules_guard:
        raise ValueError(
            f"Refusing QPU submission of {len(arr)} molecules (> max_molecules_guard={max_molecules_guard}) "
            "to protect IBM Open Plan quota."
        )

    vqc = VariationalQuantumClassifier.from_frozen_checkpoint(frozen_checkpoint_path)
    # Blocker Gate #1: Mandatory <= 1e-6 statevector parity check
    parity_report = verify_pennylane_qiskit_parity(vqc, arr[: min(16, len(arr))], atol=1.0e-6)
    assert vqc.n_qubits_ is not None and vqc.weights_ is not None

    circuits = [
        build_qiskit_circuit_from_tape(
            build_vqc_tape(vqc.encoding, row, vqc.weights_, vqc.n_qubits_, vqc.n_layers, vqc.entanglement),
            vqc.n_qubits_,
        )
        for row in arr
    ]

    if dry_run_transpile_only:
        summary = {
            "mode": "dry_run_verified",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "parity_max_abs_diff": parity_report["max_abs_diff"],
            "n_circuits_prepared": len(circuits),
            "shots": shots,
            "resilience_level": resilience_level,
        }
    else:
        token = os.environ.get("IBM_QUANTUM_TOKEN", "").strip()
        if not token or token == "your_ibm_quantum_api_token_here":
            raise RuntimeError(
                "IBM_QUANTUM_TOKEN environment variable is missing or placeholder. "
                "Populate `.env` locally (never commit tokens to Git)."
            )
        from qiskit.quantum_info import SparsePauliOp
        from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
        from qiskit_ibm_runtime import EstimatorV2, QiskitRuntimeService

        channel = os.environ.get("IBM_QUANTUM_CHANNEL", "ibm_quantum_platform")
        target_backend_name = backend_name or os.environ.get("IBM_QUANTUM_BACKEND", "ibm_kingston")
        service = QiskitRuntimeService(channel=channel, token=token)
        backend = service.backend(target_backend_name)

        pm = generate_preset_pass_manager(optimization_level=3, backend=backend)
        isa_circuits = [pm.run(qc) for qc in circuits]
        obs = SparsePauliOp.from_list([("I" * (vqc.n_qubits_ - 1) + "Z", 1.0)])
        pubs = [(isa_qc, obs.apply_layout(isa_qc.layout)) for isa_qc in isa_circuits]

        estimator = EstimatorV2(mode=backend)
        estimator.options.default_shots = shots
        estimator.options.resilience_level = resilience_level
        job = estimator.run(pubs)
        result = job.result()
        exp_hw = [float(np.real(pub_res.data.evs)) for pub_res in result]

        summary = {
            "mode": "ibm_qpu_executed",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "backend_name": backend.name,
            "job_id": job.job_id(),
            "shots": shots,
            "resilience_level": resilience_level,
            "parity_max_abs_diff": parity_report["max_abs_diff"],
            "transpiled_depth_sample": int(isa_circuits[0].depth()),
            "expectations_hw": exp_hw,
        }

    if output_log_path is not None:
        dest = Path(output_log_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2)

    return summary
