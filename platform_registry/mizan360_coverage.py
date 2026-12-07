"""Requirements coverage, separate from runtime module maturity and moral scores."""
from dataclasses import dataclass
from enum import Enum


class Status(str, Enum):
    NOT_ASSESSED = "NOT_ASSESSED"
    PARTIAL = "PARTIALLY_IMPLEMENTED"
    IMPLEMENTED = "IMPLEMENTED"
    VALIDATED = "SCIENTIFICALLY_VALIDATED"
    OPERATIONAL = "OPERATIONAL"
    AWAITING_DATA = "AWAITING_DATA"
    AWAITING_REVIEW = "AWAITING_EXPERT_VALIDATION"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    FAILED = "FAILED_VALIDATION"


PILLARS = (
    "quranic_wisdom", "environmental_intelligence", "life_biodiversity",
    "planetary_boundaries", "extended_maqasid", "sovereign_wealth",
    "scientific_engines", "mizan_decisions", "national_digital_twin",
    "sustainability", "planetary_frontend", "standards_regulation",
    "quranic_coverage", "sovereign_intelligence", "regeneration",
    "natural_cycles", "anti_waste", "industrial_symbiosis", "multicapital",
    "human_intelligence", "systemic_risk", "amanah_governance", "green_ai",
)

ENVIRONMENTAL_DOMAINS = (
    "climate", "atmosphere", "carbon", "water", "ocean_caspian",
    "groundwater", "soil", "land", "forest", "biodiversity", "wildlife",
    "animal_welfare", "plant", "pollinator", "microbial", "ecosystem",
    "energy", "mineral", "waste", "circular_economy", "chemical",
    "radiation", "noise", "light_pollution", "food", "desertification",
    "natural_disaster", "restoration", "natural_capital", "future_generations",
)

DOMAIN_REQUIREMENTS = (
    "ingestion", "indicators", "thresholds", "spatial", "historical",
    "forecast", "uncertainty", "simulation", "risk", "optimization",
    "explanation", "monitoring", "provenance",
)

REQUIREMENTS = tuple(f"pillar.{key}" for key in PILLARS) + tuple(
    f"environment.{domain}.{requirement}"
    for domain in ENVIRONMENTAL_DOMAINS for requirement in DOMAIN_REQUIREMENTS
)


@dataclass(frozen=True)
class CoverageRecord:
    key: str
    status: Status
    evidence_refs: tuple[str, ...] = ()
    reviewer: str = ""
    rationale: str = ""

    def __post_init__(self):
        if self.key not in REQUIREMENTS or not isinstance(self.status, Status):
            raise ValueError("Unknown requirement or status")
        if not isinstance(self.evidence_refs, tuple) or any(
            not isinstance(ref, str) or not ref.strip() for ref in self.evidence_refs
        ):
            raise ValueError("Invalid evidence references")
        if self.status != Status.NOT_ASSESSED and (
            not self.evidence_refs or not self.reviewer.strip() or not self.rationale.strip()
        ):
            raise ValueError("Explicit evidence, reviewer and rationale required")


def coverage_report(records: tuple[CoverageRecord, ...] = ()) -> dict:
    """Summarise declared assessments; does not authenticate reviewers or evidence.

    No inferred parent status, no automatic readiness or publication authority.
    Missing requirements count as unassessed, not completed.
    """
    by_key = {}
    for record in records:
        if record.key in by_key:
            raise ValueError("Duplicate requirement")
        by_key[record.key] = record
    counts = {status.value: 0 for status in Status}
    for key in REQUIREMENTS:
        status = by_key[key].status if key in by_key else Status.NOT_ASSESSED
        counts[status.value] += 1
    applicable = len(REQUIREMENTS) - counts[Status.NOT_APPLICABLE.value]
    validated = counts[Status.VALIDATED.value] + counts[Status.OPERATIONAL.value]
    return {
        "requirements": len(REQUIREMENTS), "applicable": applicable,
        "status_counts": counts,
        "declared_validated_fraction": validated / applicable if applicable else None,
        "evidence_independently_verified": False,
        "production_readiness_certified": False,
        "publication_authorized": False,
    }
