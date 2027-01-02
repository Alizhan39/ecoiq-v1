"""Read-only scientific API discovery contract over the existing candidate registry.

This is an internal adapter, not a public endpoint or an execution/review grant.
Definition fingerprints identify metadata, not the evaluator binary or a replay.
"""
from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import json

from ecoiq_os.formula_registry import FormulaSpec, PROVISIONAL_KPI_FORMULAS
from ecoiq_os.foundation_catalog import CATEGORIES, KPI_CATALOG

CONTRACT_VERSION = "scientific-catalogue-v1"
REGISTRY_VERSION = "candidate_formula_registry_v1"


def definition_document(spec: FormulaSpec, domain: str) -> dict:
    """Return a canonical definition descriptor without any observations."""
    if domain not in CATEGORIES:
        raise ValueError("Unknown scientific formula category.")
    return {
        "contract_version": CONTRACT_VERSION,
        "registry_version": REGISTRY_VERSION,
        "scientific_domain": domain,
        "definition": asdict(spec),
    }


def definition_digest(spec: FormulaSpec, domain: str) -> str:
    """Hash the definition only. An evaluator/environment digest is separate."""
    encoded = json.dumps(
        definition_document(spec, domain),
        sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
    ).encode("utf-8")
    return "sha256:" + sha256(encoded).hexdigest()


def scientific_catalogue(*, domain: str | None = None) -> dict:
    """Discover existing candidate formulas by the canonical KPI category.

    Industry sectors remain a separate axis (ecoiq_os.domains). No new
    evaluator, dynamic expressions, customer data or religious metadata.
    """
    if domain is not None and domain not in CATEGORIES:
        raise ValueError("Unknown scientific formula category.")
    items = {item.key: item for item in KPI_CATALOG}
    formulas = []
    for spec in PROVISIONAL_KPI_FORMULAS:
        category = items[spec.key].category
        if domain is not None and category != domain:
            continue
        formulas.append({
            **definition_document(spec, category),
            "formula_id": spec.key,
            "definition_digest": definition_digest(spec, category),
            "publication_eligible": False,
            "external_execution_enabled": False,
            "replay_available": False,
        })
    return {
        "contract_version": CONTRACT_VERSION,
        "registry_version": REGISTRY_VERSION,
        "mode": "internal_candidate_catalogue",
        "scientific_domains": list(CATEGORIES),
        "formula_count": len(formulas),
        "formulas": formulas,
    }
