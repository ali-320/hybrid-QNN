# Mid-Defense Deliverables: Quantum-Aided Drug Discovery (`hybrid_qnn`)

This directory contains the complete, LaTeX-compiled set of mid-defense deliverables prepared for the **NUST–SEECS Final Year Design Project (FYDP-I) Mid Defense (BESE Batch, December 2026)**.

- **Team Members:** Muhammad Hassan Ali (`456628`), Faisal Iqbal (`478364`), Abdul Hadi Asad (`464594`)
- **Advisor:** Dr. Hashir Moheed Kiani · **Co-Advisor:** Maajid Maqbool

All deliverables are authored exclusively in **LaTeX (`latex_src/*.tex`)** and compiled to publication-grade PDFs complying with the **NUST–SEECS Annex-B SRS Template**, the **NUST–SEECS 2023 SDS Template**, and the **BESE Mid-Defense Evaluation Rubric (`rebric.pdf`)** at the **"Excellent (5)"** standard across every criterion:
- **Criterion 1 (PLO 2):** Requirements Engineering (FR/NFR, Priorities, Use Cases, Bidirectional RTM)
- **Criterion 2 (PLO 3):** System Design and Architectural Pattern (Methodology, Process Model, Patterns, Constraints, UML 2.5 + DFD + ERD)
- **Criterion 3 (PLO 4):** Test Plan & Evaluation Strategy (25 Automated `pytest` Checks, Metrics, Invariants, Risk Matrix, Schedule)
- **Criterion 4 (PLO 5):** Code Quality, Structure & Development Practices (Native `.venv` RDKit/XGBoost/PennyLane/Qiskit Stack, Git Discipline)
- **Criterion 5 (PLO 10):** Technical Documentation & Traceability (End-to-End ID Synchronization & SHA-256 Provenance)
- **Criterion 6 (PLO 11):** Technical Feasibility & Project Execution (WBS, Dependencies, QPU Quota Math, Risk Mitigation, Monitoring)
- **GA-7:** Document Quality, Academic Presentation & Typography (List of Figures/Tables, Revision Histories, IEEE Citations)

---

## 1. Compiled Mid-Defense PDF Deliverables

| Compiled PDF (`Non Coding/Mid defence docs/`) | LaTeX Source (`latex_src/`) | Evaluation Scope & Rubric Alignment |
|---|---|---|
| **`SRS_and_Literature_Review.pdf`** | `SRS_and_Literature_Review.tex` | **Mandatory Submission #1 (PLO 2, PLO 10, GA-7):** Full SEECS Annex-B SRS structure (Sections 1–6), 6-entry Revision History, External Interface Tables (`EIR-01..10`), Use Case Diagram & Tables (`UC-01..13`), Prioritized Functional Requirements (`FR-01..21`), Non-Functional & Scientific Rules (`NFR-01..16`, `BR-01..08`), Glossary, TBD List, 2023–2026 Literature Review, and Bidirectional RTM. |
| **`System_Design_Specification.pdf`** | `System_Design_Specification.tex` | **Mandatory Submission #2 (PLO 3, PLO 10, GA-7):** Full SEECS 2023 SDS structure (Sections 1–6), Revision History, **Application Evaluation History** (Proposal feedback action log), Hybrid Functional/OOP Methodology & Stage-Gated Process Model, Pipe-and-Filter + Strategy + Guarded Facade patterns, PLO 3 quality constraint justification, 11 embedded UML 2.5 / DFD / ERD / UI diagrams, Alphabetical Data Dictionary, and CLI / 3D Web UI specifications. |
| **`Test_Plan.pdf`** | `Test_Plan.tex` | **Testing & Verification Deliverable (PLO 4, PLO 10, GA-7):** Full verification plan covering Test Items, MVS vs. Deferred FYDP-II scope, 5 Verification Levels & Team Owners, 35-compound offline EGFR fixture, Entry/Exit/Suspension criteria, all 25 individual automated `pytest` cases (`TC-01..25`) + 4 FYDP-II system gates (`TC-26..29`), Defect Management, **Testing Risk Matrix**, and Test Schedule. |
| **`Mid_Defense_Implementation_Report.pdf`** | `Mid_Defense_Implementation_Report.tex` | **Supporting Evidence for MVS, Code Quality & Execution (PLO 5, PLO 10, PLO 11, GA-7):** Native `.venv` EGFR benchmark verification (`run_id = 20261207T045145Z_f8dce054`, `N = 607`), Git commit history, 15-model AUROC/F1/MCC comparison with 1,000-sample 95% bootstrap CIs, $\Delta_{\text{comp}}$ vs. $\Delta_{\text{quant}}$ deconvolution, $8.88 \times 10^{-16}$ endianness parity, IBM Heron ZNE rehearsal ($-60.9\%$ MAE), and complete FYDP-II WBS, QPU quota math, risk register, and tracking workflow. |

---

## 2. UML 2.5, DFD, and ERD Diagrams (`uml/`)

All 13 architectural and design models are maintained as human-readable **PlantUML (`.puml`)** specifications and compiled into high-resolution PNG graphics embedded directly into the LaTeX PDFs:

```text
Non Coding/Mid defence docs/uml/
├── compile_uml.py                                 # One-click PlantUML -> PNG compiler (Kroki API)
├── README.md                                      # Diagram catalog & rubric mapping
├── plantuml/                                      # PlantUML source files (01 through 13)
└── compiled_png/                                  # High-resolution PNGs included by LaTeX
    ├── 01_system_context_use_case.png
    ├── 02_pipeline_component_architecture.png
    ├── 03_detailed_class_diagram.png
    ├── 04_stage6_hardware_sequence_diagram.png
    ├── 05_activity_data_processing_pipeline.png
    ├── 06_test_framework_architecture.png
    ├── 07_quantum_circuit_schematic.png
    ├── 08_system_deployment_diagram.png
    ├── 09_project_execution_gantt.png
    ├── 10_dfd_level0_context.png
    ├── 11_dfd_level1_pipeline.png
    ├── 12_state_transition_checkpoint.png
    └── 13_artifact_erd_schema.png
```

---

## 3. Rebuilding Diagrams, Figures, and LaTeX PDFs

```powershell
# 1. Recompile all 13 PlantUML diagrams into PNGs
py "Non Coding\Mid defence docs\uml\compile_uml.py"

# 2. Regenerate empirical EGFR vector plots from coding/artifacts/
.\coding\.venv\Scripts\python.exe "Non Coding\Mid defence docs\scripts\generate_mid_defense_figures.py"

# 3. Compile all 4 LaTeX documents into PDFs (using Tectonic / XeLaTeX)
cd "Non Coding\Mid defence docs\latex_src"
tectonic -X compile SRS_and_Literature_Review.tex --outdir ..
tectonic -X compile System_Design_Specification.tex --outdir ..
tectonic -X compile Test_Plan.tex --outdir ..
tectonic -X compile Mid_Defense_Implementation_Report.tex --outdir ..

# 4. Run the automated pytest verification suite (from coding/)
.\coding\.venv\Scripts\python.exe -m pytest coding/tests -v
```
