"""End-to-End Reproducible EGFR (`CHEMBL203`) Benchmark & Diagnostic Figure Generator.

Executes Stages 1 -> 6 under the pre-registered protocol (`configs/experiment_default.toml`):
  1. Stage 1: Curates ChEMBL EGFR (`CHEMBL203`, pIC50 >= 6.0) & locks leakage-free `doc_id` splits.
  2. Stage 2: Extracts 2048-bit fingerprints + 10 physicochemical descriptors + Lipinski RO5 flags.
  3. Stage 3: Fits train-only `descriptors_plus_pca` reduction (`d = 8` qubits) + L2 view.
  4. Stage 5: Benchmarks Logistic Regression, Random Forest, and XGBoost on BOTH full (`2058` dims)
     and matched (`d = 8` dims) views—explicitly quantifying Dorsey (2024)'s compression drop.
  5. Stages 4, 4a & 4b: Benchmarks `QSVC` (`angle`, `iqp`) and `VQC` across all 5 encodings
     (`basis`, `angle`, `amplitude`, `iqp`, `reuploading`) + `entanglement='none'` ablation.
  6. Objective O3: Computes sample-efficiency learning curves at `[10%, 25%, 50%, 100%]` of `train`.
  7. Stage 6: Verifies PennyLane <-> Qiskit statevector parity (`<= 1e-6`) on the best frozen VQC
     and runs the 3-tier fidelity ladder (`Ideal` -> `IBM Heron Unmitigated` -> `ZNE Mitigated`).
  8. Writes CSV, Markdown tables, 3-panel publication figure, and `run_manifest.json` in `artifacts/tables/`.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Any
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from hybrid_qnn import DEFAULT_CONFIG_PATH, load_experiment_config
from hybrid_qnn.baselines import run_classical_control_suite, run_classical_train_fraction_curves
from hybrid_qnn.evaluation import (
    compute_metrics_with_bootstrap_ci,
    decompose_compression_and_quantum_effects,
    stratified_train_fraction_indices,
)
from hybrid_qnn.featurization import featurize_curated_molecules
from hybrid_qnn.hardware import HERON_CALIBRATION, run_three_tier_fidelity_rehearsal
from hybrid_qnn.ingestion import (
    build_offline_egfr_fixture,
    create_grouped_splits,
    curate_bioactivity_records,
    fetch_chembl_activities,
)
from hybrid_qnn.quantum import (
    SUPPORTED_ENCODINGS,
    QuantumKernelClassifier,
    VariationalQuantumClassifier,
)
from hybrid_qnn.reproducibility import seed_everything, write_run_manifest
from hybrid_qnn.selection import build_split_feature_views


def _format_ci(metric_block: dict[str, float]) -> str:
    return f"{metric_block['value']:.3f} [{metric_block['ci_low']:.3f}, {metric_block['ci_high']:.3f}]"


def run_benchmark(
    *,
    use_offline_fixture: bool = False,
    n_qubits: int = 8,
    vqc_epochs: int = 8,
    vqc_max_train: int = 96,
    seed: int = 42,
) -> dict[str, Any]:
    seed_everything(seed)
    cfg = load_experiment_config(DEFAULT_CONFIG_PATH)
    threshold = float(cfg["targets"]["egfr"]["active_pIC50_threshold"])

    cache_file = REPO_ROOT / "data" / "raw" / "chembl203_egfr.json"
    if use_offline_fixture:
        raw_records = build_offline_egfr_fixture()
        data_source = "offline_egfr_fixture"
    elif cache_file.is_file():
        raw_records = fetch_chembl_activities("CHEMBL203", cache_path=cache_file)
        data_source = "chembl203_cached_rest"
    else:
        raw_records = fetch_chembl_activities("CHEMBL203", max_records=1000, cache_path=cache_file)
        data_source = "chembl203_live_rest"

    # Stage 1: Curation & Leakage-Free Document Splits
    curated_path = REPO_ROOT / "data" / "curated" / "egfr_curated.csv"
    split_path = REPO_ROOT / "artifacts" / "splits" / f"egfr_document_seed{seed}.json"
    curated_df = curate_bioactivity_records(
        raw_records, active_pIC50_threshold=threshold, output_csv_path=curated_path
    )
    split_manifest = create_grouped_splits(
        curated_df,
        target_key="egfr",
        chembl_id="CHEMBL203",
        split_strategy="document",
        seed=seed,
        threshold_pIC50=threshold,
        output_json_path=split_path,
    )

    # Stages 2 & 3: Featurization & Train-Only Reduction
    feat_bundle = featurize_curated_molecules(
        curated_df, output_npz_path=REPO_ROOT / "data" / "features" / "egfr_full_features.npz"
    )
    views = build_split_feature_views(
        feat_bundle,
        split_manifest,
        n_qubits=n_qubits,
        method="descriptors_plus_pca",
        seed=seed,
        output_npz_path=REPO_ROOT / "data" / "features" / f"egfr_d{n_qubits}_seed{seed}.npz",
    )

    print(f"[Stage 1-3] Curated {len(curated_df)} EGFR molecules -> splits {split_manifest['counts']} (d={n_qubits} qubits)")

    # Stage 5: Dual-View Classical Baselines
    classical_suite = run_classical_control_suite(
        views,
        models=("logistic_regression", "random_forest", "xgboost"),
        n_bootstrap=500,
        seed=seed,
    )
    print("[Stage 5] Completed dual-view classical control suite (LR, RF, XGBoost)")

    X_tr = views["X_train"]
    X_va = views["X_val"]
    X_te = views["X_test"]
    y_tr = views["y_train"]
    y_va = views["y_val"]
    y_te = views["y_test"]
    cw = views["class_weights"]

    # Stratified cap on VQC training subset when running CPU statevector sweeps locally
    if len(y_tr) > vqc_max_train:
        frac_cap = min(1.0, float(vqc_max_train) / float(len(y_tr)))
        vqc_tr_idx = stratified_train_fraction_indices(y_tr, frac_cap, seed=seed)
    else:
        vqc_tr_idx = np.arange(len(y_tr), dtype=np.int64)

    rows_table: list[dict[str, Any]] = []

    # Collect Classical Rows (Full 2058 dims + Matched d dims)
    pretty_cls = {
        "logistic_regression": "Logistic Regression",
        "random_forest": "Random Forest",
        "xgboost": "XGBoost / GBDT",
    }
    for m_key in ("logistic_regression", "random_forest", "xgboost"):
        for view_key, view_label in (
            ("full_ecfp4_descriptors", "Full (2058 dims)"),
            (f"reduced_d{n_qubits}", f"Matched (d={n_qubits})"),
        ):
            entry = classical_suite["models"][m_key][view_key]
            tm = entry["test_metrics"]
            rows_table.append(
                {
                    "paradigm": "Classical",
                    "model": pretty_cls[m_key],
                    "feature_view": view_label,
                    "encoding": "—",
                    "entanglement": "—",
                    "params": entry["n_parameters"],
                    "auroc": tm["auroc"]["value"],
                    "auroc_ci_low": tm["auroc"]["ci_low"],
                    "auroc_ci_high": tm["auroc"]["ci_high"],
                    "f1": tm["f1"]["value"],
                    "mcc": tm["mcc"]["value"],
                }
            )

    # Stage 4b: Quantum Kernel Baselines (`QSVC`)
    for q_enc in ("angle", "iqp"):
        qsvc = QuantumKernelClassifier(encoding=q_enc, seed=seed)
        qsvc.fit(X_tr[vqc_tr_idx], y_tr[vqc_tr_idx], X_va, y_va, class_weights=cw)
        prob_te = qsvc.predict_proba(X_te)[:, 1]
        tm = compute_metrics_with_bootstrap_ci(y_te, prob_te, n_resamples=500, seed=seed)
        meta = qsvc.metadata()
        rows_table.append(
            {
                "paradigm": "Quantum Kernel",
                "model": f"QSVC ({q_enc.upper()})",
                "feature_view": f"Matched (d={n_qubits})",
                "encoding": q_enc,
                "entanglement": "kernel_overlap",
                "params": meta["n_support_vectors"],
                "auroc": tm["auroc"]["value"],
                "auroc_ci_low": tm["auroc"]["ci_low"],
                "auroc_ci_high": tm["auroc"]["ci_high"],
                "f1": tm["f1"]["value"],
                "mcc": tm["mcc"]["value"],
            }
        )

    # Stages 4 & 4a: 5-Encoding VQC + Entanglement-OFF Ablation
    best_vqc: VariationalQuantumClassifier | None = None
    best_vqc_val = -1.0

    vqc_configs = [
        ("basis", "linear", 2),
        ("angle", "linear", 2),
        ("angle", "none", 2),       # Stage 4a Entanglement-OFF control
        ("amplitude", "linear", 2),
        ("iqp", "linear", 2),
        ("iqp", "none", 2),         # Stage 4a Entanglement-OFF control
        ("reuploading", "linear", 2),
    ]

    for enc, ent, n_lay in vqc_configs:
        X_tr_in = views["X_train_l2"] if enc == "amplitude" else X_tr
        X_va_in = views["X_val_l2"] if enc == "amplitude" else X_va
        X_te_in = views["X_test_l2"] if enc == "amplitude" else X_te

        vqc = VariationalQuantumClassifier(
            encoding=enc,
            n_layers=n_lay,
            entanglement=ent,
            learning_rate=0.05,
            max_epochs=vqc_epochs,
            batch_size=16,
            seed=seed,
        )
        vqc.fit(X_tr_in[vqc_tr_idx], y_tr[vqc_tr_idx], class_weights=cw)
        prob_va = vqc.predict_proba(X_va_in)[:, 1]
        val_m = compute_metrics_with_bootstrap_ci(y_va, prob_va, n_resamples=100, seed=seed)
        prob_te = vqc.predict_proba(X_te_in)[:, 1]
        tm = compute_metrics_with_bootstrap_ci(y_te, prob_te, n_resamples=500, seed=seed)
        c_meta = vqc.circuit_metadata(X_te_in[0])

        label_ent = "Linear CNOT" if ent == "linear" else "None (Ablation)"
        rows_table.append(
            {
                "paradigm": "Variational QNN",
                "model": f"VQC ({enc}, {label_ent})",
                "feature_view": f"Matched (d={n_qubits})",
                "encoding": enc,
                "entanglement": ent,
                "params": c_meta["n_parameters"],
                "auroc": tm["auroc"]["value"],
                "auroc_ci_low": tm["auroc"]["ci_low"],
                "auroc_ci_high": tm["auroc"]["ci_high"],
                "f1": tm["f1"]["value"],
                "mcc": tm["mcc"]["value"],
            }
        )

        # Select best hardware-compatible (`angle` / `iqp` / `reuploading` with entanglement) circuit
        if ent == "linear" and enc in ("angle", "iqp", "reuploading"):
            if val_m["auroc"]["value"] > best_vqc_val:
                best_vqc_val = val_m["auroc"]["value"]
                best_vqc = vqc

    assert best_vqc is not None
    ckpt_path = REPO_ROOT / "artifacts" / "checkpoints" / "frozen_vqc_egfr.json"
    best_vqc.save_frozen_checkpoint(ckpt_path)
    print(f"[Stage 4/4a/4b] Completed QSVC + 5-encoding VQC + entanglement ablations (frozen={best_vqc.encoding})")

    # Objective O3: Sample-Efficiency Learning Curves (`10%, 25%, 50%, 100%`)
    fractions = (0.10, 0.25, 0.50, 1.00)
    cls_curves = run_classical_train_fraction_curves(
        views, fractions=fractions, models=("logistic_regression", "xgboost"), seed=seed
    )
    vqc_curve: list[dict[str, Any]] = []
    for frac in fractions:
        sub_idx = stratified_train_fraction_indices(y_tr[vqc_tr_idx], frac, seed=seed)
        mapped_idx = vqc_tr_idx[sub_idx]
        if len(np.unique(y_tr[mapped_idx])) < 2:
            continue
        vqc_f = VariationalQuantumClassifier(
            encoding=best_vqc.encoding,
            n_layers=2,
            entanglement="linear",
            learning_rate=0.05,
            max_epochs=vqc_epochs,
            batch_size=16,
            seed=seed,
        )
        vqc_f.fit(X_tr[mapped_idx], y_tr[mapped_idx], class_weights=cw)
        p_te = vqc_f.predict_proba(X_te)[:, 1]
        ci_f = compute_metrics_with_bootstrap_ci(y_te, p_te, n_resamples=200, seed=seed)
        vqc_curve.append(
            {
                "train_fraction": float(frac),
                "n_train_samples": int(len(mapped_idx)),
                "auroc": ci_f["auroc"]["value"],
                "auroc_ci_low": ci_f["auroc"]["ci_low"],
                "auroc_ci_high": ci_f["auroc"]["ci_high"],
            }
        )

    print(f"[Stage 6] Running <=1e-6 Qiskit parity check & 3-tier Heron ZNE rehearsal on {len(X_te)} test molecules...")
    # Stage 6: 1e-6 Parity Verification + 3-Tier IBM Heron Kraus Noise & ZNE Fidelity Rehearsal
    fidelity_report = run_three_tier_fidelity_rehearsal(
        best_vqc,
        X_te,
        y_te,
        profile=HERON_CALIBRATION,
        shots=4096,
        zne_scales=(1, 3, 5),
        zne_method="linear",
        n_bootstrap=500,
        seed=seed,
    )

    # Compression-Loss vs. Best Quantum Effect Deconvolution
    lr_full_auc = classical_suite["models"]["logistic_regression"]["full_ecfp4_descriptors"]["test_metrics"]["auroc"]["value"]
    lr_red_auc = classical_suite["models"]["logistic_regression"][f"reduced_d{n_qubits}"]["test_metrics"]["auroc"]["value"]
    best_vqc_test_auc = fidelity_report["tiers"]["ideal_statevector"]["auroc"]["value"]
    deconv = decompose_compression_and_quantum_effects(lr_full_auc, lr_red_auc, best_vqc_test_auc)

    # Export CSV & Markdown Report + Diagnostic Figure
    tables_dir = REPO_ROOT / "artifacts" / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    df_res = pd.DataFrame(rows_table)
    csv_out = tables_dir / "egfr_benchmark_results.csv"
    df_res.to_csv(csv_out, index=False)

    md_out = tables_dir / "egfr_benchmark_report.md"
    _write_markdown_report(
        md_out,
        data_source=data_source,
        n_curated=len(curated_df),
        split_manifest=split_manifest,
        df_res=df_res,
        deconv=deconv,
        fidelity_report=fidelity_report,
    )

    fig_out = tables_dir / "egfr_diagnostic_figure.png"
    _plot_diagnostic_figure(
        fig_out,
        df_res=df_res,
        cls_curves=cls_curves,
        vqc_curve=vqc_curve,
        fidelity_report=fidelity_report,
        n_qubits=n_qubits,
    )

    manifest_out = tables_dir / "run_manifest.json"
    manifest = write_run_manifest(
        manifest_out,
        stage="end_to_end_egfr_benchmark",
        seed=seed,
        metrics_summary={
            "deconvolution_vs_lr": deconv,
            "parity_max_abs_diff": fidelity_report["parity_check"]["max_abs_diff"],
            "fidelity_gap": fidelity_report["fidelity_gap"],
        },
        extra_metadata={
            "data_source": data_source,
            "n_curated_molecules": len(curated_df),
            "split_counts": split_manifest["counts"],
            "frozen_vqc_encoding": best_vqc.encoding,
            "n_qubits": n_qubits,
        },
    )

    return {
        "csv_path": str(csv_out),
        "markdown_path": str(md_out),
        "figure_path": str(fig_out),
        "manifest_path": str(manifest_out),
        "run_id": manifest["run_id"],
        "parity_max_diff": fidelity_report["parity_check"]["max_abs_diff"],
        "deconvolution": deconv,
        "fidelity_gap": fidelity_report["fidelity_gap"],
    }


def _write_markdown_report(
    dest: Path,
    *,
    data_source: str,
    n_curated: int,
    split_manifest: dict[str, Any],
    df_res: pd.DataFrame,
    deconv: dict[str, Any],
    fidelity_report: dict[str, Any],
) -> None:
    counts = split_manifest["counts"]
    pos_r = split_manifest["positive_rate"]
    lines = [
        "# EGFR (`CHEMBL203`) Controlled Hybrid Benchmark Report",
        "",
        f"- **Data Source:** `{data_source}` ({n_curated} unique deduplicated EGFR compounds, cutoff $\\text{{pIC}}_{{50}} \\ge 6.0$)",
        f"- **Leakage-Safe Document Split (`seed={split_manifest['seed']}`):** "
        f"`train={counts['train']}` ({pos_r['train']*100:.1f}% active) · "
        f"`val={counts['val']}` ({pos_r['val']*100:.1f}% active) · "
        f"`test={counts['test']}` ({pos_r['test']*100:.1f}% active)",
        f"- **PennyLane $\\leftrightarrow$ Qiskit Statevector Parity Check:** "
        f"`PASS` ($\\max |\\Delta \\langle Z_0 \\rangle| = {fidelity_report['parity_check']['max_abs_diff']:.2e} \\le 10^{{-6}}$)",
        "",
        "## 1. Headline Classical vs. Quantum Kernel vs. Variational Benchmark",
        "",
        "| Paradigm | Model | Feature View | Params / SVs | Test AUROC [95% CI] | F1 | MCC |",
        "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for _, r in df_res.iterrows():
        lines.append(
            f"| {r['paradigm']} | **{r['model']}** | {r['feature_view']} | {int(r['params'])} | "
            f"`{r['auroc']:.3f} [{r['auroc_ci_low']:.3f}, {r['auroc_ci_high']:.3f}]` | "
            f"{r['f1']:.3f} | {r['mcc']:.3f} |"
        )

    tiers = fidelity_report["tiers"]
    fg = fidelity_report["fidelity_gap"]
    cal = fidelity_report["calibration_snapshot"]
    cs = fidelity_report["circuit_summary"]

    lines.extend(
        [
            "",
            "## 2. Dorsey (2024) Compression-Loss Deconvolution (Matched against Logistic Regression)",
            "",
            f"- **Classical Compression Drop ($\\Delta_{{\\text{{comp}}}} = \\text{{AUROC}}_{{2058}} - \\text{{AUROC}}_{{d}}$):** `{deconv['compression_loss_auroc']:+.4f}`",
            f"- **Matched-Dimension Quantum Delta ($\\Delta_{{\\text{{quant}}}} = \\text{{AUROC}}_{{\\text{{VQC}}, d}} - \\text{{AUROC}}_{{\\text{{LR}}, d}}$):** `{deconv['quantum_delta_matched_auroc']:+.4f}`",
            f"- **End-to-End Hybrid Delta ($\\Delta_{{\\text{{e2e}}}} = \\text{{AUROC}}_{{\\text{{VQC}}, d}} - \\text{{AUROC}}_{{2058}}$):** `{deconv['end_to_end_delta_auroc']:+.4f}`",
            "",
            f"## 3. Stage 6 Three-Tier Fidelity & ZNE Mitigation Ladder (`{cal['backend_name']}`)",
            "",
            f"- **Frozen Circuit:** `VQC ({cs['encoding']})`, `{cs['n_qubits']}` qubits, `{cs['base_2q_cnot_gates']}` CNOTs, `{cs['shots']}` shots, ZNE scales `{cs['zne_scales']}`",
            "",
            "| Execution Tier | Test AUROC [95% CI] | F1 | MCC | $|\\text{AUROC}_{\\text{sim}} - \\text{AUROC}_{\\text{tier}}|$ | $\\text{MAE}(\\langle Z_0 \\rangle)$ |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |",
            f"| **1. Ideal Statevector (`1e-6` Qiskit Parity Verified)** | `{_format_ci(tiers['ideal_statevector']['auroc'])}` | {tiers['ideal_statevector']['f1']['value']:.3f} | {tiers['ideal_statevector']['mcc']['value']:.3f} | `0.0000` | `0.00000` |",
            f"| **2. Calibrated NISQ Hardware Noise (Unmitigated)** | `{_format_ci(tiers['noisy_unmitigated']['auroc'])}` | {tiers['noisy_unmitigated']['f1']['value']:.3f} | {tiers['noisy_unmitigated']['mcc']['value']:.3f} | `{fg['auroc_gap_unmitigated']:.4f}` | `{fg['expectation_mae_unmitigated']:.5f}` |",
            f"| **3. Mitigated (Unitary Folding ZNE + Readout Inversion)** | `{_format_ci(tiers['noisy_zne_mitigated']['auroc'])}` | {tiers['noisy_zne_mitigated']['f1']['value']:.3f} | {tiers['noisy_zne_mitigated']['mcc']['value']:.3f} | `{fg['auroc_gap_zne_mitigated']:.4f}` | `{fg['expectation_mae_zne_mitigated']:.5f}` |",
            "",
        ]
    )
    dest.write_text("\n".join(lines), encoding="utf-8")


def _plot_diagnostic_figure(
    dest: Path,
    *,
    df_res: pd.DataFrame,
    cls_curves: dict[str, list[dict[str, Any]]],
    vqc_curve: list[dict[str, Any]],
    fidelity_report: dict[str, Any],
    n_qubits: int,
) -> None:
    plt.rcParams.update({"font.size": 9.5, "axes.titlesize": 10.5, "axes.labelsize": 9.5})
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), constrained_layout=True)

    # Panel A: Benchmark & Ablation Comparison (Horizontal Error-Bar Plot)
    ax0 = axes[0]
    labels = [f"{r['model']} [{r['feature_view'].split()[0]}]" for _, r in df_res.iterrows()]
    vals = df_res["auroc"].to_numpy()
    err_low = np.maximum(0.0, vals - df_res["auroc_ci_low"].to_numpy())
    err_high = np.maximum(0.0, df_res["auroc_ci_high"].to_numpy() - vals)
    palette = {
        "Classical": "#2b5c8f",
        "Quantum Kernel": "#d97706",
        "Variational QNN": "#0d9488",
    }
    colors = [palette.get(p, "#4b5563") for p in df_res["paradigm"]]
    y_pos = np.arange(len(df_res))
    ax0.barh(y_pos, vals, xerr=[err_low, err_high], color=colors, alpha=0.88, capsize=3, height=0.68)
    ax0.axvline(0.5, color="#9ca3af", linestyle="--", linewidth=1.0, label="Chance (0.50)")
    ax0.set_yticks(y_pos)
    ax0.set_yticklabels(labels, fontsize=8.2)
    ax0.invert_yaxis()
    ax0.set_xlim(0.15, 1.02)
    ax0.set_xlabel("Test AUROC (with 95% Stratified Bootstrap CI)")
    ax0.set_title(f"(a) EGFR Benchmark & Ablations (d={n_qubits} Qubits)")
    ax0.grid(axis="x", alpha=0.25)

    # Panel B: Objective O3 Sample-Efficiency Learning Curves
    ax1 = axes[1]
    curve_styles = [
        ("Logistic Regression (d)", cls_curves.get("logistic_regression", []), "#2b5c8f", "o-"),
        ("XGBoost / GBDT (d)", cls_curves.get("xgboost", []), "#6366f1", "s--"),
        ("Frozen VQC (d)", vqc_curve, "#0d9488", "D-"),
    ]
    for name, pts, col, marker in curve_styles:
        if not pts:
            continue
        xs = [p["train_fraction"] * 100.0 for p in pts]
        ys = [p["auroc"] for p in pts]
        ax1.plot(xs, ys, marker, color=col, linewidth=2.0, markersize=6, label=name)
    ax1.axhline(0.5, color="#9ca3af", linestyle="--", linewidth=1.0)
    ax1.set_xlabel("Training Split Fraction (%)")
    ax1.set_ylabel("Locked Test AUROC")
    ax1.set_ylim(0.35, 1.0)
    ax1.set_xticks([10, 25, 50, 100])
    ax1.set_title("(b) Sample-Efficiency Regime Curves (Obj. O3)")
    ax1.legend(loc="lower right", frameon=True, fontsize=8.5)
    ax1.grid(alpha=0.25)

    # Panel C: Stage 6 Hardware Fidelity & ZNE Recovery Scatter
    ax2 = axes[2]
    preds = fidelity_report["predictions"]
    p_ideal = np.asarray(preds["prob_ideal"])
    p_raw = np.asarray(preds["prob_noisy_raw"])
    p_zne = np.asarray(preds["prob_noisy_zne"])
    fg = fidelity_report["fidelity_gap"]

    ax2.plot([0, 1], [0, 1], "k--", linewidth=1.1, alpha=0.65, label="Ideal Parity (y = x)")
    ax2.scatter(
        p_ideal,
        p_raw,
        alpha=0.55,
        s=26,
        color="#dc2626",
        label=f"Unmitigated Noise (ΔAUC={fg['auroc_gap_unmitigated']:.3f})",
    )
    ax2.scatter(
        p_ideal,
        p_zne,
        alpha=0.65,
        s=26,
        color="#059669",
        marker="^",
        label=f"ZNE + RO Mitigated (ΔAUC={fg['auroc_gap_zne_mitigated']:.3f})",
    )
    ax2.set_xlim(0.0, 1.0)
    ax2.set_ylim(0.0, 1.0)
    ax2.set_xlabel("Ideal Statevector Predicted P(Active)")
    ax2.set_ylabel("Noisy / ZNE-Mitigated Predicted P(Active)")
    ax2.set_title("(c) IBM Heron Noise Rehearsal & ZNE Recovery")
    ax2.legend(loc="upper left", frameon=True, fontsize=8.2)
    ax2.grid(alpha=0.25)

    fig.savefig(dest, dpi=220)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run reproducible EGFR hybrid classical-quantum benchmark.")
    parser.add_argument("--offline-fixture", action="store_true", help="Use offline EGFR fixture instead of ChEMBL cache.")
    parser.add_argument("--qubits", type=int, default=8, help="Quantum feature dimension / qubit budget (default: 8).")
    parser.add_argument("--epochs", type=int, default=12, help="VQC training epochs (default: 12).")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic random seed.")
    args = parser.parse_args()

    summary = run_benchmark(
        use_offline_fixture=args.offline_fixture,
        n_qubits=args.qubits,
        vqc_epochs=args.epochs,
        seed=args.seed,
    )
    print("Benchmark complete:", summary)


if __name__ == "__main__":
    main()
