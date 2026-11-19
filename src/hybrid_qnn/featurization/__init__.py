"""Stage 2: Classical Cheminformatics Featurization & Drug-Likeness Filtering.

Contract: RDKit canonical SMILES sanitization, 2048-bit Morgan/ECFP4 fingerprints,
physicochemical descriptors, and Lipinski RO5 / ADMET alert flags.
"""

from hybrid_qnn.featurization.molecular import (
    DESCRIPTOR_NAMES,
    featurize_curated_molecules,
    has_rdkit,
)

__all__ = ["DESCRIPTOR_NAMES", "featurize_curated_molecules", "has_rdkit"]
