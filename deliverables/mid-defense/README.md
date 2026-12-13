# Mid-Defense Deliverables: Quantum-Aided Drug Discovery (`hybrid_qnn`)

This directory contains the complete set of mid-defense deliverables prepared for the **NUST–SEECS Final Year Design Project (FYDP-I) Mid Defense (Weeks 14–15)**.

All deliverables have been developed to fulfill the **NUST SEECS FYDP Mid-Defense Evaluation Rubric (BESE Batch)** at the **"Excellent (5)"** standard across all criteria:
- **Criterion 1 (PLO 2):** Requirements Engineering (FR/NFR)
- **Criterion 2 (PLO 3):** System Design and Architectural Pattern
- **Criterion 3 (PLO 4):** Test Plan & Evaluation Strategy
- **Criterion 4 (PLO 5):** Code Quality, Structure & Development Practices
- **Criterion 5 (PLO 10):** Technical Documentation & Traceability
- **Criterion 6 (PLO 11):** Technical Feasibility & Project Execution
- **GA-7:** Document Quality, Academic Presentation & Typography

---

## 1. Primary Mid-Defense Documents (Microsoft Word & PDF)

Both **Microsoft Word (`.docx`)** and **LaTeX-compiled PDF** versions of all four deliverables are provided:

| Document File (`.docx` & `.pdf`) | Rubric Criteria | Primary Content & Scope |
|---|---|---|
| **`SRS_and_Literature_Review.docx`**<br/>`SRS_and_Literature_Review.pdf` | **PLO 2, PLO 10, GA-7** | Comprehensive 2023–2026 QML & QSAR literature review; Prioritized MoSCoW Functional Requirements (FR-01..17); Non-Functional Requirements (NFR-01..06); Bidirectional Requirements Traceability Matrix; UML Use Case & System Context Diagram. |
| **`System_Design_Specification.docx`**<br/>`System_Design_Specification.pdf` | **PLO 3, PLO 10, GA-7** | Six-stage Pipe-and-Filter architecture; Strategy, Facade & Factory patterns; Detailed OOP Class Diagram; Quantum circuit schematic & causal light-cone proof; Endianness translation & Kraus noise; Sequence diagram; Physical deployment diagram. |
| **`Test_Plan.docx`**<br/>`Test_Plan.pdf` | **PLO 4, PLO 10, GA-7** | Automated pytest harness (25 tests in <25s); 35-compound deterministic chemistry fixture; Detailed test case specs (TC-01..25); Mathematical invariant verification; Quality risk matrix; FYDP-II system test plan (TC-26..29). |
| **`Mid_Defense_Implementation_Report.docx`**<br/>`Mid_Defense_Implementation_Report.pdf` | **PLO 5, PLO 10, PLO 11, GA-7** | GitHub repo status (`a8dec1d`); Git commit history; 607-compound curated EGFR MVS dataset; Comparative benchmark table with 1,000-sample bootstrap 95% CIs; Deconvolution of classical compression drop vs. quantum performance; Heron noise rehearsal with ZNE; Comprehensive FYDP-II WBS & Gantt roadmap. |

---

## 2. UML Diagram Specifications & Compiled Assets (`uml/`)

All diagrams are provided in human-readable, standard UML source formats (**PlantUML `.puml`** and **Mermaid `.mmd`**), along with high-resolution compiled PNG graphics:

```
Non Coding/Mid defence docs/uml/
├── compile_uml.py                 # One-click compiler script (Kroki REST API)
├── README.md                      # Diagram catalog & user guide
├── plantuml/                      # Standard PlantUML source code (.puml)
│   ├── 01_system_context_use_case.puml
│   ├── 02_pipeline_component_architecture.puml
│   ├── 03_detailed_class_diagram.puml
│   ├── 04_stage6_hardware_sequence_diagram.puml
│   ├── 05_activity_data_processing_pipeline.puml
│   ├── 06_test_framework_architecture.puml
│   ├── 07_quantum_circuit_schematic.puml
│   ├── 08_system_deployment_diagram.puml
│   └── 09_project_execution_gantt.puml
├── mermaid/                       # Standard Mermaid source code (.mmd)
│   ├── 01_system_context_use_case.mmd
│   ├── 02_pipeline_component_architecture.mmd
│   ├── 03_detailed_class_diagram.mmd
│   ├── 04_stage6_hardware_sequence_diagram.mmd
│   ├── 05_activity_data_processing_pipeline.mmd
│   ├── 06_test_framework_architecture.mmd
│   ├── 07_quantum_circuit_schematic.mmd
│   ├── 08_system_deployment_diagram.mmd
│   └── 09_project_execution_gantt.mmd
└── compiled_png/                  # High-resolution compiled PNG graphics (embedded in Word docs)
    ├── 01_system_context_use_case.png
    ├── 02_pipeline_component_architecture.png
    ├── 03_detailed_class_diagram.png
    ├── 04_stage6_hardware_sequence_diagram.png
    ├── 05_activity_data_processing_pipeline.png
    ├── 06_test_framework_architecture.png
    ├── 07_quantum_circuit_schematic.png
    ├── 08_system_deployment_diagram.png
    └── 09_project_execution_gantt.png
```

---

## 3. Automation Scripts (`scripts/`)

- **`scripts/generate_docx_reports.py`**: Compiles all four Word (`.docx`) documents with professional NUST typography, metadata title pages, callouts, and embedded figures.
- **`uml/compile_uml.py`**: Compiles all `.puml` and `.mmd` diagrams into high-resolution PNGs.
- **`scripts/generate_mid_defense_figures.py`**: Generates publication-grade academic vector PDF and PNG plots from experimental benchmark results.

---

## 4. How to Regenerate All Deliverables

### To recompile all UML diagrams:
```bash
py "Non Coding/Mid defence docs/uml/compile_uml.py"
```

### To regenerate all Word documents (`.docx`):
```bash
py "Non Coding/Mid defence docs/scripts/generate_docx_reports.py"
```

### To run the automated pytest verification test suite (25 tests):
```bash
py -m pytest coding/tests/ -v
```
