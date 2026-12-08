"""Offline reviewed WDI experiment preparation; no automatic policy approval."""
from datetime import date
from math import fsum, isclose, isfinite
from importlib.metadata import version
from ecoiq_os.unified_data_lake import prepare
from ecoiq_os.research_contract import digest, Provenance, Study, required
from ecoiq_os.scientific_dispatch import MODULES, run_study

REQUIREMENTS = {
    "optimization": "Reviewed objective, weights and resource constraints",
    "neural": "Adequate training sample and held-out evaluation",
    "jax": "Reviewed differentiable model and units",
    "causal": "Identification assumptions, confounders and falsification",
    "pareto": "Comparable objectives and noncompensable constraints",
    "process": "Measured process arrival/service distributions",
    "sensitivity": "Reviewed model and defensible parameter distributions",
    "rl": "Validated environment, transitions and safe reward",
    "distributed": "Reviewed scenario model and independent serial parity",
    "registry": "Completed experiment and evaluation manifest",
}


def series_manifest(code, raw, *, years):
    snapshot = prepare(code, raw)
    if (not isinstance(years, tuple) or not 2 <= len(years) <= 31
            or any(type(y) is not int for y in years)
            or sorted(set(years)) != list(years)):
        raise ValueError("Explicit sorted unique years required")
    rows = {int(row["period"]): row for row in snapshot["rows"]}
    if any(y not in rows or rows[y]["value"] is None for y in years):
        raise ValueError("Missing observations cannot be imputed")
    selected = [rows[y] for y in years]
    payload = {"source_version": snapshot["version"], "source_url": snapshot["source"],
               "raw_sha256": snapshot["raw_sha256"], "parser_version": snapshot["parser_version"],
               "years": list(years), "rows": selected, "scope": "KAZ",
               "unit": selected[0]["unit"], "source_indicator": code}
    return payload | {"dataset_sha256": digest(payload)}


def mean_plan(code, raw, *, years, study, review, authenticate_review):
    """Trusted offline caller supplies an external review authenticator.
    A declaration alone is insufficient. Only descriptive equal-weight mean.
    """
    if not isinstance(study, Study):
        raise ValueError("Study required")
    study.validate()
    dataset = series_manifest(code, raw, years=years)
    required(review.get("reviewer"), review.get("receipt_id"))
    if (review.get("dataset_sha256") != dataset["dataset_sha256"]
            or review.get("code_sha256") != study.code_sha256
            or review.get("method") != "equal_weight_historical_mean"
            or review.get("rights") not in ("licensed", "owned", "public_domain")
            or review.get("outcome") != "approved_for_research"
            or not date.fromisoformat(review["reviewed_on"]) <= date.today() <= date.fromisoformat(review["expires_on"])
            or not callable(authenticate_review) or authenticate_review(dict(review)) is not True):
        raise ValueError("Authenticated current dataset and method review required")
    if study.geography != "KAZ" or study.period != f"{years[0]}:{years[-1]}":
        raise ValueError("Study scope or period mismatch")
    if not any(isinstance(s, Provenance) and s.content_sha256 == dataset["raw_sha256"]
               and s.version == dataset["source_version"] and s.locator == dataset["source_url"]
               and s.geography == "KAZ" and s.rights == review["rights"] for s in study.sources):
        raise ValueError("Study source does not bind archived bytes")
    values = [row["value"] for row in dataset["rows"]]
    inputs = {"method": "numpy", "inputs": {"values": values,
              "weights": [1 / len(values)] * len(values)}}
    payload = {"dataset": dataset, "module": "optimization", "inputs": inputs,
               "study_id": study.study_id, "case_id": study.case.case_id,
               "code_sha256": study.code_sha256, "model_version": study.model_version,
               "assumptions": list(study.assumptions), "limitations": list(study.limitations),
               "review_sha256": digest(review)}
    return payload | {"experiment_sha256": digest(payload)}


def run_historical_mean(code, raw, *, years, study, review, authenticate_review):
    plan = mean_plan(code, raw, years=years, study=study, review=review,
                     authenticate_review=authenticate_review)
    result = run_study(study, "optimization", plan["inputs"])
    values = plan["inputs"]["inputs"]["values"]
    expected = fsum(values) / len(values)
    actual = result["result"]["result"]
    if type(actual) not in (int, float) or not isfinite(actual) or not isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError("Independent arithmetic reference mismatch")
    return {"plan": plan, "report": result, "report_sha256": digest(result),
            "reference_parity": True, "numpy_version": version("numpy"),
            "historical_range": [min(values), max(values)],
            "uncertainty_interval": None, "forecast": False,
            "publication_authorized": False, "implementation_authorized": False,
            "requires_human_review": True}


def module_inventory():
    return {key: {"entry": list(MODULES[key]), "required": REQUIREMENTS[key],
                  "adapter_available": key == "optimization",
                  "real_data_execution_verified": False} for key in MODULES}
