"""Offline aggregate welfare and non-additive national capital accounting.

No individual profiling, automated benefit eligibility or monetary valuation of
human dignity. Source authentication and disclosure approval remain external.
"""
from dataclasses import dataclass
from math import fsum, isfinite

from ecoiq_os.research_contract import Provenance, required

CAPITALS = (
    "financial", "natural", "human", "intellectual", "social", "cultural",
    "infrastructure", "institutional", "technological", "biological",
    "agricultural", "water", "energy", "digital", "strategic",
)
WELFARE_DOMAINS = (
    "poverty", "employment", "rural", "housing", "healthcare", "education",
    "child_welfare", "elderly_welfare", "disability_inclusion", "food_security",
    "regional_equality", "human_dignity", "occupational_safety",
    "workforce_development", "public_transport_access", "clean_water_access",
    "energy_affordability", "social_mobility", "community_resilience",
    "public_participation", "gender_equality", "economic_opportunity", "population_health",
)
HORIZONS = (1, 5, 10, 25, 50, 100)
# Conservative minimum cell size is an internal screening rule, not a privacy guarantee.
MIN_CELL = 30
SERVICE_DOMAINS = frozenset(("housing", "healthcare", "education", "food_security",
                             "public_transport_access", "clean_water_access", "energy_affordability"))


def amount(value):
    if type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 1e18:
        raise ValueError("Finite nonnegative bounded amount required")
    return float(value)


@dataclass(frozen=True)
class CapitalAccount:
    asset_id: str
    category: str
    scope: str
    period: str
    unit: str
    opening: float | None
    additions: float | None
    depletion: float | None
    closing: float | None
    source: Provenance
    tags: tuple[str, ...] = ()

    def __post_init__(self):
        required(self.asset_id, self.scope, self.period, self.unit)
        if self.category not in CAPITALS or not isinstance(self.tags, tuple) or any(
                t not in CAPITALS or t == self.category for t in self.tags):
            raise ValueError("One primary capital category and optional cross-cutting tags")
        if len(set(self.tags)) != len(self.tags):
            raise ValueError("Duplicate capital tags")
        for v in (self.opening, self.additions, self.depletion, self.closing):
            if v is not None:
                amount(v)
        if not isinstance(self.source, Provenance) or self.source.geography != self.scope:
            raise ValueError("Matching source geography required")


def capital_accounts(rows, *, scope, period, tolerance):
    """Separate physical accounts; no sum across capital classes or units."""
    required(scope, period)
    tolerance = amount(tolerance)
    results, seen = [], set()
    for i, row in enumerate(rows):
        if i >= 10000 or not isinstance(row, CapitalAccount):
            raise ValueError("Bounded validated accounts required")
        if row.asset_id in seen or (row.scope, row.period) != (scope, period):
            raise ValueError("Duplicate asset or non-comparable scope/period")
        seen.add(row.asset_id)
        values = (row.opening, row.additions, row.depletion, row.closing)
        residual = None if None in values else fsum(
            (row.opening, row.additions, -row.depletion, -row.closing))
        results.append({"asset_id": row.asset_id, "category": row.category,
                        "tags": row.tags, "unit": row.unit, "closing": row.closing,
                        "change": None if row.opening is None or row.closing is None
                        else row.closing-row.opening,
                        "residual": residual, "status": "UNKNOWN" if residual is None else
                        ("RECONCILED" if abs(residual) <= tolerance else "UNRECONCILED"),
                        "source_sha256": row.source.content_sha256})
    return {"scope": scope, "period": period, "accounts": results,
            "national_wealth_total": None, "moral_score": None,
            "unrepresented_categories": sorted(set(CAPITALS)-{r["category"] for r in results}),
            "requires_human_review": True, "publication_authorized": False,
            "implementation_authorized": False}


@dataclass(frozen=True)
class ServiceAccess:
    region: str
    domain: str
    period: str
    definition: str
    population: int | None
    served: int | None
    source: Provenance

    def __post_init__(self):
        required(self.region, self.period, self.definition)
        if self.domain not in SERVICE_DOMAINS:
            raise ValueError("Service access domain required")
        for v in (self.population, self.served):
            if v is not None and (type(v) is not int or not 0 <= v <= 10**9):
                raise ValueError("Bounded aggregate counts required")
        if self.population is not None and self.served is not None and self.served > self.population:
            raise ValueError("Numerator exceeds denominator")
        if not isinstance(self.source, Provenance) or self.source.geography != self.region:
            raise ValueError("Matching regional provenance required")


def access_report(rows, *, disjoint_regions_confirmed=False):
    """Aggregate access for comparable regions; suppress small cells.

    Small-cell suppression is only a preliminary safeguard; no public export
    or differencing protection is provided.
    """
    rows = tuple(rows)
    if not 1 <= len(rows) <= 1000 or any(not isinstance(r, ServiceAccess) for r in rows):
        raise ValueError("Bounded regional aggregate records required")
    if type(disjoint_regions_confirmed) is not bool:
        raise ValueError("Explicit disjointness declaration required")
    if len({r.region for r in rows}) != len(rows) or len(
            {(r.domain, r.period, r.definition) for r in rows}) != 1:
        raise ValueError("Comparable unique regions required")
    report = []
    for r in rows:
        unknown = r.population is None or r.served is None
        suppressed = not unknown and (r.population < MIN_CELL or
                     0 < r.served < MIN_CELL or 0 < r.population-r.served < MIN_CELL)
        available = not unknown and not suppressed
        report.append({"region":r.region, "status":"UNKNOWN" if unknown else
                       ("SUPPRESSED" if suppressed else "DECLARED_AGGREGATE"),
                       "population":r.population if available else None,
                       "served":r.served if available else None,
                       "access_pct":100*r.served/r.population if available else None,
                       "source_sha256":r.source.content_sha256})
    comparable = all(r["status"] == "DECLARED_AGGREGATE" for r in report)
    rates = [r["access_pct"] for r in report if r["access_pct"] is not None]
    total_pct = None
    if comparable and disjoint_regions_confirmed:
        total_pct = 100*sum(r.served for r in rows)/sum(r.population for r in rows)
    return {"domain":rows[0].domain,"period":rows[0].period,"regions":report,
            "population_weighted_access_pct":total_pct,
            "regional_gap_percentage_points":max(rates)-min(rates) if comparable and len(rates)>1 else None,
            "requires_human_review":True,"publication_authorized":False,
            "individual_eligibility_authorized":False}


@dataclass(frozen=True)
class GenerationScenario:
    key: str
    horizon_years: int
    unit: str
    baseline: float | None
    projected: float | None
    uncertainty: tuple[float, float] | None
    minimum: float | None
    source: Provenance

    def __post_init__(self):
        required(self.key,self.unit)
        if type(self.horizon_years) is not int or self.horizon_years not in HORIZONS:
            raise ValueError("Unsupported horizon")
        for v in (self.baseline,self.projected,self.minimum):
            if v is not None:
                amount(v)
        if self.uncertainty is not None:
            if not isinstance(self.uncertainty,tuple) or len(self.uncertainty)!=2:
                raise ValueError("Explicit interval required")
            lo,hi=map(amount,self.uncertainty)
            if self.projected is None or not lo <= self.projected <= hi:
                raise ValueError("Invalid scenario interval")
        if not isinstance(self.source,Provenance):
            raise ValueError("Scenario source required")


def generation_screen(scenario):
    """Minimum preservation screening, not a calibrated long-term forecast."""
    if not isinstance(scenario,GenerationScenario):
        raise ValueError("Validated scenario required")
    if None in (scenario.baseline,scenario.projected,scenario.minimum,scenario.uncertainty):
        status="UNKNOWN"
    else:
        lo,hi=scenario.uncertainty
        status=("WITHIN_DECLARED_MINIMUM" if lo>=scenario.minimum else
                "BELOW_DECLARED_MINIMUM" if hi<scenario.minimum else "POSSIBLE_DEFICIT")
    return {"key":scenario.key,"horizon_years":scenario.horizon_years,"unit":scenario.unit,
            "status":status,"projected":scenario.projected,"uncertainty":scenario.uncertainty,
            "change":None if scenario.baseline is None or scenario.projected is None
            else scenario.projected-scenario.baseline,
            "source_sha256":scenario.source.content_sha256,
            "requires_human_review":True,"implementation_authorized":False,
            "publication_authorized":False}
