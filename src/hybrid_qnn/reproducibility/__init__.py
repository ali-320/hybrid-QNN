"""Vertical Reproducibility Layer: Deterministic Seeding & Run Manifest Provenance.

Implements Objective O6 reproducibility helpers.
"""

import hashlib
import os
import random
from pathlib import Path


def seed_everything(seed: int = 42) -> None:
    """Seed Python, hash randomization, NumPy, and PyTorch (if installed)."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def sha256_file(path: Path | str) -> str:
    """Compute hex SHA-256 digest of a file for provenance manifests."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


from hybrid_qnn.reproducibility.manifest import (  # noqa: E402
    collect_package_versions,
    get_git_provenance,
    write_run_manifest,
)

__all__ = [
    "collect_package_versions",
    "get_git_provenance",
    "seed_everything",
    "sha256_file",
    "write_run_manifest",
]
