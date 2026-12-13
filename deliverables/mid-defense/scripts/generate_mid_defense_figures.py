"""Generate clean, sparse academic vector figures for the Mid-Defense LaTeX documents.

Reads data strictly READ-ONLY from `C:\\Users\\HP\\desktop\\fyp\\coding`.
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
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import pymupdf

FYP_ROOT = Path(r"C:\Users\HP\desktop\fyp")
CODING_ROOT = FYP_ROOT / "coding"
PROPOSAL_PDF = FYP_ROOT / "Non Coding" / "Proposal defence docs" / "Quantum-Drug-Discovery-Proposal.pdf"
MID_DEF_ROOT = FYP_ROOT / "Non Coding" / "Mid defence docs"
FIG_DIR = MID_DEF_ROOT / "latex_src" / "figures"

if str(CODING_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(CODING_ROOT / "src"))

plt.rcParams.update(
    {
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 10.0,
        "axes.titlesize": 10.5,
        "axes.titleweight": "normal",
        "axes.labelsize": 9.8,
        "xtick.labelsize": 9.0,
        "ytick.labelsize": 9.0,
        "legend.fontsize": 8.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.75,
    }
)

DARK = "#222222"
BLUE = "#3B5998"
TEAL = "#2F7F7A"
GOLD = "#B87333"
MUTED = "#9AA5B1"
ACCENT_RED = "#A63A3A"


def extract_nust_logo() -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(PROPOSAL_PDF))
    xref = doc[0].get_images(full=True)[0][0]
    pix = pymupdf.Pixmap(doc, xref)
    if pix.n - pix.alpha > 3:
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    out = FIG_DIR / "nust_logo.png"
    pix.save(str(out))
    doc.close()
    return out


def make_fig_dataset() -> Path:
    curated = pd.read_csv(CODING_ROOT / "data" / "curated" / "egfr_curated.csv")
    with (CODING_ROOT / "artifacts" / "splits" / "egfr_document_seed42.json").open("r", encoding="utf-8") as f:
        splits = json.load(f)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 3.5), gridspec_kw={"width_ratios": [1.25, 1.0]})

    pic50 = curated["pIC50_median"].to_numpy()
    bins = np.linspace(2.2, 11.2, 24)
    ax1.hist(pic50[pic50 < 6.0], bins=bins, color=MUTED, edgecolor="white", linewidth=0.6, label="Inactive (< 6.0)")
    ax1.hist(pic50[pic50 >= 6.0], bins=bins, color=BLUE, edgecolor="white", linewidth=0.6, label="Active (>= 6.0)")
    ax1.axvline(6.0, color=ACCENT_RED, linestyle="--", linewidth=1.2, label="1 uM cutoff")
    ax1.set_xlabel("Median pIC50")
    ax1.set_ylabel("Compounds")
    ax1.set_title("(a) Curated EGFR potency distribution (N = 607)")
    ax1.legend(frameon=False)

    id_to_lbl = dict(zip(curated["molecule_chembl_id"].astype(str), curated["label"].astype(int)))
    keys = ["train", "val", "test"]
    names = ["Train", "Validation", "Test"]
    act = [sum(id_to_lbl[m] == 1 for m in splits["molecule_ids"][k]) for k in keys]
    inact = [len(splits["molecule_ids"][k]) - a for k, a in zip(keys, act)]

    x = np.arange(3)
    ax2.bar(x, inact, width=0.46, color=MUTED, label="Inactive")
    ax2.bar(x, act, width=0.46, bottom=inact, color=TEAL, label="Active")
    for i in range(3):
        tot = act[i] + inact[i]
        ax2.text(x[i], tot + 12, f"n = {tot}", ha="center", va="bottom", fontsize=8.8, color=DARK)

    ax2.set_xticks(x)
    ax2.set_xticklabels(names)
    ax2.set_ylim(0, 490)
    ax2.set_ylabel("Compounds")
    ax2.set_title("(b) Document-grouped data splits")
    ax2.legend(frameon=False)

    fig.tight_layout(pad=1.4)
    out = FIG_DIR / "fig_egfr_dataset_eda.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_fig_benchmark() -> Path:
    df = pd.read_csv(CODING_ROOT / "artifacts" / "tables" / "egfr_benchmark_results.csv")

    fig, ax = plt.subplots(figsize=(9.4, 5.0))
    y = np.arange(len(df))
    vals = df["auroc"].to_numpy()
    err_lo = np.maximum(0.0, vals - df["auroc_ci_low"].to_numpy())
    err_hi = np.maximum(0.0, df["auroc_ci_high"].to_numpy() - vals)

    colors = []
    labels = []
    for _, r in df.iterrows():
        fv = "2058-D" if "Full" in r["feature_view"] else "d=8"
        labels.append(f"{r['model']} ({fv})")
        if r["paradigm"] == "Classical":
            colors.append(BLUE if fv == "2058-D" else "#6282B8")
        elif r["paradigm"] == "Quantum Kernel":
            colors.append(GOLD)
        else:
            colors.append(MUTED if "None" in r["model"] else TEAL)

    ax.barh(y, vals, xerr=[err_lo, err_hi], height=0.60, color=colors, capsize=2.5, error_kw={"elinewidth": 0.9, "ecolor": "#333333"})
    ax.axvline(0.50, color="#888888", linestyle="--", linewidth=0.9)

    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0.10, 1.04)
    ax.set_xlabel("Test AUROC (95% bootstrap confidence interval)")
    ax.grid(axis="x", linestyle=":", alpha=0.35)

    handles = [
        mpatches.Patch(color=BLUE, label="Classical (full 2058-D)"),
        mpatches.Patch(color="#6282B8", label="Classical (matched d=8)"),
        mpatches.Patch(color=GOLD, label="Quantum kernel (QSVC)"),
        mpatches.Patch(color=TEAL, label="Variational QNN (VQC)"),
        mpatches.Patch(color=MUTED, label="Entanglement-off ablation"),
    ]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False)

    fig.tight_layout()
    out = FIG_DIR / "fig_headline_benchmark.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_fig_ablations() -> Path:
    df = pd.read_csv(CODING_ROOT / "artifacts" / "tables" / "egfr_benchmark_results.csv")
    lookup = {(r["model"], r["feature_view"]): r for _, r in df.iterrows()}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 3.5))

    # Panel (a): Compression vs Matched comparison
    names_a = ["LR\n(2058-D)", "LR\n(d=8)", "QSVC\nAngle", "VQC\nAmplitude", "VQC\nAngle"]
    keys_a = [
        ("Logistic Regression", "Full (2058 dims)"),
        ("Logistic Regression", "Matched (d=8)"),
        ("QSVC (ANGLE)", "Matched (d=8)"),
        ("VQC (amplitude, Linear CNOT)", "Matched (d=8)"),
        ("VQC (angle, Linear CNOT)", "Matched (d=8)"),
    ]
    vals_a = [float(lookup[k]["auroc"]) for k in keys_a]
    cols_a = [BLUE, "#6282B8", GOLD, TEAL, TEAL]

    x1 = np.arange(len(names_a))
    ax1.bar(x1, vals_a, width=0.48, color=cols_a)
    for i, v in enumerate(vals_a):
        ax1.text(i, v + 0.01, f"{v:.3f}", ha="center", va="bottom", fontsize=8.5)
    ax1.axhline(vals_a[1], color="#6282B8", linestyle=":", linewidth=0.9)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(names_a)
    ax1.set_ylim(0.65, 1.02)
    ax1.set_ylabel("Test AUROC")
    ax1.set_title("(a) Full vs. matched d=8 feature space")

    # Panel (b): Entanglement ON vs OFF
    groups = ["Angle encoding", "IQP encoding"]
    on_v = [
        float(lookup[("VQC (angle, Linear CNOT)", "Matched (d=8)")]["auroc"]),
        float(lookup[("VQC (iqp, Linear CNOT)", "Matched (d=8)")]["auroc"]),
    ]
    off_v = [
        float(lookup[("VQC (angle, None (Ablation))", "Matched (d=8)")]["auroc"]),
        float(lookup[("VQC (iqp, None (Ablation))", "Matched (d=8)")]["auroc"]),
    ]

    x2 = np.arange(2)
    w = 0.28
    ax2.bar(x2 - w / 2, on_v, width=w, color=TEAL, label="Entanglement ON")
    ax2.bar(x2 + w / 2, off_v, width=w, color=MUTED, label="Entanglement OFF")
    for i in range(2):
        ax2.text(x2[i] - w / 2, on_v[i] + 0.01, f"{on_v[i]:.3f}", ha="center", va="bottom", fontsize=8.5)
        ax2.text(x2[i] + w / 2, off_v[i] + 0.01, f"{off_v[i]:.3f}", ha="center", va="bottom", fontsize=8.5)

    ax2.set_xticks(x2)
    ax2.set_xticklabels(groups)
    ax2.set_ylim(0.55, 0.98)
    ax2.set_ylabel("Test AUROC")
    ax2.set_title("(b) Entanglement ablation")
    ax2.legend(frameon=False)

    fig.tight_layout(pad=1.4)
    out = FIG_DIR / "fig_deconvolution_and_ablations.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_fig_curves_and_zne() -> Path:
    from hybrid_qnn.baselines import run_classical_train_fraction_curves
    from hybrid_qnn.evaluation import compute_metrics_with_bootstrap_ci, stratified_train_fraction_indices
    from hybrid_qnn.hardware import HERON_CALIBRATION, run_three_tier_fidelity_rehearsal
    from hybrid_qnn.quantum import VariationalQuantumClassifier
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
    X_te, y_te = d8["X_test"], d8["y_test"]
    vqc_tr_idx = stratified_train_fraction_indices(y_tr, min(1.0, 96.0 / len(y_tr)), seed=42)

    vqc_pts = []
    for frac in fractions:
        sub = stratified_train_fraction_indices(y_tr[vqc_tr_idx], frac, seed=42)
        mapped = vqc_tr_idx[sub]
        vqc_f = VariationalQuantumClassifier(
            encoding="angle", n_layers=2, entanglement="linear", learning_rate=0.05, max_epochs=12, batch_size=16, seed=42
        )
        vqc_f.fit(X_tr[mapped], y_tr[mapped], class_weights=views["class_weights"])
        p_te = vqc_f.predict_proba(X_te)[:, 1]
        ci_f = compute_metrics_with_bootstrap_ci(y_te, p_te, n_resamples=200, seed=42)
        vqc_pts.append({"train_fraction": frac, "auroc": ci_f["auroc"]["value"]})

    frozen_vqc = VariationalQuantumClassifier.from_frozen_checkpoint(
        CODING_ROOT / "artifacts" / "checkpoints" / "frozen_vqc_egfr.json"
    )
    fid = run_three_tier_fidelity_rehearsal(
        frozen_vqc, X_te, y_te, profile=HERON_CALIBRATION, shots=4096, zne_scales=(1, 3, 5), zne_method="linear", n_bootstrap=300, seed=42
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 3.6))

    for label, pts, col, style in [
        ("Logistic Regression (d=8)", cls_curves["logistic_regression"], BLUE, "o-"),
        ("XGBoost / GBDT (d=8)", cls_curves["xgboost"], GOLD, "s--"),
        ("VQC Angle (d=8)", vqc_pts, TEAL, "^-"),
    ]:
        xs = [p["train_fraction"] * 100.0 for p in pts]
        ys = [p["auroc"] for p in pts]
        ax1.plot(xs, ys, style, color=col, linewidth=1.6, markersize=5.0, label=label)

    ax1.set_xticks([10, 25, 50, 100])
    ax1.set_ylim(0.48, 0.96)
    ax1.set_xlabel("Training set fraction (%)")
    ax1.set_ylabel("Test AUROC")
    ax1.set_title("(a) Sample-efficiency curves")
    ax1.legend(loc="lower right", frameon=False)
    ax1.grid(linestyle=":", alpha=0.35)

    p_id = np.asarray(fid["predictions"]["prob_ideal"])
    p_raw = np.asarray(fid["predictions"]["prob_noisy_raw"])
    p_zne = np.asarray(fid["predictions"]["prob_noisy_zne"])

    ax2.plot([0, 1], [0, 1], "k--", linewidth=0.9, alpha=0.6, label="Ideal (y = x)")
    ax2.scatter(p_id, p_raw, s=20, alpha=0.55, color=ACCENT_RED, label="Unmitigated Heron noise")
    ax2.scatter(p_id, p_zne, s=22, marker="^", alpha=0.70, color=TEAL, label="ZNE + readout mitigated")
    ax2.set_xlim(0.0, 1.0)
    ax2.set_ylim(0.0, 1.0)
    ax2.set_xlabel("Ideal statevector P(active)")
    ax2.set_ylabel("Noisy / mitigated P(active)")
    ax2.set_title("(b) Hardware noise rehearsal & ZNE")
    ax2.legend(loc="upper left", frameon=False)
    ax2.grid(linestyle=":", alpha=0.35)

    fig.tight_layout(pad=1.4)
    out = FIG_DIR / "fig_sample_efficiency_and_zne.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    # Remove old dense heatmap plot if unused
    old_w = FIG_DIR / "fig_vqc_convergence_and_weights.pdf"
    if old_w.exists():
        old_w.unlink()
    for fn in (extract_nust_logo, make_fig_dataset, make_fig_benchmark, make_fig_ablations, make_fig_curves_and_zne):
        p = fn()
        print(f"Saved {p.name} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
