# Data Directory (`data/`)

Large raw and processed molecular tables are excluded from Git via `.gitignore` while small JSON manifests and schemas remain reproducible.

- `data/raw/` — Raw ChEMBL API extracts (`CHEMBL203`, `CHEMBL4523583`), cached locally under CC-BY-SA 4.0.
- `data/curated/` — Deduplicated `(molecule, assay)` median `pIC50` tables with binary activity labels (`Stage 1`).
- `data/features/` — Full 2048-bit Morgan/ECFP4 + RDKit descriptor arrays (`Stage 2`) and train-fitted $d$-dimensional quantum feature arrays (`Stage 3`).

See [`docs/ARCHITECTURE_AND_INTERFACES.md`](../docs/ARCHITECTURE_AND_INTERFACES.md) for exact column and array schemas.
