# Quantum-Aided Drug Discovery: A Hybrid Classical–Quantum Classifier for Molecular Bioactivity

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![PennyLane](https://img.shields.io/badge/QML-PennyLane-00b4ab.svg)](https://pennylane.ai/)
[![Qiskit Runtime](https://img.shields.io/badge/Hardware-IBM%20Quantum%20%2F%20Qiskit-6929c4.svg)](https://quantum.cloud.ibm.com/)
[![RDKit](https://img.shields.io/badge/Cheminformatics-RDKit-2e7d32.svg)](https://www.rdkit.org/)
[![Data: ChEMBL](https://img.shields.io/badge/Data-ChEMBL%20(CC--BY--SA%204.0)-orange.svg)](https://www.ebi.ac.uk/chembl/)

> **Controlled, ablation-complete, hardware-validated benchmark of a two-stage classical–quantum virtual screening pipeline on real ChEMBL drug targets.**
>
> **Stack:** PennyLane · PyTorch · RDKit · Qiskit Runtime · scikit-learn · XGBoost · ChemProp · Mitiq · ChEMBL  
> **Interactive 3D System Architecture:** [Tech-3ree Interactive Pipeline Visualization](https://ali-320.github.io/TechThree/architecture2.html)

---

## 1. Motivation & Problem Landscape

### Why Is This Needed?
Drug discovery is slow, expensive, and high-risk: bringing a single new drug to market takes **10–15 years**, costs **over US$2 billion**, and suffers a **>90% clinical-trial failure rate**. Virtual screening prunes drug-like chemical space (~$10^{60}$ molecules) before wet-lab synthesis by combining classical drug-likeness filters with machine-learning activity scorers.

Classical feature representations (deterministic bit-string fingerprints such as Morgan/ECFP) struggle to capture subtle 3D electronic-structure similarities that physically drive protein–ligand binding, while physics-based simulations (DFT, docking) are too computationally expensive for large candidate pools. Meanwhile, existing quantum drug-discovery studies often focus either on small-molecule electronic-structure demonstrations (such as VQE on $\text{H}_2$) or on isolated classification/kernel setups where assay leakage, classical dimensionality-compression loss ($2048 \rightarrow d$), encoding/entanglement ablations, and multi-tier noise effects are not jointly deconvolved.

### How Virtual Screening Is Done Today (Classical Baseline Landscape)
- **Stage 1 — Pharmacophore / ADMET Pre-Filter:** RDKit descriptors + Lipinski's Rule of Five + Tox21/ADMET filters reduce millions of compounds to thousands. Fast and scalable, but coarse and prone to false negatives.
- **Stage 2 — Bioactivity Classification:** Classical ML models—Logistic Regression, Random Forests, XGBoost, and Message-Passing Graph Neural Networks (**ChemProp**)—trained on **ChEMBL** bioactivity assays to predict target binding (e.g., **EGFR**, **SARS-CoV-2 Main Protease**).
- **Stage 3 — Physics-Based Docking:** AutoDock Vina, Glide, or DFT—physics-aware, but too slow for million-compound screening funnels.

### How Our Hybrid Classical–Quantum Pipeline Tests Quantum Value
Crucially, **the coarse pharmacophore/ADMET pre-filter stays classical**—quantum computing is layered only downstream where candidate pools are manageable and information-rich:
1. **Stage A (Classical Pre-Filter & Reduction):** Curates target-specific bioactivity records from **ChEMBL** for **EGFR (`CHEMBL203`)** and **SARS-CoV-2 Main Protease Mpro (`CHEMBL4523583`)**, assigns leakage-controlled document/scaffold splits *before* modelling, computes **RDKit** 2048-bit Morgan/ECFP4 fingerprints and physicochemical descriptors, applies Lipinski/ADMET filtering, and fits dimensionality reduction ($8\text{–}30$ features) strictly on the training split.
2. **Stage B (Quantum Scoring, Kernel Comparison, Ablations & Hardware Validation):** Encodes surviving candidates across **five standard qubit encoding families** (**Basis**, **Angle**, **Amplitude**, **IQP / ZZ**, and **Data Re-uploading**) to embed molecular descriptors into a $2^n$-dimensional Hilbert space, evaluating both **Variational Quantum Classifiers (VQC)** and **Quantum Kernel SVMs (`QSVC`)** in **PennyLane**.
3. **Three-Tier Simulation-to-Hardware Fidelity Ladder:** Full hyperparameter sweeps and component ablations (**entanglement-ON vs. OFF**, **5-way encoding swap**, **compression deconvolution**) run on PennyLane simulators (`default.qubit` / `lightning.gpu` / `lightning.kokkos`), benchmarked against **four tuned classical baselines** (**Logistic Regression**, **Random Forest**, **XGBoost**, and **ChemProp**) on identical document and scaffold splits across multiple seeds. Frozen circuits are verified to $\le 10^{-6}$ statevector parity in Qiskit, rehearsed under calibrated **`Qiskit Aer`** device noise, and executed on **IBM Quantum superconducting hardware** (Open Plan) with and without Zero-Noise Extrapolation (ZNE) to measure $|\text{AUC}_{\text{sim}} - \text{AUC}_{\text{hw}}|$.

**Scientific Integrity Commitment:** Following modern QML benchmarking standards (Bowles et al., 2024; Sheoran et al., 2025), all thresholds, splits, controls, and evaluation metrics are pre-registered (`docs/PREREGISTRATION_AND_PROTOCOL.md`). Every outcome—favourable, neutral, or unfavourable to the quantum stage—is reported in full with 95% confidence intervals.

---

## 2. System Architecture

```mermaid
flowchart TD
    subgraph Ingestion ["Stage 1: Data Ingestion & Curation"]
        A["ChEMBL Bioactivity DB<br/>EGFR (CHEMBL203) & Mpro (CHEMBL4523583)"] --> B["Deduplicate (molecule, assay)<br/>Pre-registered pIC50 Thresholds"]
        B --> C["Leakage-Controlled Splits<br/>(Document / Scaffold Split Fixed First)"]
    end

    subgraph Classical ["Stages 2 & 3: Classical Cheminformatics Layer"]
        C --> D["RDKit Featurization<br/>2048-bit Morgan/ECFP4 + 10 Descriptors<br/>Lipinski RO5 & ADMET Pre-Filter"]
        D --> E["Train-Only Feature Selection<br/>Descriptors + PCA / Importance → 8–30 dims"]
    end

    subgraph Quantum ["Stages 4, 4a & 4b: Quantum Scoring, Kernels & Ablations (PennyLane)"]
        E --> F["5 Qubit Feature Map Families<br/>Basis · Angle · Amplitude (L2) · IQP · Data Re-uploading"]
        F --> G["Stage 4: Variational Quantum Classifier (VQC)<br/>Shallow Barren-Plateau-Aware Ansatz"]
        F --> G2["Stage 4b: Quantum Kernel Baseline (QSVC)<br/>Fidelity Gram Matrix + Tuned SVM"]
        G --> H["Stage 4a: Component Ablations<br/>Entanglement ON vs. OFF · 5-Encoding Swap"]
    end

    subgraph Controls ["Stage 5: Dual-View Classical Control Suite"]
        D --> I["Full-Feature Ceiling (2058 dims)<br/>Isolates Classical Compression Drop"]
        E --> J["Dimension-Matched Baselines (d dims)<br/>Logistic Regression · Random Forest · XGBoost · ChemProp"]
    end

    subgraph Hardware ["Stage 6: 3-Tier Fidelity & QPU Validation"]
        G --> K["Frozen Best Circuit<br/>1. PennyLane ↔ Qiskit Parity (≤ 1e-6)<br/>2. Qiskit Aer Calibrated Noise Rehearsal<br/>3. IBM Quantum QPU ± ZNE & Readout Mitigation"]
    end

    H --> L["Evaluation, Provenance & Paper Layer<br/>AUROC · F1 · MCC · 95% CIs · Multi-Seed · Train-Fraction Curves<br/>Deconvolved Δ_comp, Δ_quant & |AUC_sim - AUC_hw|"]
    G2 --> L
    I --> L
    J --> L
    K --> L
```

---

## 3. Pre-Registered Objectives & Success Criteria

| ID | Objective | Scope & Deliverable | Primary Metric / Verification |
| :--- | :--- | :--- | :--- |
| **O1** | **End-to-End Hybrid Pipeline** | ChEMBL $\rightarrow$ RDKit filter $\rightarrow$ VQC scorer $\rightarrow$ ranked candidate molecules on $\ge 1$ target (EGFR & Mpro). | Reproducible CLI + end-to-end notebook producing ranked active candidates. |
| **O2** | **Controlled Classical Benchmark** | Fair comparison of VQC against **Logistic Regression, Random Forest, XGBoost, and ChemProp** on identical splits, features, and seeds. | AUROC, F1, MCC with 95% bootstrap CIs (reported regardless of winner). |
| **O3** | **Sample-Efficiency Analysis** | Characterize small-data regimes by training across data subsets ($10\%, 25\%, 50\%, 100\%$ of training split). | AUROC vs. train-fraction curves across quantum and classical models. |
| **O4** | **Hardware Fidelity & Mitigation** | Execute frozen optimal circuit on IBM Quantum QPU (Open Plan) with error mitigation (ZNE / resilience levels) ON vs. OFF. | Simulator-to-hardware gap $\|\text{AUC}_{\text{sim}} - \text{AUC}_{\text{hw}}\|$ (stretch goal: $\le 10\%$). |
| **O5** | **Quantum Component Ablations** | Isolate contribution of quantum entanglement (entanglement-ON vs. OFF) and feature-map family on identical splits. | Paired $\Delta\text{AUROC}$ and parameter-count complexity comparison. |
| **O6** | **Open Reproducibility Package** | Pinned Python 3.11 environment, seeded runs, versioned stage artifacts, circuit calibration snapshots, and full test suite. | Deterministic regeneration of every report table via command. |

---

## 4. Academic Context, Team & Supervision

**Institution:** School of Electrical Engineering and Computer Science (**SEECS**), National University of Sciences & Technology (**NUST**), Islamabad, Pakistan  
**Advisor / Supervisor:** Dr. Hashir Moheed Kiani  
**Co-Advisor:** Maajid Maqbool  

| Team Member | Qalam ID | Contact |
| :--- | :---: | :--- |
| **Muhammad Hassan Ali** (`@ali-320`) | `456628` | `mhali.bese23seecs@seecs.edu.pk` |
| **Faisal Iqbal** (`@faisaliqbalkhattak`) | `478364` | `fiqbal.bese23seecs@seecs.edu.pk` |
| **Abdul Hadi Asad** | `464594` | `ajamil.bese23seecs@seecs.edu.pk` |

*All pipeline stages, experiments, documentation, and reproducibility verification are developed collaboratively across the team via shared stage contracts (`docs/ARCHITECTURE_AND_INTERFACES.md`).*

---

## 5. Project Roadmap & Defence Gates

| Phase  | Window              | Focus                                                                                                                  | Milestone Gate                  |
| :----- | :------------------ | :--------------------------------------------------------------------------------------------------------------------- | :------------------------------ |
| **P1** | Oct 2026            | Proposal defence, interactive 3D architecture, initial ChEMBL & VQC prototype                                          | **G1 Defence** *(Completed)*    |
| **P2** | Oct 2026 – Feb 2027 | ChEMBL curation, leakage-free splits, RDKit featurization, feature selection, 4 classical baselines                    | **Baseline Table Freeze**       |
| **P3** | Dec 2026 – Mar 2027 | Multi-encoding VQC sweeps, entanglement & encoding ablations, sample-efficiency curves                                 | **Frozen Circuit Selection**    |
| **P4** | Jan – Mar 2027      | PennyLane$\leftrightarrow$Qiskit parity tests, Aer noise rehearsal, IBM QPU execution $\pm$ ZNE                        | **G2 Milestone (Mar 31, 2027)** |
| **P5** | Apr 2027            | Cross-target generalization (EGFR + Mpro) & *"When Does Quantum Help?"* regime synthesis                               | **G3 Milestone (Apr 12, 2027)** |
| **P6** | Apr 2027            | Final thesis report, open-source reproducibility audit, Open House demo, **IEEE QCE 2027 + arXiv preprint submission** | **G4 Milestone (Apr 16, 2027)** |

---

## 6. Repository Map

```text
.
├── README.md                          # Project overview, motivation, architecture, quickstart & bibliography
├── AGENTS.md                          # Canonical instructions & guardrails for AI coding agents
├── CLAUDE.md                          # Claude Code entrypoint & slash-command reference
├── CONTRIBUTING.md                    # Collaborative workflow, stage contracts, PR & Git rules
├── CITATION.cff                       # Academic citation metadata for researchers
├── Fundings.md                        # Grant opportunities & resource ceiling analysis
├── configs/
│   └── experiment_default.toml        # Pre-registered seeds, targets, thresholds & sweep parameters
├── docs/
│   ├── PROJECT_PLAN.md                # Detailed P1–P6 execution plan, publication track & risk register
│   ├── PREREGISTRATION_AND_PROTOCOL.md # Pre-registered scientific protocol, metrics & ethics policy
│   ├── ARCHITECTURE_AND_INTERFACES.md # Stage 1–6 data contracts, schemas & reproducibility manifest
│   └── RESEARCH_COLLABORATION.md      # Brief for external researchers, advisors & grant reviewers
├── paper/
│   ├── README.md                      # Venue roadmap, manual writing workflow & reviewer checklist
│   ├── STORYBOARD_AND_TABLES.md       # Exact specification for Tables I–III and Figures 1–5
│   ├── MANUSCRIPT_OUTLINE.md          # Section-by-section IEEEtran outline & mathematical definitions
│   └── references.bib                 # Verified BibTeX bibliography ready for Overleaf
├── src/hybrid_qnn/                    # Modular Python package aligned with pipeline stages
│   ├── ingestion/                     # Stage 1: ChEMBL retrieval, deduplication & split assignment
│   ├── featurization/                 # Stage 2: RDKit Morgan/ECFP4, descriptors & Lipinski/ADMET
│   ├── selection/                     # Stage 3: Train-only PCA & XGBoost feature selection
│   ├── quantum/                       # Stages 4 & 4a: Encodings, VQC ansatz & entanglement ablations
│   ├── baselines/                     # Stage 5: LR, Random Forest, XGBoost & ChemProp wrappers
│   ├── hardware/                      # Stage 6: Qiskit parity bridge, transpilation, QPU & ZNE
│   ├── evaluation/                    # Metrics (AUROC, F1, MCC, 95% CIs) & learning curves
│   └── reproducibility/               # Seed control, config hashing & run-manifest logging
├── data/                              # Versioned dataset directory (raw/processed gitignored; schemas tracked)
├── artifacts/                         # Frozen splits, transpiled circuits, calibration snapshots & tables
└── tests/                             # Automated unit, leakage-prevention & circuit-parity tests
```

---

## 7. Quickstart

```bash
# 1. Create and activate a Python 3.11 virtual environment
# On Windows (prefer `py -3.11` over MSYS2 python):
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# python3.11 -m venv .venv && source .venv/bin/activate

# 2. Install core dependencies and editable package
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

# 3. Copy environment template (never commit .env or API tokens)
cp .env.example .env

# 4. Run contract & protocol sanity tests
pytest
```

---

## 8. Foundational References & Literature Context

### A. Quantum Drug Discovery & QML Benchmarking Papers
1. Dorsey, M. A. et al. (2024). *Near-Term Quantum Classification Algorithms Applied to Antimalarial Drug Discovery.* J. Chem. Inf. Model., 64(15), 5922–5930. [PMC11338495](https://pmc.ncbi.nlm.nih.gov/articles/PMC11338495/)
2. Bhatia, A. S., Saggi, M. K., & Kais, S. (2023). *Quantum Machine Learning Predicting ADME-Tox Properties in Drug Discovery.* J. Chem. Inf. Model., 63(21), 6476–6486. [PDF](https://www.chem.purdue.edu/kais/research/bhatia-et-al-2023-quantum-machine-learning-predicting-adme-tox-properties-in-drug-discovery.pdf)
3. Pallavi, G., Altalbe, A., & Kumar, R. P. (2025). *QKDTI: A quantum kernel based machine learning model for drug target interaction prediction.* Scientific Reports, 15, 27103. [DOI](https://www.nature.com/articles/s41598-025-07303-z)
4. Garg, S., & Garg, S. (2026). *Benchmarking Classical and Quantum Machine Learning for Potency Prediction across Ten Therapeutically Relevant Targets.* ACS Medicinal Chemistry Letters, 17(8), 1736–1743. [PMC13488102](https://pmc.ncbi.nlm.nih.gov/articles/PMC13488102/) · [DOI](https://doi.org/10.1021/acsmedchemlett.5c00724)
5. Giraldo, A. et al. (2025–2026). *Q²SAR: A quantum multiple kernel learning approach for drug discovery* ([arXiv:2506.14920](https://arxiv.org/abs/2506.14920)) & *Quantum-Enhanced QSAR for DYRK1A: Evaluating Complementary and Utility QPU-Derived Molecular Representations* ([arXiv:2611.14179](https://arxiv.org/abs/2611.14179)).
6. Bowles, J., Ahmed, S., & Schuld, M. (2024). *Better than classical? The subtle art of benchmarking quantum machine learning models.* [arXiv:2403.07059](https://arxiv.org/abs/2403.07059)
7. Sheoran, S. K., Yadav, V., & Sheoran, R. K. (2025). *Robust evaluation of classical and quantum machine learning under noise, imbalance, feature reduction and explainability.* Scientific Reports, 15, 45714. [DOI](https://doi.org/10.1038/s41598-025-28412-9)
8. Liang, Z. et al. (2024). *Synergizing quantum techniques with machine learning for drug discovery.* [PMC11682165](https://europepmc.org/articles/pmc11682165)
9. Zhou, Y. et al. (2026). *Quantum-machine-assisted drug discovery.* npj Drug Discovery. [DOI](https://www.nature.com/articles/s44386-025-00033-2)
10. *Quantum Machine Learning for Drug Discovery: Taxonomy, Research Challenges, and the Road Ahead* (2025). [ACM DOI](https://dl.acm.org/doi/10.1145/3785660)
11. *Quantum Machine Learning: Variational Classifiers, Quantum Kernels, and Hybrid Architectures* (2025). [ResearchGate](https://www.researchgate.net/publication/396702894)

### B. Core Toolkits & Classical Baselines
12. Bergholm, V. et al. *PennyLane: Automatic differentiation of hybrid quantum-classical computations.* [pennylane.ai](https://pennylane.ai/topics/quantum-machine-learning/)
13. Javadi-Abhari, A. et al. (2024). *Quantum computing with Qiskit.* [arXiv:2405.08810](https://arxiv.org/abs/2405.08810) · [Qiskit Ecosystem](https://qiskit.org/ecosystem/machine-learning/)
14. *RDKit: Open-Source Cheminformatics Software.* [rdkit.org](https://www.rdkit.org/)
15. Rogers, D., & Hahn, M. (2010). *Extended-Connectivity Fingerprints (Morgan / ECFP).* J. Chem. Inf. Model., 50(5), 742–754. [DOI](https://pubs.acs.org/doi/10.1021/ci100050t)
16. Chen, T., & Guestrin, C. (2016). *XGBoost: A Scalable Tree Boosting System.* KDD '16, 785–794. [DOI](https://dl.acm.org/doi/10.1145/2939672.2939785)
17. Heid, E. et al. (2024). *Chemprop: A Machine Learning Package for Chemical Property Prediction.* J. Chem. Inf. Model., 64(1), 9–17. [DOI](https://pubs.acs.org/doi/10.1021/acs.jcim.3c01250)
18. Zdrazil, B. et al. (2024). *The ChEMBL Database in 2023.* Nucleic Acids Research, 52(D1), D1180–D1192. [DOI](https://doi.org/10.1093/nar/gkad1004)

### C. Industry Context & Hybrid Quantum-Pharma Initiatives
19. [Qubit Pharmaceuticals — ATLAS Platform](https://www.qubit-pharmaceuticals.com/) · [IBM Quantum × Cleveland Clinic](https://www.ibm.com/quantum/blog/cleveland-clinic-protein-qcsc) · [Google Quantum AI × Boehringer Ingelheim](https://blog.google/innovation-and-ai/technology/research/google-willow-quantum-chip/) · [Menten AI](https://www.dwavequantum.com/media/exqjbloj/dwave_menten-ai_case_story_v10.pdf) · [ProteinQure](https://www.proteinqure.com/)

---

## 9. Documentation Index & Licensing

- **Research Paper & Publication Blueprint:** [`paper/README.md`](paper/README.md) · [`paper/STORYBOARD_AND_TABLES.md`](paper/STORYBOARD_AND_TABLES.md) · [`paper/MANUSCRIPT_OUTLINE.md`](paper/MANUSCRIPT_OUTLINE.md)
- **Master Plan & Milestones:** [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md)
- **Pre-Registered Scientific Protocol & Ethics:** [`docs/PREREGISTRATION_AND_PROTOCOL.md`](docs/PREREGISTRATION_AND_PROTOCOL.md)
- **Stage Interfaces & Artifact Contracts:** [`docs/ARCHITECTURE_AND_INTERFACES.md`](docs/ARCHITECTURE_AND_INTERFACES.md)
- **External Research Collaboration Brief:** [`docs/RESEARCH_COLLABORATION.md`](docs/RESEARCH_COLLABORATION.md)
- **Funding & Grant Landscape:** [`Fundings.md`](Fundings.md)
- **Collaboration & Git Guide:** [`CONTRIBUTING.md`](CONTRIBUTING.md) · **Agent Guides:** [`AGENTS.md`](AGENTS.md) · [`CLAUDE.md`](CLAUDE.md)

**Data Licensing & Dual-Use Boundary:** Bioactivity data is sourced from [ChEMBL](https://www.ebi.ac.uk/chembl/) under **CC-BY-SA 4.0** attribution (no human/patient or animal-subject data). This pipeline performs passive binary bioactivity classification against public therapeutic targets; *de novo* toxin generation, toxicity optimization, and select-agent chemistry are strictly out of scope.
