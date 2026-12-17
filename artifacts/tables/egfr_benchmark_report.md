# EGFR (`CHEMBL203`) Controlled Hybrid Benchmark Report

- **Data Source:** `chembl203_cached_rest` (607 unique deduplicated EGFR compounds, cutoff $\text{pIC}_{50} \ge 6.0$)
- **Leakage-Safe Document Split (`seed=42`):** `train=428` (60.3% active) · `val=91` (61.5% active) · `test=88` (48.9% active)
- **PennyLane $\leftrightarrow$ Qiskit Statevector Parity Check:** `PASS` ($\max |\Delta \langle Z_0 \rangle| = 8.88e-16 \le 10^{-6}$)

## 1. Headline Classical vs. Quantum Kernel vs. Variational Benchmark

| Paradigm | Model | Feature View | Params / SVs | Test AUROC [95% CI] | F1 | MCC |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Classical | **Logistic Regression** | Full (2058 dims) | 2059 | `0.961 [0.922, 0.989]` | 0.900 | 0.825 |
| Classical | **Logistic Regression** | Matched (d=8) | 9 | `0.903 [0.826, 0.960]` | 0.837 | 0.682 |
| Classical | **Random Forest** | Full (2058 dims) | 4252 | `0.913 [0.845, 0.970]` | 0.843 | 0.706 |
| Classical | **Random Forest** | Matched (d=8) | 5016 | `0.904 [0.832, 0.966]` | 0.900 | 0.825 |
| Classical | **XGBoost / GBDT** | Full (2058 dims) | 1200 | `0.948 [0.899, 0.983]` | 0.850 | 0.733 |
| Classical | **XGBoost / GBDT** | Matched (d=8) | 1200 | `0.904 [0.837, 0.963]` | 0.886 | 0.805 |
| Quantum Kernel | **QSVC (ANGLE)** | Matched (d=8) | 58 | `0.863 [0.788, 0.930]` | 0.814 | 0.636 |
| Quantum Kernel | **QSVC (IQP)** | Matched (d=8) | 80 | `0.892 [0.817, 0.955]` | 0.694 | 0.287 |
| Variational QNN | **VQC (basis, Linear CNOT)** | Matched (d=8) | 34 | `0.300 [0.192, 0.418]` | 0.656 | 0.000 |
| Variational QNN | **VQC (angle, Linear CNOT)** | Matched (d=8) | 34 | `0.668 [0.539, 0.772]` | 0.687 | 0.314 |
| Variational QNN | **VQC (angle, None (Ablation))** | Matched (d=8) | 34 | `0.585 [0.466, 0.702]` | 0.656 | 0.000 |
| Variational QNN | **VQC (amplitude, Linear CNOT)** | Matched (d=8) | 14 | `0.857 [0.766, 0.930]` | 0.775 | 0.595 |
| Variational QNN | **VQC (iqp, Linear CNOT)** | Matched (d=8) | 34 | `0.663 [0.526, 0.760]` | 0.441 | 0.140 |
| Variational QNN | **VQC (iqp, None (Ablation))** | Matched (d=8) | 34 | `0.658 [0.526, 0.780]` | 0.716 | 0.354 |
| Variational QNN | **VQC (reuploading, Linear CNOT)** | Matched (d=8) | 34 | `0.658 [0.527, 0.764]` | 0.631 | 0.096 |

## 2. Dorsey (2024) Compression-Loss Deconvolution (Matched against Logistic Regression)

- **Classical Compression Drop ($\Delta_{\text{comp}} = \text{AUROC}_{2058} - \text{AUROC}_{d}$):** `+0.0578`
- **Matched-Dimension Quantum Delta ($\Delta_{\text{quant}} = \text{AUROC}_{\text{VQC}, d} - \text{AUROC}_{\text{LR}, d}$):** `-0.2354`
- **End-to-End Hybrid Delta ($\Delta_{\text{e2e}} = \text{AUROC}_{\text{VQC}, d} - \text{AUROC}_{2058}$):** `-0.2932`

## 3. Stage 6 Three-Tier Fidelity & ZNE Mitigation Ladder (`ibm_kingston_heron_r2_calibrated`)

- **Frozen Circuit:** `VQC (angle)`, `8` qubits, `14` CNOTs, `4096` shots, ZNE scales `[1, 3, 5]`

| Execution Tier | Test AUROC [95% CI] | F1 | MCC | $|\text{AUROC}_{\text{sim}} - \text{AUROC}_{\text{tier}}|$ | $\text{MAE}(\langle Z_0 \rangle)$ |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Ideal Statevector (`1e-6` Qiskit Parity Verified)** | `0.668 [0.539, 0.772]` | 0.687 | 0.314 | `0.0000` | `0.00000` |
| **2. Calibrated NISQ Hardware Noise (Unmitigated)** | `0.665 [0.538, 0.771]` | 0.687 | 0.314 | `0.0026` | `0.03457` |
| **3. Mitigated (Unitary Folding ZNE + Readout Inversion)** | `0.665 [0.539, 0.773]` | 0.687 | 0.314 | `0.0034` | `0.01350` |
