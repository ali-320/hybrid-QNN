"""ChEMBL REST API bioactivity fetcher and deterministic offline EGFR fixture."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import requests


CHEMBL_ACTIVITY_URL = "https://www.ebi.ac.uk/chembl/api/data/activity.json"


def fetch_chembl_activities(
    target_chembl_id: str = "CHEMBL203",
    activity_types: tuple[str, ...] = ("IC50", "EC50"),
    max_records: int = 2500,
    cache_path: Path | None = None,
    timeout: int = 30,
) -> list[dict[str, Any]]:
    """Retrieve target bioactivity records from the public ChEMBL REST API (CC-BY-SA 4.0).

    If ``cache_path`` exists, loads cached raw records deterministically to avoid
    redundant network calls and guarantee reproducibility.
    """
    if cache_path is not None and cache_path.is_file():
        with cache_path.open("r", encoding="utf-8") as handle:
            cached = json.load(handle)
        return list(cached["activities"])

    records: list[dict[str, Any]] = []
    limit = min(500, max_records)
    offset = 0
    types_param = ",".join(activity_types)

    session = requests.Session()
    session.headers.update({"Accept": "application/json", "User-Agent": "hybrid-qnn-nust/0.1"})

    while len(records) < max_records:
        params = {
            "target_chembl_id": target_chembl_id,
            "standard_type__in": types_param,
            "standard_units": "nM",
            "limit": limit,
            "offset": offset,
        }
        response = session.get(CHEMBL_ACTIVITY_URL, params=params, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
        page_items = payload.get("activities", [])
        if not page_items:
            break
        records.extend(page_items)
        if payload.get("page_meta", {}).get("next") is None:
            break
        offset += limit

    records = records[:max_records]
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with cache_path.open("w", encoding="utf-8") as handle:
            json.dump(
                {"target_chembl_id": target_chembl_id, "count": len(records), "activities": records},
                handle,
                indent=2,
            )
    return records


def build_offline_egfr_fixture() -> list[dict[str, Any]]:
    """Return a deterministic medicinal-chemistry EGFR fixture for fast offline tests.

    Includes real quinazoline/pyrimidine kinase inhibitor scaffolds (actives, IC50 < 1000 nM)
    and structurally distinct inactive scaffolds (IC50 > 1000 nM) grouped across multiple
    publications (`document_chembl_id`) plus duplicate `(molecule, assay)` entries and
    invalid rows to thoroughly exercise Stage 1 curation and leakage checks.
    """
    # (mol_id, smiles, ic50_nm, relation, assay_id, doc_id)
    seed_rows = [
        # Quinazoline EGFR actives (Gefitinib / Erlotinib / Afatinib / Icotinib series)
        ("CHEMBL939", "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1", 33.0, "=", "ASSAY_A1", "DOC_101"),
        ("CHEMBL939", "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1", 41.0, "=", "ASSAY_A1", "DOC_101"),  # duplicate pair -> median 37 nM
        ("CHEMBL553", "COCCOc1cc2ncnc(Nc3cccc(C#C)c3)c2cc1OCCOC", 2.0, "=", "ASSAY_A2", "DOC_101"),
        ("CHEMBL1173655", "CN(C)C/C=C/C(=O)Nc1cc2c(Nc3ccc(F)c(Cl)c3)ncnc2cc1O[C@H]1CCOC1", 0.5, "=", "ASSAY_A3", "DOC_102"),
        ("CHEMBL554", "CS(=O)(=O)CCNCc1ccc(-c2ccc3ncnc(Nc4ccc(OCc5cccc(F)c5)c(Cl)c4)c3c2)o1", 10.8, "=", "ASSAY_A4", "DOC_102"),
        ("CHEMBL24828", "COc1cc2c(Nc3ccc(Br)cc3F)ncnc2cc1OCC1CCN(C)CC1", 45.0, "=", "ASSAY_A5", "DOC_103"),
        ("CHEMBL3353410", "C=CC(=O)Nc1cc(Nc2nccc(-c3cn(C)c4ccccc34)n2)c(OC)cc1N(C)CCN(C)C", 12.0, "=", "ASSAY_A6", "DOC_104"),
        ("CHEMBL2110732", "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OC1CCN(C(=O)/C=C/CN2CCCCC2)CC1", 1.5, "=", "ASSAY_A7", "DOC_105"),
        ("CHEMBL180022", "C=CC(=O)Nc1ccc2ncnc(Nc3cccc(Br)c3)c2c1", 8.0, "=", "ASSAY_A8", "DOC_106"),
        ("CHEMBL101", "COc1cc2ncnc(Nc3cccc(Cl)c3)c2cc1OC", 25.0, "=", "ASSAY_A9", "DOC_107"),
        ("CHEMBL102", "COc1cc2ncnc(Nc3cccc(F)c3)c2cc1OCCOC", 60.0, "=", "ASSAY_A9", "DOC_107"),
        ("CHEMBL103", "Cc1cccc(Nc2ncnc3cc(OC)c(OC)cc23)c1", 95.0, "=", "ASSAY_A10", "DOC_108"),
        ("CHEMBL104", "CCOc1cc2ncnc(Nc3ccc(Cl)cc3)c2cc1OCC", 140.0, "=", "ASSAY_A10", "DOC_108"),
        ("CHEMBL105", "COc1cc2ncnc(Nc3ccc(I)cc3)c2cc1OC", 210.0, "=", "ASSAY_A11", "DOC_109"),
        ("CHEMBL106", "CNc1cc2ncnc(Nc3cccc(C#N)c3)c2cc1OC", 320.0, "=", "ASSAY_A12", "DOC_110"),
        ("CHEMBL107", "COc1cc2c(Nc3ccc(C)c(Cl)c3)ncnc2cc1OC", 480.0, "=", "ASSAY_A13", "DOC_111"),
        ("CHEMBL108", "COc1cc2ncnc(Nc3ccc(OC)cc3)c2cc1OC", 750.0, "=", "ASSAY_A14", "DOC_112"),
        # Structurally distinct EGFR inactives (IC50 > 1000 nM => pIC50 < 6.0)
        ("CHEMBL201", "CC(=O)Oc1ccccc1C(=O)O", 50000.0, "=", "ASSAY_B1", "DOC_201"),
        ("CHEMBL202", "CC(C)Cc1ccc(C(C)C(=O)O)cc1", 42000.0, "=", "ASSAY_B1", "DOC_201"),
        ("CHEMBL204", "CN1C=NC2=C1C(=O)N(C)C(=O)N2C", 85000.0, "=", "ASSAY_B2", "DOC_202"),
        ("CHEMBL205", "CC(=O)Nc1ccc(O)cc1", 63000.0, "=", "ASSAY_B2", "DOC_202"),
        ("CHEMBL206", "c1ccc2c(c1)ccc1ccccc12", 25000.0, "=", "ASSAY_B3", "DOC_203"),
        ("CHEMBL207", "O=C1NC(=O)c2ccccc21", 19000.0, "=", "ASSAY_B4", "DOC_204"),
        ("CHEMBL208", "CC12CCC3c4ccc(O)cc4CCC3C1CCC2=O", 14500.0, "=", "ASSAY_B5", "DOC_205"),
        ("CHEMBL209", "COc1ccc(CCN(C)CCCC(C#N)(c2ccc(OC)c(OC)c2)C(C)C)cc1OC", 11200.0, "=", "ASSAY_B6", "DOC_206"),
        ("CHEMBL210", "CC(C)NCC(O)COc1cccc2ccccc12", 31000.0, "=", "ASSAY_B7", "DOC_207"),
        ("CHEMBL211", "CN1CCC[C@H]1c1cccnc1", 92000.0, "=", "ASSAY_B8", "DOC_208"),
        ("CHEMBL212", "O=C(O)c1cc(O)c(O)c(O)c1", 28000.0, "=", "ASSAY_B9", "DOC_209"),
        ("CHEMBL213", "CC1=C(C(=O)Nc2ccccc2)SC=C1", 15800.0, "=", "ASSAY_B10", "DOC_210"),
        ("CHEMBL214", "CCOC(=O)c1ccc(N)cc1", 74000.0, "=", "ASSAY_B11", "DOC_211"),
        ("CHEMBL215", "O=c1[nH]cnc2[nH]ncc12", 47000.0, "=", "ASSAY_B12", "DOC_212"),
        ("CHEMBL216", "Cc1ncc(CO)c(CO)c1O", 55000.0, "=", "ASSAY_B12", "DOC_212"),
        ("CHEMBL217", "NC(=O)c1cccnc1", 68000.0, "=", "ASSAY_B13", "DOC_213"),
        # Deliberately malformed / censored rows that curation MUST filter out cleanly
        ("CHEMBL_BAD_SMILES", "", 50.0, "=", "ASSAY_BAD", "DOC_999"),
        ("CHEMBL_CENSORED_AMBIG", "c1ccccc1", 500.0, ">", "ASSAY_BAD", "DOC_999"),
    ]

    records: list[dict[str, Any]] = []
    for mol_id, smiles, val_nm, rel, assay_id, doc_id in seed_rows:
        records.append(
            {
                "molecule_chembl_id": mol_id,
                "canonical_smiles": smiles,
                "standard_value": str(val_nm),
                "standard_units": "nM",
                "standard_type": "IC50",
                "standard_relation": rel,
                "assay_chembl_id": assay_id,
                "document_chembl_id": doc_id,
            }
        )
    return records
