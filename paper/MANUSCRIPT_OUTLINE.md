# `IEEEtran` Manuscript Section & Equation Outline

Use this blueprint to draft each section manually in Overleaf (`\documentclass[conference]{IEEEtran}`).

---

## Title Candidates
1. *Deconvolving Feature Compression, Quantum Encodings, and Hardware Noise in Hybrid Quantum–Classical Virtual Screening*
2. *Benchmarking Variational and Kernel Quantum Classifiers for Target-Specific Molecular Bioactivity from Simulation to Superconducting Hardware*

---

## Abstract (~180 Words — Write Last)
1. **Context (1–2 sentences):** Virtual screening prioritizes bioactive drug candidates from vast chemical space, motivating interest in quantum feature maps for capturing non-linear structure–activity relationships.
2. **Problem / Gap (2 sentences):** However, evaluating quantum machine learning (QML) on real biological targets is frequently confounded by assay/scaffold leakage, severe information loss during classical dimensionality reduction to NISQ qubit counts, missing classical sanity controls, and unquantified hardware noise.
3. **Method (2 sentences):** We present an open, pre-registered hybrid benchmark on curated ChEMBL inhibitors of EGFR (`CHEMBL203`) and SARS-CoV-2 Mpro (`CHEMBL4523583`), evaluating five qubit encodings across Variational Quantum Classifiers (VQC) and Quantum Kernel SVMs (`QSVC`) against tuned Logistic Regression, Random Forest, XGBoost, and ChemProp baselines on identical document and Bemis–Murcko scaffold splits.
4. **Results (2 sentences):** Report exact $\Delta_{\text{comp}}$, $\Delta_{\text{quant}}$, entanglement ablation $\Delta\text{AUROC}$, small-data curves, and the three-tier fidelity gap across PennyLane statevector, calibrated Qiskit Aer noise, and IBM Quantum superconducting hardware with Zero-Noise Extrapolation (ZNE).
5. **Takeaway (1 sentence):** Practical decision criteria for when near-term quantum layers add—or fail to add—value in molecular screening pipelines.

---

## I. Introduction (~1.0 Page)
- **I-A.** Pharmaceutical early-screening bottleneck ($10^{60}$ chemical space, $>90\%$ clinical attrition) and why binary advance/discard classification is the operational decision point.
- **I-B.** The tension between domain QML studies in cheminformatics and recent QML benchmarking critiques (Bowles et al., 2024; Sheoran et al., 2025).
- **I-C.** Key methodological confounders we resolve: (1) dimensionality compression vs. quantum expressibility, (2) congeneric series leakage, (3) encoding & entanglement isolation, and (4) cross-framework verification before NISQ execution.
- **I-D.** Four concise, falsifiable contribution bullets + link to open reproducibility repository.

---

## II. Background & Related Work (~1.25 Pages)
- **II-A. Classical Virtual Screening & Molecular Representations:** Morgan/ECFP fingerprints (Rogers & Hahn, 2010), physicochemical descriptors, gradient-boosted trees (XGBoost), and message-passing GNNs (ChemProp; Heid et al., 2024).
- **II-B. Quantum Machine Learning in Drug Discovery:** Contrast ADME-Tox quantum kernels (Bhatia et al., 2023), autoencoder-compressed antimalarial VQCs (Dorsey et al., 2024), DTI kernels (QKDTI, 2025), scaffold-split 10-target simulator potency benchmarks confounded by asymmetric classical/quantum feature dimensions (Garg & Garg, 2026), DYRK1A multi-kernel and QPU projected-representation QSAR (Giraldo et al., 2025; Giraldo et al., 2026), generative priors (Vakili et al., 2025), and neutral-atom feature extraction (Kipu, 2026).
- **II-C. Rigorous QML Benchmarking, Barren Plateaus & Error Mitigation:** Bowles et al. (2024), Sheoran et al. (2025), barren plateaus (McClean et al., 2018), Fourier expressibility of data re-uploading (Pérez-Salinas et al., 2020; Schuld et al., 2021), and ZNE.
- **Insert Table I.**

---

## III. Methodology & Pre-Registered Protocol (~2.25 Pages — Draft First!)

### III-A. Target Curation & Leakage-Controlled Group Splitting
- Standardization of ChEMBL `IC50`/`EC50` records in nanomolar units:
  $$\text{pIC}_{50} = 9 - \log_{10}(\text{IC}_{50}\ [\text{nM}]), \quad y_i = \mathbb{I}[\text{pIC}_{50, i}^{\text{med}} \ge \tau]$$
  with pre-registered $\tau = 6.0$ ($1\ \mu\text{M}$), discarding censored inequalities (`>`, `<`), followed by two-stage median deduplication over `(molecule, assay)` and `molecule`.
- Stratified group partitioning over publication (`doc_id`) and Bemis–Murcko scaffold groups $\mathcal{G}_k$ such that $\mathcal{G}_{\text{train}} \cap \mathcal{G}_{\text{val}} = \emptyset$, $\mathcal{G}_{\text{train}} \cap \mathcal{G}_{\text{test}} = \emptyset$, and $\mathcal{G}_{\text{val}} \cap \mathcal{G}_{\text{test}} = \emptyset$.

### III-B. Classical Featurization & Train-Only Reduction (`descriptors_plus_pca`)
- Concatenation of 2048-bit ECFP4 ($\mathbf{f}_i \in \{0,1\}^{2048}$) and 10 continuous RDKit descriptors ($\mathbf{d}_i \in \mathbb{R}^{10}$).
- Strict train-only fitting of standardization, descriptor correlation ranking, PCA projection onto $d \in \{8, 12, 16, 24\}$ dimensions, angle scaling $\tilde{\mathbf{x}}_i \in [0, \pi]^d$, and safe unit-$L_2$ normalization $\hat{\mathbf{x}}_i = \mathbf{z}_i / \|\mathbf{z}_i\|_2$.

### III-C. Quantum Feature Maps, Variational Ansatz & Quantum Kernel Arm
Write explicit unitary definitions for all **five** encoding families on $d$ qubits:
1. **Basis Encoding:** $U_{\text{basis}}(\mathbf{b}) = \bigotimes_{j=0}^{d-1} X_j^{b_j}$ where $b_j = \mathbb{I}[\tilde{x}_j \ge \pi/2]$.
2. **Angle Encoding:** $U_{\text{angle}}(\tilde{\mathbf{x}}) = \bigotimes_{j=0}^{d-1} R_Y(\tilde{x}_j) H_j$.
3. **Amplitude Encoding:** $U_{\text{amp}}(\hat{\mathbf{x}})|0\rangle^{\otimes n} = \sum_{k=0}^{2^n - 1} \hat{x}_k |k\rangle$ ($n = \lceil \log_2 d \rceil$).
4. **IQP / ZZ Feature Map:** $U_{\text{IQP}}(\tilde{\mathbf{x}}) = \exp\left(i \sum_{j<k} \tilde{x}_j \tilde{x}_k Z_j Z_k\right) \bigotimes_{j=0}^{d-1} R_Z(\tilde{x}_j) H_j$.
5. **Data Re-Uploading:** $|\psi(\tilde{\mathbf{x}}, \boldsymbol{\theta})\rangle = \prod_{\ell=1}^{L} W^{(\ell)}(\boldsymbol{\theta}^{(\ell)}) U_{\text{angle}}(\tilde{\mathbf{x}}) |0\rangle^{\otimes d}$.

- **Variational Ansatz & Entanglement Ablation:** Near-identity initialization $\theta_{\ell, j} \sim \mathcal{N}(0, 0.01^2)$, single-qubit local readout $\hat{p}(\mathbf{x}) = \frac{1}{2}(1 + \langle Z_0 \rangle)$ (with calibrated logistic scale/bias), comparing linear CNOT ring (`Entanglement-ON`) against CNOT-free product ansatz (`Entanglement-OFF`).
- **Quantum Kernel Baseline (`QSVC`):** Fidelity kernel $K(\mathbf{x}_i, \mathbf{x}_j) = |\langle 0^{\otimes d} | U_\phi^\dagger(\mathbf{x}_i) U_\phi(\mathbf{x}_j) | 0^{\otimes d} \rangle|^2$ paired with soft-margin SVC tuned on validation splits.

### III-D. Compression-Loss Deconvolution & Statistical Evaluation
Define the three orthogonal performance deltas:
$$\Delta_{\text{comp}} = \text{AUROC}_{\text{classical}}(\mathbf{x}_{\text{full}}) - \text{AUROC}_{\text{classical}}(\tilde{\mathbf{x}}_d)$$
$$\Delta_{\text{quant}} = \text{AUROC}_{\text{quantum}}(\tilde{\mathbf{x}}_d) - \text{AUROC}_{\text{classical}}(\tilde{\mathbf{x}}_d)$$
$$\Delta_{\text{e2e}} = \text{AUROC}_{\text{quantum}}(\tilde{\mathbf{x}}_d) - \text{AUROC}_{\text{classical}}(\mathbf{x}_{\text{full}}) = \Delta_{\text{quant}} - \Delta_{\text{comp}}$$

### III-E. Cross-Framework $10^{-6}$ Parity Gate & Hardware Error Mitigation
- Gate-level circuit reconstruction from PennyLane into Qiskit verified prior to QPU execution via:
  $$\max_{\mathbf{x}_i \in \mathcal{D}_{\text{check}}} \left| \langle Z_0 \rangle_{\text{PennyLane}}(\mathbf{x}_i, \boldsymbol{\theta}^*) - \langle Z_0 \rangle_{\text{Qiskit}}(\mathbf{x}_i, \boldsymbol{\theta}^*) \right| \le 10^{-6}$$
- Calibrated `Qiskit Aer` thermal-relaxation + depolarizing + readout noise simulation followed by frozen-circuit execution on IBM Quantum superconducting hardware with and without Zero-Noise Extrapolation (ZNE), quantifying $\Delta_{\text{fidelity}} = |\text{AUROC}_{\text{sim}} - \text{AUROC}_{\text{hw}}|$.

---

## IV. Experimental Results (~2.25 Pages)
- **IV-A.** Headline Classical vs. Variational vs. Kernel Benchmark (*Table II*).
- **IV-B.** Feature-Compression Deconvolution Across Qubit Budgets (*Figure 2*).
- **IV-C.** Encoding Family & Entanglement-Off Ablation Analysis (*Figure 3*).
- **IV-D.** Sample-Efficiency Learning Curves in Small-Data Regimes (*Figure 4*).
- **IV-E.** Three-Tier Simulator-to-Hardware Fidelity & ZNE Recovery (*Table III & Figure 5*).

---

## V. Discussion: When Does Quantum Help in Virtual Screening? (~1.0 Page)
- Empirical synthesis across data size $N$, feature compression $d$, entanglement cost vs. expressibility, and NISQ two-qubit gate depth ceilings.
- Threats to validity (binary thresholding vs. affinity ranking, 2D descriptors vs. 3D conformers, single-observable readout shot noise).

---

## VI. Conclusion & Data/Code Availability (~0.25 Page)
- Concise summary of findings + open-source repository URL, ChEMBL CC-BY-SA 4.0 attribution, and reproducibility statement.
