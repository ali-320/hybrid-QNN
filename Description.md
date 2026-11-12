## Hybrid QNN + Classical Pharmacophore Filter for Drug Discovery

**Difficulty:** ★★★** · **Stack:** PennyLane · RDKit · PyTorch · ChEMBL

### Why is this needed?

Drug discovery is slow, expensive, and inefficient: the average drug takes ==10–15 years== and ==\>$2== B to bring to market, ==and >90 % of candidates that enter clinical trials fail==. Virtual screening prunes huge chemical space (~10⁶⁰ drug-like molecules) by combining classical filters with ML-based scoring functions. The bottleneck is that classical feature representations struggle to capture subtle 3D electronic similarity that drives bioactivity. ==Most existing "quantum drug discovery" papers stop at running a Variational Quantum Eigensolver (VQE) on H₂== — that's a toy physics problem, not a usable pipeline. The industry needs *end-to-end pipelines* that fuse classical cheminformatics with quantum-learned scoring functions.

### How is it being done right now?

- **Stage 1 — Pharmacophore / ADMET filter:** ==RDKit + Lipinski's Rule of Five + Tox21 classifiers== reduce the candidate pool from millions to thousands. Fast and coarse, but prone to ==false negatives==.
- **Stage 2 — Activity prediction:** ==Classical ML — Random Forests, XGBoost, Graph Neural Networks such as ChemProp== — trained on ==ChEMBL bioactivity data== to predict binding to a target (e.g., EGFR, SARS-CoV-2 main protease).
- **Stage 3 (sometimes) — Physics-based docking:** AutoDock Vina, Glide — slow but ==reward accuracy over coverage.==

### How can quantum improve it?

==Encode survivors of Stage 1 into qubit feature maps (angle, amplitude, or IQP encodings) and train a **variational quantum classifier (VQC)**== that learns a quantum-kernel scoring function. The ==exponentially large Hilbert space lets the quantum model distinguish electronic-structure similarities== that classical kernels miss. Crucially, *the pharmacophore filter stays classical* — quantum is layered only where it has a chance to help, and ==only after the candidate pool is manageable.==

### Simulation or real hardware?

**Both.** Run the full hyperparameter sweep on PennyLane `default.qubit` (CPU/GPU) at ==~30 qubits==, then submit the final trained model to **IBM Quantum Sherbrooke / Brisbane (Open Plan)** to quantify the noise-induced accuracy gap. That "hardware-vs-simulation" table is what reviewers look for.

- **Expected baselines:** ==XGBoost, ChemProp-RNN on the same ChEMBL activity assay==.
- **Deliverables:** Open-source repo · paper-ready notebook suite · F1 / AUC table · hardware-fidelity plot · discussion of *when* the quantum layer adds value.

###  References & Citations (Idea #1)

#### A. Foundational research papers
1. Dorsey, M.A. et al. (2024). **Near-Term Quantum Classification Algorithms Applied to Antimalarial Drug Discovery.** — Introduces a hybrid pipeline using Latent Bernoulli Autoencoder + VQC on ECFP6 fingerprints; direct architectural parallel. [https://pmc.ncbi.nlm.nih.gov/articles/PMC11338495/](https://pmc.ncbi.nlm.nih.gov/articles/PMC11338495/) (H)
2. **Quantum Machine Learning for Drug Discovery: Taxonomy, Research Challenges, and the Road Ahead** (2025). — Comprehensive review of QML applications across drug discovery pipelines. [https://dl.acm.org/doi/10.1145/3785660](https://dl.acm.org/doi/10.1145/3785660) (H)
3. Bhatia et al. (2023). **Quantum Machine Learning Predicting ADME-Tox Properties in Drug Discovery.** — Theoretical basis for quantum kernels on molecular descriptors. [PDF](https://www.chem.purdue.edu/kais/research/bhatia-et-al-2023-quantum-machine-learning-predicting-adme-tox-properties-in-drug-discovery.pdf) (H)
4. **Quantum Machine Learning: Variational Classifiers, Quantum Kernels, and Hybrid Architectures** (2025). — Architectural choices for QML pipelines. [https://www.researchgate.net/publication/396702894](https://www.researchgate.net/publication/396702894) (M)
5. Liang, Z. et al. (2024). **Synergizing quantum techniques with machine learning for drug discovery.** — Integration of quantum computing with ML for molecular classification. [https://europepmc.org/articles/pmc11682165](https://europepmc.org/articles/pmc11682165) (H)
6. Zhou, Y. et al. (2026). **Quantum-machine-assisted drug discovery.** *Nature Reviews — Drug Discovery* (Computational Science edition). [https://www.nature.com/articles/s44386-025-00033-2](https://www.nature.com/articles/s44386-025-00033-2) (H)

#### B. Tool & library references
7. **PennyLane: Automatic differentiation of quantum circuits** — Core library for VQC training; PyTorch/JAX integration. [https://pennylane.ai/topics/quantum-machine-learning/](https://pennylane.ai/topics/quantum-machine-learning/) (H)
8. Heid, E. et al. (2024). **Chemprop: A Machine Learning Package for Chemical Property Prediction.** *J. Chem. Inf. Model.* — Canonical ChemProp/MoleculeNet baseline reference. [https://pubs.acs.org/doi/10.1021/acs.jcim.3c01250](https://pubs.acs.org/doi/10.1021/acs.jcim.3c01250) (H)
9. **Qiskit Machine Learning** — IBM Quantum framework for quantum kernels and classifiers. [https://qiskit.org/ecosystem/machine-learning/](https://qiskit.org/ecosystem/machine-learning/) (H)
10. **RDKit: Open-Source Cheminformatics Software** — Industry standard for molecular representation, Lipinski filtering, Morgan fingerprints. [https://www.rdkit.org/](https://www.rdkit.org/) (H)

#### C. Real-world products & industry deployments
11. **Qubit Pharmaceuticals — ATLAS Platform.** — Hybrid HPC-QC molecular simulation for GPCRs/kinases. [https://www.qubit-pharmaceuticals.com/](https://www.qubit-pharmaceuticals.com/) (H)
12. **Menten AI — Quantum Protein Design.** — D-Wave + classical ML for protein design. [Case study PDF](https://www.dwavequantum.com/media/exqjbloj/dwave_menten-ai_case_story_v10.pdf) (H)
13. **ProteinQure.** — Biotech designing protein drugs via quantum computing + deep generative models. [https://www.proteinqure.com/](https://www.proteinqure.com/) (H)
14. **Google Quantum AI × Boehringer Ingelheim.** — High-fidelity molecular simulation on Google's Willow chip. [https://blog.google/innovation-and-ai/technology/research/google-willow-quantum-chip/](https://blog.google/innovation-and-ai/technology/research/google-willow-quantum-chip/) (H)
15. **IBM Quantum × Cleveland Clinic.** — 10-year partnership; biomedical research including target identification. [Press release, 2023-03-20](https://www.ibm.com/quantum/blog/cleveland-clinic-protein-qcsc) (H)

#### D. Baseline / comparison references
16. Duvenaud, D.K. et al. / Heid, E. et al. — **Directed-MPNN (ChemProp) foundational paper** — Message-passing NN for molecular property prediction. [https://pubs.acs.org/doi/10.1021/acs.jcim.3c01250](https://pubs.acs.org/doi/10.1021/acs.jcim.3c01250) (H)
17. Chen, T. & Guestrin, C. (2016). **XGBoost: A Scalable Tree Boosting System.** *KDD '16.* — Standard gradient-boosting baseline. [https://dl.acm.org/doi/10.1145/2939672.2939785](https://dl.acm.org/doi/10.1145/2939672.2939785) (H)
18. Rogers, D. & Hahn, M. (2010). **Morgan Fingerprints (Extended-Connectivity Fingerprints, ECFP).** *J. Chem. Inf. Model.* — Canonical fingerprint reference used by your RDKit pipeline. [https://pubs.acs.org/doi/10.1021/ci100050t](https://pubs.acs.org/doi/10.1021/ci100050t) (H)

> **Reading rule:** categories A + B are the *quantum / hybrid* side of your literature review; categories C + D are the *classical-product comparison* side. Aim for ≥12 of these 18 in your FYP bibliography.