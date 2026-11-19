"""Pre-registered ChEMBL bioactivity curation and deduplication (Stage 1).

Implements Section 2 of `docs/PREREGISTRATION_AND_PROTOCOL.md`:
  1. Filter exact nM IC50/EC50 records and sanitize SMILES.
  2. Convert IC50 [nM] -> pIC50 = 9.0 - log10(IC50_nM).
  3. Deduplicate first by (molecule_chembl_id, assay_chembl_id) median pIC50,
     then aggregate per molecule across assays (median pIC50).
  4. Compute Bemis-Murcko scaffolds and pre-registered binary labels.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd


def canonicalize_and_scaffold(smiles: str) -> tuple[str | None, str | None]:
    """Return `(canonical_smiles, bemis_murcko_scaffold)` for a SMILES string.

    Uses RDKit when installed; falls back to a deterministic structural ring/core
    signature only in minimal unit-test environments without RDKit.
    """
    if not isinstance(smiles, str) or not smiles.strip():
        return None, None
    raw = smiles.strip()

    try:
        from rdkit import Chem
        from rdkit.Chem.Scaffolds import MurckoScaffold

        mol = Chem.MolFromSmiles(raw)
        if mol is None:
            return None, None
        canon = Chem.MolToSmiles(mol, canonical=True)
        scaffold_mol = MurckoScaffold.GetScaffoldForMol(mol)
        scaffold = Chem.MolToSmiles(scaffold_mol, canonical=True) if scaffold_mol is not None else canon
        return canon, scaffold or canon
    except ImportError:
        # Deterministic fallback: reject obviously non-chemical strings and extract ring-core signature
        if any(ch.isspace() for ch in raw):
            return None, None
        ring_tokens = "".join(re.findall(r"[cnosCNOS1-9=#()\[\]]", raw))
        if not ring_tokens:
            return None, None
        # Strip aliphatic side-chain methyl/methoxy prefixes to approximate core scaffold grouping
        core = re.sub(r"^(CO|CC|CN)+", "", raw)
        return raw, core[:24] if core else raw


def curate_bioactivity_records(
    raw_records: list[dict[str, Any]],
    active_pIC50_threshold: float = 6.0,
    allowed_types: tuple[str, ...] = ("IC50", "EC50"),
    output_csv_path: Path | None = None,
) -> pd.DataFrame:
    """Curate raw ChEMBL activity records into a clean, deduplicated Stage 1 DataFrame."""
    parsed_rows: list[dict[str, Any]] = []

    for rec in raw_records:
        mol_id = rec.get("molecule_chembl_id")
        smiles = rec.get("canonical_smiles")
        std_type = rec.get("standard_type")
        std_units = rec.get("standard_units")
        relation = (rec.get("standard_relation") or "=").strip()
        raw_val = rec.get("standard_value")

        if not mol_id or std_type not in allowed_types or std_units != "nM":
            continue
        # Reject ambiguous censored inequalities (e.g., '> 500 nM' straddles the 1000 nM cutoff)
        if relation != "=":
            continue
        try:
            val_nm = float(raw_val)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(val_nm) or val_nm <= 0.0:
            continue

        canon_smiles, scaffold_smiles = canonicalize_and_scaffold(smiles)
        if canon_smiles is None or scaffold_smiles is None:
            continue

        pic50 = 9.0 - math.log10(val_nm)
        assay_id = str(rec.get("assay_chembl_id") or "UNKNOWN_ASSAY")
        doc_id = str(rec.get("document_chembl_id") or f"DOC_FALLBACK_{assay_id}")

        parsed_rows.append(
            {
                "molecule_chembl_id": str(mol_id),
                "canonical_smiles": canon_smiles,
                "scaffold_smiles": scaffold_smiles,
                "assay_chembl_id": assay_id,
                "doc_id": doc_id,
                "pIC50": pic50,
            }
        )

    if not parsed_rows:
        raise ValueError("No valid bioactivity records survived Stage 1 curation filters.")

    df = pd.DataFrame(parsed_rows)

    # Step 2a (Proposal Sec. 8): Deduplicate by (molecule_chembl_id, assay_chembl_id) median pIC50
    pair_df = (
        df.groupby(["molecule_chembl_id", "assay_chembl_id"], as_index=False, sort=True)
        .agg(
            canonical_smiles=("canonical_smiles", "first"),
            scaffold_smiles=("scaffold_smiles", "first"),
            doc_id=("doc_id", "first"),
            pair_pIC50=("pIC50", "median"),
            raw_count=("pIC50", "count"),
        )
    )

    # Step 2b: Aggregate to unique molecule level so no molecule ever appears in two splits
    curated = (
        pair_df.groupby("molecule_chembl_id", as_index=False, sort=True)
        .agg(
            canonical_smiles=("canonical_smiles", "first"),
            pIC50_median=("pair_pIC50", "median"),
            doc_id=("doc_id", "first"),
            scaffold_smiles=("scaffold_smiles", "first"),
            n_measurements=("raw_count", "sum"),
        )
    )

    curated["label"] = (curated["pIC50_median"] >= float(active_pIC50_threshold)).astype(np.int64)
    # Deterministic column ordering per `docs/ARCHITECTURE_AND_INTERFACES.md`
    ordered_cols = [
        "molecule_chembl_id",
        "canonical_smiles",
        "pIC50_median",
        "label",
        "doc_id",
        "scaffold_smiles",
        "n_measurements",
    ]
    curated = curated[ordered_cols].sort_values("molecule_chembl_id").reset_index(drop=True)

    if output_csv_path is not None:
        output_csv_path.parent.mkdir(parents=True, exist_ok=True)
        curated.to_csv(output_csv_path, index=False)

    return curated
