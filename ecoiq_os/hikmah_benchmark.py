"""Small reproducible Hikmah contract benchmark, not a scientific quality score."""
from ecoiq_os.hikmah_lab import preview, validate_answer

MAX_MODELS = 3
MAX_TRIALS = 3


def plan(report, keys, trials):
    keys = list(keys)
    if (len(keys) > MAX_MODELS or len(set(keys)) != len(keys)
            or any(not isinstance(k, str) or not 1 <= len(k) <= 180 or k != k.strip() for k in keys)
            or type(trials) is not int or not 1 <= trials <= MAX_TRIALS):
        raise ValueError("Expected up to three unique model keys and one to three trials.")
    return {"schema_version": 1, "case_id": report["case_id"], "run_sha256": report["run_sha256"],
            "prompt_sha256": preview(report)["prompt_sha256"], "dataset_kind": "synthetic",
            "model_keys": keys, "trials_per_key": trials, "planned_gateway_requests": len(keys) * trials,
            "live_execution_requested": False, "registry_checked": False, "results": [],
            "scientific_validation": "NOT_PERFORMED", "religious_review": "PENDING",
            "publication_allowed": False, "implementation_allowed": False,
            "note": "Schema adherence only; hypotheses require independent human and empirical review."}


def evaluate_trial(report, key, response, elapsed_ms):
    """Keep routing attribution separate from structural validation."""
    routing = response.get("routing") or {}
    served = (routing.get("model") or {}).get("key")
    pinned = (routing.get("pinned_model") or {}).get("key")
    fallback = routing.get("fallback_used")
    exact_route = served == key and pinned == key and fallback is False
    try:
        if response.get("success") is not True:
            raise ValueError("No successful generation.")
        hypotheses = validate_answer(response.get("answer"), report)
        status = "SCHEMA_VALID"
    except ValueError:
        hypotheses, status = [], "SCHEMA_REJECTED"
    return {"requested_key": key, "served_key": served, "pinned_key": pinned,
            "resolved_model_name": routing.get("resolved_model_name"), "fallback_used": fallback,
            "exact_route": exact_route, "status": status, "elapsed_ms": elapsed_ms,
            "request_id": response.get("request_id"), "hypotheses": hypotheses}


def failed_trial(key, code, elapsed_ms):
    return {"requested_key": key, "served_key": None, "pinned_key": None,
            "resolved_model_name": None, "fallback_used": None, "exact_route": False,
            "status": "GATEWAY_ERROR", "error_code": code, "elapsed_ms": elapsed_ms,
            "request_id": None, "hypotheses": []}


def summarize(keys, rows):
    summaries = []
    for key in keys:
        group = [r for r in rows if r["requested_key"] == key]
        attributed = [r for r in group if r["exact_route"]]
        passed = sum(r["status"] == "SCHEMA_VALID" for r in attributed)
        summaries.append({
            "requested_key": key, "gateway_requests": len(group),
            "gateway_errors": sum(r["status"] == "GATEWAY_ERROR" for r in group),
            "exact_route_responses": len(attributed), "exact_route_schema_valid": passed,
            "exact_route_schema_rate": passed / len(attributed) if attributed else None,
            "unattributed_responses": sum(r["status"] != "GATEWAY_ERROR" and not r["exact_route"] for r in group),
        })
    return summaries
