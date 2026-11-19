Generate a clear, supervisor-ready and team-ready status summary of the `hybrid-QNN` repository mapped against `docs/PROJECT_PLAN.md`:

1. Inspect `src/hybrid_qnn/`, `tests/`, `configs/`, and `artifacts/` ( plus recent `git log -n 10`).
2. Report completion status (`Completed`, `In Progress`, `Scaffolded / Pending`) for:
   - **Phases P1 – P6** and **Gates G1 – G4**
   - **Objectives O1 – O6**
   - **Pipeline Stage Workstreams** (Classical Pipeline & Controls, Quantum Circuits & Ablations, Hardware Validation, Evaluation & Reproducibility).
3. Run `pytest` and report test health.
4. List the top 3 concrete next engineering tasks in dependency order (respecting the "Data Before Quantum" and "Simulator Before Hardware" rules).
