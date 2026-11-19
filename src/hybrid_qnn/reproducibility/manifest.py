"""Vertical Reproducibility Layer: Run Manifest & Provenance Logger (Objective O6)."""

from __future__ import annotations

from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
from typing import Any
import uuid

from hybrid_qnn import DEFAULT_CONFIG_PATH, REPO_ROOT

TRACKED_PACKAGES: tuple[str, ...] = (
    "numpy",
    "pandas",
    "scipy",
    "scikit-learn",
    "xgboost",
    "rdkit",
    "chemprop",
    "torch",
    "pennylane",
    "qiskit",
    "qiskit-aer",
    "qiskit-ibm-runtime",
    "mitiq",
)


def collect_package_versions() -> dict[str, str | None]:
    """Return installed versions (or `None` if optional & absent) for tracked libraries."""
    versions: dict[str, str | None] = {}
    for pkg in TRACKED_PACKAGES:
        try:
            versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            versions[pkg] = None
    return versions


def get_git_provenance(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Capture current Git commit SHA and working-tree cleanliness."""
    try:
        sha = (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_root, text=True, timeout=5)
            .strip()
        )
        dirty_out = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=repo_root, text=True, timeout=5
        ).strip()
        return {"git_commit_sha": sha, "git_dirty": bool(dirty_out)}
    except Exception:
        return {"git_commit_sha": "unknown", "git_dirty": None}


def write_run_manifest(
    output_path: Path | str,
    *,
    stage: str,
    seed: int,
    metrics_summary: dict[str, Any],
    config_path: Path | str = DEFAULT_CONFIG_PATH,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Write a complete provenance `run_manifest.json` per `docs/ARCHITECTURE_AND_INTERFACES.md`."""
    from hybrid_qnn.reproducibility import sha256_file

    now = datetime.now(timezone.utc)
    run_id = f"{now.strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    git_info = get_git_provenance()

    manifest: dict[str, Any] = {
        "run_id": run_id,
        "timestamp_utc": now.isoformat(),
        "stage": stage,
        "seed": int(seed),
        "config_path": str(Path(config_path)),
        "config_sha256": sha256_file(config_path),
        **git_info,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "package_versions": collect_package_versions(),
        "metrics": metrics_summary,
    }
    if extra_metadata:
        manifest["metadata"] = extra_metadata

    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    return manifest
