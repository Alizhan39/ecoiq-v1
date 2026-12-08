"""Offline planetary-boundary screening and conserved resource accounts."""
from dataclasses import dataclass
from math import fsum, isfinite

from ecoiq_os.research_contract import Provenance, required

BOUNDARIES = (
    "climate_change", "biosphere_integrity", "land_system_change",
    "freshwater_change", "biogeochemical_flows", "ocean_acidification",
    "stratospheric_ozone_depletion", "atmospheric_aerosol_loading", "novel_entities",
)
FRAMEWORK_SOURCE = "https://www.stockholmresilience.org/research/planetary-boundaries.html"
CYCLES = ("water", "carbon", "nitrogen", "phosphorus", "sulfur", "oxygen",
          "material", "energy")


def number(value, *, nonnegative=True):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not isfinite(value) or abs(value) > 1e15
            or (nonnegative and value < 0)):
        raise ValueError("Finite bounded quantity required")
    return float(value)


@dataclass(frozen=True)
class BoundaryLimit:
    boundary: str
    indicator: str
    scope: str
    period: str
    unit: str
    direction: str
    limit: float
    source: Provenance
    allocation_method: str

    def __post_init__(self):
        required(self.indicator, self.scope, self.period, self.unit, self.allocation_method)
        if self.boundary not in BOUNDARIES or self.direction not in ("le", "ge"):
            raise ValueError("Unknown boundary or direction")
        number(self.limit, nonnegative=False)
        if not isinstance(self.source, Provenance):
            raise ValueError("Threshold source required")
        if self.source.geography != self.scope:
            raise ValueError("Threshold source geography must match scope; no automatic downscaling")


def screen_boundary(limit: BoundaryLimit, *, value, uncertainty, scope, period, unit, source):
    """Conservative screening of an explicitly sourced control variable."""
    if (scope, period, unit) != (limit.scope, limit.period, limit.unit):
        raise ValueError("Scope, period or unit mismatch")
    if value is None:
        if uncertainty is not None:
            raise ValueError("Unknown observation cannot have interval")
        status = "UNKNOWN"
    else:
        if not isinstance(source, Provenance) or source.geography != scope:
            raise ValueError("Matching observation provenance required")
        value = number(value, nonnegative=False)
        if uncertainty is None:
            status = "UNKNOWN_UNCERTAINTY"
        else:
            if not isinstance(uncertainty, tuple) or len(uncertainty) != 2:
                raise ValueError("Explicit interval required")
            lo, hi = (number(v, nonnegative=False) for v in uncertainty)
            if not lo <= value <= hi:
                raise ValueError("Invalid interval")
            if limit.direction == "le":
                status = "WITHIN_DECLARED_LIMIT" if hi <= limit.limit else (
                    "BEYOND_DECLARED_LIMIT" if lo > limit.limit else "POSSIBLE_EXCEEDANCE")
            else:
                status = "WITHIN_DECLARED_LIMIT" if lo >= limit.limit else (
                    "BEYOND_DECLARED_LIMIT" if hi < limit.limit else "POSSIBLE_EXCEEDANCE")
    return {"boundary": limit.boundary, "indicator": limit.indicator, "status": status,
            "scope": scope, "period": period, "unit": unit, "value": value,
            "uncertainty": uncertainty, "limit": limit.limit,
            "threshold_source": limit.source.content_sha256,
            "observation_source": source.content_sha256 if isinstance(source, Provenance) else None,
            "scientific_validation": False, "implementation_authorized": False,
            "requires_human_review": True}


@dataclass(frozen=True)
class FlowQuantity:
    key: str
    value: float | None
    unit: str
    source: Provenance | None

    def __post_init__(self):
        required(self.key, self.unit)
        if self.value is not None:
            number(self.value)
            if not isinstance(self.source, Provenance):
                raise ValueError("Quantity source required")


def balance(*, cycle, scope, period, unit, opening, closing, inflows, outflows, tolerance):
    """Stock + external inflows - external outflows - closing stock.

    Use a single conserved substance or energy basis. Internal transfers cancel;
    all reactions, heat, losses and boundary crossings must be accounted for.
    """
    required(scope, period, unit)
    if cycle not in CYCLES or unit not in ("kg", "t", "m3", "MJ", "MWh"):
        raise ValueError("Unknown cycle or unit")
    if cycle == "energy" and unit not in ("MJ", "MWh"):
        raise ValueError("Energy unit required")
    if cycle != "energy" and unit in ("MJ", "MWh"):
        raise ValueError("Material unit required")
    if cycle not in ("water", "material", "energy") and unit == "m3":
        raise ValueError("Elemental mass basis required")
    tol = number(tolerance)
    rows = (opening, closing, *inflows, *outflows)
    if len(rows) > 10000 or any(not isinstance(row, FlowQuantity) or row.unit != unit for row in rows):
        raise ValueError("Bounded same-unit ledger required")
    if len({row.key for row in rows}) != len(rows):
        raise ValueError("Duplicate ledger entry")
    if any(row.source is not None and row.source.geography != scope for row in rows):
        raise ValueError("Ledger source scope mismatch")
    missing = [row.key for row in rows if row.value is None]
    residual = None if missing else fsum(
        [opening.value, -closing.value] + [row.value for row in inflows]
        + [-row.value for row in outflows])
    return {"cycle": cycle, "scope": scope, "period": period, "unit": unit,
            "residual": residual, "tolerance": tol, "missing": missing,
            "status": "UNKNOWN" if missing else (
                "CLOSES_WITHIN_TOLERANCE" if abs(residual) <= tol else "UNRECONCILED"),
            "source_hashes": [row.source.content_sha256 for row in rows
                              if isinstance(row.source, Provenance)],
            "physical_validation": False, "requires_human_review": True,
            "implementation_authorized": False}


def resource_capacity(*, availability, ecological_reserve, essential_needs, proposed_use,
                      scope, period, unit):
    """Conservative local budget screening; not an ecological carrying-capacity model."""
    required(scope, period, unit)
    rows = (availability, ecological_reserve, essential_needs, proposed_use)
    if any(not isinstance(row, FlowQuantity) or row.unit != unit for row in rows):
        raise ValueError("Same-unit resource quantities required")
    if any(row.source is not None and row.source.geography != scope for row in rows):
        raise ValueError("Resource scope mismatch")
    if len({row.key for row in rows}) != 4:
        raise ValueError("Distinct resource accounts required")
    remaining = None if any(row.value is None for row in rows) else fsum(
        [availability.value, -ecological_reserve.value, -essential_needs.value, -proposed_use.value])
    return {"scope": scope, "period": period, "unit": unit, "remaining": remaining,
            "status": "UNKNOWN" if remaining is None else (
                "WITHIN_DECLARED_BUDGET" if remaining >= 0 else "BUDGET_DEFICIT"),
            "source_hashes": [row.source.content_sha256 for row in rows
                              if isinstance(row.source, Provenance)],
            "requires_human_review": True, "implementation_authorized": False}


def restoration_progress(*, baseline, current, target, direction, scope, unit, indicator):
    """Progress toward a declared target; not evidence of intervention causality."""
    required(scope, unit, indicator)
    if direction not in ("increase", "decrease"):
        raise ValueError("Invalid target direction")
    rows = (baseline, current, target)
    if any(not isinstance(row, FlowQuantity) or row.unit != unit for row in rows):
        raise ValueError("Same-unit restoration accounts required")
    if any(row.source is not None and row.source.geography != scope for row in rows):
        raise ValueError("Restoration scope mismatch")
    if len({row.key for row in rows}) != 3:
        raise ValueError("Distinct restoration accounts required")
    progress = None
    if all(row.value is not None for row in rows):
        gap = target.value - baseline.value
        if (direction == "increase" and gap <= 0) or (direction == "decrease" and gap >= 0):
            raise ValueError("Target must improve baseline in declared direction")
        progress = (current.value - baseline.value) / gap
    return {"indicator": indicator, "scope": scope, "unit": unit,
            "progress_fraction": progress, "causal_effect": None,
            "source_hashes": [row.source.content_sha256 for row in rows
                              if isinstance(row.source, Provenance)],
            "requires_human_review": True, "implementation_authorized": False,
            "publication_authorized": False}
