# External Research Collaboration & Academic Review Brief

Thank you for reviewing **`ali-320/hybrid-QNN`**. This brief provides external researchers, medicinal-chemistry advisors, quantum-computing collaborators, and grant reviewers with a concise, transparent overview of what this project investigates, how our protocol prevents common QML evaluation pitfalls, and where collaboration adds high-leverage value.

---

## 1. Executive Summary

- **Title:** *Quantum-Aided Drug Discovery: A Hybrid Classical–Quantum Classifier for Molecular Bioactivity*
- **Institution:** School of Electrical Engineering and Computer Science (SEECS), National University of Sciences & Technology (NUST), Islamabad, Pakistan
- **Interactive Architecture:** [https://ali-320.github.io/TechThree/architecture2.html](https://ali-320.github.io/TechThree/architecture2.html)
- **Core Thesis:** Near-term quantum machine learning (QML) should neither be dismissed without domain-specific testing nor over-claimed using weak controls. We provide a **pre-registered, ablation-complete, hardware-validated benchmark** of a Variational Quantum Classifier (VQC) integrated downstream of a standard RDKit cheminformatics filter on two real ChEMBL targets (**EGFR `CHEMBL203`** and **SARS-CoV-2 Mpro `CHEMBL4523583`**).

---

## 2. Why This Study Matters to Both Communities

| Community Gap (2023–2026 Literature) | How `hybrid-QNN` Addresses It |
| :--- | :--- |
| **Fragmented Controls Across Prior Molecular QML Studies:** Existing studies examine specific pieces in isolation—ADME-Tox quantum kernels (Bhatia et al., 2023), autoencoder-compressed antimalarial VQCs (Dorsey et al., 2024), DTI kernels (QKDTI, 2025), simulator-only 10-target scaffold benchmarks with asymmetric 40–75D classical vs. 6–10D quantum inputs (Garg & Garg, 2026), DYRK1A multi-kernels and unmitigated QPU feature vectors (Giraldo et al., 2025; Giraldo et al., 2026), or analog toxicity features (Kipu Quantum, 2026)—making it difficult to separate data-split leakage, dimensionality-compression loss, variational vs. kernel choice, and hardware noise. | Benchmarks **both trained `VQC` and `QSVC`** on **target-specific protein bioactivity** (`EGFR`, `SARS-CoV-2 Mpro`) across **5 encoding families** (answering Garg & Garg 2026's call for amplitude encoding and matched-$d$ controls) against **Logistic Regression, Random Forest, XGBoost, and ChemProp (D-MPNN)** on identical document/scaffold splits, followed by 3-tier superconducting QPU ($\pm$ ZNE) validation. |
| **General QML Benchmarks Lack Molecular Structure & QPU Runs:** Bowles, Ahmed & Schuld (2024) and Sheoran et al. (2025) established rigorous evaluation standards (tuned LR controls, entanglement-off ablations, honest loss reporting) on generic tabular data in simulation. | Applies the full post-2024 benchmarking protocol directly to cheminformatics bioactivity data, adding **ideal-sim $\rightarrow$ noisy-sim $\rightarrow$ real-QPU ($\pm$ ZNE)** fidelity tracking. |
| **Dimensionality Compression Confounds Quantum Evaluations:** Compressing 1024/2048-bit ECFP vectors to $\le 30$ qubits degraded classical accuracy from 0.84 to 0.63 and VQC to 0.50 in Dorsey et al. (2024). | Explicitly separates **classical compression cost** (2048-bit vs. $d$-dim classical baselines) from **quantum classifier effect** ($d$-dim classical vs. $d$-dim VQC). |

---

## 3. High-Value Collaboration Opportunities

We actively welcome academic and industry research input across four areas:

1. **Medicinal Chemistry & Curation Rigor:**
   - Assay-quality auditing on ChEMBL kinase/protease datasets (`CHEMBL203`, `CHEMBL4523583`), scaffold split edge cases, and chemically meaningful continuous descriptors ($d \in [8, 24]$) that retain binding-relevant electronic/steric information better than PCA-compressed bit fingerprints.
2. **Quantum Feature Maps, Kernels & Barren-Plateau-Free Architectures:**
   - Comparing parameterized VQCs (including data re-uploading) against projected/fidelity quantum kernels (`QSVC`) on identical molecular splits.
   - Symmetry-aware or chemically informed encodings tailored to small-molecule descriptors.
3. **NISQ Hardware & Error Mitigation Benchmarking:**
   - Cross-backend fidelity comparisons (e.g., IBM Heron superconducting processors vs. trapped-ion or neutral-atom devices) and low-overhead error mitigation (ZNE, readout TREX, Pauli twirling) under constrained shot budgets.
4. **Open Benchmark Extension:**
   - Extending the modular harness (`src/hybrid_qnn/`) to additional Therapeutics Data Commons (TDC) / MoleculeNet / ChEMBL targets for joint workshop or journal submissions (targeting **IEEE Quantum Week / QCE**, *Quantum Machine Intelligence*, *Digital Discovery*, or *Journal of Chemical Information and Modeling*).

---

## 4. What Is Explicitly Out of Scope

To maintain strict scientific focus and ethical compliance:
- No *de novo* generative molecule synthesis or wet-lab assay synthesis.
- No continuous $\text{pIC}_{50}$ regression (binary virtual-screening decision boundary only).
- No fault-tolerant quantum chemistry simulation (e.g., full active-space QPE/VQE).
- No proprietary patient records or dual-use toxin optimization.

---

## 5. Research Team & Supervision Contacts

| Name                                                 | Affiliation       | Contact                           |
| :--------------------------------------------------- | :---------------- | :-------------------------------- |
| **Dr. Hashir Moheed Kiani** *(Advisor / Supervisor)* | SEECS, NUST       | *Via SEECS Faculty Office*        |
| **Maajid Maqbool** *(Co-Advisor)*                    | SEECS, NUST       | *Via SEECS*                       |
| **Muhammad Hassan Ali**                              | BESE, SEECS, NUST | `mhali.bese23seecs@seecs.edu.pk`  |
| **Faisal Iqbal**                                     | BESE, SEECS, NUST | `fiqbal.bese23seecs@seecs.edu.pk` |
| **Abdul Hadi Asad**                                  | BESE, SEECS, NUST | `ajamil.bese23seecs@seecs.edu.pk` |
