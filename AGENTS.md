# AGENTS.md — Agentic Engineering Guide & Scientific Guardrails

This repository (`ali-320/hybrid-QNN`) is an **agent-assisted, multi-contributor research codebase** for the NUST SEECS Final Year Project: **Quantum-Aided Drug Discovery (A Hybrid Classical–Quantum Classifier for Molecular Bioactivity)**.

	Every AI coding agent (Claude Code, OpenCode, Cursor, Codex, GitHub Copilot, Windsurf) and human contributor **must** preserve the repository integrity, stage interface contracts, and pre-registered scientific rules below.

---

## 1. Non-Negotiable Repository & Scientific Invariants

1. **Preserve Core Protocol & Reference Documents:**
   - Never delete or silently overwrite pre-registered protocol files (`docs/PREREGISTRATION_AND_PROTOCOL.md`, `configs/experiment_default.toml`) or core project documentation (`README.md`, `Fundings.md`) without explicit user instruction.
2. **Zero Data Leakage (Strict Train-Only Fitting):**
   - Document-level / scaffold train–validation–test split indices (`Stage 1`) are generated **before** any feature scaling, imputation, PCA, or feature-importance ranking.
   - `PCA`, `StandardScaler`, L2 normalizers, and XGBoost feature selectors (`Stage 3`) **must** call `.fit()` on `train` indices only and `.transform()` on `val`/`test`.
3. **Fair Classical Controls (No Quantum Cherry-Picking):**
   - All four mandatory classical baselines (**Logistic Regression**, **Random Forest**, **XGBoost**, **ChemProp**) must run on the **exact same split indices and random seeds** as the VQC (`Stage 5`).
   - Always evaluate classical baselines on **both**:
     1. The identical reduced $d$-dimensional quantum input features (isolating classifier capability), and
     2. Full 2048-bit Morgan/ECFP4 + physicochemical descriptors (quantifying the classical compression loss documented by Dorsey et al., 2024).
   - **Never** use synthetic oversampling (e.g., SMOTE) on fingerprints; handle class imbalance ($<10\%$ minority class) strictly via deterministic class weights so quantum and classical models observe identical label distributions.
4. **Simulator-First, Hardware-Last (Protect QPU Quota):**
   - **Never** submit training loops, hyperparameter sweeps, or unverified circuits to real IBM Quantum QPUs.
   - All training and ablations run on PennyLane simulators (`default.qubit`, `lightning.qubit`, `lightning.gpu`, `lightning.kokkos`).
   - Before any IBM Quantum Runtime submission (`Stage 6`), a unit test **must** verify that the PennyLane circuit and transpiled/reconstructed Qiskit circuit yield identical statevector expectation values within `atol=1e-6`, followed by a local `Qiskit Aer` noise-model rehearsal.
5. **Honest Reporting (No Metric Suppression):**
   - Report AUROC, F1, and MCC with 95% confidence intervals across all runs—even when Logistic Regression or XGBoost outperforms the VQC or when entanglement-off matches entanglement-on. Negative or null quantum advantage under rigorous controls is a valid, publishable Objective O2/O5 result.
6. **Secret & Data Hygiene:**
   - Never hardcode `IBM_QUANTUM_TOKEN` or commit `.env` files, raw ChEMBL dumps (`data/raw/`), or multi-megabyte model binaries. Read credentials exclusively from environment variables.

---

## 2. Architecture & Stage Boundaries Map

Tasks are **not** tied to fixed individual owners; any team member or AI agent may work on any stage. Isolation and parallel collaboration are enforced via clean stage contracts (`docs/ARCHITECTURE_AND_INTERFACES.md`):

| Stage | Package Path | Responsibility & Boundary |
| :--- | :--- | :--- |
| **Stage 1** | `src/hybrid_qnn/ingestion/` | ChEMBL retrieval (`CHEMBL203`, `CHEMBL4523583`), `(molecule, assay)` median pIC50 deduplication, binary thresholding, leakage-free split index generation. |
| **Stage 2** | `src/hybrid_qnn/featurization/` | RDKit SMILES sanitization, 2048-bit Morgan/ECFP4 fingerprints, physicochemical descriptors, Lipinski RO5 / ADMET filtering. |
| **Stage 3** | `src/hybrid_qnn/selection/` | Train-only reduction to $d \in [8, 30]$ features (core laptop targets: $8, 12, 16$; HPC ceiling: $30$); L2 normalization helper for amplitude encoding. |
| **Stage 4** | `src/hybrid_qnn/quantum/` | 5 feature maps (`basis`, `angle`, `amplitude`, `iqp`, `reuploading`), VQC ansatz + PyTorch training loop, barren-plateau-safe initialization, and `QSVC` quantum-kernel baseline (`Stage 4b`). |
| **Stage 4a** | `src/hybrid_qnn/quantum/` | Controlled ablations: `entanglement=True` vs `entanglement=False` and feature-map swap under fixed splits/seeds. |
| **Stage 5** | `src/hybrid_qnn/baselines/` | Logistic Regression, Random Forest, XGBoost, and ChemProp wrappers trained on identical splits. |
| **Stage 6** | `src/hybrid_qnn/hardware/` | PennyLane$\leftrightarrow$Qiskit gate/parameter bridge, parity verification (`1e-6`), Aer noise rehearsal, IBM Quantum Runtime execution, ZNE / resilience mitigation ablation. |
| **Cross-Cutting** | `src/hybrid_qnn/evaluation/` & `reproducibility/` | AUROC / F1 / MCC + 95% bootstrap CIs, train-fraction curves ($10\%, 25\%, 50\%, 100\%$), fidelity-gap tables, run manifests. |

**Agent Collaboration Rule:** Whenever modifying a stage, verify against `docs/ARCHITECTURE_AND_INTERFACES.md` that upstream inputs and downstream outputs remain schema-compatible.

---

## 3. Standard Commands

```bash
# Run test suite (on Windows outside an activated .venv, use `py -3.11 -m pytest`)
pytest

# Run a single test file
pytest tests/test_config_contract.py -v

# Lint and format check (when ruff is installed)
ruff check src/ tests/
ruff format --check src/ tests/
```

### Git / Network Note (Windows & Campus Network)
- This repository's `origin` points to `https://github.com/ali-320/hybrid-QNN.git` (`main` tracks `origin/main`).
- On networks where IPv6 or post-quantum TLSv1.3 ClientHello packets stall, `.git/config` uses `http.sslBackend = schannel` and `http.version = HTTP/1.1`. Always pass `-4` (`git pull -4`, `git fetch -4`, `git push -4`) if standard IPv6 resolution hangs.

---

## 4. Required Reading Before Implementing Major Features

1. [`configs/experiment_default.toml`](configs/experiment_default.toml) — Pre-registered constants, targets, seeds, qubit counts, and thresholds.
2. [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) — P1–P6 roadmap, G1–G4 defence gates, and risk mitigations.
3. [`docs/PREREGISTRATION_AND_PROTOCOL.md`](docs/PREREGISTRATION_AND_PROTOCOL.md) — Exact curation rules, baseline rules, hardware constraints, and literature-grounded safeguards.
4. [`docs/ARCHITECTURE_AND_INTERFACES.md`](docs/ARCHITECTURE_AND_INTERFACES.md) — Data schemas and artifact contracts between stages.
