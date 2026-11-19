"""Unit tests for Stage 5 classical controls, 95% bootstrap CIs, compression audit, and manifests."""

from pathlib import Path
import numpy as np

from hybrid_qnn.baselines import run_classical_control_suite, run_classical_train_fraction_curves
from hybrid_qnn.evaluation import (
    compute_metrics_with_bootstrap_ci,
    decompose_compression_and_quantum_effects,
)
from hybrid_qnn.featurization import featurize_curated_molecules
from hybrid_qnn.ingestion import (
    build_offline_egfr_fixture,
    create_grouped_splits,
    curate_bioactivity_records,
)
from hybrid_qnn.reproducibility import write_run_manifest
from hybrid_qnn.selection import build_split_feature_views


def test_stratified_bootstrap_ci_bounds_and_decomposition() -> None:
    y_true = np.array([1, 1, 1, 1, 1, 0, 0, 0, 0, 0], dtype=np.int64)
    y_prob = np.array([0.92, 0.85, 0.78, 0.61, 0.48, 0.52, 0.35, 0.22, 0.14, 0.08])

    res = compute_metrics_with_bootstrap_ci(y_true, y_prob, n_resamples=300, seed=42)
    for metric_name in ("auroc", "f1", "mcc"):
        m = res[metric_name]
        assert m["ci_low"] <= m["value"] <= m["ci_high"]

    decomp = decompose_compression_and_quantum_effects(
        auroc_classical_full=0.84,
        auroc_classical_reduced=0.63,
        auroc_vqc_reduced=0.69,
    )
    assert decomp["compression_loss_auroc"] == 0.21
    assert decomp["quantum_delta_matched_auroc"] == 0.06
    assert decomp["end_to_end_delta_auroc"] == -0.15


def test_classical_suite_runs_both_views_and_logs_manifest(tmp_path: Path) -> None:
    curated = curate_bioactivity_records(build_offline_egfr_fixture(), active_pIC50_threshold=6.0)
    splits = create_grouped_splits(curated, split_strategy="document", seed=42)
    bundle = featurize_curated_molecules(curated)
    views = build_split_feature_views(bundle, splits, n_qubits=8, method="descriptors_plus_pca", seed=42)

    suite = run_classical_control_suite(
        views,
        models=("logistic_regression", "random_forest", "xgboost"),
        n_bootstrap=200,
        seed=42,
    )

    for model_name in ("logistic_regression", "random_forest", "xgboost"):
        assert "full_ecfp4_descriptors" in suite["models"][model_name]
        assert "reduced_d8" in suite["models"][model_name]
        assert "compression_loss_auroc" in suite["compression_loss_audit"][model_name]

    curves = run_classical_train_fraction_curves(
        views,
        fractions=(0.25, 0.50, 1.00),
        models=("logistic_regression",),
        seed=42,
    )
    assert len(curves["logistic_regression"]) == 3
    assert [pt["train_fraction"] for pt in curves["logistic_regression"]] == [0.25, 0.50, 1.00]

    manifest_path = tmp_path / "run_manifest.json"
    manifest = write_run_manifest(
        manifest_path,
        stage="stage5_classical_controls",
        seed=42,
        metrics_summary=suite["compression_loss_audit"],
    )
    assert manifest_path.is_file()
    assert len(manifest["config_sha256"]) == 64
    assert "scikit-learn" in manifest["package_versions"]
