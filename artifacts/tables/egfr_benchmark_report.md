# EGFR (`CHEMBL203`) Controlled Hybrid Benchmark Report

- **Data Source:** `chembl203_cached_rest` (607 unique deduplicated EGFR compounds, cutoff $\text{pIC}_{50} \ge 6.0$)
- **Leakage-Safe Document Split (`seed=42`):** `train=428` (60.3% active) · `val=91` (61.5% active) · `test=88` (48.9% active)
- **PennyLane $\leftrightarrow$ Qiskit Statevector Parity Check:** `PASS` ($\max |\Delta \langle Z_0 \rangle| = 3.33e-16 \le 10^{-6}$)

## 1. Headline Classical vs. Quantum Kernel vs. Variational Benchmark

| Paradigm | Model | Feature View | Params / SVs | Test AUROC [95% CI] | F1 | MCC |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Classical | **Logistic Regression** | Full (2058 dims) | 2059 | `0.944 [0.897, 0.981]` | 0.850 | 0.733 |
| Classical | **Logistic Regression** | Matched (d=8) | 9 | `0.877 [0.793, 0.947]` | 0.829 | 0.684 |
| Classical | **Random Forest** | Full (2058 dims) | 4702 | `0.920 [0.856, 0.970]` | 0.857 | 0.728 |
| Classical | **Random Forest** | Matched (d=8) | 5106 | `0.858 [0.773, 0.938]` | 0.847 | 0.704 |
| Classical | **XGBoost / GBDT** | Full (2058 dims) | 800 | `0.936 [0.875, 0.979]` | 0.829 | 0.684 |
| Classical | **XGBoost / GBDT** | Matched (d=8) | 800 | `0.872 [0.792, 0.943]` | 0.850 | 0.733 |
| Quantum Kernel | **QSVC (ANGLE)** | Matched (d=8) | 78 | `0.882 [0.799, 0.949]` | 0.791 | 0.573 |
| Quantum Kernel | **QSVC (IQP)** | Matched (d=8) | 82 | `0.856 [0.767, 0.932]` | 0.672 | 0.184 |
| Variational QNN | **VQC (basis, Linear CNOT)** | Matched (d=8) | 34 | `0.268 [0.166, 0.381]` | 0.682 | 0.240 |
| Variational QNN | **VQC (angle, Linear CNOT)** | Matched (d=8) | 34 | `0.839 [0.743, 0.915]` | 0.764 | 0.524 |
| Variational QNN | **VQC (angle, None (Ablation))** | Matched (d=8) | 34 | `0.705 [0.594, 0.805]` | 0.673 | 0.214 |
| Variational QNN | **VQC (amplitude, Linear CNOT)** | Matched (d=8) | 14 | `0.861 [0.774, 0.937]` | 0.847 | 0.704 |
| Variational QNN | **VQC (iqp, Linear CNOT)** | Matched (d=8) | 34 | `0.727 [0.620, 0.828]` | 0.696 | 0.369 |
| Variational QNN | **VQC (iqp, None (Ablation))** | Matched (d=8) | 34 | `0.749 [0.649, 0.848]` | 0.713 | 0.367 |
| Variational QNN | **VQC (reuploading, Linear CNOT)** | Matched (d=8) | 34 | `0.763 [0.659, 0.861]` | 0.720 | 0.388 |

## 2. Dorsey (2024) Compression-Loss Deconvolution (Matched against Logistic Regression)

- **Classical Compression Drop ($\Delta_{\text{comp}} = \text{AUROC}_{2058} - \text{AUROC}_{d}$):** `+0.0672`
- **Matched-Dimension Quantum Delta ($\Delta_{\text{quant}} = \text{AUROC}_{\text{VQC}, d} - \text{AUROC}_{\text{LR}, d}$):** `-0.0372`
- **End-to-End Hybrid Delta ($\Delta_{\text{e2e}} = \text{AUROC}_{\text{VQC}, d} - \text{AUROC}_{2058}$):** `-0.1044`

## 3. Stage 6 Three-Tier Fidelity & ZNE Mitigation Ladder (`ibm_kingston_heron_r2_calibrated`)

- **Frozen Circuit:** `VQC (angle)`, `8` qubits, `14` CNOTs, `4096` shots, ZNE scales `[1, 3, 5]`

| Execution Tier | Test AUROC [95% CI] | F1 | MCC | $|\text{AUROC}_{\text{sim}} - \text{AUROC}_{\text{tier}}|$ | $\text{MAE}(\langle Z_0 \rangle)$ |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Ideal Statevector (`1e-6` Qiskit Parity Verified)** | `0.840 [0.745, 0.916]` | 0.764 | 0.524 | `0.0000` | `0.00000` |
| **2. Calibrated NISQ Hardware Noise (Unmitigated)** | `0.840 [0.747, 0.918]` | 0.773 | 0.546 | `0.0000` | `0.04087` |
| **3. Mitigated (Unitary Folding ZNE + Readout Inversion)** | `0.839 [0.747, 0.918]` | 0.764 | 0.524 | `0.0005` | `0.01257` |
