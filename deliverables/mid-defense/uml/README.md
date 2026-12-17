# UML 2.5, DFD, and ERD Specifications: FYDP Mid Defense

This directory contains all formal UML 2.5, Data Flow (DFD), Entity-Relationship (ERD), and project schedule diagrams for **Quantum-Aided Drug Discovery (`hybrid_qnn`)**.

All diagrams are authored in **PlantUML (`plantuml/*.puml`)** and compiled to high-resolution PNG graphics in `compiled_png/` for direct inclusion in our LaTeX deliverables (`../latex_src/*.tex`).

---

## 1. Complete Diagram Catalog (13 Models)

| Prefix | Model Type | Scope & Contents | Embedded In | Rubric PLO |
|---|---|---|---|---|
| **`01`** | **UML 2.5 Use Case & Context** | Researchers, Evaluators, ChEMBL REST API, IBM Quantum Cloud, and `UC-01`..`UC-13` with `<<include>>`/`<<extend>>`. | `SRS` (Fig. 1) | PLO 2, PLO 10 |
| **`02`** | **Component Architecture** | Six-stage Pipe-and-Filter architecture, artifact stores, and parallel 2058-D / $d$-D / Quantum tracks. | `SDS` (Fig. 2) | PLO 3 |
| **`03`** | **UML 2.5 Class & Module Diagram** | `GateOp`, `VariationalQuantumClassifier`, `QuantumKernelClassifier`, `NoiseCalibrationProfile`, `ParityVerificationError`, and stage module interfaces. | `SDS` (Fig. 3) | PLO 3, PLO 5 |
| **`04`** | **UML 2.5 Sequence Diagram** | Stage 6 runtime sequence: $10^{-6}$ parity gate (`alt`), odd-factor Kraus/ZNE loop (`loop`), and quota-guarded QPU dispatch. | `SDS` (Fig. 6) | PLO 3, PLO 4 |
| **`05`** | **UML 2.5 Activity Diagram** | End-to-end control flow from TOML SHA-256 hashing and Stage 1 leakage audit through `fork`/`join` parallel modeling and bootstrap reporting. | `SDS` (Fig. 5) | PLO 2, PLO 3 |
| **`06`** | **Test Framework Architecture** | 5 `pytest` test modules (`TC-01..25`), 35-row EGFR fixture, runtime QPU guards, and 7 mathematical invariant checks. | `Test Plan` (Fig. 1) | PLO 4 |
| **`07`** | **Quantum Circuit Schematic** | 4-qubit slice of the $L=2$ VQC showing feature maps, near-identity ansatz, linear CNOT ladder, causal light-cone proof, and logistic calibration. | `SDS` (Fig. 4) | PLO 3 |
| **`08`** | **UML 2.5 Deployment Diagram** | 3-tier execution across Local 16 GB Workstation, Cloud GPU Node (Colab/DGX), EMBL-EBI ChEMBL Server, and IBM Heron QPU (`ibm_kingston`). | `SDS` (Fig. 1) | PLO 3 |
| **`09`** | **Project Execution Gantt** | Full P1–P6 timeline across completed FYDP-I MVS milestones and scheduled FYDP-II Gates G2, G3, and G4. | `Impl. Report` (Fig. 1) | PLO 11 |
| **`10`** | **DFD Level 0 (Context)** | External data flows between Researcher, Evaluator, ChEMBL REST API, IBM Quantum Cloud, and Process `0.0`. | `SDS` (Fig. 8) | PLO 3 |
| **`11`** | **DFD Level 1 (Balanced Pipeline)** | Balanced decomposition into 7 internal processes (`1.0`–`7.0`) and 5 persistent disk stores (`D1`–`D5`). | `SDS` (Fig. 9) | PLO 3 |
| **`12`** | **UML 2.5 State Transition** | Lifecycle of a VQC checkpoint across `Initialized`, `Training`, `Frozen_On_Disk`, `Parity_Verified`/`Parity_Rejected`, `Noise_Rehearsed`, `DryRun_Transpiled`/`Quota_Blocked`, `QPU_Executed`, and `Provenance_Archived`. | `SDS` (Fig. 7) | PLO 3 |
| **`13`** | **Artifact ERD Schema** | Crow's-foot entity-relationship schema across all 9 persistent TOML/JSON/CSV/NPZ file-contract entities. | `SDS` (Fig. 10) | PLO 3, PLO 10 |

---

## 2. Recompiling Diagrams

```powershell
py "Non Coding\Mid defence docs\uml\compile_uml.py"
```
