Audit the current repository changes (or specified module) against our pre-registered FYP protocol in `docs/PREREGISTRATION_AND_PROTOCOL.md` and `AGENTS.md`.

Check and report PASS / WARN / FAIL on each item with exact file:line references:

1. **Protected Files Intact:** Confirm `README.md`, `Fundings.md`, `docs/PREREGISTRATION_AND_PROTOCOL.md`, and `configs/experiment_default.toml` were not accidentally deleted or altered without authorization.
2. **Zero Data Leakage:** Confirm train/val/test split indices are generated before preprocessing, and that `StandardScaler`, `PCA`, L2 normalizers, and feature selectors call `.fit()` strictly on `train` data.
3. **Compression-Loss Control:** Confirm classical baselines can run on both full features (2048-bit ECFP4 + descriptors) and the identical reduced `d`-dimensional quantum feature set.
4. **Baseline Fairness & Imbalance Rule:** Confirm identical splits and seeds across quantum and classical models, Logistic Regression inclusion, and class weighting (no SMOTE/synthetic oversampling).
5. **Hardware & QPU Safety:** Confirm no real IBM Quantum QPU calls occur inside training/sweep loops, and that PennyLane <-> Qiskit statevector parity (`atol=1e-6`) is enforced before hardware execution.
6. **Secrets & Artifact Hygiene:** Confirm no API tokens, `.env` secrets, or large raw data binaries are staged for commit.
