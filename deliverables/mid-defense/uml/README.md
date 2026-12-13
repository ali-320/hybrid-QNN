# UML Specifications and Diagrams: FYDP Mid Defense

This directory contains the formal UML and architectural diagrams for the Final Year Project:
**Quantum-Aided Drug Discovery: A Deconvoluted Benchmarking Framework (`hybrid_qnn`)**.

Every diagram is provided in both **PlantUML (`.puml`)** and **Mermaid (`.mmd`)** source formats, compiled into crisp high-resolution PNGs in `compiled_png/`.

---

## 1. Directory Structure

```
Non Coding/Mid defence docs/uml/
├── compile_uml.py               # Automated compiler script (uses Kroki REST API)
├── README.md                    # Detailed documentation and Rubric alignment guide
├── plantuml/                    # Standard PlantUML source code (.puml)
│   ├── 01_system_context_use_case.puml
│   ├── 02_pipeline_component_architecture.puml
│   ├── 03_detailed_class_diagram.puml
│   ├── 04_stage6_hardware_sequence_diagram.puml
│   ├── 05_activity_data_processing_pipeline.puml
│   ├── 06_test_framework_architecture.puml
│   ├── 07_quantum_circuit_schematic.puml
│   ├── 08_system_deployment_diagram.puml
│   └── 09_project_execution_gantt.puml
├── mermaid/                     # Standard Mermaid source code (.mmd)
│   ├── 01_system_context_use_case.mmd
│   ├── 02_pipeline_component_architecture.mmd
│   ├── 03_detailed_class_diagram.mmd
│   ├── 04_stage6_hardware_sequence_diagram.mmd
│   ├── 05_activity_data_processing_pipeline.mmd
│   ├── 06_test_framework_architecture.mmd
│   ├── 07_quantum_circuit_schematic.mmd
│   ├── 08_system_deployment_diagram.mmd
│   └── 09_project_execution_gantt.mmd
└── compiled_png/                # High-resolution compiled PNG graphics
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

## 2. Diagram Catalog & Rubric Traceability

| File Prefix | UML Diagram Type | Description & System Scope | Rubric Criteria Aligned |
|---|---|---|---|
| **`01`** | **Use Case / System Context** | Primary actors (Researcher, Evaluator, ChEMBL API, IBM Quantum QPU), system boundaries, and 13 functional use cases. | **PLO 2** (Req Engineering) & **PLO 10** (Documentation) |
| **`02`** | **Component Architecture** | Pipe-and-Filter modular architecture across 6 stages, data stores, dual-view classical controls vs. quantum classifiers. | **PLO 3** (Design & Architecture) |
| **`03`** | **Detailed Class Diagram** | Complete OOP model: `GateOp`, `CircuitEngine`, `VariationalQuantumClassifier`, `QuantumKernelClassifier`, `NoiseCalibrationProfile`, `ParityValidator`, `KrausNoiseSimulator`, `ZNEExtrapolator`, `QPURuntimeWrapper`, `FeatureReducer`. | **PLO 3** (System Design) & **PLO 5** (Code Structure) |
| **`04`** | **Sequence Diagram** | Stage 6 execution: Big/Little Endianness Parity check, Kraus noise rehearsal, unitary gate folding ZNE, and guarded QPU dispatch. | **PLO 3** (Interactions) & **PLO 4** (Test Verification) |
| **`05`** | **Activity / Process Flow** | End-to-end data processing workflow: Ingestion, Curation, Anti-leakage group splitting, Train-only reduction, Parallel model training, and Bootstrap evaluation. | **PLO 2** (Requirements) & **PLO 3** (Data Flow) |
| **`06`** | **Test Framework Architecture** | Automated test harness (25 pytest checks, <25s), chemistry fixtures, hardware mock guards, and mathematical invariant verification. | **PLO 4** (Test Plan & Evaluation) |
| **`07`** | **Quantum Circuit Schematic** | Detailed 4-qubit slice of the $L=2$ VQC: 5 feature maps, near-identity ansatz, linear CNOT ladder, causal light-cone, and calibrated logistic readout. | **PLO 3** (Quantum Design) |
| **`08`** | **Deployment Diagram** | 3-tier physical deployment: Local Developer Workstation, Cloud GPU Node (Colab Pro / Spark), and IBM Quantum Heron QPU (`ibm_kingston`). | **PLO 3** (Scalability & Extensibility) |
| **`09`** | **Project Execution Gantt** | Complete 6-phase project execution roadmap, work breakdown structure (WBS), and milestones comparing FYDP-I completed vs. FYDP-II planned. | **PLO 11** (Project Execution & Feasibility) |

---

## 3. How to View, Edit, and Recompile Diagrams

### Option A: Automated Recompilation (Recommended)
Run the included Python compilation script anytime you modify any `.puml` or `.mmd` file:
```bash
py "Non Coding/Mid defence docs/uml/compile_uml.py"
```
This script queries the free, open-source Kroki multi-diagram rendering engine and compiles all diagrams into high-resolution PNGs in `compiled_png/`.

### Option B: Viewing & Editing in Visual Studio Code
1. Install the **PlantUML** extension (`jebbs.plantuml`) and **Mermaid Preview** extension (`bierner.markdown-mermaid`).
2. Open any file in `plantuml/` or `mermaid/`.
3. Press `Alt + D` (or right-click -> *Preview Current Diagram*) to see interactive live updates as you edit.

### Option C: Online Free Editors (No Installation Required)
- **PlantUML Web:** Paste the contents of any `.puml` file into [https://www.plantuml.com/plantuml/uml/](https://www.plantuml.com/plantuml/uml/) or [https://kroki.io](https://kroki.io).
- **Mermaid Live Editor:** Paste the contents of any `.mmd` file into [https://mermaid.live](https://mermaid.live).
