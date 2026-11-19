# CLAUDE.md — Claude Code Instructions

Welcome to **`ali-320/hybrid-QNN`** — NUST SEECS Final Year Project: **Quantum-Aided Drug Discovery (A Hybrid Classical–Quantum Classifier for Molecular Bioactivity)**.

Read [`AGENTS.md`](AGENTS.md) first for the full stage boundaries and scientific guardrails. Follow those rules strictly in every session.

---

## Quick Context for Claude

- **Goal:** Build and benchmark a two-stage hybrid screening pipeline (`ChEMBL -> RDKit + Lipinski/ADMET -> Feature Selection -> PennyLane VQC -> IBM Quantum QPU`) on **EGFR (`CHEMBL203`)** and **SARS-CoV-2 Mpro (`CHEMBL4523583`)** against **4 tuned classical baselines** (Logistic Regression, Random Forest, XGBoost, ChemProp).
- **Audiences:** This repository is developed collaboratively by the project team (with no fixed per-person module locks), demonstrated to academic supervisors (**Dr. Hashir Moheed Kiani**, **Maajid Maqbool**), and read by external research collaborators. Keep code clean, modular, deterministic, and free of quantum hype.
- **Protected Files:** Do **not** silently alter or overwrite `Fundings.md`, `docs/PREREGISTRATION_AND_PROTOCOL.md`, or `configs/experiment_default.toml` unless explicitly instructed.

---

## Critical Engineering Rules

1. **No Data Leakage:** Split assignment (`document` / `scaffold` split) happens in Stage 1 before any preprocessing. Fit scalers, normalizers, PCA, and feature selectors **strictly on `train` indices**.
2. **Guard Against Compression Loss (Dorsey 2024 Failure Mode):** Whenever evaluating quantum models on $d \in [8, 30]$ selected features, ensure classical baselines are benchmarked on **both** the identical $d$ features and the full 2048-bit ECFP4 + descriptor representation.
3. **Hardware Safety:** Never send training or sweep jobs to real IBM Quantum hardware. Only a single frozen circuit goes to QPU in Stage 6 **after** passing:
   - PennyLane $\leftrightarrow$ Qiskit expectation-value equivalence test (`atol=1e-6`), and
   - `Qiskit Aer` device-noise simulation rehearsal.
4. **Compute Sizing:** Core sweeps target **8, 12, and 16 qubits** (laptop CPU / 4 GB GPU feasible via PennyLane `default.qubit` / `lightning.qubit` / `lightning.gpu`). Reserve **20–30 qubits** for HPC / DGX runs.
5. **Reproducibility:** Load defaults from `configs/experiment_default.toml`, fix all random seeds (`python`, `numpy`, `torch`, `scikit-learn`), and write run manifests for every generated result table.

---

## Commands & Workflow

- **Run tests:** `pytest` (or `py -3.11 -m pytest` on Windows before `.venv` activation)
- **Git network tip:** On campus Wi-Fi where IPv6 stalls, run `git pull -4` / `git push -4`.
- **Custom Slash Commands:**
  - `/check-protocol` — Audit staged/recent code against pre-registered leakage, baseline-fairness, and QPU-safety rules.
  - `/project-status` — Generate a concise progress report mapped to Phases P1–P6 and Objectives O1–O6 for team syncs or supervisor reviews.
