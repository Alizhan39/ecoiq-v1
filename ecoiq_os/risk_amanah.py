"""Bounded scenario stress tests and decision review, not predictions or authority."""
from dataclasses import dataclass, asdict
from math import isfinite
from datetime import date

from ecoiq_os.research_contract import Provenance, digest, required
from ecoiq_os.kernel import EcoIQOSCase, evaluate_case, SIMULATE_ISLAH, HUMAN_REVIEW_FOR_IMPLEMENTATION

RISK_DOMAINS = ("water", "energy", "economic", "financial", "technology",
                "supply_chain", "climate", "biodiversity", "food", "social",
                "health", "infrastructure", "cyber", "institutional", "geopolitical")
HORIZONS = (1, 5, 10, 25, 50, 100)


def bounded(v, lo=0, hi=1):
    if type(v) not in (int, float) or not isfinite(v) or not lo <= v <= hi:
        raise ValueError("Finite bounded value required")
    return float(v)


@dataclass(frozen=True)
class RiskNode:
    key: str
    domain: str
    initial_loss: float
    source: Provenance

    def __post_init__(self):
        required(self.key)
        if self.domain not in RISK_DOMAINS or not isinstance(self.source, Provenance):
            raise ValueError("Known risk domain and provenance required")
        bounded(self.initial_loss)


@dataclass(frozen=True)
class Dependency:
    upstream: str
    downstream: str
    transmission: float
    source: Provenance

    def __post_init__(self):
        required(self.upstream, self.downstream)
        if self.upstream == self.downstream or not isinstance(self.source, Provenance):
            raise ValueError("Distinct endpoints and evidence required")
        bounded(self.transmission)


def cascade(nodes, dependencies, *, rounds):
    """Deterministic max-path loss screening; not probabilities or physical simulation.

    Each round preserves initial shocks and propagates the maximum transmitted
    fractional loss. Parallel impacts are not added; cumulative interactions
    may therefore be understated. Cycles are bounded by the explicit horizon.
    """
    nodes, dependencies = tuple(nodes), tuple(dependencies)
    if not 1 <= len(nodes) <= 500 or len(dependencies) > 5000 or type(rounds) is not int or not 1 <= rounds <= 100:
        raise ValueError("Bounded scenario required")
    if any(not isinstance(n,RiskNode) for n in nodes) or any(not isinstance(e,Dependency) for e in dependencies):
        raise ValueError("Validated graph records required")
    state = {n.key:n.initial_loss for n in nodes}
    if len(state) != len(nodes):
        raise ValueError("Duplicate node")
    pairs = set()
    for edge in dependencies:
        pair = (edge.upstream,edge.downstream)
        if pair in pairs or any(k not in state for k in pair):
            raise ValueError("Unique resolved dependencies required")
        pairs.add(pair)
    history = [dict(state)]
    for _ in range(rounds):
        nxt = dict(state)
        for e in dependencies:
            nxt[e.downstream] = max(nxt[e.downstream],state[e.upstream]*e.transmission)
        history.append(nxt)
        if nxt == state:
            break
        state = nxt
    return {"status":"MODELLED_EXPERIMENTAL","history":history,"loss_fraction":history[-1],
            "converged":len(history)>1 and history[-1]==history[-2],
            "source_hashes":[r.source.content_sha256 for r in nodes+dependencies],
            "probability":None,"implementation_authorized":False,"publication_authorized":False,
            "requires_human_review":True}


@dataclass(frozen=True)
class StressAccount:
    asset: str
    currency: str
    period: str
    revenue: float
    variable_cost: float
    fixed_cost: float
    debt_service: float
    source: Provenance

    def __post_init__(self):
        required(self.asset,self.currency,self.period)
        for v in (self.revenue,self.variable_cost,self.fixed_cost,self.debt_service):
            bounded(v,0,1e16)
        if not isinstance(self.source,Provenance):
            raise ValueError("Source required")


def stress_test(account, *, revenue_loss, variable_cost_increase, fixed_cost_increase):
    """One-period cash proxy; excludes taxes, capex and working capital."""
    revenue = account.revenue*(1-bounded(revenue_loss))
    variable = account.variable_cost*(1+bounded(variable_cost_increase,0,10))
    fixed = account.fixed_cost*(1+bounded(fixed_cost_increase,0,10))
    operating = revenue-variable-fixed
    return {"asset":account.asset,"currency":account.currency,"period":account.period,
            "operating_cash_proxy":operating,"after_debt_service_proxy":operating-account.debt_service,
            "debt_service_coverage_proxy":None if account.debt_service==0 else operating/account.debt_service,
            "source_sha256":account.source.content_sha256,
            "status":"MODELLED_EXPERIMENTAL","probability":None,
            "implementation_authorized":False,"requires_human_review":True}


@dataclass(frozen=True)
class Alternative:
    key: str
    horizon_years: int
    # All metrics minimized, with explicit common basis: cost, water, emissions, unmet essential need.
    metrics: tuple[float | None, ...]
    gates: tuple[bool | None, ...]
    source: Provenance
    case: EcoIQOSCase

    def __post_init__(self):
        required(self.key)
        if type(self.horizon_years) is not int or self.horizon_years not in HORIZONS:
            raise ValueError("Supported horizon required")
        if not isinstance(self.metrics,tuple) or len(self.metrics)!=4 or not isinstance(self.gates,tuple) or len(self.gates)!=4:
            raise ValueError("Four metrics and four gates required")
        for v in self.metrics:
            if v is not None:
                bounded(v,0,1e16)
        if any(v is not None and type(v) is not bool for v in self.gates):
            raise ValueError("Explicit gate state required")
        if not isinstance(self.source,Provenance) or not isinstance(self.case,EcoIQOSCase):
            raise ValueError("Provenance and existing kernel case required")


def compare_alternatives(rows, *, units, scope, period):
    """Pareto comparison after candidate-specific kernel and hard gates."""
    required(scope,period)
    if not isinstance(units,tuple) or len(units)!=4:
        raise ValueError("Four explicit comparable metric units required")
    required(*units)
    rows=tuple(rows)
    if not 2<=len(rows)<=500 or any(not isinstance(r,Alternative) for r in rows):
        raise ValueError("At least two bounded alternatives required")
    if len({r.key for r in rows})!=len(rows) or len({r.horizon_years for r in rows})!=1:
        raise ValueError("Unique comparable alternatives required")
    eligible, blocked = [], {}
    for row in rows:
        reasons=[]
        if row.source.geography!=scope:
            reasons.append("SCOPE_MISMATCH")
        if False in row.gates:
            reasons.append("HARD_GATE")
        if None in row.gates or None in row.metrics:
            reasons.append("INSUFFICIENT_DATA")
        decision=evaluate_case(row.case)
        if decision.blocked_by or decision.next_stage not in (SIMULATE_ISLAH,HUMAN_REVIEW_FOR_IMPLEMENTATION):
            reasons.append("KERNEL_GATE")
        if reasons:
            blocked[row.key]=reasons
        else:
            eligible.append(row)
    frontier=[a.key for a in eligible if not any(
        all(x<=y for x,y in zip(b.metrics,a.metrics)) and any(x<y for x,y in zip(b.metrics,a.metrics))
        for b in eligible if a.key!=b.key)]
    payload={"scope":scope,"period":period,"units":units,"horizon_years":rows[0].horizon_years,
             "alternatives":[{"key":r.key,"case_id":r.case.case_id,"metrics":r.metrics,
                              "gates":r.gates,"source_sha256":r.source.content_sha256} for r in rows],
             "blocked":blocked,"pareto_candidates":frontier}
    return payload | {"report_sha256":digest(payload),"selected":None,
                      "implementation_authorized":False,"publication_authorized":False,
                      "requires_human_review":True}


@dataclass(frozen=True)
class AmanahReview:
    report_sha256: str
    decision_owner: str
    reviewer: str
    rationale: str
    conflicts_disclosed: str
    reviewed_on: date
    next_review_on: date
    outcome: str

    def __post_init__(self):
        required(self.decision_owner,self.reviewer,self.rationale,self.conflicts_disclosed)
        if len(self.report_sha256)!=64 or any(c not in "0123456789abcdef" for c in self.report_sha256):
            raise ValueError("Report digest required")
        if self.decision_owner==self.reviewer:
            raise ValueError("Independent reviewer required")
        if type(self.reviewed_on) is not date or type(self.next_review_on) is not date or not self.reviewed_on<=date.today()<=self.next_review_on or self.next_review_on<=self.reviewed_on:
            raise ValueError("Valid review window required")
        if self.outcome not in ("revise","reject","refer_for_authorized_decision"):
            raise ValueError("Review cannot authorize implementation")


def review_record(report, receipt):
    if not isinstance(receipt,AmanahReview):
        raise ValueError("Review receipt required")
    payload={k:v for k,v in report.items() if k not in
             ("report_sha256","selected","implementation_authorized","publication_authorized","requires_human_review")}
    if digest(payload)!=receipt.report_sha256 or report.get("report_sha256")!=receipt.report_sha256:
        raise ValueError("Changed report or mismatched receipt")
    if report.get("implementation_authorized") is not False or report.get("publication_authorized") is not False or report.get("selected") is not None:
        raise ValueError("Unexpected report authority")
    data=asdict(receipt)
    data["reviewed_on"]=receipt.reviewed_on.isoformat()
    data["next_review_on"]=receipt.next_review_on.isoformat()
    return {"receipt":data,"receipt_sha256":digest(data),"identity_authenticated":False,
            "implementation_authorized":False,"publication_authorized":False}
