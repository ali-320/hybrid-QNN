# Mid-Defense Deliverables: Quantum-Aided Drug Discovery (`hybrid_qnn`)

This directory contains the complete set of mid-defense deliverables prepared for the **NUST–SEECS Final Year Design Project (FYDP-I) Mid Defense (Weeks 14–15)**.

All deliverables target the **NUST SEECS FYDP Mid-Defense Evaluation Rubric (BESE Batch)**:
- **Criterion 1 (PLO 2):** Requirements Engineering (FR/NFR)
- **Criterion 2 (PLO 3):** System Design and Architectural Pattern
- **Criterion 3 (PLO 4):** Test Plan & Evaluation Strategy
- **Criterion 4 (PLO 5):** Code Quality, Structure & Development Practices
- **Criterion 5 (PLO 10):** Technical Documentation & Traceability
- **Criterion 6 (PLO 11):** Technical Feasibility & Project Execution
- **GA-7:** Document Quality, Academic Presentation & Typography

---

## 0. Source of truth: LaTeX

**`latex_src/*.tex` is the single source for every document in this directory.**
The tracked `.pdf` files are build outputs of those sources, compiled with pdfLaTeX.

Microsoft Word (`.docx`) output and its generator scripts were removed on 2026-12-11.
They were a second, independent copy of the same prose and had already begun to drift from
the LaTeX. Edit the `.tex`, recompile, and commit both the `.tex` and the regenerated `.pdf`
so that every wording change is visible in the diff.

---

## 1. Primary Mid-Defense Documents

| LaTeX source (`latex_src/`) | Compiled output | Rubric Criteria | Primary Content & Scope |
|---|---|---|---|
| `SRS_and_Literature_Review.tex` | `SRS_and_Literature_Review.pdf` | **PLO 2, PLO 10, GA-7** | 2023–2026 QML & QSAR literature review; Prioritized MoSCoW Functional Requirements (FR-01..17); Non-Functional Requirements (NFR-01..06); Bidirectional Requirements Traceability Matrix; UML Use Case & System Context Diagram. |
| `System_Design_Specification.tex` | `System_Design_Specification.pdf` | **PLO 3, PLO 10, GA-7** | Six-stage Pipe-and-Filter architecture; Strategy, Facade & Factory patterns; Detailed OOP Class Diagram; Quantum circuit schematic & causal light-cone proof; Endianness translation & Kraus noise; Sequence diagram; Physical deployment diagram. |
| `Test_Plan.tex` | `Test_Plan.pdf` | **PLO 4, PLO 10, GA-7** | Automated pytest harness; deterministic chemistry fixture; Detailed test case specs (TC-01..25); Mathematical invariant verification; Quality risk matrix; FYDP-II system test plan (TC-26..29). |
| `Mid_Defense_Implementation_Report.tex` | `Mid_Defense_Implementation_Report.pdf` | **PLO 5, PLO 10, PLO 11, GA-7** | GitHub repo status; Git commit history; curated EGFR dataset; Comparative benchmark table with bootstrap 95% CIs; Deconvolution of classical compression drop vs. quantum performance; Heron noise rehearsal with ZNE; FYDP-II WBS & Gantt roadmap. |

Shared LaTeX assets live alongside the sources:

```
latex_src/
├── seecs_report.sty                # Shared NUST SEECS preamble, colours and float styles
├── references.bib                  # Bibliography
└── figures/
    ├── nust_logo.png               # Title-page logo (used by seecs_report.sty)
    ├── fig_headline_benchmark.pdf / .png          # Result plots (matplotlib)
    ├── fig_deconvolution_and_ablations.pdf / .png
    ├── fig_egfr_dataset_eda.pdf / .png
    ├── fig_sample_efficiency_and_zne.pdf / .png
    ├── fig_context.png              # Document diagrams (PlantUML)
    ├── fig_pipeline.png
    ├── fig_classes.png
    ├── fig_stage6_sequence.png
    ├── fig_test_framework.png
    └── fig_timeline.png
```

For the result plots the documents embed the vector `.pdf`; the `.png` copies are kept for
slides and for the GitHub preview of this directory.

The six document diagrams are rendered from `uml/plantuml/fig_*.puml` by
`scripts/render_doc_figures.py`. Edit the `.puml`, re-run that script, then recompile the
affected `.tex`. The only figure still drawn inline is the quantum circuit in the SDS, which
is TikZ because PlantUML cannot express qubit wires and gates.

---

## 2. UML Diagram Specifications & Compiled Assets (`uml/`)

Standalone diagram sources in two standard formats (**PlantUML `.puml`** and
**Mermaid `.mmd`**) plus compiled PNGs, for slides, the wiki and design review:

```
uml/
├── compile_uml.py                 # One-click compiler script (Kroki REST API)
├── README.md                      # Diagram catalog & user guide
├── plantuml/                      # PlantUML sources (.puml)   -- 9 diagrams
├── mermaid/                       # Mermaid sources (.mmd)     -- 9 diagrams
└── compiled_png/                  # Compiled PNG graphics      -- 9 diagrams
```

Diagrams 01–09: system context & use case, pipeline component architecture, detailed class
diagram, Stage 6 hardware sequence, activity/data-processing pipeline, test framework
architecture, quantum circuit schematic, deployment diagram, project execution Gantt.

---

## 3. Automation Scripts (`scripts/`)

- **`scripts/generate_mid_defense_figures.py`**: Generates the vector PDF and PNG benchmark
  plots in `latex_src/figures/` from experimental results.
- **`scripts/render_doc_figures.py`**: Renders `uml/plantuml/fig_*.puml` into
  `latex_src/figures/*.png` — the six diagrams embedded in the documents.
- **`uml/compile_uml.py`**: Compiles the standalone `.puml` and `.mmd` diagram catalog in
  `uml/` into `uml/compiled_png/`, for slides and the wiki. Not used by the documents.

---

## 4. How to Rebuild

Run from the repository root.

### Recompile one document

The documents use BibTeX, so the full four-pass sequence is required — running
`pdflatex` alone leaves citations rendered as `[?]`:

```bash
cd deliverables/mid-defense/latex_src
pdflatex -interaction=nonstopmode System_Design_Specification.tex
bibtex   System_Design_Specification
pdflatex -interaction=nonstopmode System_Design_Specification.tex
pdflatex -interaction=nonstopmode System_Design_Specification.tex
```

Move the resulting `.pdf` up one level, replacing the tracked copy, and delete the
`.aux`, `.log`, `.out`, `.toc`, `.bbl` and `.blg` build artifacts.

### Regenerate the benchmark figures:
```bash
py deliverables/mid-defense/scripts/generate_mid_defense_figures.py
```

### Re-render the document diagrams (after editing any `uml/plantuml/fig_*.puml`):
```bash
cd deliverables/mid-defense
py scripts/render_doc_figures.py
```

### Recompile all UML diagrams:
```bash
py deliverables/mid-defense/uml/compile_uml.py
```

### Run the automated pytest verification suite:
```bash
py -m pytest tests/ -v
```
