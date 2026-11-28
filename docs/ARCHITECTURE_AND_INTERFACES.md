# System Architecture, Stage Contracts & Artifact Schemas

To enable three teammates and multiple AI coding agents (Claude Code, OpenCode, Cursor, Copilot) to develop concurrently without breaking downstream code, every stage in `src/hybrid_qnn/` communicates through explicit, versioned data contracts.

---

## 1. End-to-End Data Flow

```text
[ChEMBL API]
     │
     ▼  Stage 1: src/hybrid_qnn/ingestion/
data/curated/<target>_curated.csv + artifacts/splits/<target>_splits.json
     │
     ▼  Stage 2: src/hybrid_qnn/featurization/
data/features/<target>_full_features.npz + metadata JSON
     │
     ▼  Stage 3: src/hybrid_qnn/selection/        (Fit ONLY on train indices!)
data/features/<target>_selected_d<k>.npz
     │
     ├────────────────────────────────────────────┐
     ▼  Stages 4, 4a & 4b: src/hybrid_qnn/quantum/ ▼  Stage 5: src/hybrid_qnn/baselines/
artifacts/checkpoints/{vqc,qsvc}_<run_id>.json  artifacts/runs/classical_<run_id>.json
     │                                            │
     ▼  Stage 6: src/hybrid_qnn/hardware/         │
   (1e-6 Parity -> Qiskit Aer Noise -> IBM QPU)   │
artifacts/runs/qpu_<run_id>.json                  │
     │                                            │
     └────────────────────┬───────────────────────┘
                          ▼  Evaluation, Provenance & Paper Layer (`evaluation/`, `paper/`)
                    artifacts/tables/benchmark_summary.csv + plots/*.pdf + run_manifest.json
```

---

## 2. Stage-by-Stage Interface Contracts

### Stage 1 — Curated Dataset & Split Manifest (`ingestion/`)

1. **Curated Table (`data/curated/<target_key>_curated.csv`):**
   - Required columns:
     - `molecule_chembl_id` (`str`, unique per target after deduplication)
     - `canonical_smiles` (`str`, RDKit-sanitized canonical SMILES)
     - `pIC50_median` (`float`, median $-\log_{10}(\text{IC}_{50}\text{ [M]})$)
     - `label` (`int`, `1` if active above pre-registered cutoff else `0`)
	     - `doc_id` (`str` or `in1`t`, primary ChEMBL document ID for leakage auditing)
     - `scaffold_smiles` (`str`, Bemis–Murcko scaffold SMILES)
     - `n_measurements` (`int`, count of raw records aggregated)

2. **Immutable Split Index Manifest (`artifacts/splits/<target_key>_<split_strategy>_seed<seed>.json`):**
   ```json
   {
     "target_key": "egfr",
     "chembl_id": "CHEMBL203",
     "split_strategy": "scaffold",
     "seed": 42,
     "threshold_pIC50": 6.0,
     "counts": {"train": 3500, "val": 750, "test": 750},
     "positive_rate": {"train": 0.54, "val": 0.53, "test": 0.54},
     "molecule_ids": {
       "train": ["CHEMBL...", "..."],
       "val": ["CHEMBL...", "..."],
       "test": ["CHEMBL...", "..."]
     }
   }
   ```
   **Contract Invariant:** `set(train) & set(val) == set()`, `set(train) & set(test) == set()`, and `set(val) & set(test) == set()`.

---

### Stage 2 — Classical Feature Matrix (`featurization/`)

- **Output (`data/features/<target_key>_full_features.npz` + `.meta.json`):**
  - `molecule_ids`: 1D string array aligned row-for-row with curated dataset.
  - `ecfp4`: `uint8` / `float32` array of shape `(N, 2048)` (`radius=2`, `nBits=2048`).
  - `descriptors`: `float32` array of shape `(N, M)` containing physicochemical RDKit descriptors.
  - `labels`: `int64` array of shape `(N,)`.
  - `lipinski_pass`: `bool` array of shape `(N,)` (drug-likeness audit flag).

---

### Stage 3 — Reduced Quantum-Ready Feature Set (`selection/`)

- **Output (`data/features/<target_key>_d<d>_<method>_seed<seed>.npz`):**
  - `X_train`, `X_val`, `X_test`: `float64` arrays of shape `(N_split, d)` scaled to angle-safe domain (e.g., $[0, \pi]$ or $[-\pi, \pi]$) for rotation/IQP maps.
  - `X_train_l2`, `X_val_l2`, `X_test_l2`: L2-normalized arrays ($\|\mathbf{x}\|_2 = 1$) for `AmplitudeEmbedding`.
  - `y_train`, `y_val`, `y_test`: `int64` label arrays.
  - `selector_metadata`: JSON sidecar recording explained variance / selected feature names and confirming `fit_split == "train"`.

---

### Stages 4 & 4a — Quantum Encoding, VQC & Ablations (`quantum/`)

- **Standard Function Signatures (Target API):**
  - `build_feature_map(encoding: str, features: Tensor, wires: Sequence[int], **kwargs) -> None`
    - Supported `encoding` values: `"angle"`, `"amplitude"`, `"iqp"`, `"basis"`, `"reuploading"`.
  - `build_ansatz(weights: Tensor, wires: Sequence[int], n_layers: int, entanglement: str = "linear") -> None`
    - Supported `entanglement` values: `"linear"`, `"ring"`, `"full"`, `"none"` (`"none"` executes the Stage 4a entanglement-off ablation).
- **Frozen Circuit Artifact (`artifacts/checkpoints/frozen_vqc_<target_key>.json`):**
  - Stores `encoding`, `n_qubits`, `n_layers`, `entanglement`, `observable`, `weights` (serialized `float64` list), `decision_threshold`, `pennylane_version`, and `seed`—everything Stage 6 needs to rebuild the exact circuit in Qiskit without retraining.

---

### Stage 5 — Classical Baseline Predictions (`baselines/`)

- Every classical baseline (`logistic_regression`, `random_forest`, `xgboost`, `chemprop`) outputs standardized prediction arrays on `val` and `test`:
  - `molecule_ids`, `y_true`, `y_prob` (`float64` predicted active probabilities in $[0, 1]$), `y_pred` (`int64`), `n_parameters` / model complexity metadata, and `feature_view` (`"full_ecfp4_desc"` vs. `"reduced_d<k>"`).

---

### Stage 6 — Qiskit Parity & Hardware Execution (`hardware/`)

1. **Parity Gate Requirement:**
   - Given a `frozen_vqc_<target_key>.json` checkpoint and $K \ge 16$ test vectors, `verify_pennylane_qiskit_parity()` must assert:
     $$\max_i |\langle Z \rangle_{\text{PennyLane}}(\mathbf{x}_i) - \langle Z \rangle_{\text{QiskitStatevector}}(\mathbf{x}_i)| \le 10^{-6}$$
2. **Hardware Run Log (`artifacts/runs/qpu_<target_key>_<timestamp>.json`):**
   - Must log: `backend_name`, `job_ids`, `shots`, `mitigation_mode` (`"none"` vs. `"zne"`), `transpiled_depth`, `transpiled_2q_gates`, `calibration_snapshot` (median T1, T2, readout error, 2Q error at run time), `y_prob_sim`, `y_prob_noisy_sim`, `y_prob_hw`, and `fidelity_gap_auroc`.

---

## 3. Vertical Reproducibility Manifest (`reproducibility/`)

Every experiment runner writes a `run_manifest.json` alongside its metrics table containing:
- `run_id` (timestamp + short UUID)
- `git_commit_sha` and `git_dirty` boolean
- `config_sha256` (SHA-256 hash of the TOML/YAML config used)
- `seed`
- `python_version` and pinned versions of `rdkit`, `pennylane`, `torch`, `qiskit`, `scikit-learn`, `xgboost`, `chemprop`, `mitiq`
- `metrics` (`auroc`, `f1`, `mcc`, and 95% bootstrap CI bounds `[ci_low, ci_high]`).
