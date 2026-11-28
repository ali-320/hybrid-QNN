# Paper Storyboard: Exact Tables & Figures Specification

Every experiment in `src/hybrid_qnn/` maps directly to one of the **3 Tables** and **5 Figures** below. No orphan experiments; no manually typed numbers.

---

## Table I — Positioning Against Prior Molecular QML & Benchmarking Literature
- **Placement:** End of Section II (*Related Work*).
- **Purpose:** Visually demonstrates why our study occupies the exact intersection between molecular drug-discovery pipelines and post-2024 rigorous QML benchmarking.
- **Columns:**
  `Study` | `Task & Target` | `Quantum Paradigm` | `Encodings Studied` | `Leakage-Safe Group Split` | `Tuned Classical Controls (incl. LR/GNN)` | `Compression Loss Isolated` | `Entanglement Ablation` | `QPU Fidelity ± Mitigation`
- **Rows:**
  1. Bhatia et al. (2023) — ADME-Tox, QSVC
  2. Dorsey et al. (2024) — ChEMBL Antimalarial, Autoencoder + VQC
  3. Bowles, Ahmed & Schuld (2024) — 160 Generic Datasets, 12 QML Models
  4. Pallavi et al. / QKDTI (2025) — DTI (DAVIS/KIBA), Quantum Kernel SVM
  5. Sheoran et al. (2025) — Generic Tabular Benchmarks, QSVM/QkNN/VQC
  6. Garg & Garg (2026) — 10 ChEMBL/BindingDB Targets (Scaffold Splits, Sim-Only, Asymmetric Dims)
  7. Giraldo et al. / Q²SAR & EME-QPU (2025–26) — DYRK1A Kinase, QMKL-SVM & QPU Projected Vectors (`ibm_boston`, Unmitigated)
  8. **This Work (`hybrid-QNN`)** — **ChEMBL EGFR (`CHEMBL203`) & SARS-CoV-2 Mpro (`CHEMBL4523583`)**, **VQC + QSVC**, **5 Encodings**, **Document + Scaffold Splits**, **LR + RF + XGB + ChemProp**, **Yes**, **Yes**, **3-Tier Sim $\rightarrow$ Aer $\rightarrow$ IBM QPU $\pm$ ZNE**.

---

## Figure 1 — Two-Stage Hybrid Architecture & Experimental Control Matrix
- **Placement:** Top of Page 3 (Section III overview, spanning two columns `figure*`).
- **Content:**
  - **Left-to-Right Pipeline:** Stage 1 ChEMBL Curation & Group Split $\rightarrow$ Stage 2 RDKit 2048-bit ECFP4 + 10 Descriptors + Lipinski Filter $\rightarrow$ Stage 3 Train-Only `descriptors_plus_pca` Reduction ($d \in \{8, 12, 16, 24\}$).
  - **Three Parallel Evaluation Tracks on Identical Splits:**
    1. *Full-Feature Classical Ceiling* (`2058` dims: LR, RF, XGBoost, ChemProp),
    2. *Dimension-Matched Classical Controls* ($d$ dims: LR, RF, XGBoost),
    3. *Quantum Track* ($d$ dims: 5 Encodings $\times$ VQC [Entanglement ON/OFF] + QSVC $\rightarrow$ $10^{-6}$ Parity Gate $\rightarrow$ Qiskit Aer Noise $\rightarrow$ IBM QPU $\pm$ ZNE).

---

## Table II — Headline Bioactivity Classification Benchmark (EGFR & SARS-CoV-2 Mpro)
- **Placement:** Section IV-A (*Main Classification & Control Comparison*, two-column `table*`).
- **Columns:**
  `Model Family` | `Feature View (Dims)` | `Params / Complexity` | `EGFR Doc-Split AUROC (95% CI)` | `EGFR Scaffold AUROC (95% CI)` | `EGFR F1 / MCC` | `Mpro Doc-Split AUROC (95% CI)` | `Mpro Scaffold AUROC (95% CI)`
- **Model Rows:**
  - *Full Classical Reference:* Logistic Regression (`2058`), Random Forest (`2058`), XGBoost (`2058`), ChemProp (`Graph`)
  - *Matched Classical ($d=12$):* Logistic Regression (`12`), Random Forest (`12`), XGBoost (`12`)
  - *Quantum Kernel ($d=12$):* `QSVC (Angle)`, `QSVC (IQP)`
  - *Variational Quantum ($d=12$):* `VQC (Basis)`, `VQC (Angle)`, `VQC (Amplitude)`, `VQC (IQP)`, `VQC (Data Re-uploading)`

---

## Figure 2 — Deconvolving Classical Compression Loss vs. Quantum Effect Across Qubit Widths
- **Placement:** Section IV-B (*Impact of Dimensionality Reduction*).
- **Axes:**
  - **X-axis:** Qubit / Reduced Feature Dimension $d \in \{8, 12, 16, 20, 24\}$ (with horizontal dashed reference line for Full $2058$-dim Logistic Regression & XGBoost).
  - **Y-axis:** Test AUROC (mean $\pm$ 95% CI shaded band).
  - **Annotations:** Explicitly brackets $\Delta_{\text{comp}} = \text{AUROC}_{\text{full}} - \text{AUROC}_{\text{classical}, d}$ and $\Delta_{\text{quant}} = \text{AUROC}_{\text{VQC}, d} - \text{AUROC}_{\text{classical}, d}$, visually resolving the Dorsey et al. (2024) confounder.

---

## Figure 3 — Quantum Component Ablations: 5 Encodings & Entanglement ON vs. OFF
- **Placement:** Section IV-C (*Component Ablation Study*).
- **Layout:** Grouped paired bar/dot-whisker plot on EGFR & Mpro ($d = 12$):
  - **Panel (a):** All 5 encodings (`Basis`, `Angle`, `Amplitude`, `IQP`, `Re-uploading`) under matched training budgets.
  - **Panel (b):** Paired $\Delta\text{AUROC}$ between `Entanglement = Linear` (CNOT ring/chain) and `Entanglement = None` (product-state circuit with identical single-qubit rotation count).

---

## Figure 4 — Sample-Efficiency Learning Curves (Small-Data Regime)
- **Placement:** Section IV-D (*Low-Data Regime Analysis — Objective O3*).
- **Axes:**
  - **X-axis:** Stratified Training Set Fraction $\{10\%, 25\%, 50\%, 100\%\}$ (also annotated with exact molecule count $N_{\text{train}}$).
  - **Y-axis:** Locked Test-Set AUROC ($\pm$ 95% CI across seeds `[42, 123, 456]`).
  - **Curves:** `Logistic Regression (d=12)`, `XGBoost (d=12)`, `QSVC (IQP)`, `VQC (Angle)`, `VQC (Data Re-uploading)`.

---

## Table III & Figure 5 — Simulator-to-Hardware Fidelity Ladder & Error Mitigation
- **Placement:** Section IV-E (*Superconducting Hardware Validation & ZNE Ablation*).
- **Table III Columns:**
  `Execution Tier` | `Backend` | `Qubits (d)` | `Transpiled Depth / 2Q Gates` | `Shots` | `Test AUROC (95% CI)` | `F1` | `MCC` | `|AUROC_sim - AUROC_tier|`
- **Tiers (5 Rows):**
  1. `PennyLane Ideal Statevector` (`default.qubit`)
  2. `Qiskit Ideal Statevector` *(verifies $|\Delta\langle Z\rangle| \le 10^{-6}$ parity)*
  3. `Qiskit Aer Calibrated Noise` *(T1/T2 + readout + 2Q depolarizing from live backend calibration)*
  4. `IBM Quantum QPU — Unmitigated` *(frozen circuit, Open Plan Heron/Eagle processor)*
  5. `IBM Quantum QPU — Mitigated (ZNE + Readout TREX)`
- **Figure 5:** Per-molecule predicted probability scatter ($\hat{p}_{\text{ideal}}$ on X-axis vs. $\hat{p}_{\text{QPU raw}}$ and $\hat{p}_{\text{QPU ZNE}}$ on Y-axis, showing calibration recovery toward the $y = x$ identity line) + ROC curve overlay.
