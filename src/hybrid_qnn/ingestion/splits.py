"""Leakage-controlled document and scaffold split generator & auditor (Stage 1).

Prevents congeneric-series and assay-level leakage (the flaw behind inflated 99%
metrics in prior QML DTI studies) by keeping entire `doc_id` or `scaffold_smiles`
groups intact inside a single split (`train`, `val`, or `test`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd


def create_grouped_splits(
    curated_df: pd.DataFrame,
    target_key: str = "egfr",
    chembl_id: str = "CHEMBL203",
    split_strategy: str = "document",
    ratios: tuple[float, float, float] = (0.70, 0.15, 0.15),
    seed: int = 42,
    threshold_pIC50: float = 6.0,
    output_json_path: Path | None = None,
) -> dict[str, Any]:
    """Partition molecules into `train / val / test` without splitting groups across folds.

    Uses seeded greedy stratified group assignment so:
      1. Zero `molecule_chembl_id` overlap across splits,
      2. Zero `doc_id` (for `document`) or `scaffold_smiles` (for `scaffold`) overlap, and
      3. Positive class ratios remain balanced across `train`, `val`, and `test`.
    """
    if split_strategy == "document":
        group_col = "doc_id"
    elif split_strategy == "scaffold":
        group_col = "scaffold_smiles"
    else:
        raise ValueError(f"Unsupported split_strategy '{split_strategy}'. Expected 'document' or 'scaffold'.")

    train_r, val_r, test_r = ratios
    if not np.isclose(train_r + val_r + test_r, 1.0):
        raise ValueError(f"Split ratios must sum to 1.0, got {ratios}")

    n_total = len(curated_df)
    if n_total < 6:
        raise ValueError(f"Need at least 6 curated molecules to form train/val/test splits, got {n_total}.")

    target_counts = {
        "train": max(1, int(round(n_total * train_r))),
        "val": max(1, int(round(n_total * val_r))),
        "test": max(1, n_total - int(round(n_total * train_r)) - int(round(n_total * val_r))),
    }
    global_pos_rate = float(curated_df["label"].mean())

    # Build deterministic group summaries, tie-broken by seeded permutation
    rng = np.random.default_rng(seed)
    grouped = []
    for grp_key, sub in curated_df.groupby(group_col, sort=True):
        grouped.append(
            {
                "group": str(grp_key),
                "mol_ids": sorted(sub["molecule_chembl_id"].astype(str).tolist()),
                "n": int(len(sub)),
                "n_pos": int(sub["label"].sum()),
                "tie": float(rng.random()),
            }
        )
    # Place largest groups first (standard bin-packing stability), seeded tie-breaker
    grouped.sort(key=lambda item: (-item["n"], item["tie"]))

    buckets: dict[str, list[str]] = {"train": [], "val": [], "test": []}
    pos_counts: dict[str, int] = {"train": 0, "val": 0, "test": 0}
    split_names = ("train", "val", "test")

    for item in grouped:
        best_split = None
        best_cost = float("inf")
        for s_name in split_names:
            cur_n = len(buckets[s_name])
            cap = target_counts[s_name]
            # Penalize exceeding target capacity + class-balance deviation
            fill_ratio = (cur_n + item["n"]) / max(cap, 1)
            new_pos_rate = (pos_counts[s_name] + item["n_pos"]) / max(cur_n + item["n"], 1)
            balance_penalty = abs(new_pos_rate - global_pos_rate) * 0.35
            empty_bonus = -10.0 if cur_n == 0 else 0.0
            cost = fill_ratio + balance_penalty + empty_bonus
            if cost < best_cost:
                best_cost = cost
                best_split = s_name
        assert best_split is not None
        buckets[best_split].extend(item["mol_ids"])
        pos_counts[best_split] += item["n_pos"]

    id_to_label = dict(zip(curated_df["molecule_chembl_id"].astype(str), curated_df["label"].astype(int)))
    manifest: dict[str, Any] = {
        "target_key": target_key,
        "chembl_id": chembl_id,
        "split_strategy": split_strategy,
        "group_column": group_col,
        "seed": int(seed),
        "threshold_pIC50": float(threshold_pIC50),
        "counts": {k: len(v) for k, v in buckets.items()},
        "positive_rate": {
            k: round(float(np.mean([id_to_label[m] for m in v])) if v else 0.0, 4)
            for k, v in buckets.items()
        },
        "molecule_ids": {k: sorted(v) for k, v in buckets.items()},
    }

    audit_split_leakage(curated_df, manifest)

    if output_json_path is not None:
        output_json_path.parent.mkdir(parents=True, exist_ok=True)
        with output_json_path.open("w", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2)

    return manifest


def audit_split_leakage(curated_df: pd.DataFrame, split_manifest: dict[str, Any]) -> None:
    """Raise `AssertionError` if any molecule or group leaks across train/val/test."""
    mol_splits = split_manifest["molecule_ids"]
    train_ids = set(mol_splits["train"])
    val_ids = set(mol_splits["val"])
    test_ids = set(mol_splits["test"])

    if not train_ids or not val_ids or not test_ids:
        raise AssertionError(f"Every split must be non-empty; got counts {split_manifest.get('counts')}")

    if train_ids & val_ids or train_ids & test_ids or val_ids & test_ids:
        raise AssertionError("CRITICAL LEAKAGE: Duplicate molecule_chembl_id across train/val/test splits!")

    group_col = split_manifest.get("group_column") or (
        "doc_id" if split_manifest["split_strategy"] == "document" else "scaffold_smiles"
    )
    id_to_group = dict(zip(curated_df["molecule_chembl_id"].astype(str), curated_df[group_col].astype(str)))

    train_groups = {id_to_group[m] for m in train_ids}
    val_groups = {id_to_group[m] for m in val_ids}
    test_groups = {id_to_group[m] for m in test_ids}

    if train_groups & val_groups or train_groups & test_ids or train_groups & test_groups or val_groups & test_groups:
        raise AssertionError(
            f"CRITICAL GROUP LEAKAGE: Shared `{group_col}` found across train/val/test splits!"
        )
