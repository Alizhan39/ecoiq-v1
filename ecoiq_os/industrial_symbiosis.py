"""Offline industrial symbiosis screening and restoration scenario accounting.

No implied material certification, actual exchange authorization or intervention.
Trusted adapters must authenticate sources, rights, safety and legal reviews.
"""
from dataclasses import dataclass
from math import fsum, isfinite

from ecoiq_os.national_gis import Location, distance_km
from ecoiq_os.research_contract import Provenance, required
from ecoiq_os.planetary_cycles import restoration_progress

RESOURCE_UNITS = {
    "reclaimed_water": "m3", "waste_heat": "MWh", "metal": "t",
    "construction_material": "t", "agricultural_residue": "t",
    "industrial_byproduct": "t", "recovered_gas": "t",
    "electronic_material": "t", "battery_material": "t",
    "recovered_energy": "MWh",
}
RESTORATION_DOMAINS = (
    "regenerative_agriculture", "desertification", "appropriate_dryland_restoration",
    "river", "wetland", "water_quality", "groundwater_recharge", "soil",
    "ecosystem", "carbon_sequestration", "wildlife", "forest", "industrial_land",
    "mine_rehabilitation", "brownfield", "marine", "pasture", "native_species",
)


def quantity(value, *, signed=False):
    if (type(value) not in (int, float) or not isfinite(value)
            or abs(value) > 1e12 or (not signed and value < 0)):
        raise ValueError("Finite bounded quantity required")
    return float(value)


@dataclass(frozen=True)
class Stream:
    key: str
    organization: str
    resource: str
    specification: str
    unit: str
    period: str
    amount: float | None
    reserve: float | None
    location: Location
    provenance: Provenance

    def __post_init__(self):
        required(self.key, self.organization, self.specification, self.period)
        if RESOURCE_UNITS.get(self.resource) != self.unit:
            raise ValueError("Unknown resource or inconsistent unit")
        for v in (self.amount, self.reserve):
            if v is not None:
                quantity(v)
        if not isinstance(self.location, Location) or not isinstance(self.provenance, Provenance):
            raise ValueError("Location and provenance required")


@dataclass(frozen=True)
class ExchangeReview:
    supplier_key: str
    receiver_key: str
    compatibility: bool | None
    contamination_safe: bool | None
    legal: bool | None
    logistics_safe: bool | None
    evidence: Provenance
    reviewer: str
    transport_cost_per_unit: float | None
    treatment_cost_per_unit: float | None
    replacement_cost_per_unit: float | None
    # Signed accounting quantities, not actual measured avoided emissions.
    transport_ghg_per_unit: float | None
    treatment_ghg_per_unit: float | None
    displaced_ghg_per_unit: float | None

    def __post_init__(self):
        required(self.supplier_key, self.receiver_key, self.reviewer)
        if not isinstance(self.evidence, Provenance):
            raise ValueError("Review source required")
        for gate in self.gates:
            if gate is not None and type(gate) is not bool:
                raise ValueError("Explicit review status required")
        for value in self.metrics:
            if value is not None:
                quantity(value)

    @property
    def gates(self):
        return (self.compatibility, self.contamination_safe, self.legal, self.logistics_safe)

    @property
    def metrics(self):
        return (self.transport_cost_per_unit, self.treatment_cost_per_unit,
                self.replacement_cost_per_unit, self.transport_ghg_per_unit,
                self.treatment_ghg_per_unit, self.displaced_ghg_per_unit)


def screen_exchange(supply: Stream, demand: Stream, review: ExchangeReview, *, max_distance_km):
    radius = quantity(max_distance_km)
    if (review.supplier_key, review.receiver_key) != (supply.key, demand.key):
        raise ValueError("Review must identify the exact pair")
    if supply.key == demand.key or supply.organization == demand.organization:
        raise ValueError("Distinct organizations and streams required")
    if (supply.resource, supply.specification, supply.unit, supply.period) != (
            demand.resource, demand.specification, demand.unit, demand.period):
        raise ValueError("Comparable specification, unit and period required")
    distance = distance_km(supply.location, demand.location)
    reasons = []
    if False in review.gates:
        reasons.append("HARD_SAFETY_OR_LEGAL_GATE")
    if None in review.gates or any(v is None for v in review.metrics) or any(
            v is None for v in (supply.amount, supply.reserve, demand.amount, demand.reserve)):
        reasons.append("INSUFFICIENT_DATA")
    if supply.amount is not None and supply.reserve is not None and supply.reserve > supply.amount:
        reasons.append("RESERVE_DEFICIT")
    if demand.reserve is not None and demand.reserve != 0:
        reasons.append("DEMAND_RESERVE_MUST_BE_ZERO")
    if distance > radius:
        reasons.append("DISTANCE_LIMIT")
    amount = None if reasons else min(supply.amount-supply.reserve, demand.amount)
    return {"supplier": supply.key, "receiver": demand.key, "unit": supply.unit,
            "period": supply.period, "distance_km": distance, "eligible_quantity": amount,
            "net_cost_saving_kzt_per_unit": None if reasons else (
                review.replacement_cost_per_unit-review.transport_cost_per_unit-review.treatment_cost_per_unit),
            "net_avoided_ghg_tco2e_per_unit": None if reasons else (
                review.displaced_ghg_per_unit-review.transport_ghg_per_unit-review.treatment_ghg_per_unit),
            "blocked_by": reasons, "status": "BLOCKED" if reasons else "DECLARED_SCREEN_ONLY",
            "source_hashes": [s.content_sha256 for s in (supply.provenance, demand.provenance, review.evidence)],
            "requires_human_review": True, "implementation_authorized": False,
            "publication_authorized": False}


def optimize_exchanges(supplies, demands, reviews, *, max_distance_km, objective):
    """Maximize declared net benefit without double allocation of resources.

    Only positive-benefit edges admitted; either financial or carbon objective.
    No hidden weighted moral score, no actual transaction.
    """
    if objective not in ("cost", "ghg"):
        raise ValueError("Explicit single objective required")
    supplies, demands, reviews = tuple(supplies), tuple(demands), tuple(reviews)
    if not 1 <= len(supplies) <= 100 or not 1 <= len(demands) <= 100 or len(reviews) > 10000:
        raise ValueError("Bounded scenario required")
    s_map, d_map = {s.key:s for s in supplies}, {d.key:d for d in demands}
    if len(s_map) != len(supplies) or len(d_map) != len(demands) or set(s_map) & set(d_map):
        raise ValueError("Globally unique stream keys required")
    if len({(s.resource,s.specification,s.unit,s.period) for s in supplies+demands}) != 1:
        raise ValueError("One comparable resource scenario required")
    edges, blocked, pairs = [], [], set()
    for review in reviews:
        pair = (review.supplier_key, review.receiver_key)
        if pair in pairs or pair[0] not in s_map or pair[1] not in d_map:
            raise ValueError("Unique resolved review pair required")
        pairs.add(pair)
        report = screen_exchange(s_map[pair[0]], d_map[pair[1]], review,
                                 max_distance_km=max_distance_km)
        metric = report["net_cost_saving_kzt_per_unit" if objective == "cost"
                        else "net_avoided_ghg_tco2e_per_unit"]
        if report["blocked_by"] or metric is None or metric <= 0:
            blocked.append({"pair": pair, "reasons": report["blocked_by"] or ["NO_POSITIVE_DECLARED_BENEFIT"]})
        elif report["eligible_quantity"] > 0:
            edges.append((pair, metric, report))
    common = {"objective": objective, "blocked": blocked, "requires_human_review": True,
              "implementation_authorized": False, "publication_authorized": False}
    if not edges:
        return common | {"status": "NO_ELIGIBLE_POSITIVE_EDGE", "allocations": [], "objective_value": None}
    import numpy as np
    from scipy.optimize import linprog
    keys = list(s_map) + list(d_map)
    index = {k:i for i,k in enumerate(keys)}
    matrix = np.zeros((len(keys),len(edges)))
    caps = np.array([0 if s.amount is None or s.reserve is None else max(0,s.amount-s.reserve)
                     for s in supplies] + [0 if d.amount is None else d.amount for d in demands])
    for j,(pair,_,_) in enumerate(edges):
        for k in pair:
            matrix[index[k],j] = 1
    benefits = np.array([v for _,v,_ in edges])
    result = linprog(-benefits,A_ub=matrix,b_ub=caps,
                     bounds=[(0,e[2]["eligible_quantity"]) for e in edges],
                     method="highs",options={"time_limit":10.0})
    if (not result.success or not np.isfinite(result.x).all()
            or np.any(result.x < -1e-7) or np.any(matrix@result.x > caps+1e-6)
            or any(x > e[2]["eligible_quantity"]+1e-6 for x,e in zip(result.x,edges))):
        return common | {"status":"NO_VERIFIED_SOLUTION","allocations":None,"objective_value":None}
    allocations = [report | {"quantity":float(x)} for x,(_,_,report) in zip(result.x,edges) if x > 1e-7]
    return common | {"status":"MODELLED_EXPERIMENTAL","allocations":allocations,
                     "objective_value":float(benefits@result.x),
                     "net_cost_saving_kzt":fsum(a["quantity"]*a["net_cost_saving_kzt_per_unit"] for a in allocations),
                     "net_avoided_ghg_tco2e":fsum(a["quantity"]*a["net_avoided_ghg_tco2e_per_unit"] for a in allocations)}


def restoration_scenario(*, domain, baseline, current, target, direction, scope, unit,
                         indicator, water_required, water_budget, ecological_fit,
                         maintenance_funded):
    """Screen restoration progress and declared water/maintenance safeguards."""
    if domain not in RESTORATION_DOMAINS:
        raise ValueError("Unknown restoration domain")
    for v in (water_required,water_budget):
        if v is not None:
            quantity(v)
    for gate in (ecological_fit,maintenance_funded):
        if gate is not None and type(gate) is not bool:
            raise ValueError("Explicit review status required")
    report = restoration_progress(baseline=baseline,current=current,target=target,
                                  direction=direction,scope=scope,unit=unit,indicator=indicator)
    reasons = []
    if ecological_fit is False or maintenance_funded is False:
        reasons.append("RESTORATION_SAFEGUARD")
    if None in (ecological_fit,maintenance_funded,water_required,water_budget,report["progress_fraction"]):
        reasons.append("INSUFFICIENT_DATA")
    if water_required is not None and water_budget is not None and water_required > water_budget:
        reasons.append("WATER_BUDGET")
    return report | {"domain":domain,"blocked_by":reasons,
                     "status":"BLOCKED" if reasons else "DECLARED_SCREEN_ONLY",
                     "water_required_m3":water_required,"water_budget_m3":water_budget}
