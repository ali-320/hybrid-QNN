# Research Paper & Publication Guide (`paper/`)

This directory contains the complete blueprint, figure/table storyboard, mathematical section outline, and verified BibTeX database for turning **`hybrid-QNN`** into a peer-reviewed benchmark paper.

---

## 1. Target Publication Venues & Strategy

| Track                      | Venue                                                                                                             | Format & Scope                                                                        | Timing / Strategy                                                                                                                 |
| :------------------------- | :---------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------ | :-------------------------------------------------------------------------------------------------------------------------------- |
| **Primary Conference**     | **IEEE Quantum Week (IEEE QCE 2027)** — *Quantum Machine Learning & Applications Track* (or *QuBench Workshop*)   | 6–10 pages, two-column `IEEEtran` LaTeX                                               | Target April 2027 submission cycle (aligned with FYP Phase P6 / G4).                                                              |
| **Open Preprint**          | **arXiv** (`quant-ph`, cross-listed to `cs.LG` and `q-bio.BM`)                                                    | Same `IEEEtran` LaTeX source + Zenodo code DOI                                        | Upload simultaneously at conference submission to timestamp priority and provide a citable link for collaborators and evaluators. |
| **Extended Journal Track** | ***Quantum Machine Intelligence* (Springer)**, ***Digital Discovery* (RSC)**, or ***J. Chem. Inf. Model.* (ACS)** | Extended journal article (full cross-target ablations + multi-backend noise analysis) | Rolling submission following G4 completion (May–August 2027).                                                                     |

---

## 2. Core Positioning & Defensible Thesis

### Paper Framing Principle
Do **not** frame the manuscript around a fragile *"quantum beats classical"* claim. Modern QML peer reviewers reward **tightly controlled methodological deconvolution**. Our paper answers a specific, open domain question:

> *"When classical cheminformatics features for target-specific protein bioactivity (`EGFR`, `SARS-CoV-2 Mpro`) are mapped into shallow variational and kernel quantum classifiers, how much predictive performance is governed by classical dimensionality compression versus encoding expressibility, circuit entanglement, training sample size, and superconducting hardware noise?"*

### Five Verifiable Contributions of This Manuscript
1. **Target-Specific, Leakage-Controlled Molecular Benchmark:** Evaluates binary bioactivity on two curated ChEMBL targets (**EGFR `CHEMBL203`** and **SARS-CoV-2 Mpro `CHEMBL4523583`**) under both **document-level (`doc_id`)** and **Bemis–Murcko scaffold** splits across multiple random seeds.
2. **Explicit Deconvolution of Feature-Compression Loss:** Evaluates four tuned classical controls (**Logistic Regression, Random Forest, XGBoost, ChemProp**) on *both* full ($2048$-bit ECFP4 + descriptors) and reduced $d$-dimensional quantum-matched representations, isolating classical compression loss ($\Delta_{\text{comp}}$) from true quantum effect ($\Delta_{\text{quant}}$).
3. **Comprehensive Quantum Architecture Matrix (5 Encodings + VQC vs. QSVC + Entanglement Ablation):** Compares **Basis, Angle, Amplitude, IQP (`ZZFeatureMap`), and Data Re-uploading** encodings across both **trained Variational Quantum Classifiers (VQC)** and **Quantum Kernel SVMs (`QSVC`)**, alongside **Entanglement-ON vs. Entanglement-OFF** ablations.
4. **Sample-Efficiency Regime Mapping:** Quantifies low-data learning curves ($10\%, 25\%, 50\%, 100\%$ training fractions) relevant to emerging biological targets.
5. **Three-Tier Hardware Fidelity & Mitigation Ladder:** Tracks exact prediction drift from **Ideal Statevector** $\xrightarrow{\le 10^{-6}\text{ parity}}$ **Calibrated `Qiskit Aer` Device Noise** $\longrightarrow$ **IBM Superconducting QPU (Unmitigated vs. ZNE + Readout Mitigated)** with full device calibration snapshots.

---

## 3. Manual Writing Workflow (Reverse-Dependency Order)

Never write an empirical systems/QML paper linearly from Title to Conclusion. Follow this exact 7-step manual sequence:

1. **Step 1 — Lock Overleaf + `references.bib` (Start Immediately):**
   - Create an Overleaf project using `\documentclass[conference]{IEEEtran}` and upload [`paper/references.bib`](references.bib).
   - **Strict Citation Integrity Rule:** Every entry added to `references.bib` must come from a primary DOI, journal page, or arXiv PDF that a team member personally opened and verified. Never paste unverified AI-generated BibTeX entries.
2. **Step 2 — Freeze the Figure & Table Storyboard ([`STORYBOARD_AND_TABLES.md`](STORYBOARD_AND_TABLES.md)):**
   - Place empty table shells (Tables I–III) and figure captions (Figures 1–5) into Overleaf *before* running large compute sweeps. Every experiment script exists strictly to populate one of those 8 artifacts.
3. **Step 3 — Draft Section III: Methodology & Experimental Protocol ([`MANUSCRIPT_OUTLINE.md`](MANUSCRIPT_OUTLINE.md)):**
   - Write Section III manually while Phases P2–P3 run. Because curation thresholds, split rules, unitary feature maps, ansatzes, and parity tolerances are pre-registered in `configs/experiment_default.toml`, 90% of Section III can be written and polished months before final QPU runs.
4. **Step 4 — Draft Section II: Background & Related Work + Table I:**
   - Read the core literature (Dorsey 2024, Bhatia 2023, QKDTI 2025, Garg & Garg 2026, Giraldo et al. 2025–2026, Kipu 2026, Vakili 2025, Bowles 2024, Sheoran 2025, Pérez-Salinas 2020, Schuld 2021) and synthesize them thematically, ending with **Table I**.
5. **Step 5 — Populate Section IV: Experimental Results (Script-Generated Only):**
   - Export `.csv` / `.tex` summary tables and vector PDF plots (`.pdf`, 300+ DPI, colorblind-safe palette) directly from `artifacts/runs/` manifests. Zero manual number transcription.
6. **Step 6 — Draft Section V: Discussion (*"When Does Quantum Help?"*) & Threats to Validity:**
   - Interpret results objectively regardless of direction, highlighting compression bottlenecks, encoding expressibility, and hardware depth/shot trade-offs.
7. **Step 7 — Write Abstract & Section I: Introduction Last:**
   - Once final numbers are locked, write a tight 180-word Abstract and 1-page Introduction ending with quantified contribution bullets.

---

## 4. Pre-Submission Peer-Review Defense Checklist

Before submitting to IEEE QCE or arXiv, verify every box:

- [ ] **Prior Art Complete:** Bhatia et al. (2023), Dorsey et al. (2024), QKDTI (2025), Garg & Garg (2026), Giraldo et al. (2025–2026), Vakili et al. (2025), Bowles et al. (2024), and Sheoran et al. (2025) are accurately cited and contrasted in Table I.
- [ ] **No Overclaiming:** Manuscript makes zero unsupported claims of universal quantum advantage or clinical deployment readiness.
- [ ] **Multi-Seed & CI Reporting:** All headline metrics report mean/median across seeds `[42, 123, 456]` and/or 95% stratified bootstrap confidence intervals.
- [ ] **Compression Deconvolved:** Classical baselines are shown on *both* full ($2048+$) features and matched $d$-qubit features.
- [ ] **Kernel vs. Variational Covered:** Both `VQC` and `QSVC` results are included so kernel-vs-variational questions are pre-answered.
- [ ] **Hardware Provenance Logged:** QPU table reports exact backend name, execution date, transpiled 2Q gate count, circuit depth, shot count, and median T1/T2/readout/2Q error at run time.
- [ ] **Code & Artifact Availability:** Public GitHub URL + commit tag / Zenodo DOI included in the Data & Code Availability statement.
