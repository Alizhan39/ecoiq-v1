"""One executable, strictly synthetic Civilization Studio research case.

This is a research demonstration, not a forecast, religious ruling, automated
intervention, public API or production capability. It assembles existing OS
contracts rather than creating a second decision authority.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from math import isclose

from ecoiq_os.flow import FlowEdge, FlowNode, UniversalFlowGraph
from ecoiq_os.formula_discovery import Observation, discover
from ecoiq_os.islah import IslahProposal
from ecoiq_os.kernel import EcoIQOSCase, evaluate_case
from islamic_knowledge.contracts import KnowledgeBinding, PrincipleDefinition
from islamic_knowledge.principles import DRAFT_PRINCIPLES
from mizan.system_balance import BalanceDimension, INSUFFICIENT_DATA, MIZAN_DIMENSIONS, assess_balance


UNIT = "million m3/year"
CASE_ID = "synthetic-water-v1"
REVIEW_LOCATOR = "https://sunnah.com/nawawi40:32"
NOTICE = "Synthetic teaching example only — not Kazakhstan observations, forecast, religious ruling or policy advice."


def _scenario(formula, *, key, title, supply, recovery, training_range):
    """Closed toy mass balance; recovery is an assumption, not a fitted effect."""
    if not training_range[0] <= supply <= training_range[1] or not 0 <= recovery <= 0.5:
        raise ValueError("Scenario lies outside the declared demonstration bounds.")
    baseline_delivery = formula.predict(supply)
    if not 0 <= baseline_delivery <= supply:
        raise ValueError("Fitted delivery violates the toy water balance.")
    delivered = baseline_delivery + recovery * (supply - baseline_delivery)
    residual = supply - delivered
    return {
        "id": key, "title": title, "year": 2050, "kind": "synthetic_scenario",
        "supply": supply, "delivery": delivered, "residual": residual,
        "recovery_assumption": recovery, "unit": UNIT,
        "conserves_water": isclose(supply, delivered + residual, rel_tol=1e-12),
        "cost": None, "ecological_impact": None, "uncertainty": None,
        "implementation_allowed": False,
    }


def run_demo() -> dict:
    """Return a JSON-compatible, reproducible report with all gates preserved."""
    xs = (100, 120, 140, 160, 180, 110, 150, 170)
    rows = tuple(Observation(2000 + i, x, 0.8 * x, f"{CASE_ID}:row:{i}") for i, x in enumerate(xs))
    fit = discover(rows, dataset_id=CASE_ID, dataset_kind="synthetic",
                   input_unit=UNIT, output_unit=UNIT, holdout_start=2005)
    # Existing Quran-inspired draft definitions; a new no-harm review question
    # has only a citation locator, deliberately no fabricated SourceRecord.
    concepts = ("mizan", "amanah", "israf", "khalifah", "adl", "islah", "maqasid")
    drafts = tuple(p for p in DRAFT_PRINCIPLES if p.concept in concepts)
    no_harm = PrincipleDefinition(
        id="ecoiq.water.no_harm.draft.v1", concept="la_darar_wa_la_dirar", version="1",
        statement="Investigate harm and unintended consequences before proposing a water intervention.",
        scope="Synthetic water research question; no religious or legal ruling.", source_ids=(),
    )
    bindings = tuple(KnowledgeBinding(p) for p in (*drafts, no_harm))
    ethics = []
    for binding in bindings:
        definition = binding.definition
        gate = binding.assess()
        ethics.append({
            "id": definition.id, "concept": definition.concept, "question": definition.statement,
            "quran_locators": [ref.locator for ref in definition.quran_references],
            "hadith_review_locator": REVIEW_LOCATOR if definition is no_harm else None,
            "source_status": "review_pending", "ready": gate.ready,
            "blocked_by": list(gate.reasons),
        })
    graph = UniversalFlowGraph(
        nodes=(FlowNode("supply", "Synthetic supply", "source"),
               FlowNode("network", "Water distribution", "process"),
               FlowNode("users", "End users", "household"),
               FlowNode("residual", "Unallocated water", "sink")),
        edges=(FlowEdge("in", "supply", "network", "water", period="reference",
                        unit=UNIT, evidence_refs=()),
               FlowEdge("out", "network", "users", "water", period="reference", unit=UNIT),
               FlowEdge("res", "network", "residual", "water", period="reference", unit=UNIT)),
    )
    # Real-world observations and Mizan thresholds remain unknown.
    balance = assess_balance(scope_level="region", dimensions=tuple(
        BalanceDimension(key, INSUFFICIENT_DATA, notes="No observed evidence in this synthetic case.")
        for key in MIZAN_DIMENSIONS), time_horizons=("reference", "2050-scenario"))
    decision = evaluate_case(EcoIQOSCase(CASE_ID, "water", "Investigate water delivery",
                                         graph, balance, fit.evidence_status, bindings))
    proposal = IslahProposal(
        id="water-recovery-draft", title="Investigate possible distribution improvements",
        intervention_level="process", target_mechanism="Hypothetical recoverable residual",
        current_rule="Synthetic baseline only", proposed_rule="Test alternative recovery fractions",
        expected_behaviour_change="Unknown", expected_flow_change="Toy redistribution only",
        affected_dimensions=("water", "resource_efficiency", "environment", "justice"),
        new_risks=("Ecological flows, cost, access and distribution impacts not measured.",),
    )
    variants = (
        ("baseline", "Baseline", 150, 0.0),
        ("recovery25", "Islah: 25% residual recovery assumed", 150, 0.25),
        ("recovery50", "Islah: 50% residual recovery assumed", 150, 0.5),
        ("stress", "Stress: lower supply assumed", 120, 0.0),
    )
    scenarios = [_scenario(fit.selected, key=key, title=title, supply=supply,
                           recovery=recovery, training_range=fit.training_input_range)
                 for key, title, supply, recovery in variants]
    # This is an explicit bounded toy search, not a multi-objective policy ranking.
    eligible = [s for s in scenarios if s["supply"] == 150]
    best = max(eligible, key=lambda item: item["delivery"])
    roles = [
        {"title": "Mizan Water Systems Engineer", "research_gap": "Measure flows and validate water balance",
         "competencies": ["Hydrology", "Mass balance", "Sensor QA"], "demand_verified": False},
        {"title": "Amanah Scenario Analyst", "research_gap": "Quantify uncertainty and future trade-offs",
         "competencies": ["Statistics", "Scenario analysis", "Risk communication"], "demand_verified": False},
        {"title": "Ethical Evidence Researcher", "research_gap": "Obtain verified sources and independent review",
         "competencies": ["Source provenance", "Causal methods", "Research ethics"], "demand_verified": False},
        {"title": "Civilization Visualisation Engineer", "research_gap": "Connect reviewed data to accessible visualisations",
         "competencies": ["Data visualisation", "GIS", "Media provenance"], "demand_verified": False},
    ]
    storyboard = [
        {"id": "history", "kind": "archive_required", "year": None,
         "caption": "Historical footage and observed data not available.", "scenario_id": None,
         "delivery": None, "unit": UNIT},
        {"id": "reference", "kind": "synthetic_observation", "year": rows[-1].period,
         "caption": "Last synthetic sample — not an actual historical observation.",
         "scenario_id": None, "delivery": rows[-1].y, "unit": UNIT},
    ]
    storyboard.extend({
        "id": s["id"], "kind": "synthetic_scenario", "year": s["year"],
        "caption": s["title"] + " — illustrative arithmetic, not a forecast.",
        "scenario_id": s["id"], "delivery": s["delivery"], "unit": UNIT,
    } for s in scenarios)
    payload = {
        "schema_version": 1, "case_id": CASE_ID, "notice": NOTICE,
        "question": "How could a water distribution system be studied responsibly?",
        "dataset": {"kind": "synthetic", "observations": [asdict(r) for r in rows]},
        "ethics": ethics, "flow": graph.to_dict(),
        "formula": {**asdict(fit), "expression": fit.selected.expression,
                    "evidence_status": fit.evidence_status, "requires_review": fit.requires_review},
        "mizan": balance.to_dict(), "decision": asdict(decision), "islah": proposal.to_dict(),
        "scenarios": scenarios, "bounded_search": {
            "objective": "Illustrative delivery at equal assumed supply only",
            "best_toy_candidate": best["id"], "policy_recommendation": None,
            "unmeasured_tradeoffs": ["cost", "ecology", "equity", "risk"],
        },
        "proposed_roles": roles, "storyboard": storyboard,
        "publication_allowed": False, "video_generated": False,
        "ai_research": {"status": "not_executed", "provider": None,
                        "planned_use": "Hypothesis suggestions and narration via the existing model gateway."},
    }
    # Normalize tuples and other JSON-compatible containers at the contract boundary.
    payload = json.loads(json.dumps(payload, allow_nan=False))
    payload["run_sha256"] = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                             allow_nan=False).encode()).hexdigest()
    return payload


def main():
    parser = argparse.ArgumentParser(description=NOTICE)
    parser.add_argument("--format", choices=("json", "html"), default="json")
    args = parser.parse_args()
    report = run_demo()
    if args.format == "html":
        from ecoiq_os.civilization_report import render_html
        print(render_html(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
