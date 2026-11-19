"""Classical cheminformatics featurization & Lipinski/ADMET pre-filtering (Stage 2).

Computes:
  - 2048-bit Morgan / ECFP4 fingerprints (`radius=2`, `nBits=2048`),
  - 10 continuous physicochemical descriptors (`MW`, `LogP`, `TPSA`, `HBD`, `HBA`,
    `RotatableBonds`, `AromaticRings`, `HeavyAtoms`, `FractionCSP3`, `QED`),
  - Lipinski Rule of Five & ADMET drug-likeness flags.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd

DESCRIPTOR_NAMES: tuple[str, ...] = (
    "mw",
    "logp",
    "tpsa",
    "hbd",
    "hba",
    "rotatable_bonds",
    "aromatic_rings",
    "heavy_atoms",
    "fraction_csp3",
    "qed",
)


def has_rdkit() -> bool:
    """Return True if RDKit is importable in the active Python environment."""
    try:
        import rdkit  # noqa: F401

        return True
    except ImportError:
        return False


def _featurize_single_rdkit(smiles: str, radius: int, nbits: int) -> tuple[np.ndarray, np.ndarray]:
    from rdkit import Chem
    from rdkit.Chem import Crippen, Descriptors, Lipinski, QED, rdMolDescriptors

    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"RDKit failed to parse canonical SMILES: {smiles}")

    try:
        from rdkit.Chem import rdFingerprintGenerator

        gen = rdFingerprintGenerator.GetMorganGenerator(radius=radius, fpSize=nbits)
        fp_arr = gen.GetFingerprintAsNumPy(mol).astype(np.uint8)
    except (ImportError, AttributeError):
        from rdkit.Chem import AllChem

        bv = AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=nbits)
        fp_arr = np.zeros((nbits,), dtype=np.uint8)
        for bit in bv.GetOnBits():
            fp_arr[bit] = 1

    desc = np.array(
        [
            float(Descriptors.MolWt(mol)),
            float(Crippen.MolLogP(mol)),
            float(rdMolDescriptors.CalcTPSA(mol)),
            float(Lipinski.NumHDonors(mol)),
            float(Lipinski.NumHAcceptors(mol)),
            float(Lipinski.NumRotatableBonds(mol)),
            float(rdMolDescriptors.CalcNumAromaticRings(mol)),
            float(mol.GetNumHeavyAtoms()),
            float(rdMolDescriptors.CalcFractionCSP3(mol)),
            float(QED.qed(mol)),
        ],
        dtype=np.float32,
    )
    return fp_arr, desc


def _featurize_single_fallback(smiles: str, nbits: int) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic SMILES k-mer & elemental heuristic fallback when RDKit is absent."""
    fp_arr = np.zeros((nbits,), dtype=np.uint8)
    padded = f"^{smiles}$"
    for k in (2, 3, 4, 5):
        for i in range(max(0, len(padded) - k + 1)):
            sub = padded[i : i + k].encode("utf-8")
            idx = int.from_bytes(hashlib.blake2b(sub, digest_size=4).digest(), "little") % nbits
            fp_arr[idx] = 1

    s = smiles
    n_c = s.count("C") + s.count("c")
    n_n = s.count("N") + s.count("n")
    n_o = s.count("O") + s.count("o")
    n_s = s.count("S") + s.count("s")
    n_hal = s.count("F") + s.count("Cl") + s.count("Br") + s.count("I")
    heavy = max(1, n_c + n_n + n_o + n_s + n_hal)
    arom_atoms = sum(1 for ch in s if ch in "cnos")

    mw = 12.0 * n_c + 14.0 * n_n + 16.0 * n_o + 32.0 * n_s + 35.0 * n_hal + 1.0 * heavy
    logp = 0.45 * n_c + 0.65 * n_hal - 0.75 * (n_n + n_o)
    tpsa = 20.2 * n_o + 15.8 * n_n
    hbd = float(s.count("NH") + s.count("OH") + s.count("[nH]"))
    hba = float(n_n + n_o)
    rot = float(max(0, s.count("CC") + s.count("CO") + s.count("CN") - 1))
    arom_rings = float(arom_atoms // 5)
    frac_csp3 = float(s.count("C")) / float(max(1, n_c))
    qed_est = float(np.clip(1.0 - max(0.0, mw - 450.0) / 600.0, 0.1, 0.95))

    desc = np.array(
        [mw, logp, tpsa, hbd, hba, rot, arom_rings, float(heavy), frac_csp3, qed_est],
        dtype=np.float32,
    )
    return fp_arr, desc


def featurize_curated_molecules(
    curated_df: pd.DataFrame,
    morgan_radius: int = 2,
    morgan_nbits: int = 2048,
    require_rdkit: bool = False,
    output_npz_path: Path | None = None,
) -> dict[str, Any]:
    """Compute Stage 2 fingerprints, descriptors, and Lipinski RO5 flags."""
    use_rdkit = has_rdkit()
    if require_rdkit and not use_rdkit:
        raise RuntimeError("RDKit is required (`require_rdkit=True`) but is not installed.")

    n = len(curated_df)
    ecfp4 = np.zeros((n, morgan_nbits), dtype=np.uint8)
    descriptors = np.zeros((n, len(DESCRIPTOR_NAMES)), dtype=np.float32)

    for row_idx, smiles in enumerate(curated_df["canonical_smiles"].astype(str)):
        if use_rdkit:
            fp_row, desc_row = _featurize_single_rdkit(smiles, morgan_radius, morgan_nbits)
        else:
            fp_row, desc_row = _featurize_single_fallback(smiles, morgan_nbits)
        ecfp4[row_idx] = fp_row
        descriptors[row_idx] = desc_row

    # Lipinski Rule of Five: <= 1 violation among MW<=500, LogP<=5, HBD<=5, HBA<=10
    violations = (
        (descriptors[:, 0] > 500.0).astype(int)
        + (descriptors[:, 1] > 5.0).astype(int)
        + (descriptors[:, 3] > 5.0).astype(int)
        + (descriptors[:, 4] > 10.0).astype(int)
    )
    lipinski_pass = violations <= 1

    molecule_ids = curated_df["molecule_chembl_id"].astype(str).to_numpy()
    labels = curated_df["label"].astype(np.int64).to_numpy()

    bundle: dict[str, Any] = {
        "molecule_ids": molecule_ids,
        "ecfp4": ecfp4,
        "descriptors": descriptors,
        "descriptor_names": list(DESCRIPTOR_NAMES),
        "labels": labels,
        "lipinski_pass": lipinski_pass,
        "backend": "rdkit" if use_rdkit else "smiles_fallback",
    }

    if output_npz_path is not None:
        output_npz_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            output_npz_path,
            molecule_ids=molecule_ids,
            ecfp4=ecfp4,
            descriptors=descriptors,
            labels=labels,
            lipinski_pass=lipinski_pass,
        )
        meta_path = output_npz_path.with_suffix(".meta.json")
        with meta_path.open("w", encoding="utf-8") as handle:
            json.dump(
                {
                    "n_molecules": int(n),
                    "morgan_radius": morgan_radius,
                    "morgan_nbits": morgan_nbits,
                    "descriptor_names": list(DESCRIPTOR_NAMES),
                    "lipinski_pass_rate": round(float(lipinski_pass.mean()), 4),
                    "backend": bundle["backend"],
                },
                handle,
                indent=2,
            )

    return bundle
