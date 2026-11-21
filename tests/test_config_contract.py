"""Automated protocol & repository-integrity guardrails (`tests/test_config_contract.py`).

Ensures that whosoever (human teammate or AI coding agent) modifies the repository,
foundational proposal files and pre-registered scientific invariants remain intact.
"""

from pathlib import Path
from hybrid_qnn import DEFAULT_CONFIG_PATH, REPO_ROOT, load_experiment_config
from hybrid_qnn.reproducibility import sha256_file


def test_foundational_repo_files_remain_intact() -> None:
    """Core documentation, agent guides, and protocol files must never be deleted."""
    required_files = [
        "Fundings.md",
        "README.md",
        "AGENTS.md",
        "CLAUDE.md",
        "CONTRIBUTING.md",
        "CITATION.cff",
        "docs/PROJECT_PLAN.md",
        "docs/PREREGISTRATION_AND_PROTOCOL.md",
        "docs/ARCHITECTURE_AND_INTERFACES.md",
        "docs/RESEARCH_COLLABORATION.md",
        "paper/README.md",
        "paper/STORYBOARD_AND_TABLES.md",
        "paper/MANUSCRIPT_OUTLINE.md",
        "paper/references.bib",
    ]
    for rel_path in required_files:
        path = REPO_ROOT / rel_path
        assert path.is_file(), f"Required repository file missing: {rel_path}"
        assert path.stat().st_size > 0, f"Required repository file is empty: {rel_path}"
    assert not (REPO_ROOT / "Summary.md").exists(), "Summary.md was removed and should stay absent"
    assert not (REPO_ROOT / "Description.md").exists(), "Description.md was merged into README.md"


def test_preregistered_config_invariants() -> None:
    """Validate pre-registered proposal rules in configs/experiment_default.toml."""
    cfg = load_experiment_config(DEFAULT_CONFIG_PATH)

    # 1. Both ChEMBL targets from the Proposal Defence must be configured
    targets = cfg["targets"]
    assert targets["egfr"]["chembl_id"] == "CHEMBL203"
    assert targets["egfr"]["active_pIC50_threshold"] == 6.0
    assert targets["sars_cov2_mpro"]["chembl_id"] == "CHEMBL4523583"

    # 2. Strict anti-leakage & imbalance policy
    assert cfg["feature_selection"]["fit_on_split"] == "train"
    assert cfg["splits"]["imbalance_policy"]["method"] == "class_weight"

    # 3. NISQ simulator ceiling <= 30 qubits
    all_dims = (
        cfg["feature_selection"]["core_qubit_dims"]
        + cfg["feature_selection"]["scaling_qubit_dims"]
    )
    assert all(4 <= d <= 30 for d in all_dims)

    # 4. Mandatory 5 quantum encodings, VQC + QSVC paradigms & entanglement-off ablation
    assert set(cfg["quantum"]["encodings"]["core"]) == {
        "basis",
        "angle",
        "amplitude",
        "iqp",
        "reuploading",
    }
    assert set(cfg["quantum"]["paradigms"]["models"]) == {"vqc", "qsvc"}
    assert "none" in cfg["quantum"]["ablations"]["entanglement_modes"]

    # 5. Mandatory 4 classical controls & dual feature views (Dorsey 2024 compression guard)
    baselines = set(cfg["classical_baselines"]["mandatory_models"])
    assert baselines == {"logistic_regression", "random_forest", "xgboost", "chemprop"}
    views = set(cfg["classical_baselines"]["feature_views"])
    assert {"reduced_quantum_matched", "full_ecfp4_descriptors"}.issubset(views)

    # 6. Hardware parity gate & error mitigation ablation
    assert cfg["hardware"]["parity_tolerance"] <= 1e-6
    assert cfg["hardware"]["require_aer_noise_rehearsal"] is True
    assert {"none", "zne"}.issubset(set(cfg["hardware"]["mitigation_modes"]))

    # 7. Config hashing works for provenance manifests
    digest = sha256_file(DEFAULT_CONFIG_PATH)
    assert len(digest) == 64
