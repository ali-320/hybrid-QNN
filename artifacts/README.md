# Artifacts Directory (`artifacts/`)

Stores versioned split indices, frozen circuit checkpoints, hardware calibration logs, and final benchmark tables.

- `artifacts/splits/` — Immutable `train / val / test` split index JSON manifests (`Stage 1` — tracked in Git once locked).
- `artifacts/checkpoints/` — Frozen trained VQC parameter JSONs ready for Qiskit parity verification (`Stage 4`).
- `artifacts/runs/` — Simulator sweep logs, classical baseline outputs, and IBM Quantum QPU execution + calibration snapshots (`Stages 5 & 6`).
- `artifacts/tables/` — Regenerable CSV/Markdown tables and `run_manifest.json` provenance files for the final thesis and paper.
