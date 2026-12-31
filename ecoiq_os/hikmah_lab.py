"""Hikmah Lab: bounded, untrusted research drafts, never scientific approval."""
from __future__ import annotations

import json
from hashlib import sha256

FAMILIES = ("constant", "proportional", "affine")
MAX_ANSWER = 12000
DRAFT_FIELDS = {"question", "candidate_family", "principle_ids", "measurements",
                "experiment", "falsifier"}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field.")
        result[key] = value
    return result


def _text(value, limit=500):
    if (not isinstance(value, str) or not 1 <= len(value.strip()) <= limit
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in value)):
        raise ValueError("Invalid draft text.")
    return value.strip()


def _list(value, *, maximum, item_limit):
    if not isinstance(value, list) or not 1 <= len(value) <= maximum:
        raise ValueError("Invalid draft list.")
    values = [_text(item, item_limit) for item in value]
    if len(set(values)) != len(values):
        raise ValueError("Duplicate draft list entry.")
    return values


def build_prompt(report):
    """Only selected, fixed synthetic report fields leave the application."""
    context = {
        "case_id": report["case_id"],
        "dataset_kind": "synthetic",
        "question": report["question"],
        "ethical_research_questions": [
            {"id": row["id"], "concept": row["concept"], "question": row["question"]}
            for row in report["ethics"]
        ],
        "unknowns": ["real observations", "cost", "ecological impact", "uncertainty", "equity"],
        "candidate_families": FAMILIES,
    }
    return (
        "Propose one or two TESTABLE water-system research hypotheses. "
        "The context is synthetic; the ethical questions are draft operationalisations, "
        "not authoritative religious interpretations. Do not quote or invent scripture, "
        "claim results, recommend implementation, or provide executable formulas. "
        "Return only a JSON object with key hypotheses, a list of objects with exactly "
        "these keys: question (string), candidate_family (one of constant, proportional, affine), "
        "principle_ids (list of 1-3 exact IDs from context), measurements (list of 1-5 strings), "
        "experiment (string), falsifier (string). Each string at most 500 characters; "
        "each measurement at most 160. No Markdown. "
        "Propose experiments and falsifiers, not conclusions. Context: "
        + json.dumps(context, ensure_ascii=True, separators=(",", ":"))
    )


def validate_answer(raw, report):
    """Schema validation is not factual, religious or causal validation."""
    if not isinstance(raw, str) or len(raw) > MAX_ANSWER:
        raise ValueError("Invalid research draft.")
    try:
        obj = json.loads(raw, object_pairs_hook=_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Invalid research draft JSON.") from exc
    if not isinstance(obj, dict) or set(obj) != {"hypotheses"}:
        raise ValueError("Unexpected research draft fields.")
    rows = obj["hypotheses"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 2:
        raise ValueError("Expected one or two hypotheses.")
    permitted_ids = {row["id"] for row in report["ethics"]}
    validated = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != DRAFT_FIELDS:
            raise ValueError("Unexpected hypothesis fields.")
        family = row["candidate_family"]
        if family not in FAMILIES:
            raise ValueError("Unsupported candidate family.")
        ids = _list(row["principle_ids"], maximum=3, item_limit=160)
        if not set(ids) <= permitted_ids:
            raise ValueError("Unknown ethical research question.")
        validated.append({
            "question": _text(row["question"]),
            "candidate_family": family,
            "principle_ids": ids,
            "measurements": _list(row["measurements"], maximum=5, item_limit=160),
            "experiment": _text(row["experiment"]),
            "falsifier": _text(row["falsifier"]),
            "validation_status": "UNTESTED",
            "religious_review_status": "PENDING",
        })
    return validated


def preview(report):
    prompt = build_prompt(report)
    return {
        "schema_version": 1, "case_id": report["case_id"], "run_sha256": report["run_sha256"],
        "dataset_kind": "synthetic", "candidate_families": list(FAMILIES),
        "research_question_ids": [row["id"] for row in report["ethics"]],
        "prompt_sha256": sha256(prompt.encode()).hexdigest(),
        "model_execution_requested": False, "hypotheses": [],
        "publication_allowed": False, "implementation_allowed": False,
        "scientific_validation": "NOT_PERFORMED", "requires_human_review": True,
    }


def draft_result(report, response):
    if not isinstance(response, dict) or response.get("success") is not True:
        raise ValueError("Invalid gateway response.")
    hypotheses = validate_answer(response.get("answer"), report)
    result = preview(report)
    # Routing metadata is returned by the existing gateway, not model text.
    routing = response.get("routing") or {}
    model = routing.get("model") or {}
    result.update(
        model_execution_requested=True, hypotheses=hypotheses,
        model_key=model.get("key"), model_name=model.get("name"),
        request_id=response.get("request_id"),
        note="Unverified AI draft: not a discovery, forecast, religious ruling or permission.",
    )
    return result
