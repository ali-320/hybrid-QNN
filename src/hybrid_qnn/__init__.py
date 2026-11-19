"""Hybrid Classical-Quantum Bioactivity Screening Benchmark (`hybrid_qnn`).

Two-stage virtual screening pipeline:
  Stage 1: ChEMBL ingestion, deduplication & leakage-controlled split assignment (`ingestion`)
  Stage 2: RDKit Morgan/ECFP4 + descriptors & Lipinski/ADMET filtering (`featurization`)
  Stage 3: Train-only dimensionality reduction to NISQ qubit budget (`selection`)
  Stage 4: Qubit feature maps, VQC ansatz & component ablations (`quantum`)
  Stage 5: Identical-split classical control models (`baselines`)
  Stage 6: PennyLane<->Qiskit parity check, Aer rehearsal & IBM QPU execution (`hardware`)
"""

from pathlib import Path
import tomllib
from typing import Any

__version__ = "0.1.0"

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = REPO_ROOT / "configs" / "experiment_default.toml"


def load_experiment_config(config_path: Path | str = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load and return the pre-registered TOML (or YAML) experiment configuration."""
    path = Path(config_path)
    if path.suffix.lower() == ".toml":
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    else:
        import yaml

        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in experiment config: {path}")
    return data
