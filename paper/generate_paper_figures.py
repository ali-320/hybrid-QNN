"""Generate publication-grade IEEE vector PDF & PNG figures for `coding/paper/main.tex`.

Reads strictly READ-ONLY from the latest native-library benchmark artifacts in `coding/`
(`run_id`: `20261207T045145Z_f8dce054` — native RDKit, XGBoost, PennyLane, Qiskit).
Never mutates any pre-registered config or benchmark artifact.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PAPER_DIR = Path(__file__).resolve().parent
CODING_ROOT = PAPER_DIR.parent
FIG_DIR = PAPER_DIR / "figures"

if str(CODING_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(CODING_ROOT / "src"))

plt.rcParams.update(
    {
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 9.2,
        "axes.titlesize": 9.8,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.2,
        "xtick.labelsize": 8.4,
        "ytick.labelsize": 8.4,
        "legend.fontsize": 8.0,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.75,
    }
)

# Colorblind-safe academic palette (Okabe-Ito / IEEE print-safe)
NAVY = "#1F4E79"       # Full 2058-D Classical
STEEL = "#5B84B1"      # Matched d=8 Classical
AMBER = "#C87D0A"      # Quantum Kernel (QSVC)
TEAL = "#1B7F79"       # Variational QNN (VQC - Entanglement ON)
SLATE = "#8C96A0"      # Entanglement-OFF Ablation / Inactive
CRIMSON = "#B83A3A"    # Cutoff / Unmitigated Noise
DARK = "#1A1A1A"


def _save_both(fig: plt.Figure, stem: str) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = FIG_DIR / f"{stem}.pdf"
    png_path = FIG_DIR / f"{stem}.png"
    fig.savefig(pdf_path, bbox_inches="tight")
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return pdf_path


def make_fig_dataset_eda() -> Path:
    """Figure 2: Curated EGFR (CHEMBL203) pIC50 distribution and zero-overlap doc_id splits."""
    curated = pd.read_csv(CODING_ROOT / "data" / "curated" / "egfr_curated.csv")
    with (CODING_ROOT / "artifacts" / "splits" / "egfr_document_seed42.json").open("r", encoding="utf-8") as f:
        splits = json.load(f)

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(7.15, 2.75), gridspec_kw={"width_ratios": [1.28, 1.0]}
    )

    pic50 = curated["pIC50_median"].to_numpy()
    bins = np.linspace(2.2, 11.2, 24)
    ax1.hist(
        pic50[pic50 < 6.0],
        bins=bins,
        color=SLATE,
        edgecolor="white",
        linewidth=0.55,
        label="Inactive (< 6.0, n=250)",
    )
    ax1.hist(
        pic50[pic50 >= 6.0],
        bins=bins,
        color=NAVY,
        edgecolor="white",
        linewidth=0.55,
        label="Active (>= 6.0, n=357)",
    )
    ax1.axvline(6.0, color=CRIMSON, linestyle="--", linewidth=1.15, label=r"1 $\mu$M cutoff ($\tau=6.0$)")
    ax1.set_xlabel(r"Deduplicated Median $\mathrm{pIC}_{50}$")
    ax1.set_ylabel("Unique Compounds")
    ax1.set_title("(a) EGFR Potency Distribution (N = 607)")
    ax1.legend(frameon=False, loc="upper right", fontsize=7.5)
    ax1.grid(axis="y", linestyle=":", alpha=0.35)

    id_to_lbl = dict(zip(curated["molecule_chembl_id"].astype(str), curated["label"].astype(int)))
    id_to_doc = dict(zip(curated["molecule_chembl_id"].astype(str), curated["doc_id"].astype(str)))
    keys = ["train", "val", "test"]
    names = ["Train\n(70.5%)", "Val\n(15.0%)", "Test\n(14.5%)"]
    act = [sum(id_to_lbl[m] == 1 for m in splits["molecule_ids"][k]) for k in keys]
    inact = [len(splits["molecule_ids"][k]) - a for k, a in zip(keys, act)]
    ndocs = [len({id_to_doc[m] for m in splits["molecule_ids"][k]}) for k in keys]

    x = np.arange(3)
    ax2.bar(x, inact, width=0.46, color=SLATE, label="Inactive")
    ax2.bar(x, act, width=0.46, bottom=inact, color=TEAL, label="Active")
    for i in range(3):
        tot = act[i] + inact[i]
        pct = 100.0 * act[i] / tot
        ax2.text(
            x[i],
            tot + 10,
            f"n={tot}\n({ndocs[i]} docs, {pct:.0f}%+)",
            ha="center",
            va="bottom",
            fontsize=7.3,
            color=DARK,
        )

    ax2.set_xticks(x)
    ax2.set_xticklabels(names)
    ax2.set_ylim(0, 520)
    ax2.set_ylabel("Unique Compounds")
    ax2.set_title("(b) Zero-Overlap Publication Splits")
    ax2.legend(frameon=False, loc="upper right", fontsize=7.6)
    ax2.grid(axis="y", linestyle=":", alpha=0.35)

    fig.tight_layout(pad=1.1)
    return _save_both(fig, "fig_egfr_dataset_eda")


def make_fig_headline_benchmark() -> Path:
    """Figure 3: Full 15-model EGFR test AUROC comparison with 95% bootstrap CIs."""
    df = pd.read_csv(CODING_ROOT / "artifacts" / "tables" / "egfr_benchmark_results.csv")

    fig, ax = plt.subplots(figsize=(7.15, 4.35))
    y = np.arange(len(df))
    vals = df["auroc"].to_numpy()
    err_lo = np.maximum(0.0, vals - df["auroc_ci_low"].to_numpy())
    err_hi = np.maximum(0.0, df["auroc_ci_high"].to_numpy() - vals)

    colors = []
    labels = []
    for _, r in df.iterrows():
        fv = "Full 2058-D" if "Full" in r["feature_view"] else "Matched d=8"
        pretty_name = (
            r["model"]
            .replace("Linear CNOT", "Ent-ON")
            .replace("None (Ablation)", "Ent-OFF")
            .replace("XGBoost / GBDT", "XGBoost")
        )
        labels.append(f"{pretty_name} [{fv}]")
        if r["paradigm"] == "Classical":
            colors.append(NAVY if "Full" in fv else STEEL)
        elif r["paradigm"] == "Quantum Kernel":
            colors.append(AMBER)
        else:
            colors.append(SLATE if "None" in r["model"] else TEAL)

    ax.barh(
        y,
        vals,
        xerr=[err_lo, err_hi],
        height=0.62,
        color=colors,
        capsize=2.4,
        error_kw={"elinewidth": 0.85, "ecolor": "#2B2B2B"},
    )
    ax.axvline(0.50, color="#777777", linestyle="--", linewidth=0.85)
    ax.text(0.508, 8.0, "Random (0.50)", fontsize=7.5, color="#555555", va="center")

    for i, v in enumerate(vals):
        hi = vals[i] + err_hi[i]
        ax.text(min(hi + 0.012, 1.015), y[i], f"{v:.3f}", va="center", ha="left", fontsize=7.5, color=DARK)

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.0)
    ax.invert_yaxis()
    ax.set_xlim(0.12, 1.08)
    ax.set_xlabel("Locked Test-Set AUROC (with 95% Stratified Bootstrap CI)")
    ax.grid(axis="x", linestyle=":", alpha=0.38)

    handles = [
        mpatches.Patch(color=NAVY, label="Classical (Full 2058-D)"),
        mpatches.Patch(color=STEEL, label="Classical (Matched d=8)"),
        mpatches.Patch(color=AMBER, label="Quantum Kernel (QSVC, d=8)"),
        mpatches.Patch(color=TEAL, label="Variational QNN (VQC, Ent-ON)"),
        mpatches.Patch(color=SLATE, label="VQC Entanglement-OFF Ablation"),
    ]
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.48, 1.01),
        ncol=3,
        frameon=False,
        fontsize=7.8,
    )

    fig.tight_layout(pad=0.9)
    return _save_both(fig, "fig_headline_benchmark")


def make_fig_deconvolution_and_ablations() -> Path:
    """Figure 4: (a) Compression loss vs. quantum paradigms; (b) Entanglement ON vs OFF."""
    df = pd.read_csv(CODING_ROOT / "artifacts" / "tables" / "egfr_benchmark_results.csv")
    lookup = {(r["model"], r["feature_view"]): r for _, r in df.iterrows()}

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(7.15, 2.95), gridspec_kw={"width_ratios": [1.35, 1.0]}
    )

    # Panel (a): Compression deconvolution across Full vs Matched d=8
    names_a = [
        "LR\n(2058-D)",
        "XGB\n(2058-D)",
        "LR\n(d=8)",
        "QSVC\n(IQP)",
        "QSVC\n(Angle)",
        "VQC\n(Amp, 3q)",
        "VQC\n(Angle)",
    ]
    keys_a = [
        ("Logistic Regression", "Full (2058 dims)"),
        ("XGBoost / GBDT", "Full (2058 dims)"),
        ("Logistic Regression", "Matched (d=8)"),
        ("QSVC (IQP)", "Matched (d=8)"),
        ("QSVC (ANGLE)", "Matched (d=8)"),
        ("VQC (amplitude, Linear CNOT)", "Matched (d=8)"),
        ("VQC (angle, Linear CNOT)", "Matched (d=8)"),
    ]
    vals_a = [float(lookup[k]["auroc"]) for k in keys_a]
    cols_a = [NAVY, NAVY, STEEL, AMBER, AMBER, TEAL, TEAL]

    x1 = np.arange(len(names_a))
    ax1.bar(x1, vals_a, width=0.54, color=cols_a)
    for i, v in enumerate(vals_a):
        ax1.text(i, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=7.4, color=DARK)

    # Reference line for matched LR (d=8)
    ax1.axhline(vals_a[2], color=STEEL, linestyle="--", linewidth=0.85, alpha=0.85)
    # Annotate Delta_comp between LR 2058 and LR d=8
    ax1.annotate(
        r"$\Delta_{\mathrm{comp}} = 0.058$",
        xy=(2, vals_a[2] + 0.045),
        xytext=(0.75, 1.015),
        fontsize=7.5,
        color=NAVY,
        ha="center",
        arrowprops={"arrowstyle": "->", "color": NAVY, "lw": 0.8},
    )

    ax1.set_xticks(x1)
    ax1.set_xticklabels(names_a, fontsize=7.5)
    ax1.set_ylim(0.50, 1.07)
    ax1.set_ylabel("Test AUROC")
    ax1.set_title("(a) Compression vs. Quantum Paradigms")
    ax1.grid(axis="y", linestyle=":", alpha=0.35)

    # Panel (b): Entanglement ON vs OFF causal light-cone ablation
    groups = ["Angle VQC\n(Product Feature Map)", "IQP VQC\n(ZZ-Entangled Map)"]
    on_v = [
        float(lookup[("VQC (angle, Linear CNOT)", "Matched (d=8)")]["auroc"]),
        float(lookup[("VQC (iqp, Linear CNOT)", "Matched (d=8)")]["auroc"]),
    ]
    off_v = [
        float(lookup[("VQC (angle, None (Ablation))", "Matched (d=8)")]["auroc"]),
        float(lookup[("VQC (iqp, None (Ablation))", "Matched (d=8)")]["auroc"]),
    ]

    x2 = np.arange(2)
    w = 0.29
    ax2.bar(x2 - w / 2, on_v, width=w, color=TEAL, label="Ansatz CNOTs ON")
    ax2.bar(x2 + w / 2, off_v, width=w, color=SLATE, label="Ansatz CNOTs OFF")
    for i in range(2):
        ax2.text(x2[i] - w / 2, on_v[i] + 0.012, f"{on_v[i]:.3f}", ha="center", va="bottom", fontsize=7.5)
        ax2.text(x2[i] + w / 2, off_v[i] + 0.012, f"{off_v[i]:.3f}", ha="center", va="bottom", fontsize=7.5)

    # Annotate drops
    ax2.text(0, 0.735, r"$\Delta = -0.084$" + "\n(Light-cone lost)", ha="center", fontsize=7.3, color=CRIMSON)
    ax2.text(1, 0.735, r"$\Delta = -0.005$" + "\n(Map entangled)", ha="center", fontsize=7.3, color="#444444")

    ax2.set_xticks(x2)
    ax2.set_xticklabels(groups, fontsize=7.7)
    ax2.set_ylim(0.45, 0.88)
    ax2.set_ylabel("Test AUROC")
    ax2.set_title("(b) Entanglement-Off Light-Cone Ablation")
    ax2.legend(frameon=False, loc="upper right", fontsize=7.4)
    ax2.grid(axis="y", linestyle=":", alpha=0.35)

    fig.tight_layout(pad=1.05)
    return _save_both(fig, "fig_deconvolution_and_ablations")


def make_fig_sample_efficiency_and_zne() -> Path:
    """Figure 5: (a) Low-data learning curves; (b) 3-tier IBM Heron noise & ZNE recovery."""
    from hybrid_qnn.baselines import run_classical_train_fraction_curves
    from hybrid_qnn.evaluation import compute_metrics_with_bootstrap_ci, stratified_train_fraction_indices
    from hybrid_qnn.hardware import HERON_CALIBRATION, run_three_tier_fidelity_rehearsal
    from hybrid_qnn.quantum import QuantumKernelClassifier, VariationalQuantumClassifier
    from hybrid_qnn.reproducibility import seed_everything
    from hybrid_qnn.selection import build_split_feature_views

    seed_everything(42)
    d8 = np.load(CODING_ROOT / "data" / "features" / "egfr_d8_seed42.npz")
    full_npz = np.load(CODING_ROOT / "data" / "features" / "egfr_full_features.npz", allow_pickle=True)
    with (CODING_ROOT / "artifacts" / "splits" / "egfr_document_seed42.json").open("r", encoding="utf-8") as f:
        split_manifest = json.load(f)

    bundle = {
        "molecule_ids": full_npz["molecule_ids"],
        "ecfp4": full_npz["ecfp4"],
        "descriptors": full_npz["descriptors"],
        "labels": full_npz["labels"],
    }
    views = build_split_feature_views(bundle, split_manifest, n_qubits=8, method="descriptors_plus_pca", seed=42)

    fractions = (0.10, 0.25, 0.50, 1.00)
    cls_curves = run_classical_train_fraction_curves(
        views, fractions=fractions, models=("logistic_regression", "xgboost"), seed=42
    )

    X_tr, y_tr = d8["X_train"], d8["y_train"]
    X_va, y_va = d8["X_val"], d8["y_val"]
    X_te, y_te = d8["X_test"], d8["y_test"]
    X_tr_l2, X_te_l2 = views["X_train_l2"], views["X_test_l2"]
    vqc_tr_idx = stratified_train_fraction_indices(y_tr, min(1.0, 96.0 / len(y_tr)), seed=42)

    qsvc_pts = []
    vqc_amp_pts = []
    for frac in fractions:
        sub = stratified_train_fraction_indices(y_tr[vqc_tr_idx], frac, seed=42)
        mapped = vqc_tr_idx[sub]

        qsvc_f = QuantumKernelClassifier(encoding="iqp", seed=42)
        qsvc_f.fit(X_tr[mapped], y_tr[mapped], X_va, y_va, class_weights=views["class_weights"])
        p_qsvc = qsvc_f.predict_proba(X_te)[:, 1]
        ci_q = compute_metrics_with_bootstrap_ci(y_te, p_qsvc, n_resamples=200, seed=42)
        qsvc_pts.append({"train_fraction": frac, "auroc": ci_q["auroc"]["value"]})

        vqc_amp = VariationalQuantumClassifier(
            encoding="amplitude",
            n_layers=2,
            entanglement="linear",
            learning_rate=0.05,
            max_epochs=12,
            batch_size=16,
            seed=42,
        )
        vqc_amp.fit(X_tr_l2[mapped], y_tr[mapped], class_weights=views["class_weights"])
        p_amp = vqc_amp.predict_proba(X_te_l2)[:, 1]
        ci_a = compute_metrics_with_bootstrap_ci(y_te, p_amp, n_resamples=200, seed=42)
        vqc_amp_pts.append({"train_fraction": frac, "auroc": ci_a["auroc"]["value"]})

    frozen_vqc = VariationalQuantumClassifier.from_frozen_checkpoint(
        CODING_ROOT / "artifacts" / "checkpoints" / "frozen_vqc_egfr.json"
    )
    fid = run_three_tier_fidelity_rehearsal(
        frozen_vqc,
        X_te,
        y_te,
        profile=HERON_CALIBRATION,
        shots=4096,
        zne_scales=(1, 3, 5),
        zne_method="linear",
        n_bootstrap=500,
        seed=42,
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.15, 2.95))

    for label, pts, col, style in [
        ("Logistic Regression (d=8)", cls_curves["logistic_regression"], NAVY, "o-"),
        ("XGBoost (d=8)", cls_curves["xgboost"], STEEL, "s--"),
        ("QSVC IQP (d=8)", qsvc_pts, AMBER, "D-"),
        ("VQC Amplitude (d=8, 3q)", vqc_amp_pts, TEAL, "^-"),
    ]:
        xs = [p["train_fraction"] * 100.0 for p in pts]
        ys = [p["auroc"] for p in pts]
        ax1.plot(xs, ys, style, color=col, linewidth=1.55, markersize=4.8, label=label)

    ax1.axhline(0.50, color="#888888", linestyle=":", linewidth=0.8)
    ax1.set_xticks([10, 25, 50, 100])
    ax1.set_ylim(0.45, 0.98)
    ax1.set_xlabel("Stratified Training Fraction (%)")
    ax1.set_ylabel("Locked Test AUROC")
    ax1.set_title("(a) Low-Data Sample-Efficiency Curves")
    ax1.legend(loc="lower right", frameon=False, fontsize=7.2)
    ax1.grid(linestyle=":", alpha=0.35)

    p_id = np.asarray(fid["predictions"]["prob_ideal"])
    p_raw = np.asarray(fid["predictions"]["prob_noisy_raw"])
    p_zne = np.asarray(fid["predictions"]["prob_noisy_zne"])
    fg = fid["fidelity_gap"]

    ax2.plot([0.30, 0.88], [0.30, 0.88], "k--", linewidth=0.9, alpha=0.65, label="Ideal Parity (y = x)")
    ax2.scatter(
        p_id,
        p_raw,
        s=18,
        alpha=0.58,
        color=CRIMSON,
        label=f"Heron Raw (MAE<Z0>={fg['expectation_mae_unmitigated']:.4f})",
    )
    ax2.scatter(
        p_id,
        p_zne,
        s=20,
        marker="^",
        alpha=0.75,
        color=TEAL,
        label=f"ZNE+RO (MAE<Z0>={fg['expectation_mae_zne_mitigated']:.4f})",
    )
    ax2.set_xlim(0.30, 0.88)
    ax2.set_ylim(0.30, 0.88)
    ax2.set_xlabel("Ideal Statevector Predicted P(Active)")
    ax2.set_ylabel("Noisy / ZNE-Mitigated P(Active)")
    ax2.set_title("(b) IBM Heron Noise & ZNE Recovery")
    ax2.legend(loc="upper left", frameon=False, fontsize=7.0)
    ax2.grid(linestyle=":", alpha=0.35)

    summary_json = FIG_DIR / "curve_and_zne_summary.json"
    summary_json.write_text(
        json.dumps(
            {
                "lr_d8_curve": cls_curves["logistic_regression"],
                "xgb_d8_curve": cls_curves["xgboost"],
                "qsvc_iqp_curve": qsvc_pts,
                "vqc_amp_curve": vqc_amp_pts,
                "fidelity_gap": fid["fidelity_gap"],
                "parity_check": fid["parity_check"],
                "tiers": fid["tiers"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    fig.tight_layout(pad=1.05)
    return _save_both(fig, "fig_sample_efficiency_and_zne")


def main() -> None:
    for fn in (
        make_fig_dataset_eda,
        make_fig_headline_benchmark,
        make_fig_deconvolution_and_ablations,
        make_fig_sample_efficiency_and_zne,
    ):
        out = fn()
        print(f"Generated {out.name} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
