# Pre-Registered Scientific Protocol, Benchmarks & Ethics Policy

This document locks the experimental rules, thresholds, controls, and reporting commitments from the **NUST SEECS FYP Proposal Document** (*Quantum Aided Drug Discovery: A Hybrid Classical–Quantum Classifier for Molecular Bioactivity*), augmented with technical safeguards from our post-G1 literature review.

All code and AI agents in this repository must adhere strictly to this protocol. Any deviation for exploratory analysis must be explicitly labeled `exploratory` and separated from pre-registered tables.

---

## 1. Research Question & Positioned Novelty

### Precisely Stated Problem
For a given protein target (**EGFR** or **SARS-CoV-2 Mpro**) and candidate molecules curated from **ChEMBL**, predict binary bioactivity above a pre-registered potency cutoff using a two-stage hybrid pipeline whose scoring stage is a **Variational Quantum Classifier (VQC)**—and quantify under controlled, reproducible conditions:
1. How the quantum stage compares against tuned classical controls on identical splits, features, and seeds (across full and small-data regimes),
2. Which quantum circuit components (encoding family, entanglement) drive performance, and
3. How predictions change across ideal simulation, calibrated noisy simulation, and real superconducting quantum hardware with and without error mitigation.

### Accurate Literature Positioning
Prior molecular QML studies span ADME-Tox quantum-kernel classification on superconducting devices (Bhatia et al., 2023), autoencoder-compressed antimalarial VQCs (Dorsey et al., 2024), drug–target interaction kernels (QKDTI, 2025), scaffold-split 10-target simulator benchmarks where asymmetric classical (40–75D) vs. quantum (6–10D) feature spaces confounded comparisons (Garg & Garg, 2026), DYRK1A multi-kernel and unmitigated QPU projected-representation SVMs (Giraldo et al., 2025; Giraldo et al., 2026), neutral-atom feature extraction for toxicity (Kipu Quantum, 2026), and generative molecular priors (Vakili et al., 2025), alongside general-purpose QML benchmarking critiques (Bowles, Ahmed & Schuld, 2024; Sheoran et al., 2025).

**Our Specific Contribution:** While recent works individually adopt scaffold splits in noiseless simulation (Garg & Garg, 2026), synthetic entanglement ablations (Bowles et al., 2024), or static QPU expectation vectors inside classical SVMs (Giraldo et al., 2026), we provide the first pre-registered, open-source benchmark of **both variational (`VQC`) and fidelity-kernel (`QSVC`) quantum classifiers** for **target-specific protein bioactivity** (`EGFR`, `SARS-CoV-2 Mpro`) that jointly unifies leakage-controlled document and scaffold splits, exact deconvolution of classical compression loss vs. quantum expressibility ($\Delta_{\text{comp}}$ vs. $\Delta_{\text{quant}}$), five encoding families (including amplitude and data re-uploading) + entanglement-off light-cone ablations, sample-efficiency learning curves, and a $10^{-6}$-verified three-tier simulator $\rightarrow$ calibrated Aer noise $\rightarrow$ mitigated/unmitigated superconducting QPU ($\pm$ ZNE) fidelity analysis.

---

## 2. Dataset & Curation Protocol (Stage 1)

### Primary Source
- **ChEMBL Open Bioactivity Database** (CC-BY-SA 4.0).

### Target Definitions
| Target                                         |    ChEMBL ID    |            Standard Activity Type             | Pre-Registered Active Cutoff                                                                                                                   | Rationale                                                                                             |
| :--------------------------------------------- | :-------------: | :-------------------------------------------: | :--------------------------------------------------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------- |
| **EGFR** *(Epidermal Growth Factor Receptor)*  |   `CHEMBL203`   | `IC50` / `EC50` $\rightarrow \text{pIC}_{50}$ | **$\text{pIC}_{50} \ge 6.0$** ($\le 1\ \mu\text{M}$)                                                                                           | Largest curated kinase set; standard oncology benchmark comparable to Q²SAR kinase line.              |
| **SARS-CoV-2 Mpro** *(Main Protease / 3CLpro)* | `CHEMBL4523583` | `IC50` / `EC50` $\rightarrow \text{pIC}_{50}$ | Literature-standard $\text{pIC}_{50}$ cutoff fixed & logged at extraction time (default $\ge 6.0$, verified against curated Mpro distribution) | Compact, well-characterized antiviral target enabling cross-target generalization & small-data tests. |

### Mandatory Curation Steps
1. **Standardization:** Keep records with standard units (`nM` converted to molarity $\rightarrow \text{pIC}_{50} = -\log_{10}(\text{IC}_{50}\text{ [M]})$ or `pchembl_value`); discard missing/invalid SMILES (verified via RDKit sanitization) and censored inequalities (`>`, `<`) where ambiguous across the binary cutoff.
2. **Deduplication:** Group by `(canonical_smiles / molecule_chembl_id, assay_chembl_id)` and across repeated measurements per molecule; retain the **median $\text{pIC}_{50}$** and drop molecules whose conflicting assays straddle the cutoff within assay noise if flagged during audit.
3. **Leakage-Controlled Split Assignment (Executed First):**
   - Partition into `train (70%) / val (15%) / test (15%)` using **document-level (`doc_id`)** and/or **Bemis–Murcko scaffold** grouping so compounds from the same publication/assay series or identical core scaffold do not leak across train and test.
   - Save immutable split index manifests before Stage 2 begins.
4. **Class Balance Policy:**
   - Preserve natural class ratios via stratified group splitting where feasible.
   - If the minority class is $< 10\%$, apply **deterministic class weighting** in loss functions—**never** synthetic oversampling (e.g., SMOTE), ensuring quantum and classical models observe identical empirical distributions.

---

## 3. Featurization & Dimensionality Reduction Protocol (Stages 2 & 3)

1. **Stage 2 — Classical Featurization & Filtering:**
   - **Fingerprints:** RDKit Morgan / ECFP4 (`radius=2`, `nBits=2048`).
   - **Descriptors:** Physicochemical molecular descriptors (`MW`, `LogP`, `HBD`, `HBA`, `TPSA`, `RotatableBonds`, `AromaticRings`, `QED`, partial-charge summaries).
   - **Coarse Drug-Likeness Filter:** Lipinski's Rule of Five and ADMET-style structural alerts logged as stage flags so screening funnels are auditable.
2. **Stage 3 — Train-Only Feature Selection ($d \in [8, 30]$):**
   - **Strict Rule:** Fit `StandardScaler`, `PCA`, and `XGBoost` feature-importance selectors **exclusively on `train` split rows**.
   - **Dual Representation Safeguard:** Because compressing 2048-bit fingerprints to $\sim 28$ bits caused chance-level VQC accuracy in Dorsey et al. (2024), evaluate both PCA-compressed features and top-$d$ continuous physicochemical + informative substructure features, while benchmarking classical baselines on **both** full ($2048+$) features and the exact reduced $d$ features.
   - **Qubit Width Tiers:**
     - **Core Sweeps (Laptop / 4 GB GPU feasible):** $d \in \{8, 12, 16\}$ qubits.
     - **Scaling Sweeps (Cluster / DGX ceiling):** $d \in \{20, 24, 30\}$ qubits ($30\text{ qubits} = 2^{30}\text{ complex128 amplitudes} \approx 16\text{ GB}$ statevector ceiling).
   - **Amplitude Encoding Normalization:** L2-normalize feature vectors per sample ($\|\mathbf{x}\|_2 = 1$, with safe zero-norm epsilon handling) prior to `AmplitudeEmbedding`.

---

## 4. Quantum Model, Kernel Comparison & Ablation Protocol (Stages 4, 4a & 4b)

1. **Five First-Class Feature-Map Arms (`Stage 4`):**
   1. `basis`: Computational basis encoding (`X` gates on thresholded binary features).
   2. `angle`: Single-qubit rotation embedding (`RX`/`RY` per feature; shallowest depth, most NISQ-resilient).
   3. `amplitude`: State-preparation into $2^n$ amplitudes ($\lceil\log_2 d\rceil$ qubits; compact width, deep circuit).
   4. `iqp`: Instantaneous Quantum Polynomial embedding (`H` + diagonal `Z` and pairwise `ZZ` interactions; equivalent to Qiskit `ZZFeatureMap`).
   5. `reuploading`: Interleaved data encoding and trainable variational layers ($L$ repetitions; Fourier-expressive shallow width).
2. **Variational Ansatz (`VQC`) & Quantum Kernel Baseline (`QSVC` — Stage 4b):**
   - **VQC:** Shallow hardware-efficient / strongly entangling layers ($L \in \{1, 2, 3, 4\}$) with barren-plateau-aware near-identity parameter initialization, single-qubit Pauli-$Z$ expectation readout, and PennyLane + PyTorch training (`adjoint` cross-checked against `parameter-shift`).
   - **QSVC:** Fidelity quantum kernel $K(\mathbf{x}_i, \mathbf{x}_j) = |\langle \phi(\mathbf{x}_i) | \phi(\mathbf{x}_j) \rangle|^2$ constructed from the identical feature maps and paired with validation-tuned soft-margin SVM—directly comparing variational vs. kernel QML paradigms.
3. **Entanglement Ablation (Stage 4a):**
   - Compare `entanglement="linear" / "ring"` (**Entanglement-ON**) against `entanglement="none"` (**Entanglement-OFF**, removing all two-qubit gates on identical splits, seeds, and single-qubit gate layouts) to isolate $\Delta\text{AUROC}_{\text{entanglement}}$.

---

## 5. Classical Control Suite (Stage 5)

All classical controls must be hyperparameter-tuned on the identical `val` split and evaluated on the locked `test` split with identical random seeds:

1. **Logistic Regression (`LR`):** L1/L2-regularized linear classifier — **mandatory sanity baseline** per Bowles et al. (2024) and Sheoran et al. (2025).
2. **Random Forest (`RF`):** Ensemble tree baseline (`scikit-learn`).
3. **XGBoost (`XGB`):** Gradient-boosted decision trees (`xgboost`).
4. **ChemProp (`D-MPNN`):** Directed message-passing graph neural network operating directly on molecular graphs from SMILES (`chemprop`).

---

## 6. Hardware Validation & Error Mitigation Protocol (Stage 6)

1. **Parity Gate (Blocker):** Automated unit test must verify $|\langle Z \rangle_{\text{PennyLane}} - \langle Z \rangle_{\text{Qiskit}}| \le 10^{-6}$ on statevector simulators for the frozen parameter vector before any QPU call.
2. **Noise Rehearsal:** Evaluate frozen circuit on `Qiskit Aer` using calibration noise models from the target IBM Quantum backend (`ideal_sim` vs. `noisy_sim`).
3. **One-Time Frozen Circuit QPU Execution:**
   - Target an active **IBM Quantum Open Plan** superconducting processor confirmed at run time (e.g., Heron-class `ibm_kingston` or active Open Plan Eagle/Heron backend).
   - Budget discipline: Batch stratified test subset ($\sim 200$ molecules, $8\text{–}12$ qubits, shallow transpiled depth, $\le 4{,}096\text{–}10{,}000$ shots) inside Open Plan limits ($10\text{ min / 28 days} + 180\text{-min}$ opt-in promotion).
   - Record full provenance: backend name, execution timestamp, qubit T1/T2/readout/2Q gate error calibration snapshot, transpiled circuit depth, and 2Q gate count.
4. **Error Mitigation Ablation:**
   - Compare **Unmitigated** vs. **Mitigated** (Zero-Noise Extrapolation via Mitiq / Qiskit Runtime `EstimatorV2` resilience levels + readout mitigation).
   - Compute hardware fidelity gap:
     $$\Delta_{\text{fidelity}} = |\text{AUROC}_{\text{sim}} - \text{AUROC}_{\text{hw}}|$$
     *(Pre-registered stretch goal: $\Delta_{\text{fidelity}} \le 0.10$ with mitigation).*

---

## 7. Pre-Registered Evaluation Metrics & Reporting Rules

- **Classification Metrics:** `AUROC` (primary), `F1-Score`, `Matthews Correlation Coefficient (MCC)`, plus trainable parameter count and circuit depth/2Q-gate complexity.
- **Sample Efficiency (Objective O3):** Stratified sub-sampling of `train` split at $\{10\%, 25\%, 50\%, 100\%\}$ evaluated on the full locked `test` split.
- **Uncertainty Quantification:** Report **95% confidence intervals** (via stratified test-set bootstrap, $B = 1{,}000$ resamples, and multi-seed runs across seeds `[42, 123, 456]`).
- **Direction-Agnostic Reporting:** Every experiment in the pre-registered matrix is reported in full whether VQC beats, ties, or loses to classical baselines.

---

## 8. Ethics, Licensing & Dual-Use Compliance

1. **Open Data Attribution:** ChEMBL data is used and redistributed strictly with **CC-BY-SA 4.0** attribution. Zero human-subject, clinical-trial patient, or animal-experiment data is touched; no IRB clearance is required.
2. **Anti-Hype Commitment:** Results must never claim general "quantum supremacy" or commercial clinical readiness from NISQ virtual-screening benchmarks.
3. **Dual-Use Safety Boundary:** This codebase implements **passive bioactivity classification** on established public therapeutic targets (`EGFR` oncology, `SARS-CoV-2 Mpro` antiviral). Generative *de novo* molecular design, toxicity maximization, and select-agent targets are strictly out of scope and prohibited in this repository.
