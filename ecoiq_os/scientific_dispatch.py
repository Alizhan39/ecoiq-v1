"""Allowlisted adapters over existing labs. Offline trusted use only."""
from importlib import import_module

from ecoiq_os.research_contract import Study, digest


MODULES = {
    "optimization": ("scientific_lab", "run_research"),
    "neural": ("neural_lab", "train_regression"),
    "jax": ("jax_lab", "quadratic_sensitivity"),
    "causal": ("causal_lab", "estimate_effect"),
    "pareto": ("pareto_mizan_lab", "optimize_mizan"),
    "process": ("process_simulation_lab", "simulate_process"),
    "sensitivity": ("sensitivity_lab", "analyze_sensitivity"),
    "rl": ("rl_twin_lab", "train_inventory_policy"),
    "distributed": ("distributed_lab", "evaluate_scenarios"),
    "registry": ("experiment_registry_lab", "record_experiment"),
}


def run_study(study: Study, module: str, inputs: dict) -> dict:
    """Trusted local dispatch; not an API, worker sandbox or authorization boundary."""
    study.validate()
    if module not in MODULES or not isinstance(inputs, dict) or "context" in inputs:
        raise ValueError("Invalid module or inputs")
    from ecoiq_os.scientific_lab import ResearchContext
    context = ResearchContext(study.case, tuple(
        f"{s.source_id}:{s.version}:{s.content_sha256}" for s in study.sources),
        study.assumptions)
    if module != "causal":
        context.validate()
    path, entry = MODULES[module]
    fn = getattr(import_module("ecoiq_os." + path), entry)
    result = fn(context, **inputs)
    if not isinstance(result, dict) or result.get("publication_authorized") is not False or result.get("implementation_authorized") is not False:
        raise ValueError("Unexpected research output authorization")
    return {
        "study_id": study.study_id, "case_id": study.case.case_id,
        "module": module, "model_version": study.model_version,
        "code_sha256": study.code_sha256, "geography": study.geography,
        "period": study.period, "methodology": study.methodology,
        "assumptions": list(study.assumptions), "limitations": list(study.limitations),
        "source_versions": list(context.evidence_refs),
        "result": result, "result_sha256": digest(result),
        "evidence_independently_verified": False,
        "confidence_level": None, "uncertainty_range": None,
        "requires_human_review": True, "publication_authorized": False,
        "implementation_authorized": False,
    }
