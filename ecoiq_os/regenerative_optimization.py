"""Offline robust portfolio screening across explicit annual scenarios.

No automatic intervention, forecasts, or source/reviewer authentication.
"""
from dataclasses import dataclass
from math import fsum, isfinite
from ecoiq_os.research_contract import Provenance, digest, required
from ecoiq_os.planetary_cycles import FlowQuantity, resource_capacity
from ecoiq_os.kernel import evaluate_case, EcoIQOSCase, SIMULATE_ISLAH, HUMAN_REVIEW_FOR_IMPLEMENTATION

HORIZONS = (5, 10, 25, 50, 100)
GATES = ("legal", "safety", "human_rights", "ecological_fit", "maintenance",
         "scientific_review", "ethical_review")
# Separate metrics, all minimized. No universal monetary conversion.
METRICS = ("cost", "water_use", "ghg", "waste", "unmet_essential_need",
           "habitat_deficit", "capital_depletion")


def quantity(value):
    if type(value) not in (float, int) or not isfinite(value) or not 0 <= value <= 1e12:
        raise ValueError("Finite nonnegative bounded value required")
    return float(value)


@dataclass(frozen=True)
class AnnualScenario:
    year: int
    available: float | None
    reserve: float | None
    essential: float | None
    proposed: float | None
    metrics: tuple
    source: Provenance

    def __post_init__(self):
        if type(self.year) is not int or not 1 <= self.year <= 100:
            raise ValueError("Explicit annual period required")
        if not isinstance(self.metrics, tuple) or len(self.metrics) != len(METRICS):
            raise ValueError("Separate metrics required")
        for v in (self.available, self.reserve, self.essential, self.proposed, *self.metrics):
            if v is not None:
                quantity(v)
        if not isinstance(self.source, Provenance):
            raise ValueError("Source required")


@dataclass(frozen=True)
class Portfolio:
    key: str
    case: EcoIQOSCase
    gates: tuple
    scenarios: tuple  # tuple of (scenario name, tuple of annual records)

    def __post_init__(self):
        required(self.key)
        if not isinstance(self.case, EcoIQOSCase):
            raise ValueError("Existing Mizan case required")
        if not isinstance(self.gates, tuple) or len(self.gates) != len(GATES) or any(
                g is not None and type(g) is not bool for g in self.gates):
            raise ValueError("Explicit hard gates required")
        if not isinstance(self.scenarios, tuple) or not 1 <= len(self.scenarios) <= 10:
            raise ValueError("Bounded explicit scenario family required")
        names = []
        for name, rows in self.scenarios:
            required(name)
            names.append(name)
            if not isinstance(rows, tuple) or len(rows) != 100 or any(
                    not isinstance(r, AnnualScenario) for r in rows):
                raise ValueError("Full annual horizon required")
            if tuple(r.year for r in rows) != tuple(range(1,101)):
                raise ValueError("No gaps or duplicate years")
        if len(set(names)) != len(names):
            raise ValueError("Duplicate scenario")


def compare_portfolios(portfolios, *, scope, base_year, resource_unit, metric_units, baseline_key):
    required(scope, resource_unit, baseline_key)
    if type(base_year) is not int or not 1900 <= base_year <= 2100:
        raise ValueError("Explicit calendar base required")
    if not isinstance(metric_units, tuple) or len(metric_units) != len(METRICS):
        raise ValueError("Explicit common units required")
    required(*metric_units)
    if metric_units[1] != resource_unit:
        raise ValueError("Water metric must share budget unit")
    if not isinstance(portfolios, tuple) or not 2 <= len(portfolios) <= 50 or any(
            not isinstance(p, Portfolio) for p in portfolios):
        raise ValueError("Bounded portfolio family required")
    if len({p.key for p in portfolios}) != len(portfolios) or baseline_key not in {p.key for p in portfolios}:
        raise ValueError("Unique alternatives including baseline required")
    families = {tuple(sorted(name for name, _ in p.scenarios)) for p in portfolios}
    if len(families) != 1:
        raise ValueError("Common stress scenario family required")
    reports = {}
    for p in portfolios:
        reasons = [g for g, value in zip(GATES, p.gates) if value is not True]
        decision = evaluate_case(p.case)
        if decision.blocked_by or decision.next_stage not in (SIMULATE_ISLAH, HUMAN_REVIEW_FOR_IMPLEMENTATION):
            reasons.append("KERNEL_GATE")
        horizons = {}
        details = []
        for name, rows in p.scenarios:
            for row in rows:
                if row.source.geography != scope:
                    raise ValueError("Source scope mismatch")
                if row.metrics[1] != row.proposed:
                    raise ValueError("Water use metric must match proposed budget use")
                q = [FlowQuantity(k, v, resource_unit, row.source) for k,v in zip(
                    ("available","reserve","essential","proposed"),
                    (row.available,row.reserve,row.essential,row.proposed))]
                budget = resource_capacity(availability=q[0],ecological_reserve=q[1],
                    essential_needs=q[2],proposed_use=q[3],scope=scope,
                    period=str(base_year+row.year),unit=resource_unit)
                if budget["status"] != "WITHIN_DECLARED_BUDGET":
                    reasons.append("RESOURCE_BUDGET")
                if None in row.metrics:
                    reasons.append("MISSING_METRIC")
                details.append({"scenario":name,"year":row.year,"budget":budget,
                                "metrics":row.metrics,"source_sha256":row.source.content_sha256})
        for h in HORIZONS:
            # Worst cumulative annual flows/deficits, not expected values.
            totals = []
            for _, rows in p.scenarios:
                totals.append([None if any(r.metrics[i] is None for r in rows[:h])
                               else fsum(r.metrics[i] for r in rows[:h]) for i in range(len(METRICS))])
            horizons[str(h)] = [None if any(t[i] is None for t in totals)
                                else max(t[i] for t in totals) for i in range(len(METRICS))]
        reports[p.key] = {"blocked_by":sorted(set(reasons)),"horizons":horizons,"annual":details,
                          "case_id":p.case.case_id,"gates":p.gates}
    eligible = [k for k,r in reports.items() if not r["blocked_by"]]
    frontier = {}
    for h in map(str,HORIZONS):
        def dominates(a,b,horizon=h):
            x,y = reports[a]["horizons"][horizon], reports[b]["horizons"][horizon]
            return all(i<=j for i,j in zip(x,y)) and any(i<j for i,j in zip(x,y))
        frontier[h] = [a for a in eligible if not any(dominates(b,a) for b in eligible if a!=b)]
    payload = {"scope":scope,"base_year":base_year,"baseline":baseline_key,
               "metrics":METRICS,"metric_units":metric_units,"resource_unit":resource_unit,
               "portfolios":reports,"pareto_by_horizon":frontier}
    return payload | {"report_sha256":digest(payload),"selected":None,
                      "probabilities":None,"publication_authorized":False,
                      "implementation_authorized":False,"requires_human_review":True}
