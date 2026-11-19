"""Stage 1: ChEMBL Bioactivity Ingestion, Curation & Split Assignment.

Contract: See `docs/ARCHITECTURE_AND_INTERFACES.md` (Stage 1).
Invariant: Assign document/scaffold train-val-test splits BEFORE Stage 2/3 modelling.
"""

from hybrid_qnn.ingestion.chembl_client import build_offline_egfr_fixture, fetch_chembl_activities
from hybrid_qnn.ingestion.curation import canonicalize_and_scaffold, curate_bioactivity_records
from hybrid_qnn.ingestion.splits import audit_split_leakage, create_grouped_splits

__all__ = [
    "audit_split_leakage",
    "build_offline_egfr_fixture",
    "canonicalize_and_scaffold",
    "create_grouped_splits",
    "curate_bioactivity_records",
    "fetch_chembl_activities",
]
