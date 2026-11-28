# Master Project Plan, Milestones & Risk Register

**Project:** Quantum-Aided Drug Discovery (A Hybrid Classical–Quantum Classifier for Molecular Bioactivity)  
**Institution:** School of Electrical Engineering and Computer Science (SEECS), NUST  
**Advisors:** Dr. Hashir Moheed Kiani (Advisor) · Maajid Maqbool (Co-Advisor)  
**Team Members:** Muhammad Hassan Ali (`456628`) · Faisal Iqbal (`478364`) · Abdul Hadi Asad (`464594`)

---

## 1. Guiding Engineering Discipline

Development follows four strict sequencing rules established in our Proposal Defence:

1. **Data Before Quantum:** Complete ChEMBL curation, leakage-free splits, RDKit featurization, and all four classical baselines *before* claiming or tuning headline quantum comparisons.
2. **Simulator Before Hardware:** Run 100% of training, architecture sweeps, and component ablations on PennyLane simulators (`default.qubit` / `lightning.qubit` / `lightning.gpu` / `lightning.kokkos`). Real IBM Quantum hardware is invoked exclusively for the frozen final circuit (`Stage 6`).
3. **Ablation as Design Principle:** Treat every quantum choice (feature-map family, entanglement presence, circuit depth, qubit count, error mitigation) as an explicit experimental variable with a controlled comparison—never a convenience pick.
4. **Pre-Registration & Full Transparency:** Lock metrics, splits, and thresholds prior to final evaluation (`configs/experiment_default.toml`) and report all results with 95% confidence intervals regardless of whether quantum outperforms, ties, or trails classical baselines.

---

## 2. Phase-by-Phase Execution Plan (P1 – P6)

*Note: Work across all phases is shared flexibly across the team rather than locked to individual owners. Handoffs between phases are governed by the data contracts in Section 3.*

### Phase 1 (P1) — Proposal & Architectural Foundation *(Oct 2026 — Completed)*
- **Milestone Gate:** **G1 Proposal Defence** *(Completed)*
- **Completed Deliverables:**
  - Formal 18-page FYP Proposal Document & 12-slide G1 Defence Presentation.
  - Live interactive 3D architecture visualization ([Tech-3ree Architecture](https://ali-320.github.io/TechThree/architecture2.html)).
  - Initial ChEMBL extraction proof-of-concept and PennyLane VQC simulator prototype.
  - Post-G1 literature & hardware audit (refining encoding roadmap and active IBM Heron/Eagle QPU fleet checks).

---

### Phase 2 (P2) — Classical Cheminformatics Pipeline & Baselines *(Oct 2026 – Feb 2027)*
- **Tasks:**
  1. **P2.1 — ChEMBL Extraction & Curation (`ingestion/`):**
     - Pull IC50/EC50 records for **EGFR (`CHEMBL203`)** and **SARS-CoV-2 Mpro (`CHEMBL4523583`)**.
     - Convert standard values to $\text{pIC}_{50} / \text{pChEMBL}$; drop missing SMILES and non-standard units; deduplicate by `(molecule_chembl_id, assay_chembl_id)` retaining median $\text{pIC}_{50}$.
     - Apply pre-registered binary labels ($\text{pIC}_{50} \ge 6.0$ for EGFR; documented literature cutoff for Mpro).
  2. **P2.2 — Leakage-Controlled Splits & Audits (`ingestion/`):**
     - Assign deterministic **document-level** and **Bemis–Murcko scaffold** `train / val / test` split indices *before* any featurization or scaling.
     - Run automated assay/scaffold overlap leakage checks.
  3. **P2.3 — RDKit Featurization & Pre-Filtering (`featurization/` & `selection/`):**
     - Compute 2048-bit Morgan/ECFP4 fingerprints + physicochemical descriptors; apply Lipinski Rule of Five & ADMET filters.
     - Fit `PCA` and `XGBoost` feature-importance selectors **strictly on `train` split** to produce $d \in \{8, 12, 16\}$ core qubit feature sets (and $d \in \{20, 24, 30\}$ scaling sets).
  4. **P2.4 — Classical Control Suite (`baselines/`):**
     - Train **Logistic Regression** (mandatory sanity control), **Random Forest**, **XGBoost**, and **ChemProp (D-MPNN)** on identical split indices and seeds—both on full 2048-bit + descriptor features and on the reduced $d$-dim quantum input features.
- **Deliverable Gate:** **Baseline Table Freeze (Dev)** — Versioned split indices, feature matrices, and classical benchmark table locked before final quantum evaluation.

---

### Phase 3 (P3) — Quantum Pipeline, Kernel Comparison, Sweeps & Ablations *(Dec 2026 – Mar 2027)*
- **Tasks:**
  1. **P3.1 — Five Feature Maps, Variational Ansatz & Quantum Kernel Arm (`quantum/`):**
     - Implement all five first-class encodings: **Basis**, **Angle**, **Amplitude** (L2-normalized), **IQP (`ZZFeatureMap` equivalent)**, and **Data Re-uploading**.
     - Build shallow, barren-plateau-aware variational ansatzes (`VQC`) with near-identity initialization + PyTorch/PennyLane integration, alongside a **Quantum Kernel SVM (`QSVC`)** baseline on identical feature maps.
  2. **P3.2 — Simulator Sweeps (`quantum/`):**
     - Run controlled width ($8, 12, 16$ core qubits; up to $24\text{–}30$ on GPU/DGX) and depth sweeps on validation splits.
  3. **P3.3 — Component Ablations (`quantum/` — Objective O5):**
     - **Entanglement-ON vs. Entanglement-OFF** ablation (removing entangling CNOT/CZ layers while keeping single-qubit gates and parameter counts matched/logged).
     - **Feature-Map Swap** ablation on identical splits and ansatzes.
  4. **P3.4 — Sample-Efficiency Curves (`evaluation/` — Objective O3):**
     - Evaluate VQC vs. classical baselines at $10\%, 25\%, 50\%, 100\%$ stratified fractions of the training split.
- **Deliverable Gate:** **Headline Simulator Evaluation & Single Frozen Circuit Selection** (weights + architecture frozen for Stage 6).

---

### Phase 4 (P4) — IBM Quantum Hardware Validation *(Jan – Mar 31, 2027)*
- **Milestone Gate:** **G2 Milestone (March 31, 2027)**
- **Tasks:**
  1. **P4.1 — PennyLane $\leftrightarrow$ Qiskit Bridge & Parity Verification (`hardware/`):**
     - Export frozen circuit weights to Qiskit 1.x/2.x and pass automated statevector expectation-value parity test (`atol <= 1e-6`).
  2. **P4.2 — Device-Noise Rehearsal (`hardware/`):**
     - Rehearse execution on `Qiskit Aer` calibrated with target IBM backend noise models (`ideal_sim` vs. `noisy_sim` prediction).
  3. **P4.3 — QPU Execution & Error Mitigation Ablation (`hardware/` — Objective O4):**
     - Transpile frozen shallow circuit ($8\text{–}12$ hardware-optimal qubits, within $\le 30$ ceiling) to native gate set of active IBM Open Plan QPU (Heron/Eagle fleet confirmed live at run time, e.g., `ibm_kingston`).
     - Execute stratified test batch within Open Plan quota ($10\text{ min / 28 days} + 180\text{-min}$ promotion) with **Zero-Noise Extrapolation (ZNE / IBM Runtime resilience)** toggled **ON** vs. **OFF**, logging calibration snapshot and transpiled circuit depth/2Q-gate count.
     - Compute simulator-to-hardware fidelity gap $|\text{AUC}_{\text{sim}} - \text{AUC}_{\text{hw}}|$ (stretch target: $\le 10\%$).

---

### Phase 5 (P5) — Cross-Target Validation & Synthesis *(Apr 1 – Apr 12, 2027)*
- **Milestone Gate:** **G3 Milestone (April 12, 2027)**
- **Tasks:**
  - Cross-target comparison (EGFR vs. SARS-CoV-2 Mpro) and synthesis of the empirical *"When Does Quantum Help?"* decision matrix (data regime, compression loss vs. Hilbert-space expressibility, NISQ noise threshold).

---

### Phase 6 (P6) — Final Report, Open-Source Release, Open House & Paper Submission *(Apr 12 – Apr 16+, 2027)*
- **Milestone Gate:** **G4 Final Submission (April 16, 2027) & IEEE QCE 2027 / arXiv Submission**
- **Tasks:**
  - Complete end-to-end reproducibility verification (regenerating all tables and plots from clean checkout).
  - Finalize FYP thesis report and interactive screening demo for NUST SEECS Open House.
  - Execute the **Research Publication Track (`paper/`)**:
    1. *Nov–Dec 2026:* Lock `IEEEtran` Overleaf template, `paper/references.bib`, storyboard (`paper/STORYBOARD_AND_TABLES.md`), and draft Section III (Methodology).
    2. *Jan–Feb 2027:* Complete Section II (Related Work + Table I) and multi-seed (`42, 123, 456`) EGFR & Mpro sweeps.
    3. *Mar 2027:* Populate Section IV (Tables II–III, Figures 2–5) including 3-tier QPU $\pm$ ZNE fidelity results.
    4. *Apr 2027:* Submit technical benchmark manuscript to **IEEE Quantum Week (QCE 2027)** + upload **arXiv preprint** (`quant-ph`, `cs.LG`, `q-bio.BM`), followed by extended journal track (*Quantum Machine Intelligence* / *Digital Discovery*).

---

## 3. Collaborative Workflow & Stage Handoff Contracts

Work is coordinated around decoupled pipeline layers (`docs/ARCHITECTURE_AND_INTERFACES.md`) so anyone can contribute to any layer without blocking parallel tasks:

| Pipeline Layer                   | Packages (`src/hybrid_qnn/`)                               | Upstream Input                                              | Downstream Handoff Artifact                                                                                               |
| :------------------------------- | :--------------------------------------------------------- | :---------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------ |
| **Classical Data & Controls**    | `ingestion/`, `featurization/`, `selection/`, `baselines/` | Raw ChEMBL API records & `experiment_default.toml`          | Curated tables, locked `train/val/test` split indices, full & $d$-dim feature matrices, frozen classical baseline metrics |
| **Quantum Modeling & Ablations** | `quantum/`                                                 | Locked $d$-dim feature matrices & `experiment_default.toml` | Trained VQC checkpoints, encoding & entanglement ablation logs                                                            |
| **Hardware Validation**          | `hardware/`                                                | Frozen VQC checkpoint & stratified test split               | Parity-verified Qiskit circuits, Aer noise rehearsal logs, QPU $\pm$ ZNE execution & calibration snapshots                |
| **Evaluation & Provenance**      | `evaluation/`, `reproducibility/`                          | Classical, simulator, ablation, and QPU prediction files    | Sample-efficiency curves, 95% CI benchmark tables, fidelity-gap tables, `run_manifest.json`                               |

---

## 4. Active Risk Register & Mitigations

| Risk | Likelihood | Impact | Pre-Registered Mitigation |
| :--- | :---: | :---: | :--- |
| **Dimensionality compression ($2048 \rightarrow d$) destroys signal before VQC (Dorsey 2024 failure mode)** | High | High | Benchmark classical baselines on *both* full 2048-bit ECFP4 and identical $d$-dim features; combine physicochemical descriptors with selected bits so compression loss and quantum effect are quantified separately. |
| **VQC underperforms tuned classical baselines** | High *(literature-precedented)* | Medium | Objectives O2 & O5 explicitly frame rigorous, honest comparison (positive or negative) as a primary scientific deliverable. |
| **Barren plateaus stall VQC optimization** | Medium | Medium | Restrict core runs to $8\text{–}16$ qubits, shallow circuit depth, near-identity initialization, and local Pauli observables. |
| **NISQ hardware noise degrades accuracy** | Medium | Medium | Shallow hardware circuits ($8\text{–}12$ qubits), native-gate transpilation with minimal 2Q gates, Qiskit Aer noise rehearsal prior to QPU submission, and ZNE + readout mitigation ablation. |
| **ChEMBL assay noise or split leakage corrupts evaluation** | Medium | High | Deduplicate by `(molecule, assay)` median $\text{pIC}_{50}$; assign document/scaffold splits *before* any modelling; automated zero-overlap split unit tests; class weighting instead of synthetic oversampling. |
| **IBM Open Plan QPU quota exhausted or fleet changes** | Low | Medium | Simulator-first policy; confirm active Open Plan backend at run time (e.g., Heron-class `ibm_kingston` or active Eagle/Heron processor); batch stratified ~200-molecule hardware test set inside one Runtime session. |
| **Framework API churn across semesters** | Medium | Low | Pin Python 3.11 + exact package versions in `requirements.txt`, maintain PennyLane$\leftrightarrow$Qiskit parity unit test (`atol=1e-6`). |
