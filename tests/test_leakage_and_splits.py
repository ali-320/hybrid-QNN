"""Automated tests for Stage 1-3 curation, split isolation, and zero train->test leakage."""

from pathlib import Path
import numpy as np
import pytest

from hybrid_qnn.featurization import featurize_curated_molecules
from hybrid_qnn.ingestion import (
    audit_split_leakage,
    build_offline_egfr_fixture,
    create_grouped_splits,
    curate_bioactivity_records,
)
from hybrid_qnn.selection import build_split_feature_views, l2_normalize_rows


def test_stage1_curation_deduplicates_and_filters_bad_rows(tmp_path: Path) -> None:
    raw = build_offline_egfr_fixture()
    csv_path = tmp_path / "egfr_curated.csv"
    curated = curate_bioactivity_records(raw, active_pIC50_threshold=6.0, output_csv_path=csv_path)

    assert csv_path.is_file()
    # Duplicate CHEMBL939 (33 nM and 41 nM in ASSAY_A1) -> median 37 nM -> 1 unique row
    assert curated["molecule_chembl_id"].is_unique
    assert "CHEMBL_BAD_SMILES" not in set(curated["molecule_chembl_id"])
    assert "CHEMBL_CENSORED_AMBIG" not in set(curated["molecule_chembl_id"])

    gefitinib = curated.loc[curated["molecule_chembl_id"] == "CHEMBL939"].iloc[0]
    assert int(gefitinib["n_measurements"]) == 2
    assert int(gefitinib["label"]) == 1
    assert 7.3 < float(gefitinib["pIC50_median"]) < 7.5


@pytest.mark.parametrize("strategy", ["document", "scaffold"])
def test_grouped_splits_have_zero_molecule_or_group_leakage(strategy: str, tmp_path: Path) -> None:
    curated = curate_bioactivity_records(build_offline_egfr_fixture(), active_pIC50_threshold=6.0)
    split_path = tmp_path / f"egfr_{strategy}.json"
    manifest = create_grouped_splits(
        curated,
        split_strategy=strategy,
        seed=42,
        output_json_path=split_path,
    )

    assert split_path.is_file()
    audit_split_leakage(curated, manifest)
    assert sum(manifest["counts"].values()) == len(curated)


def test_leakage_auditor_catches_injected_group_overlap() -> None:
    curated = curate_bioactivity_records(build_offline_egfr_fixture(), active_pIC50_threshold=6.0)
    manifest = create_grouped_splits(curated, split_strategy="document", seed=42)

    # Deliberately corrupt manifest by moving one molecule from a multi-compound doc_id into test
    doc_101_mols = curated.loc[curated["doc_id"] == "DOC_101", "molecule_chembl_id"].tolist()
    assert len(doc_101_mols) == 2
    corrupted = {
        **manifest,
        "molecule_ids": {
            "train": [doc_101_mols[0]] + [m for m in manifest["molecule_ids"]["train"] if m not in doc_101_mols],
            "val": [m for m in manifest["molecule_ids"]["val"] if m not in doc_101_mols],
            "test": [doc_101_mols[1]] + [m for m in manifest["molecule_ids"]["test"] if m not in doc_101_mols],
        },
    }
    with pytest.raises(AssertionError, match="CRITICAL GROUP LEAKAGE"):
        audit_split_leakage(curated, corrupted)


def test_stage3_train_only_fitting_is_invariant_to_test_perturbation() -> None:
    """Proves mathematically that corrupting X_test NEVER changes X_train or selector fit."""
    curated = curate_bioactivity_records(build_offline_egfr_fixture(), active_pIC50_threshold=6.0)
    manifest = create_grouped_splits(curated, split_strategy="document", seed=42)
    bundle_clean = featurize_curated_molecules(curated)

    views_clean = build_split_feature_views(bundle_clean, manifest, n_qubits=8, method="descriptors_plus_pca", seed=42)

    # Massively perturb ONLY test-split feature rows by +10,000 before Stage 3 runs!
    bundle_perturbed = {
        **bundle_clean,
        "descriptors": bundle_clean["descriptors"].copy(),
        "ecfp4": bundle_clean["ecfp4"].copy(),
    }
    id_to_idx = {str(m): i for i, m in enumerate(bundle_perturbed["molecule_ids"])}
    for test_mol in manifest["molecule_ids"]["test"]:
        idx = id_to_idx[test_mol]
        bundle_perturbed["descriptors"][idx] += 10000.0
        bundle_perturbed["ecfp4"][idx] = 1 - bundle_perturbed["ecfp4"][idx]

    views_perturbed = build_split_feature_views(
        bundle_perturbed, manifest, n_qubits=8, method="descriptors_plus_pca", seed=42
    )

    # Because scalers & PCA are fit strictly on `train`, X_train and X_val MUST be identical to 1e-12!
    np.testing.assert_allclose(views_clean["X_train"], views_perturbed["X_train"], atol=1e-12)
    np.testing.assert_allclose(views_clean["X_val"], views_perturbed["X_val"], atol=1e-12)
    assert np.all((views_perturbed["X_test"] >= 0.0) & (views_perturbed["X_test"] <= np.pi))

    # Verify L2 normalization produces exact unit vectors, including on all-zero inputs
    zero_test = l2_normalize_rows(np.zeros((2, 8)))
    np.testing.assert_allclose(np.linalg.norm(zero_test, axis=1), np.ones(2), atol=1e-12)
    np.testing.assert_allclose(np.linalg.norm(views_clean["X_test_l2"], axis=1), np.ones(len(views_clean["X_test_l2"])), atol=1e-12)
